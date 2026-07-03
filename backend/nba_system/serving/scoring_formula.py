import logging
import math
from typing import Any, Dict, List, Tuple

from nba_system.config.model_config import (
    ALPHA_EXPONENTS,
    PROFITABILITY_WEIGHTS,
    REASON_CODE_MAP,
    RISK_PENALTY_RATES,
)

logger = logging.getLogger(__name__)


class ScoringFormula:
    def compute_score(
        self,
        offer_type: str,
        probability: float,
        features: Dict[str, Any],
        channel: str = "email",
    ) -> Tuple[float, List[str]]:
        alpha = ALPHA_EXPONENTS.get(offer_type, 1.0)
        profitability = PROFITABILITY_WEIGHTS.get(offer_type, 1.0)
        risk_penalty = RISK_PENALTY_RATES.get(offer_type, 0.0)

        prob_score = math.pow(probability, alpha)

        risk_adjustment = self._compute_risk_adjustment(offer_type, features, risk_penalty)

        channel_affinity = self._compute_channel_affinity(features, channel)

        fatigue_penalty = self._compute_fatigue_penalty(features)

        urgency = self._compute_urgency(offer_type, features)

        final_score = (
            prob_score *
            profitability *
            risk_adjustment *
            channel_affinity *
            fatigue_penalty *
            urgency
        )

        final_score = min(max(final_score, 0.0), 1.0)
        final_score = round(final_score, 6)

        reason_codes = self._generate_reason_codes(
            offer_type, probability, features
        )

        return final_score, reason_codes

    def _compute_risk_adjustment(
        self, offer_type: str, features: Dict[str, Any], risk_penalty: float
    ) -> float:
        adjustment = 1.0 - risk_penalty

        risk_segment = str(features.get("risk_segment", "unknown")).lower()
        if risk_segment == "sub_prime" or risk_segment == "deep_subprime":
            adjustment *= 0.5
        elif risk_segment == "near_prime":
            adjustment *= 0.85

        has_npa = int(features.get("has_npa", 0))
        if has_npa == 1:
            adjustment *= 0.0

        max_dpd = int(features.get("max_dpd", 0))
        if max_dpd > 90:
            adjustment *= 0.3
        elif max_dpd > 60:
            adjustment *= 0.6
        elif max_dpd > 30:
            adjustment *= 0.8

        return max(adjustment, 0.0)

    def _compute_channel_affinity(
        self, features: Dict[str, Any], channel: str
    ) -> float:
        mobile_app_pct = float(features.get("mobile_app_pct", 0))
        netbanking_pct = float(features.get("netbanking_pct", 0))

        if channel == "mobile_app" or channel == "push":
            if mobile_app_pct > 80:
                return 1.2
            elif mobile_app_pct > 50:
                return 1.1
            return 0.9

        elif channel == "netbanking":
            if netbanking_pct > 80:
                return 1.2
            elif netbanking_pct > 50:
                return 1.1
            return 0.9

        elif channel == "email":
            email_campaigns = int(features.get("email_campaigns_sent", 0))
            if email_campaigns > 5:
                return 1.1
            return 1.0

        elif channel == "rm":
            rm_campaigns = int(features.get("rm_campaigns_sent", 0))
            if rm_campaigns > 3:
                return 1.15
            return 1.05

        elif channel == "whatsapp" or channel == "sms":
            sms_campaigns = int(features.get("sms_campaigns_sent", 0))
            if sms_campaigns > 10:
                return 1.05
            return 1.0

        return 1.0

    def _compute_fatigue_penalty(self, features: Dict[str, Any]) -> float:
        days_since_last = int(features.get("days_since_last_campaign", 999))

        if days_since_last >= 90:
            return 1.0
        elif days_since_last >= 60:
            return 0.95
        elif days_since_last >= 30:
            return 0.85
        elif days_since_last >= 14:
            return 0.7
        elif days_since_last >= 7:
            return 0.5
        else:
            return 0.3

    def _compute_urgency(self, offer_type: str, features: Dict[str, Any]) -> float:
        life_events = int(features.get("total_life_events", 0))
        if life_events > 0:
            days_since = int(features.get("days_since_last_life_event", 999))
            if days_since <= 30:
                if offer_type == "home_loan":
                    family = int(features.get("family_expansion_events", 0))
                    if family > 0:
                        return 1.5
                    asset = int(features.get("asset_events", 0))
                    if asset > 0:
                        return 1.4
                elif offer_type == "credit_card":
                    windfall = int(features.get("windfall_events", 0))
                    if windfall > 0:
                        return 1.3
                elif offer_type == "fixed_deposit":
                    windfall = int(features.get("windfall_events", 0))
                    if windfall > 0:
                        return 1.4
                elif offer_type == "mutual_fund":
                    career = int(features.get("career_events", 0))
                    if career > 0:
                        return 1.3

        if offer_type == "retention" or offer_type == "churn":
            days_since_txn = int(features.get("days_since_last_txn", 0))
            if days_since_txn > 60:
                return 1.4
            elif days_since_txn > 30:
                return 1.2

        return 1.0

    def _generate_reason_codes(
        self, offer_type: str, probability: float, features: Dict[str, Any]
    ) -> List[str]:
        reason_codes = []

        if probability > 0.5:
            reason_codes.append("high_affinity")

        offer_reasons = REASON_CODE_MAP.get(offer_type, {})
        for code, condition_expr in offer_reasons.items():
            if self._evaluate_condition(condition_expr, features):
                reason_codes.append(code)

        return reason_codes[:5]

    def _evaluate_condition(self, condition: str, features: Dict[str, Any]) -> bool:
        try:
            # Handle compound AND — find a valid split where both sides have an operator
            if "_and_" in condition:
                ops = ("_gt_", "_lt_", "_eq_", "_in_")
                idx = 0
                while True:
                    pos = condition.find("_and_", idx)
                    if pos == -1:
                        break
                    left  = condition[:pos]
                    right = condition[pos + 5:]
                    if any(op in left for op in ops) and any(op in right for op in ops):
                        return (
                            self._evaluate_condition(left, features) and
                            self._evaluate_condition(right, features)
                        )
                    idx = pos + 1

            if "_gt_" in condition:
                parts = condition.rsplit("_gt_", 1)
                if len(parts) == 2:
                    return float(features.get(parts[0], 0) or 0) > float(parts[1])

            elif "_lt_" in condition:
                parts = condition.rsplit("_lt_", 1)
                if len(parts) == 2:
                    return float(features.get(parts[0], 0) or 0) < float(parts[1])

            elif "_eq_" in condition:
                parts = condition.rsplit("_eq_", 1)
                if len(parts) == 2:
                    return int(features.get(parts[0], 0) or 0) == int(parts[1])

            elif "_in_" in condition:
                parts = condition.split("_in_", 1)
                if len(parts) == 2:
                    field_value = str(features.get(parts[0], "") or "").lower()
                    return any(v.lower() == field_value for v in parts[1].split("_"))

            return False

        except (ValueError, TypeError, KeyError) as e:
            logger.debug("Condition eval error for '%s': %s", condition, e)
            return False


scoring_formula = ScoringFormula()
