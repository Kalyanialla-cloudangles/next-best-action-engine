import logging
from typing import Optional

import pandas as pd

from nba_system.services.csv_loader import csv_loader

logger = logging.getLogger(__name__)

SEGMENT_MAP = {
    "Premium": ("15-25L", "25L+"),
    "Affluent": ("10-15L",),
    "Mass Affluent": ("6-10L",),
    "Mass": ("3-6L",),
}

VALUE_MAP = {
    "Premium": ("15-25L", "25L+"),
    "High": ("10-15L",),
    "Medium": ("6-10L",),
    "Standard": ("3-6L",),
}

ALL_SEGMENTS = list(SEGMENT_MAP.keys())
ALL_RISKS = ["Low", "Medium", "High"]


class CustomerService:
    def __init__(self):
        self._loader = csv_loader

    def _compute_segment(self, row: pd.Series) -> str:
        income = str(row.get("income_band", "")).strip()
        if income in ("15-25L", "25L+"):
            return "Premium"
        if income == "10-15L":
            return "Affluent"
        if income == "6-10L":
            return "Mass Affluent"
        return "Mass"

    def _compute_risk(self, row: pd.Series) -> str:
        cs = row.get("cibil_score")
        if pd.notna(cs) and cs >= 700:
            return "Low"
        if pd.notna(cs) and cs >= 550:
            return "Medium"
        return "High"

    def _compute_value(self, income_band: str) -> str:
        income = income_band.strip()
        if income in ("15-25L", "25L+"):
            return "Premium"
        if income == "10-15L":
            return "High"
        if income == "6-10L":
            return "Medium"
        return "Standard"

    def list_customers(
        self,
        search: Optional[str] = None,
        customer_id: Optional[str] = None,
        segment: Optional[str] = None,
        risk: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict:
        df = self._loader.get_customers()
        if df is None or df.empty:
            return {"customers": [], "total": 0}

        df = df.copy()
        df.columns = [c.lower() for c in df.columns]

        try:
            products = self._loader.get_product_holdings()
            if products is not None and "customer_id" in products.columns:
                product_counts = products.groupby("customer_id").size()
                df["product_count"] = df["customer_id"].map(product_counts).fillna(0).astype(int)
            else:
                df["product_count"] = 0
        except Exception:
            df["product_count"] = 0

        df["_segment"] = df.apply(self._compute_segment, axis=1)
        df["_risk"] = df.apply(self._compute_risk, axis=1)

        if search:
            mask = (
                df["name"].str.contains(search, case=False, na=False)
                | df["customer_id"].astype(str).str.contains(search, na=False)
            )
            df = df[mask]

        if customer_id:
            df = df[df["customer_id"].astype(str).str.contains(customer_id, case=False, na=False)]

        if segment:
            df = df[df["_segment"].str.lower() == segment.strip().lower()]

        if risk:
            df = df[df["_risk"].str.lower() == risk.strip().lower()]

        total = len(df)
        page = df.iloc[offset:offset + limit]

        customers = []
        for _, row in page.iterrows():
            income_band = str(row.get("income_band", "")).strip()
            customers.append({
                "customer_id": str(row["customer_id"]),
                "name": str(row.get("name", "")),
                "segment": str(row["_segment"]),
                "relationship_value": self._compute_value(income_band),
                "risk": str(row["_risk"]),
                "product_count": int(row.get("product_count", 0)),
            })

        return {"customers": customers, "total": total}


customer_service = CustomerService()
