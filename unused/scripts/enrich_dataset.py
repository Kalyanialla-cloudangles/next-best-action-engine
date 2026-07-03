"""
Dataset Enrichment Pipeline for NBA Banking System
===================================================
Preserves ALL schema columns and ML pipeline compatibility.
Only improves data realism and distribution quality.

Usage:
    python scripts/enrich_dataset.py

Outputs enriched CSV files to:
    dataset/enriched/  (or overwrite originals with --apply)
"""

import argparse
import os
import sys
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

DATASET_DIR = os.path.normpath(os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "dataset",
))

INCOME_BAND_MAP: Dict[str, Tuple[float, float]] = {
    "0-3L": (0, 300000),
    "3-6L": (300000, 600000),
    "6-10L": (600000, 1000000),
    "10-15L": (1000000, 1500000),
    "15-25L": (1500000, 2500000),
    "25L+": (2500000, 10000000),
}


def band_to_midpoint(band: str) -> float:
    low, high = INCOME_BAND_MAP.get(band, (0, 0))
    return (low + high) / 2


def band_to_range(band: str) -> Tuple[float, float]:
    return INCOME_BAND_MAP.get(band, (0, 0))


# ---------------------------------------------------------------------------
# 1. OCCUPATION DIVERSIFICATION
# ---------------------------------------------------------------------------

# Realistic occupation groups mapped to income bands
# (occupation, weight_within_low_income, weight_within_mid_income,
#  weight_within_high_income, weight_within_affluent)
OCCUPATION_SPEC: Dict[str, Tuple[float, float, float, float]] = {
    "Software Engineer":       (0.05, 0.25, 0.30, 0.10),
    "Teacher":                 (0.25, 0.10, 0.02, 0.00),
    "Doctor":                  (0.02, 0.08, 0.20, 0.25),
    "Business Owner":          (0.10, 0.12, 0.15, 0.35),
    "Banker":                  (0.05, 0.15, 0.15, 0.10),
    "Designer":                (0.10, 0.08, 0.03, 0.00),
    "Government Employee":     (0.25, 0.15, 0.05, 0.02),
    "Consultant":              (0.03, 0.07, 0.10, 0.18),
}

OCCUPATION_LIST = list(OCCUPATION_SPEC.keys())


def _income_tier_index(band: str) -> int:
    tier_map = {
        "0-3L": 0, "3-6L": 0,
        "6-10L": 1, "10-15L": 1,
        "15-25L": 2, "25L+": 3,
    }
    return tier_map.get(band, 1)


def diversify_occupation(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    for band in ["0-3L", "3-6L", "6-10L", "10-15L", "15-25L", "25L+"]:
        mask = result["income_band"] == band
        n = mask.sum()
        if n == 0:
            continue
        tier = _income_tier_index(band)
        weights = np.array([occ[tier] for occ in OCCUPATION_SPEC.values()])
        if weights.sum() == 0:
            weights = np.ones(len(OCCUPATION_LIST)) / len(OCCUPATION_LIST)
        else:
            weights = weights / weights.sum()
        chosen = rng.choice(OCCUPATION_LIST, size=n, p=weights)
        result.loc[mask, "occupation"] = chosen
    return result


# ---------------------------------------------------------------------------
# 2. CITY DIVERSIFICATION
# ---------------------------------------------------------------------------

# Indian cities with realistic weights and tier mapping
CITY_SPEC: Dict[str, Tuple[int, float]] = {
    "Mumbai":     (1, 0.12),
    "Delhi":      (1, 0.10),
    "Bangalore":  (1, 0.11),
    "Hyderabad":  (1, 0.09),
    "Chennai":    (1, 0.08),
    "Kolkata":    (1, 0.06),
    "Pune":       (1, 0.07),
    "Ahmedabad":  (2, 0.06),
    "Jaipur":     (2, 0.04),
    "Lucknow":    (2, 0.04),
    "Surat":      (2, 0.03),
    "Indore":     (2, 0.03),
    "Bhopal":     (2, 0.03),
    "Nagpur":     (2, 0.03),
    "Kochi":      (2, 0.03),
    "Coimbatore": (2, 0.02),
    "Vadodara":   (2, 0.02),
    "Visakhapatnam": (2, 0.02),
    "Guwahati":   (3, 0.02),
    "Raipur":     (3, 0.02),
    "Ranchi":     (3, 0.02),
    "Patna":      (3, 0.02),
    "Bhuvaneshwar": (3, 0.01),
}

CITY_LIST = list(CITY_SPEC.keys())


def diversify_city(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    weights = np.array([CITY_SPEC[c][1] for c in CITY_LIST])
    weights = weights / weights.sum()

    # Correlate city tier with income band
    band_order = ["0-3L", "3-6L", "6-10L", "10-15L", "15-25L", "25L+"]
    for band in band_order:
        mask = result["income_band"] == band
        n = mask.sum()
        if n == 0:
            continue
        tier = _income_tier_index(band)
        if tier <= 1:
            low_tier_weight = np.array([1.5 if CITY_SPEC[c][0] <= 2 else 0.5 for c in CITY_LIST])
        elif tier <= 3:
            low_tier_weight = np.array([1.2 if CITY_SPEC[c][0] <= 2 else 0.8 for c in CITY_LIST])
        else:
            low_tier_weight = np.array([1.8 if CITY_SPEC[c][0] == 1 else 0.3 if CITY_SPEC[c][0] == 3 else 0.8 for c in CITY_LIST])
        adj_weights = weights * low_tier_weight
        adj_weights = adj_weights / adj_weights.sum()
        chosen = rng.choice(CITY_LIST, size=n, p=adj_weights)
        result.loc[mask, "city"] = chosen
        result.loc[mask, "city_tier"] = [CITY_SPEC[c][0] for c in chosen]
    return result


# ---------------------------------------------------------------------------
# 3. FINANCIAL REALISM
# ---------------------------------------------------------------------------

def _income_band_to_numeric(band: str) -> float:
    return band_to_midpoint(band)


def adjust_financials(
    customers_df: pd.DataFrame,
    features_df: pd.DataFrame,
    transactions_df: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    cust = customers_df.copy()
    feats = features_df.copy()
    txns = transactions_df.copy()

    # ---- 3a. Adjust CIBIL score distribution ----
    # Real banking: right-skewed, mean ~720, std ~60, most 650-800
    cust["cibil_score"] = _generate_realistic_cibil(cust)
    feats["cibil_score"] = feats["customer_id"].map(
        cust.set_index("customer_id")["cibil_score"]
    ).fillna(feats["cibil_score"])

    # ---- 3b. Adjust NPS score ----
    # Real banking: left-skewed, most customers 7-9
    cust["nps_score"] = _generate_realistic_nps(cust)

    # ---- 3c. Adjust monetary_90d (90-day spend) ----
    # Realistic: 90-day spend should be ~0.6 to 1.8 months of income
    # Variation increases for lower income, decreases for higher (smoother spending)
    for idx, row in feats.iterrows():
        income = band_to_midpoint(row.get("income_band", "3-6L"))
        if income <= 0:
            income = 450000
        monthly = income / 12
        band_idx = _income_tier_index(row.get("income_band", "3-6L"))
        if band_idx <= 0:
            months_ratio = rng.uniform(0.8, 1.8)
        elif band_idx <= 1:
            months_ratio = rng.uniform(0.7, 1.6)
        elif band_idx <= 2:
            months_ratio = rng.uniform(0.6, 1.4)
        else:
            months_ratio = rng.uniform(0.4, 1.0)
        noise = rng.normal(1.0, 0.12)
        new_monetary = monthly * months_ratio * noise
        new_monetary = max(new_monetary, 8000)
        feats.at[idx, "monetary_90d"] = round(new_monetary, 2)

    # ---- 3d. Adjust frequency_90d correlated with spend ----
    for idx, row in feats.iterrows():
        spend = float(row["monetary_90d"])
        base_txns = max(3, int(spend / 3000))
        noise_txn = max(0, int(rng.normal(0, 5)))
        new_freq = min(80, base_txns + noise_txn)
        feats.at[idx, "frequency_90d"] = new_freq

    # ---- 3e. Adjust transaction amounts ----
    txns = _adjust_transaction_amounts(txns, cust)

    return cust, feats, txns


def _generate_realistic_cibil(df: pd.DataFrame) -> pd.Series:
    n = len(df)
    # Right-skewed: most 650-800, some 300-650, some 800-900
    base = rng.normal(720, 65, n)
    base = np.clip(base, 300, 900)
    # Add positive skew: pull some up
    boost_mask = rng.random(n) < 0.2
    base[boost_mask] = base[boost_mask] + rng.uniform(20, 60, boost_mask.sum())
    return np.clip(np.round(base).astype(int), 300, 900)


def _generate_realistic_nps(df: pd.DataFrame) -> pd.Series:
    n = len(df)
    # Left-skewed: most 7-10
    base = rng.beta(6, 2, n) * 10
    choices = rng.random(n)
    # ~10% are detractors (0-6)
    detractor_mask = choices < 0.10
    base[detractor_mask] = rng.uniform(3, 6, detractor_mask.sum())
    return np.clip(np.round(base).astype(int), 1, 10)


def _adjust_transaction_amounts(
    txns: pd.DataFrame, cust: pd.DataFrame,
) -> pd.DataFrame:
    result = txns.copy()
    income_map = cust.set_index("customer_id")["income_band"].to_dict()

    for idx, row in result.iterrows():
        cid = row["customer_id"]
        band = income_map.get(cid, "3-6L")
        income = band_to_midpoint(band)
        monthly = income / 12
        cat = str(row.get("mcc_category", ""))

        if cat == "Salary Credit":
            # Salary credits should match income
            monthly_income = income / 12
            noise = rng.normal(1.0, 0.02)
            result.at[idx, "amount_inr"] = round(monthly_income * noise, 2)
            continue

        base_amount = float(row["amount_inr"])
        if base_amount <= 0:
            base_amount = rng.uniform(200, 5000)

        # Scale amount by income (using sqrt to dampen extreme values)
        income_factor = max(0.3, min(3.0, monthly / 50000))
        noise = rng.normal(1.0, 0.20)
        new_amount = base_amount * (income_factor ** 0.5) * noise
        new_amount = max(new_amount, 50)
        result.at[idx, "amount_inr"] = round(new_amount, 2)

    return result


# ---------------------------------------------------------------------------
# 4. AGE-GENDER CORRELATION (minor fix)
# ---------------------------------------------------------------------------

def fix_age_gender(df: pd.DataFrame) -> pd.DataFrame:
    """Add realistic age-gender-life-stage patterns."""
    result = df.copy()
    # Make age distribution more realistic: multi-modal
    # (young adults 25-35, mid-career 35-50, senior 50+)
    n = len(result)
    age_groups = rng.choice([0, 1, 2], n, p=[0.35, 0.45, 0.20])
    ages = np.zeros(n)
    ages[age_groups == 0] = rng.normal(29, 4, (age_groups == 0).sum())
    ages[age_groups == 1] = rng.normal(42, 6, (age_groups == 1).sum())
    ages[age_groups == 2] = rng.normal(57, 6, (age_groups == 2).sum())
    result["age"] = np.clip(np.round(ages).astype(int), 18, 75)
    return result


# ---------------------------------------------------------------------------
# 5. CUSTOMER SEGMENTATION (derived, safe)
# ---------------------------------------------------------------------------

SEGMENT_THRESHOLDS = {
    "HNI": (1500000, float("inf")),
    "Mid Income Salaried": (600000, 1500000),
    "Mass Market": (250000, 600000),
    "Low Income": (0, 250000),
}


def add_segments(customers_df: pd.DataFrame) -> pd.DataFrame:
    result = customers_df.copy()
    segments = []
    for _, row in result.iterrows():
        income = band_to_midpoint(row["income_band"])
        if income >= 1500000:
            segments.append("HNI")
        elif income >= 600000:
            segments.append("Mid Income Salaried")
        elif income >= 250000:
            segments.append("Mass Market")
        else:
            segments.append("Low Income")
    result["segment"] = segments
    return result


# ---------------------------------------------------------------------------
# 6. FULL PIPELINE
# ---------------------------------------------------------------------------

def load_datasets(dataset_dir: str = DATASET_DIR) -> Dict[str, pd.DataFrame]:
    return {
        "customers": pd.read_csv(os.path.join(dataset_dir, "customers.csv")),
        "customer_features": pd.read_csv(os.path.join(dataset_dir, "customer_features.csv")),
        "transactions": pd.read_csv(os.path.join(dataset_dir, "transactions.csv")),
        "behavioral_events": pd.read_csv(os.path.join(dataset_dir, "behavioral_events.csv")),
        "product_holdings": pd.read_csv(os.path.join(dataset_dir, "product_holdings.csv")),
        "offer_log": pd.read_csv(os.path.join(dataset_dir, "offer_log.csv")),
        "offer_catalogue": pd.read_csv(os.path.join(dataset_dir, "offer_catalogue.csv")),
    }


def run_enrichment(datasets: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    customers = datasets["customers"]
    features = datasets["customer_features"]
    txns = datasets["transactions"]

    # Preserve original row counts
    orig_counts = {k: len(v) for k, v in datasets.items()}

    customers = fix_age_gender(customers)
    customers = diversify_occupation(customers)
    customers = diversify_city(customers)
    customers, features, txns = adjust_financials(customers, features, txns)
    customers = add_segments(customers)

    # Sync city/occupation changes to customer_features
    sync_cols = {"city", "city_tier", "occupation", "income_band"}
    for col in sync_cols:
        if col in customers.columns:
            features[col] = features["customer_id"].map(
                customers.set_index("customer_id")[col]
            ).fillna(features[col])

    # Sync age to features
    features["age"] = features["customer_id"].map(
        customers.set_index("customer_id")["age"]
    ).fillna(features["age"])

    # Sync tenure
    features["relationship_tenure_months"] = features["customer_id"].map(
        customers.set_index("customer_id")["relationship_tenure_months"]
    ).fillna(features["relationship_tenure_months"])

    # Sync cibil_score and nps_score to features
    for col in ["cibil_score", "nps_score"]:
        if col in customers.columns:
            features[col] = features["customer_id"].map(
                customers.set_index("customer_id")[col]
            ).fillna(features[col])

    # Verify row counts preserved
    for name, df in [
        ("customers", customers),
        ("customer_features", features),
        ("transactions", txns),
    ]:
        assert len(df) == orig_counts[name], (
            f"Row count mismatch for {name}: {len(df)} vs {orig_counts[name]}"
        )

    datasets["customers"] = customers
    datasets["customer_features"] = features
    datasets["transactions"] = txns

    if "behavioral_events" in datasets:
        datasets["behavioral_events"] = _enrich_behavioral_events(
            datasets["behavioral_events"], customers,
        )

    return datasets


def _enrich_behavioral_events(
    events: pd.DataFrame, customers: pd.DataFrame,
) -> pd.DataFrame:
    result = events.copy()
    income_map = customers.set_index("customer_id")["income_band"].to_dict()

    # Higher income customers have more digital events
    for idx, row in result.iterrows():
        cid = row["customer_id"]
        band = income_map.get(cid, "3-6L")
        income = band_to_midpoint(band)
        monthly = income / 12
        if pd.notna(row.get("session_duration_sec")) and str(row["session_duration_sec"]).strip():
            try:
                base_dur = float(row["session_duration_sec"])
                factor = max(0.5, min(2.0, monthly / 50000))
                noise = rng.normal(1.0, 0.2)
                new_dur = base_dur * factor * noise
                result.at[idx, "session_duration_sec"] = round(max(new_dur, 30), 1)
            except (ValueError, TypeError):
                pass
    return result


def print_summary(datasets: Dict[str, pd.DataFrame], enriched: Dict[str, pd.DataFrame]):
    print("=" * 70)
    print("DATASET ENRICHMENT SUMMARY")
    print("=" * 70)

    for name in ["customers", "customer_features", "transactions"]:
        before = datasets[name]
        after = enriched[name]
        print(f"\n--- {name} ---")
        print(f"  Rows: {len(before)} -> {len(after)} (unchanged)")
        numeric_cols = before.select_dtypes(include=[np.number]).columns
        for col in numeric_cols[:5]:
            if col in before.columns and col in after.columns:
                b_mean = before[col].mean()
                a_mean = after[col].mean()
                b_std = before[col].std()
                a_std = after[col].std()
                print(f"  {col}: mean {b_mean:.1f} -> {a_mean:.1f}, std {b_std:.1f} -> {a_std:.1f}")

    # Occupation before/after
    print("\n--- Occupation Distribution ---")
    print("Before:")
    print(datasets["customers"]["occupation"].value_counts().to_string())
    print("\nAfter:")
    print(enriched["customers"]["occupation"].value_counts().to_string())

    # City before/after
    print("\n--- City Distribution (top 10) ---")
    print("Before:")
    print(datasets["customers"]["city"].value_counts().head(10).to_string())
    print("\nAfter:")
    print(enriched["customers"]["city"].value_counts().head(10).to_string())

    # Segment distribution
    if "segment" in enriched["customers"].columns:
        print(f"\n--- Segment Distribution ---")
        print(enriched["customers"]["segment"].value_counts().to_string())

    # Financial metrics
    print("\n--- Financial Metrics ---")
    for name, col in [("customers", "cibil_score"), ("customers", "nps_score"),
                       ("customer_features", "monetary_90d")]:
        if name in enriched and col in enriched[name].columns:
            s = enriched[name][col]
            print(f"  {name}.{col}: mean={s.mean():.1f}, std={s.std():.1f}, "
                  f"min={s.min():.1f}, max={s.max():.1f}")


def save_datasets(datasets: Dict[str, pd.DataFrame], output_dir: str):
    os.makedirs(output_dir, exist_ok=True)
    for name, df in datasets.items():
        filename = f"{name}.csv" if name != "customer_features" else "customer_features.csv"
        path = os.path.join(output_dir, filename) if name != "customer_features" else os.path.join(output_dir, "customer_features.csv")
        df.to_csv(path, index=False)
        print(f"  Wrote {path} ({len(df)} rows)")
    print(f"\nAll datasets saved to: {output_dir}")


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Enrich NBA banking dataset with realistic distributions"
    )
    parser.add_argument(
        "--apply", action="store_true",
        help="Overwrite original dataset files (default: only show summary)",
    )
    parser.add_argument(
        "--output-dir", type=str, default=None,
        help="Custom output directory (default: dataset/enriched/)",
    )
    args = parser.parse_args()

    print("Loading datasets...")
    datasets = load_datasets()

    print("Running enrichment pipeline...")
    enriched = run_enrichment({k: v.copy() for k, v in datasets.items()})

    print_summary(datasets, enriched)

    if args.apply:
        output_dir = args.output_dir or DATASET_DIR
        print(f"\nApplying changes to: {output_dir}")
        save_datasets(enriched, output_dir)
        print("Dataset enrichment complete!")
    else:
        output_dir = args.output_dir or os.path.join(DATASET_DIR, "enriched")
        print(f"\nDry run. Use --apply to write to: {output_dir}")
        print("Or specify --output-dir <path> to write to a custom location.")
        save_datasets(enriched, output_dir)
        print("(Dry run - originals NOT modified)")


if __name__ == "__main__":
    main()
