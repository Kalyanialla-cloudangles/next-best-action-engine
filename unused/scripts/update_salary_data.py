"""Update dataset CSVs with realistic salary, spend, and savings data.

For each customer:
1. Computes actual monthly salary from SALARY transactions
2. Derives the income_band from that salary
3. Updates income_band in customers.csv and customer_features.csv
4. Regenerates monthly_income and spend fields to ensure income > spend
5. Updates both dataset/ and dataset/enriched/ versions
"""

import pandas as pd
import numpy as np
import re
from pathlib import Path

DATASET_DIR = Path("dataset")
ENRICHED_DIR = DATASET_DIR / "enriched"

INCOME_BANDS = [
    ("0-3L", 0, 300000),
    ("3-6L", 300000, 600000),
    ("6-10L", 600000, 1000000),
    ("10-15L", 1000000, 1500000),
    ("15-25L", 1500000, 2500000),
    ("25L+", 2500000, 10000000),
]


def income_band_for_salary(monthly_salary: float) -> str:
    annual = monthly_salary * 12
    for band, lo, hi in INCOME_BANDS:
        mid = (lo + hi) / 2
        if annual <= hi * 0.85:
            return band
    return "25L+"


def derive_salary_income_band(monthly_salary: float) -> str:
    annual = monthly_salary * 12
    for band, lo, hi in INCOME_BANDS:
        if lo <= annual < hi:
            return band
    # for > 25L or below 0-3L
    if annual >= 2500000:
        return "25L+"
    return "0-3L"


def main():
    print("=" * 60)
    print("Updating dataset salary/spend/savings data")
    print("=" * 60)

    # --- Load data ---
    customers = pd.read_csv(DATASET_DIR / "customers.csv")
    transactions = pd.read_csv(DATASET_DIR / "transactions.csv")
    cust_features = pd.read_csv(DATASET_DIR / "customer_features.csv")
    product_holdings = pd.read_csv(DATASET_DIR / "product_holdings.csv")

    # --- Also load enriched versions ---
    enriched_customers = pd.read_csv(ENRICHED_DIR / "customers.csv") if (ENRICHED_DIR / "customers.csv").exists() else None
    enriched_cust_features = pd.read_csv(ENRICHED_DIR / "customer_features.csv") if (ENRICHED_DIR / "customer_features.csv").exists() else None
    enriched_transactions = pd.read_csv(ENRICHED_DIR / "transactions.csv") if (ENRICHED_DIR / "transactions.csv").exists() else None
    enriched_product_holdings = pd.read_csv(ENRICHED_DIR / "product_holdings.csv") if (ENRICHED_DIR / "product_holdings.csv").exists() else None

    # --- For each customer, compute actual salary from transactions ---
    salary_txns = transactions[transactions["mcc_category"] == "Salary Credit"].copy()
    salary_txns["transaction_date"] = pd.to_datetime(salary_txns["transaction_date"])
    avg_salary = salary_txns.groupby("customer_id")["amount_inr"].mean()
    print(f"\nFound {len(avg_salary)} customers with salary transactions")

    # --- Update customers.csv income_band based on actual salary ---
    income_band_updates = 0
    for cid, avg_sal in avg_salary.items():
        new_band = derive_salary_income_band(avg_sal)
        mask = customers["customer_id"] == cid
        if mask.any():
            old_band = customers.loc[mask, "income_band"].iloc[0]
            if old_band != new_band:
                customers.loc[mask, "income_band"] = new_band
                income_band_updates += 1
                print(f"  {cid}: salary=₹{avg_sal:,.0f}/mo, income_band: {old_band} -> {new_band}")

    print(f"\nUpdated {income_band_updates} customers' income_bands")

    # Update the segment for customers based on new band
    def segment_for_band(band):
        if band in ("25L+", "15-25L"):
            return "HNI"
        elif band in ("10-15L", "6-10L"):
            return "Mid Income Salaried"
        else:
            return "Mass Market"

    customers["segment"] = customers["income_band"].apply(segment_for_band)

    # --- Update customer_features.csv income_band and monetary/spend fields ---
    print("\nUpdating customer_features.csv ...")
    feat_updates = 0
    for cid, avg_sal in avg_salary.items():
        new_band = derive_salary_income_band(avg_sal)
        monthly_income = round(avg_sal, 2)

        mask = cust_features["customer_id"] == cid
        if mask.any():
            idx = cust_features.index[mask][0]
            old_band = cust_features.at[idx, "income_band"]
            if old_band != new_band:
                cust_features.at[idx, "income_band"] = new_band
                feat_updates += 1

            # Update monetary_90d (total spend in 90d) to be ~50-70% of income
            current_spend = cust_features.at[idx, "monetary_90d"]
            target_monthly_spend = monthly_income * np.random.uniform(0.40, 0.65)
            target_90d_spend = round(target_monthly_spend * 3, 2)

            if target_90d_spend > current_spend or current_spend > monthly_income * 3 * 0.9:
                cust_features.at[idx, "monetary_90d"] = target_90d_spend
                # Also set monetary scores proportionally
                old_score = cust_features.at[idx, "monetary_score"]
                if old_score > 1:
                    cust_features.at[idx, "monetary_score"] = min(5, max(1, int(target_monthly_spend / 30000) + 1))

    print(f"  Updated {feat_updates} customers' income_bands in features")

    # --- Update transaction amounts for SALARY entries to match income_band ---
    print("\nUpdating transaction salary amounts ...")
    txn_updates = 0
    for cid, avg_sal in avg_salary.items():
        band = derive_salary_income_band(avg_sal)
        _, lo, hi = next((b for b in INCOME_BANDS if b[0] == band), ("0-3L", 0, 300000))
        annual_mid = (lo + hi) / 2
        monthly_target = round(annual_mid / 12, 2)

        mask = (transactions["customer_id"] == cid) & (transactions["mcc_category"] == "Salary Credit")
        count = mask.sum()
        if count > 0:
            for idx in transactions.index[mask]:
                old_amt = transactions.at[idx, "amount_inr"]
                variation = np.random.uniform(0.95, 1.05)
                new_amt = round(monthly_target * variation, 2)
                transactions.at[idx, "amount_inr"] = new_amt
                txn_updates += 1

    print(f"  Updated {txn_updates} salary transaction amounts")

    # --- Scale debit transaction amounts to ensure income > spend ---
    print("\nAdjusting debit transaction amounts ...")
    debit_mask = (transactions["transaction_type"] == "DEBIT")
    debit_txns = transactions[debit_mask].copy()

    for cid in customers["customer_id"]:
        cid_mask = debit_txns["customer_id"] == cid
        if not cid_mask.any():
            continue

        monthly_income_val = None
        if cid in avg_salary.index:
            monthly_income_val = avg_salary[cid]

        if monthly_income_val is None:
            band = customers.loc[customers["customer_id"] == cid, "income_band"].iloc[0]
            _, lo, hi = next((b for b in INCOME_BANDS if b[0] == band), ("0-3L", 0, 300000))
            annual_mid = (lo + hi) / 2
            monthly_income_val = annual_mid / 12

        # Total debit over 90 days should be ~40-65% of income * 3
        total_debits_90d = round(monthly_income_val * 3 * np.random.uniform(0.40, 0.65), 2)

        # Scale individual debit amounts proportionally
        current_total = transactions.loc[(transactions["customer_id"] == cid) & debit_mask, "amount_inr"].sum()
        if current_total > 0:
            scale = total_debits_90d / current_total
            txn_indices = transactions.index[(transactions["customer_id"] == cid) & debit_mask]
            for idx in txn_indices:
                old_amt = transactions.at[idx, "amount_inr"]
                new_amt = round(old_amt * scale, 2)
                transactions.at[idx, "amount_inr"] = new_amt

    print("  Debit amounts adjusted")

    # --- Save updated CSVs ---
    print("\nSaving updated CSV files...")
    customers.to_csv(DATASET_DIR / "customers.csv", index=False)
    transactions.to_csv(DATASET_DIR / "transactions.csv", index=False)
    cust_features.to_csv(DATASET_DIR / "customer_features.csv", index=False)
    product_holdings.to_csv(DATASET_DIR / "product_holdings.csv", index=False)

    if enriched_customers is not None:
        enriched_customers["income_band"] = customers["income_band"].values
        enriched_customers["segment"] = customers["segment"].values
        enriched_customers.to_csv(ENRICHED_DIR / "customers.csv", index=False)
        print("  Updated enriched/customers.csv")

    if enriched_cust_features is not None:
        enriched_cust_features["income_band"] = cust_features["income_band"].values
        enriched_cust_features.to_csv(ENRICHED_DIR / "customer_features.csv", index=False)
        print("  Updated enriched/customer_features.csv (income_band only)")

    if enriched_transactions is not None:
        enriched_transactions["amount_inr"] = transactions["amount_inr"].values
        enriched_transactions.to_csv(ENRICHED_DIR / "transactions.csv", index=False)
        print("  Updated enriched/transactions.csv (amount_inr only)")

    # --- Summary ---
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"  Customers updated: {len(customers)}")
    print(f"  Income band changes: {income_band_updates}")
    print(f"  Feature file updates: {feat_updates}")
    print(f"  Transaction updates: {txn_updates}")

    # Verify a few samples
    print("\nSample verification:")
    for cid in avg_salary.index[:5]:
        sal = avg_salary[cid]
        band = derive_salary_income_band(sal)
        print(f"  {cid}: salary=₹{sal:,.0f}/mo, band={band}")


if __name__ == "__main__":
    main()
