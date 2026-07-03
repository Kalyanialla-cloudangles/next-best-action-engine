import logging
import os
import sys
import time
from typing import Any, Dict, List, Tuple

from nba_system.features.feature_service import feature_service
from nba_system.models.workspace_schemas import (
    ActionHistoryItem,
    CustomerInfo,
    CustomerIntelligence,
    RecommendedChannel,
    ScoreItem,
    TopAction,
    WorkspaceResponse,
)
from nba_system.services.csv_loader import csv_loader
from nba_system.services.executive_summary_generator import executive_summary_generator
from nba_system.services.customer_intelligence_builder import customer_intelligence_builder
from nba_system.services.reason_code_generator import reason_code_generator
from nba_system.services.scoring_service import scoring_service
from nba_system.utils.exceptions import CustomerNotFoundError

logger = logging.getLogger(__name__)

PRODUCT_META: Dict[str, Dict[str, Any]] = {
    "credit_card": {
        "display_name": "Credit Card",
        "channel": "RM Call",
        "business_value_base": 12000,
        "description": "Premium rewards card with exclusive travel and lifestyle benefits",
        "ownership_flag": "has_credit_card",
    },
    "personal_loan": {
        "display_name": "Personal Loan",
        "channel": "RM Call",
        "business_value_base": 15000,
        "description": "Instant approval personal loan at competitive interest rates",
        "ownership_flag": "has_personal_loan",
    },
    "home_loan": {
        "display_name": "Home Loan",
        "channel": "RM Call",
        "business_value_base": 25000,
        "description": "Attractive home loan with flexible repayment options",
        "ownership_flag": "has_home_loan",
    },
    "fixed_deposit": {
        "display_name": "Fixed Deposit",
        "channel": "Email",
        "business_value_base": 10000,
        "description": "High-yield fixed deposit with special rate for existing customers",
        "ownership_flag": "has_fixed_deposit",
    },
    "mutual_fund": {
        "display_name": "Mutual Fund",
        "channel": "Email",
        "business_value_base": 9000,
        "description": "Tax-saving ELSS fund with Section 80C benefit and growth potential",
        "ownership_flag": "has_mutual_fund",
    },
    "retention": {
        "display_name": "Retention Offer",
        "channel": "Phone Call",
        "business_value_base": 20000,
        "description": "Exclusive retention offer to strengthen banking relationship",
        "ownership_flag": None,
    },
    "churn": {
        "display_name": "Churn Intervention",
        "channel": "Phone Call",
        "business_value_base": 30000,
        "description": "Immediate intervention to prevent customer churn",
        "ownership_flag": None,
    },
}

PRODUCT_ORDER = ["credit_card", "personal_loan", "home_loan", "fixed_deposit", "mutual_fund", "retention", "churn"]

PRODUCT_CODE_PATTERNS: Dict[str, List[str]] = {
    "credit_card": ["CREDIT", "CC_"],
    "personal_loan": ["PERSONAL_LOAN", "PL_"],
    "home_loan": ["HOME_LOAN", "HL_"],
    "fixed_deposit": ["FD_", "FIXED"],
    "mutual_fund": ["MF_", "MUTUAL"],
}


def _get_persistence():
    """Lazy import to avoid startup circular imports."""
    try:
        backend_dir = os.path.normpath(
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
        )
        if backend_dir not in sys.path:
            sys.path.insert(0, backend_dir)
        from database.persistence_service import persistence
        return persistence
    except Exception:
        return None


class WorkspaceService:

    def __init__(self):
        self._feature_service = feature_service
        self._scoring_service = scoring_service
        self._reason_code_generator = reason_code_generator
        self._summary_generator = executive_summary_generator
        self._intelligence_builder = customer_intelligence_builder

    def get_workspace(self, customer_id: str) -> WorkspaceResponse:
        t0 = time.time()

        customers_df = csv_loader.get_customers()
        csv_loader.normalize_customer_ids()
        customer_id = csv_loader._parse_customer_id(customer_id)
        if customers_df is not None and customer_id not in customers_df["customer_id"].astype(str).values:
            raise CustomerNotFoundError(customer_id)

        features = self._feature_service.get_features(customer_id)
        features = self._feature_service.validate_features(features)

        # Additive: persist customer + features to PostgreSQL (fails silently)
        persistence = _get_persistence()
        if persistence is not None:
            try:
                persistence.upsert_customer(customer_id, features)
                persistence.save_features(customer_id, features)
            except Exception as exc:
                logger.debug("PostgreSQL customer/feature save skipped: %s", exc)

        scored_products = self._score_with_ml(customer_id, features)

        top_actions = self._build_top_actions_from_ml(scored_products, customer_id)
        if not top_actions:
            top_actions = self._build_top_actions(scored_products)

        reason_codes = self._reason_code_generator.generate(features, [(s["key"], s["probability"]) for s in scored_products])
        customer_info = self._build_customer_info(features)
        top_action_name = top_actions[0].offer if top_actions else ""
        top_channel = top_actions[0].channel if top_actions else "email"
        executive_summary = self._summary_generator.generate(
            features, [(s["key"], s["probability"]) for s in scored_products], top_action_name, top_channel,
        )
        intelligence = self._intelligence_builder.build(features)
        score_items = self._build_score_items(scored_products)
        channel = self._build_recommended_channel(top_channel, features)

        action_history = self._build_action_history(features)
        last_contact_date = self._build_last_contact(features)
        last_action_taken = self._build_last_action(features)

        # Additive: persist final NBA recommendations to PostgreSQL (fails silently)
        if persistence is not None:
            try:
                persistence.save_recommendations(customer_id, top_actions)
            except Exception as exc:
                logger.debug("PostgreSQL recommendations save skipped: %s", exc)

        elapsed = (time.time() - t0) * 1000
        logger.info("Workspace generated for customer %s in %.1fms", customer_id, elapsed)

        return WorkspaceResponse(
            customer=customer_info,
            executive_summary=executive_summary,
            scores=score_items,
            top_actions=top_actions,
            reason_codes=reason_codes,
            customer_intelligence=intelligence,
            recommended_channel=channel,
            action_history=action_history,
            last_contact_date=last_contact_date,
            last_action_taken=last_action_taken,
        )

    def _score_with_ml(self, customer_id: str, features: Dict[str, Any]) -> List[Dict[str, Any]]:
        t0 = time.time()

        ml_scores = self._scoring_service.score_customer(customer_id)

        results = []
        for key in PRODUCT_ORDER:
            meta = PRODUCT_META.get(key)
            if not meta:
                continue

            probability = ml_scores.get(key, 0.0)

            ownership_flag = meta["ownership_flag"]
            if ownership_flag:
                owns_product = int(features.get(ownership_flag, 0) or 0)
                if owns_product:
                    probability *= 0.3

            probability = round(min(max(probability, 0.01), 0.98), 4)

            if probability >= 0.5:
                priority = "High"
            elif probability >= 0.2:
                priority = "Medium"
            else:
                priority = "Low"

            business_value = round(probability * meta["business_value_base"])

            results.append({
                "key": key,
                "offer": meta["display_name"],
                "probability": probability,
                "priority": priority,
                "business_value": business_value,
                "channel": meta["channel"],
                "description": meta["description"],
            })

        results.sort(key=lambda x: -x["probability"])
        for i, r in enumerate(results, 1):
            r["rank"] = i

        elapsed = (time.time() - t0) * 1000
        logger.info("ML scored %d products for %s in %.1fms", len(results), customer_id, elapsed)
        return results

    def _get_owned_offers(self, customer_id: str) -> set:
        owned: set = set()
        try:
            holdings = csv_loader.get_product_holdings()
            if holdings is None or holdings.empty:
                return owned
            customer_holdings = holdings[holdings["customer_id"] == customer_id]
            if customer_holdings.empty:
                return owned
            product_codes = customer_holdings["product_code"].str.upper()

            for offer_key, patterns in PRODUCT_CODE_PATTERNS.items():
                for pattern in patterns:
                    if product_codes.str.contains(pattern, na=False).any():
                        owned.add(offer_key)
                        break
        except Exception as e:
            logger.warning("Failed to check product holdings for %s: %s", customer_id, e)
        return owned

    def _build_top_actions_from_ml(self, scored_products: List[Dict[str, Any]], customer_id: str) -> List[TopAction]:
        owned_offers = self._get_owned_offers(customer_id)
        eligible = [s for s in scored_products if s["key"] not in owned_offers]
        top = eligible[:3]
        actions = []
        for item in top:
            actions.append(TopAction(
                offer=item["offer"],
                priority=item["priority"],
                probability=item["probability"],
                business_value=item["business_value"],
                channel=item["channel"],
                description=item.get("description"),
            ))
        return actions

    def _build_customer_info(self, features: Dict[str, Any]) -> CustomerInfo:
        first = str(features.get("first_name", ""))
        last = str(features.get("last_name", ""))
        cid = str(features.get("customer_id", ""))
        name = f"{first} {last}".strip() or f"Customer {cid}"

        segment = features.get("risk_segment", "standard")
        if segment is None:
            segment = "standard"
        segment_display = str(segment).replace("_", " ").title()

        risk_raw = str(segment).lower() if segment else "prime"
        if risk_raw in ("deep_subprime", "sub_prime"):
            risk = "High"
        elif risk_raw == "near_prime":
            risk = "Medium"
        else:
            risk = "Low"

        product_count = int(features.get("product_count", 0) or 0)
        relationship_days = int(features.get("relationship_days", 0) or 0)
        years = max(1, relationship_days // 365)
        income = float(features.get("annual_income", 0) or 0)

        if income > 5000000:
            rel_value = "Premium"
        elif income > 1500000:
            rel_value = "High"
        elif income > 500000:
            rel_value = "Medium"
        else:
            rel_value = "Standard"

        gender = str(features.get("gender", "") or "")
        city = str(features.get("city", "") or "")
        occupation = str(features.get("occupation", "") or "")
        income_band = str(features.get("income_band", "") or "")
        avg_monthly_income_raw = float(features.get("avg_monthly_income_raw", 0) or 0)

        Rs = "Rs."
        if avg_monthly_income_raw >= 100000:
            avg_monthly_income_fmt = f"{Rs}{avg_monthly_income_raw / 100000:.1f}L"
        else:
            avg_monthly_income_fmt = f"{Rs}{avg_monthly_income_raw:,.0f}"

        return CustomerInfo(
            id=cid,
            name=name,
            segment=segment_display,
            relationship_value=rel_value,
            risk_category=risk,
            customer_since=max(2018, 2026 - years),
            product_count=product_count,
            gender=gender or None,
            city=city or None,
            occupation=occupation or None,
            income_band=income_band or None,
            avg_monthly_income=avg_monthly_income_fmt if avg_monthly_income_raw else None,
        )

    def _build_score_items(self, scored_products: List[Dict[str, Any]]) -> List[ScoreItem]:
        return [
            ScoreItem(
                name=s["offer"],
                key=s["key"],
                probability=s["probability"],
                rank=s["rank"],
            )
            for s in scored_products
        ]

    def _build_top_actions(self, scored_products: List[Dict[str, Any]]) -> List[TopAction]:
        actions = []
        for s in scored_products[:3]:
            if s["probability"] < 0.05:
                continue
            actions.append(TopAction(
                offer=s["offer"],
                priority=s["priority"],
                probability=s["probability"],
                business_value=s["business_value"],
                channel=s["channel"],
                description=s["description"],
            ))
        return actions

    @staticmethod
    def _build_action_history(features: Dict[str, Any]) -> List[ActionHistoryItem]:
        history: List[ActionHistoryItem] = []
        days_since_txn = int(features.get("days_since_last_txn", 999) or 999)
        total_txns = int(features.get("txn_count_12m", 0) or 0)
        campaigns = int(features.get("total_campaigns_sent", 0) or 0)
        interactions = int(features.get("total_service_interactions_12m", 0) or 0)
        complaints = int(features.get("complaint_count_12m", 0) or 0)
        digital = int(features.get("digital_events_12m", 0) or 0)
        accepted = int(features.get("accepted_campaigns", 0) or 0)
        days_since_activity = int(features.get("days_since_last_activity", 999) or 999)

        if total_txns > 0:
            ago = f"{days_since_txn}d ago" if days_since_txn <= 30 else f"{days_since_txn // 30}m ago"
            history.append(ActionHistoryItem(
                action="Transaction",
                date=ago,
                detail=f"{total_txns} transactions in last 12 months",
            ))

        if digital > 0:
            ago = f"{days_since_activity}d ago" if days_since_activity <= 30 else f"{days_since_activity // 30}m ago"
            history.append(ActionHistoryItem(
                action="Digital Activity",
                date=ago,
                detail=f"{digital} digital events in last 12 months",
            ))

        if campaigns > 0:
            history.append(ActionHistoryItem(
                action="Campaign",
                date=f"{campaigns} campaigns",
                detail=f"{accepted} accepted, {campaigns - accepted} sent",
            ))

        if interactions > 0:
            history.append(ActionHistoryItem(
                action="Service Interaction",
                date=f"{interactions} interactions",
                detail=f"{complaints} complaints in 12 months",
            ))

        return history

    @staticmethod
    def _build_last_contact(features: Dict[str, Any]) -> str:
        days_since_txn = int(features.get("days_since_last_txn", 999) or 999)
        days_since_activity = int(features.get("days_since_last_activity", 999) or 999)
        days_since_campaign = int(features.get("days_since_last_campaign", 999) or 999)

        min_days = min(days_since_txn, days_since_activity, days_since_campaign)
        if min_days >= 999:
            return "No recent activity"
        if min_days == 0:
            return "Today"
        if min_days == 1:
            return "Yesterday"
        if min_days < 30:
            return f"{min_days} days ago"
        return f"{min_days // 30} months ago"

    @staticmethod
    def _build_last_action(features: Dict[str, Any]) -> str:
        days_since_txn = int(features.get("days_since_last_txn", 999) or 999)
        days_since_activity = int(features.get("days_since_last_activity", 999) or 999)
        interactions = int(features.get("total_service_interactions_12m", 0) or 0)
        campaigns = int(features.get("total_campaigns_sent", 0) or 0)

        if days_since_txn < 90 and days_since_txn <= days_since_activity:
            return "Last Transaction"
        if days_since_activity < 90:
            return "Digital Activity"
        if campaigns > 0:
            return "Campaign Response"
        if interactions > 0:
            return "Service Interaction"
        return "No recent action"

    @staticmethod
    def _build_recommended_channel(
        channel: str, features: Dict[str, Any],
    ) -> RecommendedChannel:
        display_map = {
            "RM Call": "RM Call",
            "Email": "Email",
            "Push Notification": "Push Notification",
            "SMS": "SMS",
            "WhatsApp": "WhatsApp",
            "Net Banking": "Net Banking",
            "Mobile App": "Mobile App",
        }
        display = display_map.get(channel, channel)

        mobile_pct = float(features.get("mobile_app_pct", 0) or 0)
        income = float(features.get("annual_income", 0) or 0)
        digital = int(features.get("digital_events_12m", 0) or 0)

        if display == "RM Call":
            if income > 1500000:
                reason = "High-value customers show higher conversion with direct RM engagement."
            elif mobile_pct > 60:
                reason = "Customer has high digital affinity but responds best to personal RM outreach."
            else:
                reason = "Recommended based on offer complexity requiring relationship manager support."
        elif display == "Email":
            if digital > 50:
                reason = "Customer has strong digital engagement with above-average email responsiveness."
            else:
                reason = "Standard communication channel based on customer profile."
        elif display == "Phone Call":
            reason = "Direct phone outreach recommended for retention-focused conversations."
        else:
            reason = "Recommended channel based on customer communication preferences."

        return RecommendedChannel(channel=display, reason=reason)


workspace_service = WorkspaceService()
