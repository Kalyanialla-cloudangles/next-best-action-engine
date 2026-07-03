import logging
from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Tuple

from nba_system.config.settings import settings
from nba_system.services.csv_loader import csv_loader

logger = logging.getLogger(__name__)


class SuppressionEngine:
    def __init__(self):
        self._rules_cache: Optional[List[Dict]] = None
        self._rules_cache_time: Optional[date] = None

    def check_suppressions(
        self, customer_id: str, features: Dict[str, Any]
    ) -> Tuple[bool, Optional[str]]:
        blocked, reason = self._check_customer_suppression(customer_id, features)
        if blocked:
            return True, reason

        blocked, reason = self._check_opt_out(features)
        if blocked:
            return True, reason

        blocked, reason = self._check_risk_block(features)
        if blocked:
            return True, reason

        return False, None

    def filter_offers(
        self, customer_id: str, offer_scores: Dict[str, float], features: Dict[str, Any]
    ) -> Tuple[Dict[str, float], Dict[str, str], int]:
        filtered = {}
        suppression_reasons: Dict[str, str] = {}
        suppressed_count = 0

        for offer_type, score in offer_scores.items():
            blocked, reason = self._check_offer_suppression(
                customer_id, offer_type, features
            )
            if blocked:
                suppression_reasons[offer_type] = reason
                suppressed_count += 1
                logger.info("Offer %s suppressed for customer %s: %s",
                            offer_type, customer_id, reason)
            else:
                filtered[offer_type] = score

        return filtered, suppression_reasons, suppressed_count

    def _check_customer_suppression(self, customer_id: str, features: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        suppression_flag = features.get("suppression_flag", False)
        if suppression_flag:
            return True, "Customer is suppressed in CSV data"
        return False, None

    def _check_opt_out(self, features: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        opt_out_count = features.get("opt_out_count", 0)
        if opt_out_count and int(opt_out_count) > 0:
            return True, "Customer has opted out of communications"
        return False, None

    def _check_risk_block(self, features: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        has_npa = features.get("has_npa", 0)
        if has_npa and int(has_npa) == 1:
            return True, "Customer has NPA status - all offers blocked"
        has_fraud = features.get("has_fraud_flag", 0)
        if has_fraud and int(has_fraud) == 1:
            return True, "Customer has fraud flag - all offers blocked"
        return False, None

    def _check_offer_suppression(
        self, customer_id: str, offer_type: str, features: Dict[str, Any]
    ) -> Tuple[bool, str]:
        try:
            offers = csv_loader.get_offer_log()
            if not offers.empty:
                cust_offers = offers[offers["customer_id"].astype(str) == customer_id]
                if not cust_offers.empty:
                    for _, row in cust_offers.iterrows():
                        suppressed_offer = row.get("offer_name", "")
                        if suppressed_offer and str(suppressed_offer).lower() == offer_type.lower():
                            return True, f"Offer {offer_type} previously sent"
        except Exception:
            pass

        return self._check_offer_eligibility(offer_type, features)

    def _check_offer_eligibility(
        self, offer_type: str, features: Dict[str, Any]
    ) -> Tuple[bool, str]:
        if offer_type == "credit_card":
            if features.get("has_credit_card", 0) == 1:
                return True, "Already has credit card"
            score = features.get("credit_score", 0)
            if score and int(score) < 650:
                return True, f"Credit score {score} below minimum 650 for credit card"

        elif offer_type == "personal_loan":
            if features.get("has_personal_loan", 0) == 1:
                return True, "Already has personal loan"
            emi_ratio = features.get("emi_to_income_ratio_pct", 0)
            if emi_ratio and float(emi_ratio) > 60:
                return True, f"EMI/income ratio {emi_ratio}% exceeds 60%"

        elif offer_type == "home_loan":
            if features.get("has_home_loan", 0) == 1:
                return True, "Already has home loan"
            score = features.get("credit_score", 0)
            if score and int(score) < 700:
                return True, f"Credit score {score} below minimum 700 for home loan"

        elif offer_type == "fixed_deposit":
            if features.get("has_fixed_deposit", 0) == 1:
                return True, "Already has fixed deposit"

        elif offer_type == "mutual_fund":
            if features.get("has_mutual_fund", 0) == 1:
                return True, "Already has mutual fund investment"

        return False, ""


suppression_engine = SuppressionEngine()
