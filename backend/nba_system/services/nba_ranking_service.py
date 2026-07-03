import logging
import math
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from nba_system.config.settings import settings
from nba_system.services.csv_loader import csv_loader

logger = logging.getLogger(__name__)

PRODUCT_PROFITABILITY: Dict[str, float] = {
    "credit_card": 1.8,
    "personal_loan": 2.5,
    "home_loan": 4.0,
    "fixed_deposit": 0.8,
    "mutual_fund": 1.2,
    "retention": 3.0,
    "churn": 5.0,
}

PRODUCT_DISPLAY_NAMES: Dict[str, str] = {
    "credit_card": "Credit Card",
    "personal_loan": "Personal Loan",
    "home_loan": "Home Loan",
    "fixed_deposit": "Fixed Deposit",
    "mutual_fund": "Mutual Fund",
    "retention": "Retention Offer",
    "churn": "Churn Intervention",
}

PRODUCT_CHANNELS: Dict[str, str] = {
    "credit_card": "RM Call",
    "personal_loan": "RM Call",
    "home_loan": "RM Call",
    "fixed_deposit": "Email",
    "mutual_fund": "Email",
    "retention": "Phone Call",
    "churn": "Phone Call",
}

PRODUCT_ORDER: List[str] = [
    "credit_card", "personal_loan", "home_loan",
    "fixed_deposit", "mutual_fund", "retention", "churn",
]


class NBARankingService:
    def rank_offers(
        self,
        model_scores: Dict[str, float],
        features: Dict[str, Any],
        customer_id: str,
        owned_offers: Optional[set] = None,
        channel: Optional[str] = None,
        top_n: int = 3,
    ) -> List[Dict[str, Any]]:
        if owned_offers is None:
            owned_offers = set()

        if channel is None:
            channel = self._recommend_channel(features)

        scored_offers: List[Tuple[str, float, float, List[str]]] = []

        for product_key in PRODUCT_ORDER:
            if product_key in owned_offers:
                continue

            probability = model_scores.get(product_key, 0.0)
            if probability <= 0.0:
                probability = 0.01

            final_score, reason_codes = self._compute_commercial_score(
                product_key, probability, features, channel, customer_id,
            )

            scored_offers.append((product_key, final_score, probability, reason_codes))

        scored_offers.sort(key=lambda x: -x[1])

        results = []
        for rank, (product_key, final_score, probability, reasons) in enumerate(scored_offers, 1):
            rec_channel = self._resolve_channel(product_key, features, channel)
            results.append({
                "product": product_key,
                "offer": PRODUCT_DISPLAY_NAMES.get(product_key, product_key),
                "model_probability": round(probability, 6),
                "commercial_score": round(final_score, 6),
                "rank": rank,
                "channel": rec_channel,
                "reasons": reasons,
                "profitability_weight": PRODUCT_PROFITABILITY.get(product_key, 1.0),
                "risk_adjustment": self._compute_risk_adjustment(product_key, features),
                "channel_affinity": self._compute_channel_affinity(features, rec_channel),
                "fatigue_penalty": self._compute_fatigue_penalty(product_key, customer_id, features),
                "urgency_boost": self._compute_urgency_boost(product_key, features),
            })

        return results[:top_n]

    def _compute_commercial_score(
        self,
        product_key: str,
        probability: float,
        features: Dict[str, Any],
        channel: str,
        customer_id: str,
    ) -> Tuple[float, List[str]]:
        alpha = settings.nba_scoring_alpha
        profitability = PRODUCT_PROFITABILITY.get(product_key, 1.0)
        risk_adj = self._compute_risk_adjustment(product_key, features)
        chan_aff = self._compute_channel_affinity(features, channel)
        fatigue = self._compute_fatigue_penalty(product_key, customer_id, features)
        urgency = self._compute_urgency_boost(product_key, features)

        prob_score = math.pow(probability, alpha)

        final_score = (
            prob_score *
            profitability *
            risk_adj *
            chan_aff *
            fatigue *
            urgency
        )

        final_score = min(max(final_score, 0.0), 1.0)
        final_score = round(final_score, 6)

        reasons = self._generate_reasons(product_key, probability, features)

        return final_score, reasons

    def _compute_risk_adjustment(
        self, offer_type: str, features: Dict[str, Any],
    ) -> float:
        risk_segment = str(features.get("risk_segment", "unknown")).lower()
        credit_score = float(features.get("credit_score", 0) or 0)
        has_npa = int(features.get("has_npa", 0) or 0)
        max_dpd = int(features.get("max_dpd", 0) or 0)

        if has_npa == 1:
            return 0.0

        if credit_score >= 750:
            risk_factor = 1.20
        elif credit_score >= 700:
            risk_factor = 1.10
        elif credit_score >= 650:
            risk_factor = 1.00
        elif credit_score >= 550:
            risk_factor = 0.85
        else:
            risk_factor = 0.70

        if risk_segment == "sub_prime" or risk_segment == "deep_subprime":
            risk_factor *= 0.8
        elif risk_segment == "near_prime":
            risk_factor *= 0.95

        if max_dpd > 90:
            risk_factor *= 0.3
        elif max_dpd > 60:
            risk_factor *= 0.6
        elif max_dpd > 30:
            risk_factor *= 0.8

        return max(risk_factor, 0.0)

    def _compute_channel_affinity(
        self, features: Dict[str, Any], channel: str,
    ) -> float:
        mobile_app_pct = float(features.get("mobile_app_pct", 0) or 0)
        netbanking_pct = float(features.get("netbanking_pct", 0) or 0)
        digital_events = int(features.get("digital_events_12m", 0) or 0)
        email_response = float(features.get("campaign_acceptance_rate_pct", 0) or 0)

        ch = channel.lower() if channel else "email"

        if ch in ("rm call", "phone call", "rm"):
            if mobile_app_pct > 60 or digital_events > 100:
                return 1.15
            return 1.05

        elif ch in ("push", "mobile_app", "mobile app"):
            if mobile_app_pct > 80:
                return 1.20
            elif mobile_app_pct > 50:
                return 1.10
            return 0.90

        elif ch in ("netbanking", "net banking"):
            if netbanking_pct > 80:
                return 1.20
            elif netbanking_pct > 50:
                return 1.10
            return 0.90

        elif ch == "email":
            if email_response > 20:
                return 1.10
            return 1.00

        elif ch in ("whatsapp", "sms"):
            sms_sent = int(features.get("sms_campaigns_sent", 0) or 0)
            if sms_sent > 10:
                return 1.05
            return 1.00

        return 1.00

    def _compute_fatigue_penalty(
        self, product_key: str, customer_id: str, features: Dict[str, Any],
    ) -> float:
        try:
            offers = csv_loader.get_offer_log()
            if offers is not None and not offers.empty:
                cust_offers = offers[offers["customer_id"].astype(str) == customer_id]
                if not cust_offers.empty:
                    offer_name = PRODUCT_DISPLAY_NAMES.get(product_key, product_key)
                    same_offer = cust_offers[
                        cust_offers["offer_name"].str.lower().str.contains(
                            offer_name.lower(), na=False
                        )
                    ]
                    if not same_offer.empty:
                        return 0.50
        except Exception:
            pass

        days_since_campaign = int(features.get("days_since_last_campaign", 999) or 999)
        if days_since_campaign >= 90:
            return 1.00
        elif days_since_campaign >= 60:
            return 0.95
        elif days_since_campaign >= 30:
            return 0.85
        elif days_since_campaign >= 14:
            return 0.70
        elif days_since_campaign >= 7:
            return 0.50
        else:
            return 0.30

    def _compute_urgency_boost(
        self, offer_type: str, features: Dict[str, Any],
    ) -> float:
        life_events = int(features.get("total_life_events", 0) or 0)
        if life_events > 0:
            days_since = int(features.get("days_since_last_life_event", 999) or 999)
            if days_since <= 30:
                if offer_type == "home_loan":
                    family = int(features.get("family_expansion_events", 0) or 0)
                    if family > 0:
                        return 1.50
                    asset = int(features.get("asset_events", 0) or 0)
                    if asset > 0:
                        return 1.40
                elif offer_type == "credit_card":
                    windfall = int(features.get("windfall_events", 0) or 0)
                    if windfall > 0:
                        return 1.30
                    career = int(features.get("career_events", 0) or 0)
                    if career > 0:
                        return 1.20
                elif offer_type == "fixed_deposit":
                    windfall = int(features.get("windfall_events", 0) or 0)
                    if windfall > 0:
                        return 1.40
                elif offer_type == "mutual_fund":
                    career = int(features.get("career_events", 0) or 0)
                    if career > 0:
                        return 1.30
                    windfall = int(features.get("windfall_events", 0) or 0)
                    if windfall > 0:
                        return 1.20

                return 1.10

        if offer_type in ("retention", "churn"):
            days_since_txn = int(features.get("days_since_last_txn", 0) or 0)
            if days_since_txn > 60:
                return 1.40
            elif days_since_txn > 30:
                return 1.20

        salary_growth = float(features.get("income_growth_pct", 0) or 0)
        if salary_growth > 10:
            return 1.15

        balance_growth = float(features.get("avg_balance_growth_pct", 0) or 0)
        if balance_growth > 20:
            return 1.10

        return 1.00

    def _recommend_channel(self, features: Dict[str, Any]) -> str:
        mobile_app_pct = float(features.get("mobile_app_pct", 0) or 0)
        netbanking_pct = float(features.get("netbanking_pct", 0) or 0)

        if mobile_app_pct > 60:
            return "push"
        elif netbanking_pct > 60:
            return "netbanking"

        engagement_tier = str(features.get("engagement_tier", "low") or "low")
        if engagement_tier == "high":
            return "email"
        elif engagement_tier == "medium":
            return "whatsapp"

        return "email"

    def _resolve_channel(self, product_key: str, features: Dict[str, Any], default_channel: str) -> str:
        base = PRODUCT_CHANNELS.get(product_key, default_channel)
        return base

    def _generate_reasons(
        self, product_key: str, probability: float, features: Dict[str, Any],
    ) -> List[str]:
        reasons = []

        if probability > 0.7:
            reasons.append("high_model_affinity")
        elif probability > 0.5:
            reasons.append("moderate_affinity")

        risk_segment = str(features.get("risk_segment", "") or "").lower()
        if risk_segment in ("prime", "near_prime"):
            reasons.append("favorable_risk_profile")

        credit_score = float(features.get("credit_score", 0) or 0)
        if credit_score >= 750:
            reasons.append("excellent_credit_score")

        life_events = int(features.get("total_life_events", 0) or 0)
        if life_events > 0:
            reasons.append("life_event_triggered")

        days_since_campaign = int(features.get("days_since_last_campaign", 999) or 999)
        if days_since_campaign >= 90:
            reasons.append("long_cooldown_elapsed")

        digital = int(features.get("digital_events_12m", 0) or 0)
        if digital > 50:
            reasons.append("high_digital_engagement")

        income = float(features.get("annual_income", 0) or 0)
        if income > 1500000 and product_key in ("credit_card", "personal_loan", "home_loan"):
            reasons.append("high_income_eligible")

        return reasons[:5]


nba_ranking_service = NBARankingService()
