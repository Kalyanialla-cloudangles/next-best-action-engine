import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


class EligibilityRule(ABC):
    @abstractmethod
    def is_eligible(self, features: Dict[str, Any]) -> bool:
        ...


class MinAgeRule(EligibilityRule):
    def __init__(self, min_age: int):
        self.min_age = min_age

    def is_eligible(self, features: Dict[str, Any]) -> bool:
        age = features.get("age")
        if age is None:
            return False
        return int(age) >= self.min_age


class MinIncomeRule(EligibilityRule):
    def __init__(self, min_income: float):
        self.min_income = min_income

    def is_eligible(self, features: Dict[str, Any]) -> bool:
        income = features.get("annual_income")
        if income is None:
            return False
        return float(income) >= self.min_income


class MinCreditScoreRule(EligibilityRule):
    def __init__(self, min_score: int):
        self.min_score = min_score

    def is_eligible(self, features: Dict[str, Any]) -> bool:
        score = features.get("credit_score")
        if score is None:
            return False
        return int(score) >= self.min_score


class NotOwnedRule(EligibilityRule):
    def __init__(self, ownership_flag: str):
        self.ownership_flag = ownership_flag

    def is_eligible(self, features: Dict[str, Any]) -> bool:
        owns = features.get(self.ownership_flag, 0)
        return owns is None or int(owns) == 0


class ProductEligibility:
    def __init__(self, product_key: str, rules: List[EligibilityRule]):
        self.product_key = product_key
        self.rules = rules

    def is_eligible(self, features: Dict[str, Any]) -> bool:
        for rule in self.rules:
            if not rule.is_eligible(features):
                return False
        return True


class EligibilityService:
    def __init__(self):
        self._products: Dict[str, ProductEligibility] = {
            "credit_card": ProductEligibility("credit_card", [
                MinAgeRule(21),
                MinIncomeRule(25000),
                MinCreditScoreRule(700),
                NotOwnedRule("has_credit_card"),
            ]),
            "personal_loan": ProductEligibility("personal_loan", [
                MinIncomeRule(30000),
                MinCreditScoreRule(650),
            ]),
            "fixed_deposit": ProductEligibility("fixed_deposit", [
                MinIncomeRule(20000),
            ]),
        }

    @property
    def products(self) -> Dict[str, ProductEligibility]:
        return self._products

    def check_all(self, features: Dict[str, Any]) -> Dict[str, bool]:
        result: Dict[str, bool] = {}
        for product_key, product_eligibility in self._products.items():
            eligible = product_eligibility.is_eligible(features)
            result[product_key] = eligible
            logger.debug(
                "Eligibility for %s: %s (age=%(age)s, income=%(income)s, credit=%(credit)s)",
                product_key, eligible,
                {"age": features.get("age"), "income": features.get("annual_income"),
                 "credit": features.get("credit_score")},
            )
        return result

    def register_product(self, product_key: str, rules: List[EligibilityRule]):
        self._products[product_key] = ProductEligibility(product_key, rules)
        logger.info("Registered eligibility rules for product: %s", product_key)


eligibility_service = EligibilityService()
