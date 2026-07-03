import hashlib
import logging
import re
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd

from nba_system.services.csv_loader import csv_loader

logger = logging.getLogger(__name__)

INCOME_BAND_MAP = {
    "0-3L": (0, 300000), "3-6L": (300000, 600000),
    "6-10L": (600000, 1000000), "10-15L": (1000000, 1500000),
    "15-25L": (1500000, 2500000), "25L+": (2500000, 10000000),
    "30-50L": (3000000, 5000000), "50L-1Cr": (5000000, 10000000),
    "1Cr+": (10000000, 20000000),
}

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

MCC_CATEGORY_MAP = {
    "Shopping": "shopping_spend",
    "Travel": "travel_spend",
    "Food": "food_spend",
    "Fuel": "fuel_spend",
    "Entertainment": "entertainment_spend",
    "Groceries": "groceries_spend",
    "Utilities": "utilities_spend",
    "Healthcare": "healthcare_spend",
    "Medical": "healthcare_spend",
    "International": "international_spend",
}


class FeatureEngineering:
    def __init__(self):
        self._features_cache: Dict[str, Dict[str, Any]] = {}
        self._features_df: Optional[pd.DataFrame] = None

    @staticmethod
    def _deterministic_jitter(customer_id: str, low: float, high: float, width_pct: float = 0.8) -> float:
        key = f"{customer_id}_income"
        h = int(hashlib.md5(key.encode()).hexdigest()[:8], 16)
        ratio = (h % 10001) / 10000.0
        center = (low + high) / 2.0
        half_span = (high - low) * width_pct / 2.0
        left = max(low, center - half_span)
        right = min(high, center + half_span)
        return round(left + (right - left) * ratio, 2)

    def _parse_income_band(self, band: str, customer_id: str = "") -> float:
        if pd.isna(band) or not band:
            return 0.0
        band = str(band).strip()
        if band in INCOME_BAND_MAP:
            low, high = INCOME_BAND_MAP[band]
            if customer_id:
                return self._deterministic_jitter(customer_id, low, high)
            return (low + high) / 2
        return 0.0

    def _get_cibil_segment(self, score: float) -> str:
        if pd.isna(score):
            return "unknown"
        score = float(score)
        if score >= 750:
            return "prime"
        elif score >= 650:
            return "near_prime"
        else:
            return "sub_prime"

    def _get_cibil_bucket(self, score: float) -> str:
        if pd.isna(score):
            return "unknown"
        score = float(score)
        if score >= 750:
            return "excellent"
        elif score >= 700:
            return "good"
        elif score >= 650:
            return "fair"
        elif score >= 550:
            return "poor"
        else:
            return "very_poor"

    def _get_age_cohort(self, age: float) -> str:
        if pd.isna(age):
            return "unknown"
        age = float(age)
        if age < 25:
            return "young_adult"
        elif age < 35:
            return "early_career"
        elif age < 45:
            return "mid_career"
        elif age < 55:
            return "senior"
        else:
            return "retirement"

    def _compute_channel_features(self, txns: pd.DataFrame) -> Dict[str, float]:
        if txns.empty:
            return {"upi_txn_count": 0, "card_txn_count": 0, "atm_txn_count": 0,
                    "upi_ratio": 0, "card_ratio": 0, "atm_ratio": 0,
                    "online_txn_pct": 0, "upi_txn_pct": 0, "pos_txn_pct": 0}

        channel = txns["channel"].str.lower() if "channel" in txns.columns else pd.Series()
        upi = (channel == "upi").sum()
        card = (channel == "card").sum()
        atm = (channel == "atm").sum()
        online = (channel.isin(["netbanking", "app", "online", "upi"])).sum()
        pos = (channel == "pos").sum()
        total = len(channel)
        upi_ratio = round(upi / total * 100, 2) if total else 0
        card_ratio = round(card / total * 100, 2) if total else 0
        atm_ratio = round(atm / total * 100, 2) if total else 0

        return {
            "upi_txn_count": int(upi),
            "card_txn_count": int(card),
            "atm_txn_count": int(atm),
            "upi_ratio": upi_ratio,
            "card_ratio": card_ratio,
            "atm_ratio": atm_ratio,
            "online_txn_pct": round(online / total * 100, 2) if total else 0,
            "upi_txn_pct": upi_ratio,
            "pos_txn_pct": round(pos / total * 100, 2) if total else 0,
        }

    def _compute_category_features(self, txns: pd.DataFrame) -> Dict[str, float]:
        result = {}
        if txns.empty:
            for cat in ["shopping_spend", "travel_spend", "food_spend", "fuel_spend",
                        "entertainment_spend", "groceries_spend", "utilities_spend",
                        "healthcare_spend", "international_spend"]:
                result[cat] = 0.0
            return result

        for col in ["shopping_spend", "travel_spend", "food_spend", "fuel_spend",
                     "entertainment_spend", "groceries_spend", "utilities_spend",
                     "healthcare_spend", "international_spend"]:
            result[col] = 0.0

        if "mcc_category" in txns.columns and "amount_inr" in txns.columns:
            for mcc_cat, feature_key in MCC_CATEGORY_MAP.items():
                mask = txns["mcc_category"].str.contains(mcc_cat, case=False, na=False)
                if mask.any():
                    result[feature_key] = float(txns.loc[mask, "amount_inr"].sum())

        total_spend = sum(v for v in result.values())
        for key in list(result.keys()):
            pct_key = key.replace("_spend", "_spend_pct")
            result[pct_key] = round(result[key] / total_spend * 100, 2) if total_spend > 0 else 0.0

        return result

    def _compute_spend_features(self, txns: pd.DataFrame, reference_date=None) -> Dict[str, float]:
        empty = {"txn_count_12m": 0, "total_debits_12m": 0.0, "avg_debit_amount": 0.0,
                 "txn_count_30d": 0, "txn_count_90d": 0, "txn_count_180d": 0,
                 "total_spend_30d": 0.0, "total_spend_90d": 0.0, "total_spend_180d": 0.0,
                 "avg_txn_value": 0.0, "max_txn_value": 0.0,
                 "spend_volatility": 0.0, "spend_cv": 0.0}

        if txns.empty or "amount_inr" not in txns.columns:
            return empty

        if reference_date is None or "transaction_date" not in txns.columns:
            return self._compute_spend_features_no_date(txns)

        amounts = txns["amount_inr"].fillna(0)
        amounts_abs = amounts.abs()

        try:
            txn_dates = pd.to_datetime(txns["transaction_date"])
        except Exception:
            return self._compute_spend_features_no_date(txns)

        ref_date = pd.Timestamp(reference_date)

        def _window_mask(days):
            cutoff = ref_date - pd.Timedelta(days=days)
            return txn_dates >= cutoff

        mask_30d = _window_mask(30)
        mask_90d = _window_mask(90)
        mask_180d = _window_mask(180)
        mask_12m = _window_mask(365)

        def _agg(mask):
            subset = amounts_abs[mask]
            if len(subset) == 0:
                return 0, 0.0
            return int(mask.sum()), float(subset.sum())

        count_30d, spend_30d = _agg(mask_30d)
        count_90d, spend_90d = _agg(mask_90d)
        count_180d, spend_180d = _agg(mask_180d)
        count_12m, total_debits = _agg(mask_12m)

        all_abs = amounts_abs
        avg_val = float(all_abs.mean())
        max_val = float(all_abs.max())

        return {
            "txn_count_12m": count_12m,
            "total_debits_12m": round(total_debits, 2),
            "avg_debit_amount": round(avg_val, 2),
            "txn_count_30d": count_30d,
            "txn_count_90d": count_90d,
            "txn_count_180d": count_180d,
            "total_spend_30d": round(spend_30d, 2),
            "total_spend_90d": round(spend_90d, 2),
            "total_spend_180d": round(spend_180d, 2),
            "avg_txn_value": round(avg_val, 2),
            "max_txn_value": round(max_val, 2),
            "spend_volatility": round(float(all_abs.std()), 2) if len(all_abs) > 1 else 0.0,
            "spend_cv": round(float(all_abs.std() / all_abs.mean()), 4) if len(all_abs) > 1 and all_abs.mean() > 0 else 0.0,
        }

    def _compute_spend_features_no_date(self, txns: pd.DataFrame) -> Dict[str, float]:
        if txns.empty or "amount_inr" not in txns.columns:
            return {"txn_count_12m": 0, "total_debits_12m": 0.0, "avg_debit_amount": 0.0,
                    "txn_count_30d": 0, "txn_count_90d": 0, "txn_count_180d": 0,
                    "total_spend_30d": 0.0, "total_spend_90d": 0.0, "total_spend_180d": 0.0,
                    "avg_txn_value": 0.0, "max_txn_value": 0.0,
                    "spend_volatility": 0.0, "spend_cv": 0.0}

        amounts = txns["amount_inr"].fillna(0)
        total_count = len(txns)
        total_spend = float(amounts.sum())

        amounts_abs = amounts.abs()
        avg_val = float(amounts_abs.mean())
        max_val = float(amounts_abs.max())

        return {
            "txn_count_12m": total_count,
            "total_debits_12m": round(total_spend, 2),
            "avg_debit_amount": round(avg_val, 2),
            "txn_count_30d": total_count,
            "txn_count_90d": total_count,
            "txn_count_180d": total_count,
            "total_spend_30d": round(total_spend, 2),
            "total_spend_90d": round(total_spend, 2),
            "total_spend_180d": round(total_spend, 2),
            "avg_txn_value": round(avg_val, 2),
            "max_txn_value": round(max_val, 2),
            "spend_volatility": round(float(amounts_abs.std()), 2) if len(amounts_abs) > 1 else 0.0,
            "spend_cv": round(float(amounts_abs.std() / amounts_abs.mean()), 4) if len(amounts_abs) > 1 and amounts_abs.mean() > 0 else 0.0,
        }

    def _compute_digital_features(self, events: pd.DataFrame) -> Dict[str, Any]:
        if events.empty:
            return {"digital_events_12m": 0, "digital_engagement_score": 0,
                    "unique_sessions_12m": 0, "active_days_12m": 0,
                    "login_count": 0, "failed_login_rate_pct": 0,
                    "avg_digital_session_seconds": 0, "events_per_session": 0,
                    "days_since_last_activity": 999}

        total_events = len(events)
        unique_sessions = events["event_id"].nunique() if "event_id" in events.columns else total_events
        digital_score = min(100, int(total_events / 2))

        session_seconds = 0
        if "session_duration_sec" in events.columns:
            durations = events["session_duration_sec"].fillna(0)
            session_seconds = float(durations.mean())

        return {
            "digital_events_12m": total_events,
            "digital_engagement_score": digital_score,
            "unique_sessions_12m": unique_sessions,
            "active_days_12m": min(total_events, unique_sessions),
            "login_count": int((events["event_type"] == "login").sum()) if "event_type" in events.columns else 0,
            "failed_login_rate_pct": 0.0,
            "avg_digital_session_seconds": round(session_seconds, 2),
            "events_per_session": round(total_events / max(unique_sessions, 1), 2),
            "days_since_last_activity": 0,
        }

    def _compute_product_features(self, products: pd.DataFrame, monthly_income: float = 0.0) -> Dict[str, Any]:
        result = {
            "has_savings_account": 0, "has_current_account": 0, "has_credit_card": 0,
            "has_personal_loan": 0, "has_home_loan": 0, "has_auto_loan": 0,
            "has_education_loan": 0, "has_fixed_deposit": 0, "has_recurring_deposit": 0,
            "has_mutual_fund": 0, "has_insurance": 0, "has_demat_account": 0,
            "has_trading_account": 0, "product_count": 0,
            "active_loan_count": 0, "fd_count": 0, "active_cc_count": 0,
            "total_fd_amount": 0.0, "total_credit_limit": 0, "credit_utilization_pct": 0,
        }

        if products.empty:
            return result

        active = products[products["status"].str.upper() == "ACTIVE"] if "status" in products.columns else products
        product_codes = active["product_code"].str.upper() if "product_code" in active.columns else pd.Series()

        result["product_count"] = len(active)

        result["has_savings_account"] = int(product_codes.str.contains("SAVINGS", na=False).any())
        result["has_current_account"] = int(product_codes.str.contains("CURRENT", na=False).any())
        result["has_credit_card"] = int(product_codes.str.contains("CREDIT|CC_", na=False).any())
        result["has_personal_loan"] = int(product_codes.str.contains("PERSONAL_LOAN|PL_", na=False).any())
        result["has_home_loan"] = int(product_codes.str.contains("HOME_LOAN|HL_", na=False).any())
        result["has_auto_loan"] = int(product_codes.str.contains("AUTO|CAR", na=False).any())
        result["has_education_loan"] = int(product_codes.str.contains("EDUCATION|EDU_", na=False).any())
        result["has_fixed_deposit"] = int(product_codes.str.contains("FD_|FIXED", na=False).any())
        result["has_recurring_deposit"] = int(product_codes.str.contains("RECURRING|RD_", na=False).any())
        result["has_mutual_fund"] = int(product_codes.str.contains("MF_|MUTUAL", na=False).any())
        result["has_insurance"] = int(product_codes.str.contains("INSURANCE|INS_|TERM", na=False).any())
        result["has_demat_account"] = int(product_codes.str.contains("DEMAT", na=False).any())
        result["has_trading_account"] = int(product_codes.str.contains("TRADING", na=False).any())

        loan_product_codes = ["PERSONAL_LOAN", "PL_", "HOME_LOAN", "HL_", "AUTO", "CAR", "EDUCATION", "EDU_"]
        result["active_loan_count"] = sum(1 for pc in product_codes if any(lp in pc for lp in loan_product_codes))

        fd_mask = product_codes.str.contains("FD_|FIXED", na=False)
        result["fd_count"] = int(fd_mask.sum())

        cc_mask = product_codes.str.contains("CREDIT|CC_", na=False)
        result["active_cc_count"] = int(cc_mask.sum())

        if result["has_fixed_deposit"] and monthly_income > 0:
            fd_ratio_map = {
                "FD_SENIOR": monthly_income * 18,
                "FD_STANDARD": monthly_income * 12,
            }
            fd_product_codes = active[fd_mask]["product_code"].str.upper()
            total = 0.0
            for code in fd_product_codes:
                if "SENIOR" in code:
                    total += fd_ratio_map["FD_SENIOR"]
                else:
                    total += fd_ratio_map["FD_STANDARD"]
            result["total_fd_amount"] = round(total, 2)

        return result

    def _compute_campaign_features(self, offers: pd.DataFrame) -> Dict[str, Any]:
        result = {
            "total_campaigns_sent": 0, "accepted_campaigns": 0, "rejected_campaigns": 0,
            "opt_out_count": 0, "campaign_acceptance_rate_pct": 0.0,
            "days_since_last_campaign": 999,
            "rm_campaigns_sent": 0, "email_campaigns_sent": 0, "sms_campaigns_sent": 0,
            "cc_offers_sent": 0, "pl_offers_sent": 0, "hl_offers_sent": 0,
            "fd_offers_sent": 0, "mf_offers_sent": 0, "retention_offers_sent": 0,
            "total_conversion_amount": 0.0,
        }
        if offers.empty:
            return result

        result["total_campaigns_sent"] = len(offers)

        if "clicked" in offers.columns:
            clicked = offers["clicked"].fillna(False)
            if clicked.dtype == bool or clicked.dtype == object:
                result["accepted_campaigns"] = int(clicked.astype(str).str.upper().isin(["TRUE", "1", "YES"]).sum())
            else:
                result["accepted_campaigns"] = int(clicked.sum())

        if "converted" in offers.columns:
            converted = offers["converted"].fillna(False)
            if converted.dtype == bool or converted.dtype == object:
                conv_true = int(converted.astype(str).str.upper().isin(["TRUE", "1", "YES"]).sum())
            else:
                conv_true = int(converted.sum())
        else:
            conv_true = 0

        if result["total_campaigns_sent"] > 0:
            result["campaign_acceptance_rate_pct"] = round(
                conv_true / result["total_campaigns_sent"] * 100, 2
            )

        if "channel" in offers.columns:
            ch = offers["channel"].str.lower()
            result["rm_campaigns_sent"] = int(ch.str.contains("rm|call", na=False).sum())
            result["email_campaigns_sent"] = int(ch.str.contains("email", na=False).sum())
            result["sms_campaigns_sent"] = int(ch.str.contains("sms", na=False).sum())

        if "reward" in offers.columns:
            result["total_conversion_amount"] = float(offers["reward"].fillna(0).sum())

        return result

    def _compute_cross_sell_flags(self, features: Dict[str, Any]) -> Dict[str, int]:
        return {
            "cross_sell_credit_card_flag": 1 if features.get("has_credit_card", 0) == 0 else 0,
            "cross_sell_mutual_fund_flag": 1 if features.get("has_mutual_fund", 0) == 0 else 0,
            "cross_sell_fd_flag": 1 if features.get("has_fixed_deposit", 0) == 0 else 0,
            "cross_sell_home_loan_flag": 1 if features.get("has_home_loan", 0) == 0 else 0,
            "cross_sell_personal_loan_flag": 1 if features.get("has_personal_loan", 0) == 0 else 0,
        }

    def build_features_for_customer(self, customer_id: str) -> Dict[str, Any]:
        csv_loader.load_all()
        csv_loader.normalize_customer_ids()
        customer_id = csv_loader._parse_customer_id(customer_id)

        if customer_id in self._features_cache:
            return self._features_cache[customer_id]

        features: Dict[str, Any] = {col: 0 for col in FEATURE_COLUMNS}
        features["customer_id"] = customer_id

        customers_df = csv_loader.get_customers()
        cust_row = customers_df[customers_df["customer_id"].astype(str) == customer_id]
        if not cust_row.empty:
            r = cust_row.iloc[0]
            name_parts = str(r.get("name", "")).split(" ", 1)
            features["first_name"] = name_parts[0] if len(name_parts) > 0 else ""
            features["last_name"] = name_parts[1] if len(name_parts) > 1 else ""
            features["age"] = int(r["age"]) if pd.notna(r.get("age")) else 0
            features["employment_type"] = str(r.get("occupation", ""))
            features["customer_tenure_days"] = int(float(r.get("relationship_tenure_months", 0)) * 30)
            features["relationship_days"] = features["customer_tenure_days"]
            features["credit_score"] = int(r["cibil_score"]) if pd.notna(r.get("cibil_score")) else 0

        cf_df = csv_loader.get_customer_features()
        cf_row = cf_df[cf_df["customer_id"].astype(str) == customer_id] if not cf_df.empty else pd.DataFrame()
        if not cf_row.empty:
            r = cf_row.iloc[0]
            features["age"] = int(r["age"]) if "age" in r and pd.notna(r.get("age")) else features.get("age", 0)

            income_band = r.get("income_band", "")
            annual_income = self._parse_income_band(income_band, customer_id)
            features["annual_income"] = annual_income
            features["monthly_income"] = round(annual_income / 12, 2)

            cs = int(r["cibil_score"]) if "cibil_score" in r and pd.notna(r.get("cibil_score")) else 0
            features["credit_score"] = cs if cs > 0 else features.get("credit_score", 0)

            features["customer_tenure_days"] = int(float(r.get("relationship_tenure_months", 0)) * 30)
            features["relationship_days"] = features["customer_tenure_days"]
            features["days_since_last_txn"] = int(r.get("recency_days", 0)) if pd.notna(r.get("recency_days", 0)) else 0
            features["txn_count_90d"] = int(r.get("frequency_90d", 0)) if pd.notna(r.get("frequency_90d", 0)) else 0
            features["total_spend_90d"] = float(r.get("monetary_90d", 0)) if pd.notna(r.get("monetary_90d", 0)) else 0.0

            features["mobile_app_pct"] = float(r.get("channel_pref_app", 0) or 0) * 100
            features["netbanking_pct"] = float(r.get("channel_pref_netbanking", 0) or 0) * 100
            # RFM signals from customer_features.csv
            recency = int(float(r.get("recency_days", 0) or 0))
            if recency > 0:
                features["days_since_last_txn"] = recency
            freq = int(float(r.get("frequency_90d", 0) or 0))
            if freq > 0:
                features["txn_count_90d"] = freq
            mon = float(r.get("monetary_90d", 0) or 0)
            if mon > 0:
                features["total_spend_90d"] = mon
            # Life events
            features["family_expansion_events"] = 1 if str(r.get("life_event_new_dependent", "False")).lower() == "true" else 0
            features["career_events"]           = 1 if str(r.get("life_event_salary_change",  "False")).lower() == "true" else 0
            features["asset_events"]            = 1 if str(r.get("life_event_travel_active",  "False")).lower() == "true" else 0
            features["windfall_events"]         = 1 if str(r.get("life_event_emi_payoff",      "False")).lower() == "true" else 0
            life_total = (features["family_expansion_events"] + features["career_events"] +
                          features["asset_events"] + features["windfall_events"])
            if life_total > 0:
                features["total_life_events"] = life_total
                features["days_since_last_life_event"] = 30
            # Scores
            features["recency_score"]     = float(r.get("recency_score",   0) or 0)
            features["frequency_score"]   = float(r.get("frequency_score", 0) or 0)
            features["monetary_score"]    = float(r.get("monetary_score",  0) or 0)
            features["product_gap_score"] = float(r.get("product_gap_score", 0) or 0)
            features["nps_score"]         = float(r.get("nps_score", 0) or 0)

            features["product_count"] = int(r.get("n_products_held", 0)) if pd.notna(r.get("n_products_held", 0)) else 0

            features["total_life_events"] = sum([
                1 if str(r.get("life_event_travel_active", "False")).lower() == "true" else 0,
                1 if str(r.get("life_event_salary_change", "False")).lower() == "true" else 0,
                1 if str(r.get("life_event_emi_payoff", "False")).lower() == "true" else 0,
                1 if str(r.get("life_event_new_dependent", "False")).lower() == "true" else 0,
            ])
            features["days_since_last_life_event"] = 30 if features["total_life_events"] > 0 else 999

        enriched_df = csv_loader.get_customers_enriched()
        enriched_row = enriched_df[enriched_df["customer_id"].astype(str) == customer_id] if not enriched_df.empty else pd.DataFrame()
        if not enriched_row.empty:
            r = enriched_row.iloc[0]
            inc = float(r.get("avg_monthly_income", 0) or 0)
            if inc > 0:
                features["monthly_income"] = round(inc, 2)
                features["annual_income"] = round(inc * 12, 2)

            sav = float(r.get("avg_monthly_savings", 0) or 0)
            if sav > 0:
                features["monthly_savings"] = round(sav, 2)

            spd = float(r.get("avg_monthly_spend", 0) or 0)
            if spd > 0:
                features["monthly_spend_from_enriched"] = round(spd, 2)

            n_prods = int(r.get("n_active_products", 0) or 0)
            if n_prods > 0:
                features["product_count"] = n_prods

            features["gender"] = str(r.get("gender", "") or "") if pd.notna(r.get("gender")) else ""
            features["city"] = str(r.get("city", "") or "") if pd.notna(r.get("city")) else ""
            features["occupation"] = str(r.get("occupation", "") or "") if pd.notna(r.get("occupation")) else ""
            features["income_band"] = str(r.get("income_band", "") or "") if pd.notna(r.get("income_band")) else ""
            features["avg_monthly_income_raw"] = inc

        risk_seg = self._get_cibil_segment(features["credit_score"])
        features["risk_segment"] = risk_seg
        features["customer_segment"] = "standard"
        features["credit_score_bucket"] = self._get_cibil_bucket(features["credit_score"])
        features["credit_score_val"] = features["credit_score"]
        features["risk_segment_val"] = {"prime": 1, "near_prime": 2, "sub_prime": 3}.get(risk_seg, 2)
        features["age_cohort"] = self._get_age_cohort(features["age"])

        txns = csv_loader.get_transactions()
        cust_txns = txns[txns["customer_id"].astype(str) == customer_id] if not txns.empty else pd.DataFrame()

        if not txns.empty and "transaction_date" in txns.columns:
            try:
                ref_date = pd.to_datetime(txns["transaction_date"]).max()
            except Exception:
                ref_date = None
        else:
            ref_date = None

        spend_feats = self._compute_spend_features(cust_txns, reference_date=ref_date)
        features.update(spend_feats)

        channel_feats = self._compute_channel_features(cust_txns)
        features.update(channel_feats)

        cat_feats = self._compute_category_features(cust_txns)
        features.update(cat_feats)

        income = features["monthly_income"]
        spend = features["total_spend_30d"]
        features["income_spend_ratio_pct"] = round(spend / income * 100, 2) if income > 0 else 0.0

        if features["monthly_savings"] == 0:
            avg_monthly_spend_180d = features["total_spend_180d"] / 6 if features["total_spend_180d"] > 0 else 0
            avg_monthly_spend_90d = features["total_spend_90d"] / 3 if features["total_spend_90d"] > 0 else 0
            avg_monthly_spend = max(avg_monthly_spend_180d, avg_monthly_spend_90d)
            if avg_monthly_spend == 0:
                avg_monthly_spend = features["total_debits_12m"] / 12 if features["total_debits_12m"] > 0 else 0
            features["monthly_savings"] = round(max(0, income - avg_monthly_spend), 2)

        events = csv_loader.get_behavioral_events()
        cust_events = events[events["customer_id"].astype(str) == customer_id] if not events.empty else pd.DataFrame()
        digital_feats = self._compute_digital_features(cust_events)
        features.update(digital_feats)

        products = csv_loader.get_product_holdings()
        cust_products = products[products["customer_id"].astype(str) == customer_id] if not products.empty else pd.DataFrame()
        product_feats = self._compute_product_features(cust_products, monthly_income=income)
        features.update(product_feats)
        features["engagement_tier"] = "active_7d" if digital_feats["digital_engagement_score"] > 50 else "active_30d"

        offers = csv_loader.get_offer_log()
        cust_offers = offers[offers["customer_id"].astype(str) == customer_id] if not offers.empty else pd.DataFrame()
        campaign_feats = self._compute_campaign_features(cust_offers)
        features.update(campaign_feats)

        cross_sell = self._compute_cross_sell_flags(features)
        features.update(cross_sell)

        features["max_dpd"] = 0
        features["has_npa"] = 0
        features["has_fraud_flag"] = 0
        features["total_outstanding"] = 0.0
        features["total_monthly_emi"] = 0.0
        features["emi_to_income_ratio_pct"] = 0.0
        features["delinquent_accounts"] = 0

        self._features_cache[customer_id] = features
        return features

    def build_features_dataframe(self) -> pd.DataFrame:
        csv_loader.load_all()
        csv_loader.normalize_customer_ids()
        customers_df = csv_loader.get_customers()
        all_features = []
        for cid in customers_df["customer_id"].unique():
            feats = self.build_features_for_customer(cid)
            all_features.append(feats)
        return pd.DataFrame(all_features)

    def get_all_feature_columns(self) -> List[str]:
        return list(FEATURE_COLUMNS)

    @staticmethod
    def validate_feature_distributions(df: pd.DataFrame) -> Dict[str, Any]:
        issues = []
        stats = {}

        checks = [
            ("annual_income", "annual_income", lambda s: s.nunique() / max(len(s), 1)),
            ("monthly_income", "monthly_income", lambda s: s.nunique() / max(len(s), 1)),
            ("total_spend_30d", "total_spend_30d", lambda s: s.nunique() / max(len(s), 1)),
            ("total_spend_90d", "total_spend_90d", lambda s: s.nunique() / max(len(s), 1)),
            ("total_spend_180d", "total_spend_180d", lambda s: s.nunique() / max(len(s), 1)),
        ]

        for label, col, fn in checks:
            if col in df.columns:
                ratio = fn(df[col])
                stats[col] = {
                    "unique_ratio": round(ratio, 4),
                    "unique_values": int(df[col].nunique()),
                    "mean": round(float(df[col].mean()), 2),
                    "std": round(float(df[col].std()), 2),
                }
                if ratio < 0.01 and df[col].nunique() < 10:
                    issues.append(
                        f"OVERWRITE DETECTED: {col} has only {df[col].nunique()} unique values "
                        f"out of {len(df)} rows (ratio={ratio:.4f}). Values are likely deterministic."
                    )

        # Check spend bucketing collapse
        if all(c in df.columns for c in ["total_spend_30d", "total_spend_90d", "total_spend_180d"]):
            eq_mask = (df["total_spend_30d"] == df["total_spend_90d"]) & (df["total_spend_90d"] == df["total_spend_180d"])
            collapsed = eq_mask.sum()
            if collapsed > len(df) * 0.5:
                issues.append(
                    f"SPEND COLLAPSE: {collapsed}/{len(df)} rows have identical 30d=90d=180d spend. "
                    "Time bucketing is not working correctly."
                )

        # Check occupation diversity
        if "employment_type" in df.columns:
            occ_counts = df["employment_type"].value_counts()
            stats["employment_type"] = {
                "unique_values": len(occ_counts),
                "distribution": occ_counts.to_dict(),
            }
            if len(occ_counts) <= 2:
                issues.append(
                    f"OCCUPATION COLLAPSE: Only {len(occ_counts)} unique employment types found. "
                    "Enriched occupation data is likely being overwritten."
                )

        result = {
            "row_count": len(df),
            "column_count": len(df.columns),
            "stats": stats,
            "issues": issues,
            "pass": len(issues) == 0,
        }

        if issues:
            logger.warning("Feature validation found %d issue(s):", len(issues))
            for issue in issues:
                logger.warning("  - %s", issue)
        else:
            logger.info("Feature validation passed: all distributions look healthy")

        return result

    def build_features_dataframe(self) -> pd.DataFrame:
        csv_loader.load_all()
        csv_loader.normalize_customer_ids()
        customers_df = csv_loader.get_customers()
        all_features = []
        for cid in customers_df["customer_id"].unique():
            feats = self.build_features_for_customer(cid)
            all_features.append(feats)
        df = pd.DataFrame(all_features)
        validation = self.validate_feature_distributions(df)
        if not validation["pass"]:
            logger.warning("Feature distribution issues detected - see validate_feature_distributions()")
        return df


feature_engineering = FeatureEngineering()
