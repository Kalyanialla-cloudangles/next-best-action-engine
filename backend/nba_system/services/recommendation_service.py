import logging
import time
from typing import Any, Dict, List

from nba_system.models.workspace_schemas import TopAction
from nba_system.services.csv_loader import csv_loader
from nba_system.services.eligibility_service import eligibility_service
from nba_system.services.fatigue_service import fatigue_service
from nba_system.serving.scorer import model_scorer

logger = logging.getLogger(__name__)

PRODUCT_CODE_PATTERNS: Dict[str, List[str]] = {
    "credit_card": ["CREDIT", "CC_"],
    "personal_loan": ["PERSONAL_LOAN", "PL_"],
    "home_loan": ["HOME_LOAN", "HL_"],
    "fixed_deposit": ["FD_", "FIXED"],
    "mutual_fund": ["MF_", "MUTUAL"],
}

PRODUCT_DISPLAY_MAP: Dict[str, Dict[str, Any]] = {
    "credit_card": {
        "display_name": "Credit Card",
        "channel": "RM Call",
        "business_value_base": 12000,
        "description": "Premium rewards card with exclusive travel and lifestyle benefits",
    },
    "personal_loan": {
        "display_name": "Personal Loan",
        "channel": "RM Call",
        "business_value_base": 15000,
        "description": "Instant approval personal loan at competitive interest rates",
    },
    "home_loan": {
        "display_name": "Home Loan",
        "channel": "RM Call",
        "business_value_base": 25000,
        "description": "Attractive home loan with flexible repayment options",
    },
    "fixed_deposit": {
        "display_name": "Fixed Deposit",
        "channel": "Email",
        "business_value_base": 10000,
        "description": "High-yield fixed deposit with special rate for existing customers",
    },
    "mutual_fund": {
        "display_name": "Mutual Fund",
        "channel": "Email",
        "business_value_base": 9000,
        "description": "Tax-saving ELSS fund with Section 80C benefit and growth potential",
    },
    "retention": {
        "display_name": "Retention Offer",
        "channel": "Phone Call",
        "business_value_base": 20000,
        "description": "Exclusive retention offer to strengthen banking relationship",
    },
    "churn": {
        "display_name": "Churn Intervention",
        "channel": "Phone Call",
        "business_value_base": 30000,
        "description": "Immediate intervention to prevent customer churn",
    },
}

ALL_PRODUCTS: List[str] = [
    "credit_card", "personal_loan", "home_loan",
    "fixed_deposit", "mutual_fund", "retention", "churn",
]


class RecommendationService:
    def __init__(self):
        self._eligibility = eligibility_service
        self._fatigue = fatigue_service
        self._model_scorer = model_scorer

    def get_recommendations(self, customer_id: str, features: Dict[str, Any], top_n: int = 3) -> List[TopAction]:
        t0 = time.time()
        logger.info("Generating recommendations for customer %s", customer_id)

        eligibility = self._eligibility.check_all(features)
        logger.debug("Eligibility results for %s: %s", customer_id, eligibility)

        owned_offers = self._get_owned_offers(customer_id)

        ml_scores = self._model_scorer.score_customer(customer_id, features)
        logger.debug("ML scores for %s: %s", customer_id, ml_scores)

        candidate_scores: Dict[str, float] = {}
        for product in ALL_PRODUCTS:
            if product in owned_offers:
                logger.debug("Product %s skipped - already owned", product)
                continue
            if product in eligibility and not eligibility[product]:
                logger.debug("Product %s skipped - eligibility rules not met", product)
                continue
            candidate_scores[product] = ml_scores.get(product, 0.0)

        if not candidate_scores:
            logger.warning("No eligible candidates for customer %s", customer_id)
            return []

        filtered_scores = self._fatigue.filter_products(customer_id, candidate_scores)
        logger.debug("After fatigue filter for %s: %s", customer_id, filtered_scores)

        if not filtered_scores:
            logger.warning("All products suppressed by fatigue rules for customer %s", customer_id)
            return []

        sorted_products = sorted(filtered_scores.items(), key=lambda x: -x[1])

        top = sorted_products[:top_n]
        actions = []
        for product_key, probability in top:
            meta = PRODUCT_DISPLAY_MAP.get(product_key, {})
            clamped_prob = round(min(max(probability, 0.01), 0.98), 4)
            if clamped_prob >= 0.5:
                priority = "High"
            elif clamped_prob >= 0.2:
                priority = "Medium"
            else:
                priority = "Low"
            business_value = round(clamped_prob * meta.get("business_value_base", 10000))

            actions.append(TopAction(
                offer=meta.get("display_name", product_key.replace("_", " ").title()),
                priority=priority,
                probability=clamped_prob,
                business_value=business_value,
                channel=meta.get("channel", "Email"),
                description=meta.get("description"),
            ))

        elapsed = (time.time() - t0) * 1000
        logger.info(
            "Generated %d recommendations for %s in %.1fms",
            len(actions), customer_id, elapsed,
        )

        return actions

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


recommendation_service = RecommendationService()
