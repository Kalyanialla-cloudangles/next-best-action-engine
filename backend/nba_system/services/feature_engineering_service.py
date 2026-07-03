import logging

import pandas as pd

from nba_system.services.csv_loader import csv_loader
from nba_system.utils.exceptions import CustomerNotFoundError

logger = logging.getLogger(__name__)

INCOME_MAP = {
    "0-3L": 150000, "3-6L": 450000, "6-10L": 800000, "10-15L": 1250000,
    "15-25L": 2000000, "25L+": 5000000, "30-50L": 4000000,
    "50L-1Cr": 7500000, "1Cr+": 15000000,
}

EVENT_WEIGHTS = {
    "app_open": 30,
    "page_view": 50,
    "offer_click": 100,
    "offer_impression": 20,
    "session_end": 10,
}

DIGITAL_CHANNELS = {"app", "netbanking"}


class FeatureEngineeringService:
    def __init__(self):
        self._loader = csv_loader

    def _compute_segment(self, income_band: str) -> str:
        income = income_band.strip()
        if income in ("15-25L", "25L+"):
            return "Premium"
        if income == "10-15L":
            return "Affluent"
        if income == "6-10L":
            return "Mass Affluent"
        return "Mass"

    def _parse_income(self, income_band: str) -> float:
        return float(INCOME_MAP.get(income_band.strip(), 0))

    def get_features(self, customer_id: str) -> dict:
        self._loader.load_all()
        self._loader.normalize_customer_ids()
        customer_id = self._loader._parse_customer_id(customer_id)
        customers_df = self._loader.get_customers()
        match = customers_df[customers_df["customer_id"].astype(str) == customer_id]
        if match.empty:
            raise CustomerNotFoundError(f"Customer {customer_id} not found")

        row = match.iloc[0]

        age = int(row["age"]) if pd.notna(row.get("age")) else 0
        tenure = int(row["relationship_tenure_months"]) if pd.notna(row.get("relationship_tenure_months")) else 0
        income_band = str(row.get("income_band", "")).strip()
        income = self._parse_income(income_band)
        segment = self._compute_segment(income_band)

        monthly_income_val = 0.0
        monthly_spend_val = 0.0
        monthly_savings_val = 0.0
        savings_rate_val = 0.0
        enriched_df = self._loader.get_customers_enriched()
        enriched_row = enriched_df[enriched_df["customer_id"].astype(str) == customer_id] if not enriched_df.empty else pd.DataFrame()
        if not enriched_row.empty:
            er = enriched_row.iloc[0]
            monthly_income_val = float(er.get("avg_monthly_income", 0) or 0)
            monthly_spend_val = float(er.get("avg_monthly_spend", 0) or 0)
            monthly_savings_val = float(er.get("avg_monthly_savings", 0) or 0)
            savings_rate_val = float(er.get("savings_rate", 0) or 0)

        txns = self._loader.get_transactions()
        cust_txns = txns[txns["customer_id"].astype(str) == customer_id]
        if cust_txns.empty:
            total_spend = 0.0
            avg_spend = 0.0
            txn_count = 0
        else:
            debits = cust_txns[cust_txns["transaction_type"].str.upper() == "DEBIT"]
            total_spend = float(debits["amount_inr"].sum()) if not debits.empty else 0.0
            avg_spend = float(debits["amount_inr"].mean()) if not debits.empty else 0.0
            txn_count = len(cust_txns)

        products = self._loader.get_product_holdings()
        cust_products = products[products["customer_id"].astype(str) == customer_id]
        if cust_products.empty:
            product_count = 0
        else:
            active = cust_products[cust_products["status"].str.upper() == "ACTIVE"]
            product_count = len(active)

        events = self._loader.get_behavioral_events()
        cust_events = events[events["customer_id"].astype(str) == customer_id]
        if cust_events.empty:
            engagement_score = 0.0
            digital_score = 0.0
            recent_activity_score = 0
        else:
            total_events = len(cust_events)
            weighted = sum(
                EVENT_WEIGHTS.get(str(et).lower(), 10)
                for et in cust_events["event_type"]
            )
            engagement_score = round(float(weighted) / total_events, 1)

            digital_count = int((cust_events["channel"].str.lower().isin(DIGITAL_CHANNELS)).sum())
            digital_score = round(float(digital_count) / total_events, 2)

            max_date = pd.to_datetime(events["event_date"]).max()
            cutoff = max_date - pd.Timedelta(days=30)
            event_dates = pd.to_datetime(cust_events["event_date"])
            recent_activity_score = int((event_dates >= cutoff).sum())

        gender = str(row.get("gender", "")) if pd.notna(row.get("gender")) else ""
        city = str(row.get("city", "")) if pd.notna(row.get("city")) else ""
        occupation = str(row.get("occupation", "")) if pd.notna(row.get("occupation")) else ""
        income_band = str(row.get("income_band", "")) if pd.notna(row.get("income_band")) else ""

        return {
            "customer_id": customer_id,
            "customer_features": {
                "age": age,
                "tenure": tenure,
                "income": income,
                "segment": segment,
                "gender": gender,
                "city": city,
                "occupation": occupation,
                "income_band": income_band,
            },
            "spend_features": {
                "total_spend": round(total_spend, 2),
                "avg_spend": round(avg_spend, 2),
                "txn_count": txn_count,
            },
            "product_features": {
                "product_count": product_count,
            },
            "behavior_features": {
                "engagement_score": engagement_score,
                "digital_score": digital_score,
                "recent_activity_score": recent_activity_score,
            },
            "enriched_features": {
                "avg_monthly_income": round(monthly_income_val, 2),
                "avg_monthly_spend": round(monthly_spend_val, 2),
                "avg_monthly_savings": round(monthly_savings_val, 2),
                "savings_rate": round(savings_rate_val, 4),
            },
        }


feature_engineering_service = FeatureEngineeringService()
