import logging

from fastapi import APIRouter, HTTPException, Path

from nba_system.services.csv_loader import csv_loader
from nba_system.api.routes import router

logger = logging.getLogger(__name__)


@router.get("/customers/income-bands", tags=["Income Band"])
async def list_income_bands():
    csv_loader.load_all()
    customers_df = csv_loader.get_customers()
    if customers_df is None or customers_df.empty:
        return {"customers": []}

    results = []
    for _, row in customers_df.iterrows():
        results.append({
            "customer_id": str(row.get("customer_id", "")),
            "name": str(row.get("name", "")),
            "income_band": str(row.get("income_band", "")).strip(),
            "segment": str(row.get("segment", "")).strip(),
        })

    return {"customers": results}


@router.get("/customers/{customer_id}/income-band", tags=["Income Band"])
async def get_customer_income_band(
    customer_id: str = Path(..., description="Customer ID"),
):
    csv_loader.load_all()
    csv_loader.normalize_customer_ids()
    customer_id = csv_loader._parse_customer_id(customer_id)

    customers_df = csv_loader.get_customers()
    if customers_df is None or customers_df.empty:
        raise HTTPException(status_code=404, detail="No customer data available")

    match = customers_df[customers_df["customer_id"].astype(str) == customer_id]
    if match.empty:
        raise HTTPException(status_code=404, detail=f"Customer {customer_id} not found")

    row = match.iloc[0]
    return {
        "customer_id": str(row.get("customer_id", "")),
        "name": str(row.get("name", "")),
        "income_band": str(row.get("income_band", "")).strip(),
        "segment": str(row.get("segment", "")).strip(),
    }
