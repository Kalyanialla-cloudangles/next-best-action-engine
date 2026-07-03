import logging
from typing import Any, Dict, List, Tuple

logger = logging.getLogger(__name__)

OFFER_DISPLAY_NAMES = {
    "credit_card": "Credit Card",
    "personal_loan": "Personal Loan",
    "home_loan": "Home Loan",
    "fixed_deposit": "Fixed Deposit",
    "mutual_fund": "Mutual Fund",
    "retention": "Retention Offer",
    "churn": "Churn Intervention",
}

_PROFILE_FEATURES = [
    "annual_income",
    "total_spend_30d",
    "txn_count_30d",
    "digital_engagement_score",
    "relationship_days",
    "product_count",
]


class ExecutiveSummaryGenerator:

    def __init__(self):
        self._percentiles: Dict[str, Dict[str, float]] = {}

    def _ensure_percentiles(self):
        if self._percentiles:
            return
        try:
            from nba_system.services.reason_code_generator import reason_code_generator
            self._percentiles = getattr(reason_code_generator, "_percentiles", {})
        except Exception:
            pass

    def generate(
        self,
        features: Dict[str, Any],
        sorted_scores: List[Tuple[str, float]],
        top_action_name: str,
        top_action_channel: str = "email",
    ) -> str:
        self._ensure_percentiles()

        first = str(features.get("first_name", ""))
        last = str(features.get("last_name", ""))
        name = f"{first} {last}".strip() or f"Customer {features.get('customer_id', '')}"

        profile_parts = self._build_profile(features, name)
        profile = " ".join(profile_parts)

        insight = self._build_insight(features, sorted_scores, top_action_name, top_action_channel)

        return f"{profile} {insight}"

    def _compare(self, val: float, key: str) -> str:
        stats = self._percentiles.get(key)
        if stats is None:
            return ""
        if val >= stats["p90"]:
            return "very high"
        elif val >= stats["p75"]:
            return "high"
        elif val >= stats["p50"]:
            return "solid"
        elif val >= stats["p25"]:
            return "moderate"
        else:
            return "low"

    def _build_profile(self, features: Dict[str, Any], name: str) -> List[str]:
        parts: List[str] = []

        income = float(features.get("annual_income", 0) or 0)
        products = int(features.get("product_count", 0) or 0)
        segment = str(features.get("risk_segment", "standard")).replace("_", " ").title()
        spend = float(features.get("total_spend_30d", 0) or 0)
        txn = int(features.get("txn_count_30d", 0) or 0)
        digital = float(features.get("digital_engagement_score", 0) or 0)
        tenure = int(features.get("relationship_days", 0) or 0)
        credit = float(features.get("credit_score", 0) or 0)

        income_level = self._compare(income, "annual_income")
        spend_level = self._compare(spend, "total_spend_30d")
        txn_level = self._compare(txn, "txn_count_30d")
        digital_level = self._compare(digital, "digital_engagement_score")

        parts.append(f"{name} is a {segment.lower()} risk customer")

        if income_level:
            parts.append(f"with {income_level} income")

        if products >= 3:
            parts.append(f"holding {products} products")
        elif products > 0:
            parts.append(f"with {products} active product{'s' if products != 1 else ''}")

        if spend_level and txn_level:
            parts.append(f"exhibiting {spend_level} spend and {txn_level} transaction activity")
        elif spend_level:
            parts.append(f"with {spend_level} spend levels")

        if digital_level == "very high":
            parts.append("and very strong digital engagement")
        elif digital_level == "high":
            parts.append("and strong digital engagement")

        tenure_years = tenure / 365
        if tenure_years >= 5:
            parts.append(f"having a {int(tenure_years)}-year banking relationship")
        elif tenure_years >= 2:
            parts.append(f"as a {int(tenure_years)}-year relationship customer")

        if credit >= 750:
            parts.append("with excellent credit quality")
        elif credit >= 650:
            parts.append("with fair credit standing")

        return parts

    def _build_insight(
        self,
        features: Dict[str, Any],
        sorted_scores: List[Tuple[str, float]],
        top_action_name: str,
        top_action_channel: str,
    ) -> str:
        insight_parts: List[str] = []

        if not sorted_scores:
            return "No actionable recommendations at this time."

        top_key = sorted_scores[0][0]
        top_prob = sorted_scores[0][1]

        action_display = OFFER_DISPLAY_NAMES.get(top_key, top_key)

        if top_prob >= 0.5:
            insight_parts.append(
                f"Recommended action is {action_display} through {top_action_channel}"
            )
            insight_parts.append("with high expected acceptance probability")
        elif top_prob >= 0.2:
            insight_parts.append(
                f"Recommended action is {action_display} through {top_action_channel}"
            )
            insight_parts.append("with moderate acceptance probability")

        if len(sorted_scores) > 1 and sorted_scores[1][1] >= 0.3:
            second = OFFER_DISPLAY_NAMES.get(sorted_scores[1][0], sorted_scores[1][0])
            insight_parts.append(f"and {second} as a secondary opportunity")

        if insight_parts:
            return " ".join(insight_parts) + "."

        return "No high-propensity opportunities identified at this time."


executive_summary_generator = ExecutiveSummaryGenerator()
