import logging
import time
from typing import Any, Dict, List, Tuple

logger = logging.getLogger(__name__)

PRODUCT_META: Dict[str, Dict[str, Any]] = {
    "credit_card": {
        "display_name": "Credit Card",
        "channel": "RM Call",
        "business_value_base": 12000,
        "description": "Premium rewards card with exclusive travel and lifestyle benefits",
        "ownership_flag": "has_credit_card",
    },
    "fixed_deposit": {
        "display_name": "Fixed Deposit",
        "channel": "Email",
        "business_value_base": 10000,
        "description": "High-yield fixed deposit with special rate for existing customers",
        "ownership_flag": "has_fixed_deposit",
    },
    "personal_loan": {
        "display_name": "Personal Loan",
        "channel": "RM Call",
        "business_value_base": 15000,
        "description": "Instant approval personal loan at competitive interest rates",
        "ownership_flag": "has_personal_loan",
    },
    "mutual_fund": {
        "display_name": "Mutual Fund",
        "channel": "Email",
        "business_value_base": 9000,
        "description": "Tax-saving ELSS fund with Section 80C benefit and growth potential",
        "ownership_flag": "has_mutual_fund",
    },
}

PRODUCT_ORDER = ["credit_card", "fixed_deposit", "personal_loan", "mutual_fund"]


class ProductScoringEngine:

    def score_all(self, features: Dict[str, Any]) -> List[Dict[str, Any]]:
        t0 = time.time()

        results = []
        for key in PRODUCT_ORDER:
            meta = PRODUCT_META[key]
            probability = self._compute_product_score(key, features)
            ownership_flag = meta["ownership_flag"]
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
        logger.debug("Scored %d products in %.1fms", len(results), elapsed)
        return results

    def _normalize(self, value: Any, low: float, high: float) -> float:
        if value is None:
            return 0.0
        v = float(value)
        if v <= low:
            return 0.0
        if v >= high:
            return 1.0
        return (v - low) / (high - low)

    def _compute_product_score(self, product_key: str, features: Dict[str, Any]) -> float:
        if product_key == "credit_card":
            return self._score_credit_card(features)
        elif product_key == "fixed_deposit":
            return self._score_fixed_deposit(features)
        elif product_key == "personal_loan":
            return self._score_personal_loan(features)
        elif product_key == "mutual_fund":
            return self._score_mutual_fund(features)
        return 0.0

    def _score_credit_card(self, f: Dict[str, Any]) -> float:
        income = self._normalize(f.get("annual_income", 0), 0, 3000000)
        spend = self._normalize(f.get("total_spend_180d", 0), 0, 600000)
        txn = self._normalize(f.get("txn_count_12m", 0), 0, 100)
        credit = self._normalize(f.get("credit_score", 600), 300, 900)
        digital = self._normalize(f.get("digital_events_12m", 0), 0, 150)
        prod_score = min(1.0, float(f.get("product_count", 0) or 0) / 8)
        owns = int(f.get("has_credit_card", 0) or 0)

        score = (
            (1 - owns) * 0.25 +
            income * 0.15 +
            spend * 0.20 +
            txn * 0.15 +
            credit * 0.15 +
            digital * 0.05 +
            prod_score * 0.05
        )
        return score

    def _score_fixed_deposit(self, f: Dict[str, Any]) -> float:
        income = self._normalize(f.get("annual_income", 0), 200000, 2000000)
        savings = self._normalize(f.get("total_fd_amount", 0), 0, 2000000)
        spend = self._normalize(f.get("total_spend_180d", 0), 0, 500000)
        relationship = self._normalize(f.get("relationship_days", 0), 0, 4000)
        digital = self._normalize(f.get("digital_events_12m", 0), 0, 100)
        owns = int(f.get("has_fixed_deposit", 0) or 0)

        risk_raw = str(f.get("risk_segment", "")).lower()
        risk_safety = 1.0 if risk_raw in ("prime", "near_prime") else 0.4 if risk_raw else 0.7

        score = (
            (1 - owns) * 0.20 +
            income * 0.10 +
            savings * 0.25 +
            spend * 0.10 +
            relationship * 0.10 +
            digital * 0.05 +
            risk_safety * 0.20
        )
        return score

    def _score_personal_loan(self, f: Dict[str, Any]) -> float:
        income = self._normalize(f.get("annual_income", 0), 300000, 5000000)
        credit = self._normalize(f.get("credit_score", 600), 300, 900)
        relationship = self._normalize(f.get("relationship_days", 0), 0, 4000)
        txn = self._normalize(f.get("txn_count_12m", 0), 0, 80)
        digital = self._normalize(f.get("digital_events_12m", 0), 0, 100)
        owns = int(f.get("has_personal_loan", 0) or 0)

        emp = str(f.get("employment_type", "")).lower()
        stability = 1.0 if "salaried" in emp else 0.6 if "self" in emp else 0.5

        score = (
            (1 - owns) * 0.15 +
            income * 0.15 +
            credit * 0.25 +
            relationship * 0.10 +
            txn * 0.10 +
            digital * 0.05 +
            stability * 0.20
        )
        return score

    def _score_mutual_fund(self, f: Dict[str, Any]) -> float:
        income = self._normalize(f.get("annual_income", 0), 300000, 3000000)
        savings = self._normalize(f.get("total_fd_amount", 0), 0, 1000000)
        digital = self._normalize(f.get("digital_events_12m", 0), 0, 150)
        credit = self._normalize(f.get("credit_score", 600), 300, 900)
        relationship = self._normalize(f.get("relationship_days", 0), 0, 4000)
        age = float(f.get("age", 35) or 35)
        owns = int(f.get("has_mutual_fund", 0) or 0)

        age_score = 1.0 - abs(age - 35) / 40 if 20 <= age <= 60 else 0.3
        age_score = max(0.1, min(1.0, age_score))

        score = (
            (1 - owns) * 0.20 +
            income * 0.15 +
            savings * 0.10 +
            digital * 0.20 +
            credit * 0.10 +
            relationship * 0.05 +
            age_score * 0.20
        )
        return score


product_scoring_engine = ProductScoringEngine()
