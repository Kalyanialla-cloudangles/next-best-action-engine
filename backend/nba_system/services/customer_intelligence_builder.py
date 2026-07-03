import hashlib
import logging
from typing import Any, Dict

from nba_system.models.workspace_schemas import CustomerIntelligence

logger = logging.getLogger(__name__)


class CustomerIntelligenceBuilder:

    MAX_PRODUCTS = 13

    @staticmethod
    def _estimate_savings(customer_id: str, features: Dict[str, Any]) -> float:
        # Use real monthly_savings from enriched CSV if available
        monthly_savings_real = float(features.get("monthly_savings", 0) or 0)
        tenure_months = max(1, int(features.get("relationship_days", 0) or 0) // 30)

        if monthly_savings_real > 0:
            return round(monthly_savings_real * min(tenure_months, 36), 2)

        # Fallback: derive from income minus spend
        fd_amount = float(features.get("total_fd_amount", 0) or 0)
        monthly_income = float(features.get("monthly_income", 0) or 0)
        monthly_spend_180d = float(features.get("total_spend_180d", 0) or 0) / 6
        monthly_spend_90d = float(features.get("total_spend_90d", 0) or 0) / 3
        monthly_spend = max(monthly_spend_180d, monthly_spend_90d)
        if monthly_spend == 0:
            monthly_spend = float(features.get("total_debits_12m", 0) or 0) / 12

        surplus = max(0, monthly_income - monthly_spend)
        estimated = fd_amount + surplus * min(tenure_months, 36) * 0.4
        return max(estimated, fd_amount)

    def build(self, features: Dict[str, Any]) -> CustomerIntelligence:
        customer_id = str(features.get("customer_id", "unknown"))
        monthly_income = float(features.get("monthly_income", 0) or 0)
        annual_income = float(features.get("annual_income", 0) or 0)
        if monthly_income == 0 and annual_income > 0:
            monthly_income = annual_income / 12

        monthly_spend = float(features.get("monthly_spend_from_enriched", 0) or 0)
        if monthly_spend == 0:
            monthly_spend_180d = float(features.get("total_spend_180d", 0) or 0) / 6
            monthly_spend_90d = float(features.get("total_spend_90d", 0) or 0) / 3
            monthly_spend = max(monthly_spend_180d, monthly_spend_90d)
        if monthly_spend == 0:
            monthly_spend = float(features.get("total_debits_12m", 0) or 0) / 12

        savings = self._estimate_savings(customer_id, features)
        digital_score = int(features.get("digital_engagement_score", 0) or 0)
        if digital_score == 0:
            digital_events = int(features.get("digital_events_12m", 0) or 0)
            digital_score = min(100, int((digital_events / 100) * 100))

        product_count = int(features.get("product_count", 0) or 0)
        product_score = min(100, int((product_count / self.MAX_PRODUCTS) * 100))

        credit_score = int(features.get("credit_score", 0) or 0)
        if credit_score < 300:
            credit_score = int(features.get("cibil_score", 0) or 0)

        risk_score = self._compute_risk_score(features)

        Rs = "Rs."

        def fmt_rupees(val: float) -> str:
            if val >= 10000000:
                return f"{Rs}{val / 10000000:.1f}Cr"
            if val >= 100000:
                return f"{Rs}{val / 100000:.1f}L"
            return f"{Rs}{val:,.0f}"

        monthly_savings = float(features.get("monthly_savings", 0) or 0)
        if monthly_savings == 0:
            monthly_savings = round(max(0, monthly_income - monthly_spend), 2)

        return CustomerIntelligence(
            avg_monthly_income=fmt_rupees(monthly_income) if monthly_income else f"{Rs}0",
            avg_monthly_spend=fmt_rupees(monthly_spend) if monthly_spend else f"{Rs}0",
            avg_monthly_savings=fmt_rupees(monthly_savings) if monthly_savings else f"{Rs}0",
            savings_balance=fmt_rupees(max(0, savings)) if savings else f"{Rs}0",
            digital_engagement_score=digital_score,
            product_holding_score=product_score,
            credit_score=credit_score,
            risk_score=risk_score,
        )

    @staticmethod
    def _compute_risk_score(features: Dict[str, Any]) -> int:
        score = 0
        credit_score = int(features.get("credit_score", 0) or 0)
        risk_segment = features.get("risk_segment", "unknown")
        active_loan_count = int(features.get("active_loan_count", 0) or 0)
        credit_utilization = float(features.get("credit_utilization_pct", 0) or 0)
        income_spend_ratio = float(features.get("income_spend_ratio_pct", 0) or 0)
        digital_engagement = int(features.get("digital_engagement_score", 0) or 0)
        days_since_last_txn = int(features.get("days_since_last_txn", 0) or 0)
        complaint_count = int(features.get("complaint_count_12m", 0) or 0)
        negative_interactions = int(features.get("negative_interaction_count_12m", 0) or 0)
        total_outstanding = float(features.get("total_outstanding", 0) or 0)
        emi_to_income = float(features.get("emi_to_income_ratio_pct", 0) or 0)

        if credit_score < 550:
            score += 25
        elif credit_score < 650:
            score += 15
        elif credit_score < 700:
            score += 8
        elif credit_score < 750:
            score += 3

        if risk_segment == "sub_prime":
            score += 20
        elif risk_segment == "near_prime":
            score += 10

        if active_loan_count >= 3:
            score += 15
        elif active_loan_count == 2:
            score += 8
        elif active_loan_count == 1:
            score += 3

        if credit_utilization > 80:
            score += 15
        elif credit_utilization > 50:
            score += 8
        elif credit_utilization > 30:
            score += 3

        if income_spend_ratio > 100:
            score += 12
        elif income_spend_ratio > 80:
            score += 6
        elif income_spend_ratio > 60:
            score += 3

        if digital_engagement < 10:
            score += 8
        elif digital_engagement < 30:
            score += 4

        if days_since_last_txn > 90:
            score += 10
        elif days_since_last_txn > 60:
            score += 6
        elif days_since_last_txn > 30:
            score += 3

        if complaint_count > 0:
            score += min(10, complaint_count * 3)

        if negative_interactions > 0:
            score += min(15, negative_interactions * 5)

        if total_outstanding > 0 and emi_to_income > 50:
            score += 10
        elif total_outstanding > 0 and emi_to_income > 30:
            score += 5

        has_npa = int(features.get("has_npa", 0) or 0)
        max_dpd = int(features.get("max_dpd", 0) or 0)
        has_fraud = int(features.get("has_fraud_flag", 0) or 0)

        if has_npa:
            score += 40
        if has_fraud:
            score += 30
        if max_dpd > 90:
            score += 25
        elif max_dpd > 60:
            score += 20
        elif max_dpd > 30:
            score += 10
        elif max_dpd > 0:
            score += 5

        return min(100, score)


customer_intelligence_builder = CustomerIntelligenceBuilder()
