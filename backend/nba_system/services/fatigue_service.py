import logging
import os
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import pandas as pd

from nba_system.services.csv_loader import csv_loader

logger = logging.getLogger(__name__)

PRODUCT_FATIGUE_PATTERNS: Dict[str, List[str]] = {
    "credit_card": ["credit card", "credit", "cc_", "travel rewards", "cashback"],
    "personal_loan": ["personal loan", "personal", "pl_", "loan"],
    "home_loan": ["home loan", "hl_", "home loan", "mortgage"],
    "fixed_deposit": ["fixed deposit", "fd_", "fixed", "fd"],
    "mutual_fund": ["mutual fund", "mutual", "mf_", "elss"],
    "retention": ["retention"],
    "churn": ["churn"],
}


def _get_dataset_path() -> str:
    return os.path.normpath(os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
        "dataset",
    ))


def _product_matches(product_key: str, name: str) -> bool:
    name_lower = name.lower().replace("_", " ").replace("-", " ")
    name_words = set(name_lower.split())

    product_words = set(product_key.lower().split("_"))
    if product_words.issubset(name_words):
        return True

    for pattern in PRODUCT_FATIGUE_PATTERNS.get(product_key, []):
        pattern_words = set(pattern.lower().replace("_", " ").replace("-", " ").split())
        if pattern_words.issubset(name_words):
            return True
    return False


class FatigueRule(ABC):
    @abstractmethod
    def should_suppress(self, customer_id: str, product_key: str) -> bool:
        ...


class RecentOfferFatigueRule(FatigueRule):
    def __init__(self, days: int = 7):
        self.days = days
        self._cutoff: Optional[str] = None

    def should_suppress(self, customer_id: str, product_key: str) -> bool:
        cutoff = self._get_cutoff()
        if self._check_offer_log(customer_id, product_key, cutoff):
            return True
        if self._check_recommendation_outcomes(customer_id, product_key, cutoff):
            return True
        if self._check_actions_log(customer_id, cutoff):
            return True
        return False

    def _get_cutoff(self) -> str:
        if self._cutoff is None:
            self._cutoff = (datetime.now() - timedelta(days=self.days)).strftime("%Y-%m-%d")
        return self._cutoff

    def _check_offer_log(self, customer_id: str, product_key: str, cutoff: str) -> bool:
        try:
            offers = csv_loader.get_offer_log()
            if offers is None or offers.empty:
                return False
            cust_offers = offers[offers["customer_id"].astype(str) == customer_id]
            if cust_offers.empty:
                return False
            recent = cust_offers[cust_offers["impression_ts"] >= cutoff]
            if recent.empty:
                return False
            for _, row in recent.iterrows():
                offer_name = row.get("offer_name", "")
                if offer_name and _product_matches(product_key, str(offer_name)):
                    logger.info(
                        "Fatigue: %s suppressed for %s - offered recently (offer_log)",
                        product_key, customer_id,
                    )
                    return True
        except Exception as e:
            logger.warning("Failed to check offer_log for fatigue: %s", e)
        return False

    def _check_recommendation_outcomes(self, customer_id: str, product_key: str, cutoff: str) -> bool:
        try:
            outcomes_path = os.path.join(_get_dataset_path(), "recommendation_outcomes.csv")
            if not os.path.exists(outcomes_path):
                return False
            outcomes = pd.read_csv(outcomes_path, low_memory=False)
            if outcomes.empty:
                return False
            cust_outcomes = outcomes[outcomes["customer_id"].astype(str) == customer_id]
            if cust_outcomes.empty:
                return False
            recent = cust_outcomes[cust_outcomes["recommended_date"] >= cutoff]
            if recent.empty:
                return False
            for _, row in recent.iterrows():
                product = row.get("product", "")
                if product and _product_matches(product_key, str(product)):
                    logger.info(
                        "Fatigue: %s suppressed for %s - recommended recently (outcomes)",
                        product_key, customer_id,
                    )
                    return True
        except Exception as e:
            logger.warning("Failed to check recommendation_outcomes for fatigue: %s", e)
        return False

    def _check_actions_log(self, customer_id: str, cutoff: str) -> bool:
        try:
            actions_path = os.path.join(_get_dataset_path(), "actions_log.csv")
            if not os.path.exists(actions_path):
                return False
            actions = pd.read_csv(actions_path, low_memory=False)
            if actions.empty:
                return False
            cust_actions = actions[actions["customer_id"].astype(str) == customer_id]
            if cust_actions.empty:
                return False
            recent = cust_actions[cust_actions["action_date"] >= cutoff]
            if not recent.empty:
                logger.info(
                    "Fatigue: suppressing all products for %s - recent action found",
                    customer_id,
                )
                return True
        except Exception as e:
            logger.warning("Failed to check actions_log for fatigue: %s", e)
        return False


class FatigueService:
    def __init__(self):
        self._rules: List[FatigueRule] = [
            RecentOfferFatigueRule(days=7),
        ]

    def add_rule(self, rule: FatigueRule):
        self._rules.append(rule)

    def clear_rules(self):
        self._rules.clear()

    def filter_products(
        self, customer_id: str, scored_products: Dict[str, float],
    ) -> Dict[str, float]:
        if not scored_products:
            return {}

        filtered: Dict[str, float] = {}
        for product_key, probability in scored_products.items():
            suppressed = False
            for rule in self._rules:
                if rule.should_suppress(customer_id, product_key):
                    logger.info(
                        "Product %s suppressed for customer %s by %s",
                        product_key, customer_id, rule.__class__.__name__,
                    )
                    suppressed = True
                    break
            if not suppressed:
                filtered[product_key] = probability

        return filtered


fatigue_service = FatigueService()
