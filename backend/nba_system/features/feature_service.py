import logging
import time
from typing import Any, Dict, Optional

from nba_system.features.feature_cache import feature_cache
from nba_system.services.feature_engineering import feature_engineering
from nba_system.utils.exceptions import CustomerNotFoundError, FeaturesNotFoundError

logger = logging.getLogger(__name__)


class FeatureService:
    FEATURE_COLUMNS = [
        "customer_id", "first_name", "last_name", "email",
        "monthly_income", "annual_income", "employment_type",
        "credit_score", "risk_segment", "customer_segment",
        "customer_tenure_days", "relationship_days", "age",
        "txn_count_12m", "total_debits_12m", "avg_debit_amount",
        "days_since_last_txn", "income_spend_ratio_pct", "monthly_savings",
        "active_loan_count", "total_monthly_emi", "total_outstanding",
        "emi_to_income_ratio_pct", "max_delinquency_days", "delinquent_loan_count",
        "fd_count", "total_fd_amount", "active_cc_count",
        "total_credit_limit", "credit_utilization_pct",
        "txn_count_30d", "txn_count_90d", "txn_count_180d",
        "total_spend_30d", "total_spend_90d", "total_spend_180d",
        "avg_txn_value", "max_txn_value",
        "upi_txn_count", "card_txn_count", "atm_txn_count",
        "upi_ratio", "card_ratio", "atm_ratio",
        "shopping_spend", "travel_spend", "food_spend", "fuel_spend", "entertainment_spend",
        "travel_spend_pct", "shopping_spend_pct", "food_spend_pct",
        "groceries_spend_pct", "fuel_spend_pct", "entertainment_spend_pct",
        "utilities_spend_pct", "healthcare_spend_pct", "international_spend_pct",
        "online_txn_pct", "upi_txn_pct", "pos_txn_pct",
        "weekend_weekday_txn_ratio", "spend_volatility", "spend_cv",
        "digital_events_12m", "digital_engagement_score",
        "unique_sessions_12m", "active_days_12m",
        "engagement_frequency_pct", "login_count", "failed_login_rate_pct",
        "credit_card_views", "personal_loan_views", "home_loan_views",
        "fixed_deposit_views", "mutual_fund_views",
        "calculator_usage_count", "emi_calculator_uses", "fd_calculator_uses",
        "mobile_app_pct", "netbanking_pct",
        "days_since_last_activity", "engagement_tier",
        "avg_digital_session_seconds", "events_per_session",
        "has_savings_account", "has_current_account", "has_credit_card",
        "has_personal_loan", "has_home_loan", "has_auto_loan",
        "has_education_loan", "has_fixed_deposit", "has_recurring_deposit",
        "has_mutual_fund", "has_insurance", "has_demat_account",
        "has_trading_account", "product_count",
        "cross_sell_credit_card_flag", "cross_sell_mutual_fund_flag",
        "cross_sell_fd_flag", "cross_sell_home_loan_flag",
        "cross_sell_personal_loan_flag",
        "credit_score_val", "risk_segment_val", "credit_score_bucket",
        "age_cohort", "delinquent_accounts", "max_dpd", "total_dpd",
        "max_loan_dpd", "has_npa", "credit_application_attempts_3m",
        "loan_application_attempts_3m",
        "total_service_interactions_12m", "complaint_count_12m",
        "fraud_report_count_12m", "negative_interaction_count_12m",
        "avg_sentiment_score", "has_fraud_flag",
        "total_campaigns_sent", "accepted_campaigns", "rejected_campaigns",
        "opt_out_count", "campaign_acceptance_rate_pct",
        "rm_campaigns_sent", "email_campaigns_sent", "sms_campaigns_sent",
        "cc_offers_sent", "pl_offers_sent", "hl_offers_sent",
        "fd_offers_sent", "mf_offers_sent", "retention_offers_sent",
        "total_conversion_amount", "days_since_last_campaign",
        "total_life_events", "family_expansion_events", "career_events",
        "asset_events", "windfall_events", "days_since_last_life_event",
    ]

    def __init__(self):
        self._cached_columns = self.FEATURE_COLUMNS

    def get_features(self, customer_id: str) -> Dict[str, Any]:
        t0 = time.time()

        cached = feature_cache.get_features(customer_id)
        if cached is not None:
            logger.info("Cache hit for customer %s features", customer_id)
            return cached

        logger.info("Cache miss for customer %s, computing from CSV", customer_id)
        features = self._compute_from_csv(customer_id)

        if features is None:
            raise FeaturesNotFoundError(customer_id)

        features = self.validate_features(features)
        feature_cache.set_features(customer_id, features)

        elapsed = (time.time() - t0) * 1000
        logger.info("Feature computation for customer %s took %.1fms", customer_id, elapsed)
        return features

    def _compute_from_csv(self, customer_id: str) -> Optional[Dict[str, Any]]:
        try:
            return feature_engineering.build_features_for_customer(customer_id)
        except Exception as e:
            logger.warning("Feature computation failed for customer %s: %s", customer_id, e)
            raise CustomerNotFoundError(customer_id)

    def validate_features(self, features: Dict[str, Any]) -> Dict[str, Any]:
        for col in ["credit_score", "age", "monthly_income", "annual_income"]:
            if col in features and features[col] is None:
                features[col] = 0

        for str_col in ["employment_type", "risk_segment", "credit_score_bucket", "age_cohort"]:
            if str_col in features and features[str_col] is None:
                features[str_col] = "unknown"

        if "engagement_tier" in features and features["engagement_tier"] is None:
            features["engagement_tier"] = "low"

        numeric_cols = [
            "annual_income", "monthly_income", "txn_count_12m", "total_debits_12m",
            "credit_utilization_pct", "active_loan_count", "total_monthly_emi",
            "total_outstanding", "credit_score", "age",
            "days_since_last_txn", "days_since_last_activity",
            "days_since_last_campaign", "txn_count_30d", "txn_count_90d",
            "txn_count_180d", "total_spend_30d", "total_spend_90d",
            "digital_engagement_score",
        ]
        for col in numeric_cols:
            if col in features:
                try:
                    features[col] = float(features[col]) if features[col] is not None else 0.0
                except (ValueError, TypeError):
                    features[col] = 0.0

        return features

    def get_normalized_features(self, customer_id: str) -> Dict[str, Any]:
        features = self.get_features(customer_id)
        numeric_keys = [k for k, v in features.items() if isinstance(v, (int, float))]
        normalized = {}
        for k in numeric_keys:
            v = features[k]
            if v is None:
                normalized[k] = 0.0
            elif k in ("age", "relationship_days", "customer_tenure_days"):
                normalized[k] = float(v)
            elif isinstance(v, (int, float)):
                normalized[k] = float(v)
            else:
                normalized[k] = 0.0
        return normalized


feature_service = FeatureService()
