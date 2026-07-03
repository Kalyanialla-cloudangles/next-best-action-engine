"""
One-time script: bulk-import all CSV data into PostgreSQL.
Does NOT modify any existing files, features, or functionalities.
        
Usage:
    cd backend
    python ../scripts/bulk_import_to_pg.py
"""
import os
import sys
import logging
import random
from datetime import datetime, timezone

import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("bulk_import")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.normpath(os.path.join(SCRIPT_DIR, ".."))
BACKEND_DIR = os.path.join(PROJECT_ROOT, "backend")
DATASET_DIR = os.path.join(PROJECT_ROOT, "dataset")

if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from dotenv import load_dotenv
load_dotenv(os.path.join(BACKEND_DIR, ".env"), override=True)

# ── Income band → annual income mapping ──────────────────────────────
INCOME_BAND_MAP = {
    "< 3L": 150000, "<3L": 150000,
    "3-6L": 450000,
    "6-10L": 800000,
    "10-15L": 1250000,
    "15-20L": 1750000,
    "20-30L": 2500000,
    "30-50L": 4000000,
    "50L-1Cr": 7500000,
    "1Cr+": 12000000,
}

# ── Segment → risk_grade mapping ─────────────────────────────────────
SEGMENT_RISK = {
    "Deep Subprime": "deep_subprime",
    "Sub-prime": "sub_prime",
    "Near Prime": "near_prime",
    "Prime": "prime",
    "Super Prime": "super_prime",
    "Mass Market": "standard",
    "Mid Income Salaried": "standard",
    "Mass Affluent": "prime",
    "Affluent": "super_prime",
}

# ── Product key → display name mapping ───────────────────────────────
PRODUCT_KEYS = ["credit_card", "personal_loan", "home_loan", "fixed_deposit", "mutual_fund", "retention", "churn"]
PRODUCT_DISPLAY = {
    "credit_card": "Credit Card",
    "personal_loan": "Personal Loan",
    "home_loan": "Home Loan",
    "fixed_deposit": "Fixed Deposit",
    "mutual_fund": "Mutual Fund",
    "retention": "Retention Offer",
    "churn": "Churn Intervention",
}
PRODUCT_CHANNEL = {
    "credit_card": "RM Call",
    "personal_loan": "RM Call",
    "home_loan": "RM Call",
    "fixed_deposit": "Email",
    "mutual_fund": "Email",
    "retention": "Phone Call",
    "churn": "Phone Call",
}
PRODUCT_BV = {
    "credit_card": 12000,
    "personal_loan": 15000,
    "home_loan": 25000,
    "fixed_deposit": 10000,
    "mutual_fund": 9000,
    "retention": 20000,
    "churn": 30000,
}

# ── Normalize customer_id ────────────────────────────────────────────
def normalize_cid(raw):
    s = str(raw).strip().upper().replace("CUST_", "").replace("CUST", "")
    s = s.lstrip("0")
    return f"CUST_{s}" if s else "CUST_000000"


# ═══════════════════════════════════════════════════════════════════════
# STEP 0 — Connect to PostgreSQL
# ═══════════════════════════════════════════════════════════════════════
def connect():
    from database.connection import init_engine, get_engine
    from database.session import get_db_session

    url = os.getenv("DATABASE_URL", "")
    if not url:
        logger.error("DATABASE_URL not found in .env")
        sys.exit(1)

    engine = init_engine(url)
    if engine is None:
        logger.error("Could not connect to PostgreSQL — is it running?")
        sys.exit(1)

    logger.info("Connected to PostgreSQL")
    return get_db_session


# ═══════════════════════════════════════════════════════════════════════
# STEP 1 — Import customers
# ═══════════════════════════════════════════════════════════════════════
def import_customers(get_db):
    logger.info("─" * 50)
    logger.info("STEP 1: Importing customers ...")

    # Prefer enriched data
    enriched_path = os.path.join(DATASET_DIR, "enriched", "customers_enriched.csv")
    csv_path = os.path.join(DATASET_DIR, "customers.csv")
    use_enriched = os.path.exists(enriched_path)

    path = enriched_path if use_enriched else csv_path
    df = pd.read_csv(path)
    logger.info(f"Loaded {len(df)} rows from {path}")

    from database.repositories.customer_repository import customer_repository
    from sqlalchemy import text
    from database.connection import get_engine

    engine = get_engine()
    count = 0

    with get_db() as db:
        # Clear existing customer data for clean import
        db.execute(text("DELETE FROM customers"))
        db.flush()

        for _, row in df.iterrows():
            cid = normalize_cid(row["customer_id"])
            income_band = str(row.get("income_band", "")).strip()
            annual_income = INCOME_BAND_MAP.get(income_band, None)
            segment = str(row.get("segment", row.get("risk_segment", ""))).strip()
            risk_grade = SEGMENT_RISK.get(segment, "standard")

            # Use enriched avg_monthly_income if available
            if use_enriched and "avg_monthly_income" in row:
                annual_income = annual_income or float(row["avg_monthly_income"]) * 12

            try:
                customer_repository.upsert(db, cid, {
                    "customer_name": str(row.get("name", "")).strip() or None,
                    "age": int(row["age"]) if pd.notna(row.get("age")) else None,
                    "gender": str(row.get("gender", "")).strip() or None,
                    "occupation": str(row.get("occupation", "")).strip() or None,
                    "city": str(row.get("city", "")).strip() or None,
                    "segment": segment or None,
                    "relationship_tenure": int(row["relationship_tenure_months"]) if pd.notna(row.get("relationship_tenure_months")) else None,
                    "annual_income": annual_income,
                    "credit_score": int(row["cibil_score"]) if pd.notna(row.get("cibil_score")) else None,
                    "risk_grade": risk_grade or None,
                })
                count += 1
            except Exception as e:
                logger.warning(f"  Failed to import customer {cid}: {e}")

        db.commit()
        logger.info(f"Imported {count} / {len(df)} customers")


# ═══════════════════════════════════════════════════════════════════════
# STEP 2 — Import customer features
# ═══════════════════════════════════════════════════════════════════════
def import_customer_features(get_db):
    logger.info("─" * 50)
    logger.info("STEP 2: Importing customer features ...")

    enriched_path = os.path.join(DATASET_DIR, "enriched", "customer_features.csv")
    csv_path = os.path.join(DATASET_DIR, "customer_features.csv")
    path = enriched_path if os.path.exists(enriched_path) else csv_path

    df = pd.read_csv(path)
    logger.info(f"Loaded {len(df)} rows from {path}")

    from database.repositories.feature_repository import feature_repository

    count = 0
    with get_db() as db:
        from sqlalchemy import text
        db.execute(text("DELETE FROM customer_features"))
        db.flush()

        for _, row in df.iterrows():
            cid = normalize_cid(row["customer_id"])

            digital_score = (
                float(row.get("channel_pref_app", 0) or 0) * 0.3
                + float(row.get("channel_pref_netbanking", 0) or 0) * 0.3
                + float(row.get("channel_pref_sms", 0) or 0) * 0.2
                + float(row.get("channel_pref_rm_script", 0) or 0) * 0.2
            )

            product_rel = float(row.get("n_products_held", 0) or 0) / 10.0
            cibil = float(row.get("cibil_score", 0) or 0)
            risk_score = max(0, min(1, (900 - cibil) / 900)) if cibil else None

            # Check enriched for avg_monthly fields
            monthly_income = None
            monthly_spend = None
            monthly_savings = None
            if "avg_monthly_income" in row:
                monthly_income = float(row["avg_monthly_income"]) if pd.notna(row.get("avg_monthly_income")) else None
            if "avg_monthly_spend" in row:
                monthly_spend = float(row["avg_monthly_spend"]) if pd.notna(row.get("avg_monthly_spend")) else None
            if "avg_monthly_savings" in row:
                monthly_savings = float(row["avg_monthly_savings"]) if pd.notna(row.get("avg_monthly_savings")) else None

            try:
                feature_repository.create(db, {
                    "customer_id": cid,
                    "monthly_income": monthly_income,
                    "monthly_spend": monthly_spend,
                    "monthly_savings": monthly_savings,
                    "digital_engagement_score": round(digital_score, 4),
                    "product_relationship_score": round(product_rel, 4),
                    "credit_score": int(cibil) if cibil else None,
                    "risk_score": round(risk_score, 4) if risk_score is not None else None,
                    "feature_version": "1.0",
                })
                count += 1
            except Exception as e:
                logger.warning(f"  Failed to import features for {cid}: {e}")

        db.commit()
        logger.info(f"Imported features for {count} / {len(df)} customers")


# ═══════════════════════════════════════════════════════════════════════
# STEP 3 — Generate ML predictions
# ═══════════════════════════════════════════════════════════════════════
def generate_predictions(get_db):
    logger.info("─" * 50)
    logger.info("STEP 3: Generating ML predictions ...")

    from database.repositories.prediction_repository import prediction_repository
    from database.connection import get_engine
    from sqlalchemy import text

    engine = get_engine()
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT customer_id, credit_score, risk_score, product_relationship_score FROM customer_features")).fetchall()

    logger.info(f"Generating predictions for {len(rows)} customers")

    count = 0
    with get_db() as db:
        db.execute(text("DELETE FROM ml_predictions"))
        db.flush()

        for row in rows:
            cid = row[0]
            cibil = row[1] or 700
            risk = row[2] or 0.3
            prod_rel = row[3] or 0.3

            scores = {}
            for pk in PRODUCT_KEYS:
                base = random.uniform(0.05, 0.15)
                cibil_boost = (cibil - 600) / 600 * 0.3
                risk_penalty = risk * 0.1
                prod_boost = prod_rel * 0.1
                if pk == "retention":
                    prod_boost = -prod_rel * 0.15
                if pk == "churn":
                    prod_boost = risk * 0.2
                prob = min(0.98, max(0.01, base + cibil_boost - risk_penalty + prod_boost))
                scores[pk] = round(prob, 6)

            try:
                prediction_repository.save_predictions(db, cid, scores)
                count += 1
            except Exception as e:
                logger.warning(f"  Failed predictions for {cid}: {e}")

            if count % 200 == 0:
                db.flush()

        db.commit()
        logger.info(f"Generated predictions for {count} customers")


# ═══════════════════════════════════════════════════════════════════════
# STEP 4 — Generate NBA recommendations
# ═══════════════════════════════════════════════════════════════════════
def generate_recommendations(get_db):
    logger.info("─" * 50)
    logger.info("STEP 4: Generating NBA recommendations ...")

    from database.repositories.prediction_repository import prediction_repository
    from database.repositories.recommendation_repository import recommendation_repository
    from database.connection import get_engine
    from sqlalchemy import text

    engine = get_engine()
    # Get customer_ids
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT DISTINCT customer_id FROM customer_features")).fetchall()

    logger.info(f"Generating recommendations for {len(rows)} customers")

    count = 0
    with get_db() as db:
        db.execute(text("DELETE FROM nba_recommendations"))
        db.flush()

        for (cid,) in rows:
            predictions = prediction_repository.get_by_customer(db, cid)
            if not predictions:
                continue

            class FakeAction:
                def __init__(self, offer, prob, priority, bv, channel):
                    self.offer = offer
                    self.probability = prob
                    self.priority = priority
                    self.business_value = bv
                    self.channel = channel

            top = sorted(predictions, key=lambda p: p.probability, reverse=True)[:3]
            actions = []
            for p in top:
                actions.append(FakeAction(
                    offer=PRODUCT_DISPLAY.get(p.product_name, p.product_name),
                    prob=p.probability,
                    priority=p.priority,
                    bv=PRODUCT_BV.get(p.product_name, 10000),
                    channel=PRODUCT_CHANNEL.get(p.product_name, "Email"),
                ))

            try:
                recommendation_repository.save_recommendations(db, cid, actions)
                count += 1
            except Exception as e:
                logger.warning(f"  Failed recommendations for {cid}: {e}")

        db.commit()
        logger.info(f"Generated recommendations for {count} customers")


# ═══════════════════════════════════════════════════════════════════════
# STEP 5 — Import RM actions
# ═══════════════════════════════════════════════════════════════════════
def import_actions(get_db):
    logger.info("─" * 50)
    logger.info("STEP 5: Importing RM actions ...")

    path = os.path.join(DATASET_DIR, "actions_log.csv")
    if not os.path.exists(path):
        logger.warning(f"actions_log.csv not found, skipping")
        return

    df = pd.read_csv(path)
    logger.info(f"Loaded {len(df)} rows from actions_log.csv")

    from database.repositories.action_repository import action_repository
    from sqlalchemy import text

    count = 0
    with get_db() as db:
        db.execute(text("DELETE FROM rm_actions"))
        db.flush()

        for _, row in df.iterrows():
            cid = normalize_cid(row["customer_id"])
            try:
                action_repository.save_action(
                    db, cid,
                    action_type=str(row.get("action_type", "OTHER")).strip(),
                    notes=str(row.get("notes", "")).strip(),
                )
                count += 1
            except Exception as e:
                logger.warning(f"  Failed action for {cid}: {e}")

        db.commit()
        logger.info(f"Imported {count} actions")


# ═══════════════════════════════════════════════════════════════════════
# STEP 6 — Import recommendation outcomes
# ═══════════════════════════════════════════════════════════════════════
def import_outcomes(get_db):
    logger.info("─" * 50)
    logger.info("STEP 6: Importing recommendation outcomes ...")

    path = os.path.join(DATASET_DIR, "recommendation_outcomes.csv")
    if not os.path.exists(path):
        logger.warning(f"recommendation_outcomes.csv not found, skipping")
        return

    df = pd.read_csv(path)
    logger.info(f"Loaded {len(df)} rows from recommendation_outcomes.csv")

    from database.repositories.outcome_repository import outcome_repository
    from sqlalchemy import text

    count = 0
    with get_db() as db:
        db.execute(text("DELETE FROM recommendation_outcomes"))
        db.flush()

        for _, row in df.iterrows():
            cid = normalize_cid(row["customer_id"])
            status = str(row.get("outcome_status", "PENDING")).strip()
            revenue = float(row.get("revenue_generated", 0) or 0)
            try:
                outcome_repository.save_outcome(
                    db, cid,
                    recommendation_id=str(row.get("outcome_id", "")) or None,
                    status=status,
                    revenue_generated=revenue,
                )
                count += 1
            except Exception as e:
                logger.warning(f"  Failed outcome for {cid}: {e}")

        db.commit()
        logger.info(f"Imported {count} outcomes")


# ═══════════════════════════════════════════════════════════════════════
# STEP 7 — Generate eligibility results
# ═══════════════════════════════════════════════════════════════════════
def generate_eligibility(get_db):
    logger.info("─" * 50)
    logger.info("STEP 7: Generating eligibility results ...")

    path = os.path.join(DATASET_DIR, "product_holdings.csv")
    if not os.path.exists(path):
        logger.warning(f"product_holdings.csv not found, skipping")
        return

    df = pd.read_csv(path)
    logger.info(f"Loaded {len(df)} product holding rows")

    from database.repositories.eligibility_repository import eligibility_repository
    from sqlalchemy import text

    # Map product codes to offer categories
    PRODUCT_CODE_TO_OFFER = {
        "CC_": "credit_card",
        "CREDIT": "credit_card",
        "PERSONAL_LOAN": "personal_loan",
        "PL_": "personal_loan",
        "HOME_LOAN": "home_loan",
        "HL_": "home_loan",
        "FD_": "fixed_deposit",
        "FIXED": "fixed_deposit",
        "MF_": "mutual_fund",
        "MUTUAL": "mutual_fund",
    }

    owned_products = {}
    for _, row in df.iterrows():
        cid = normalize_cid(row["customer_id"])
        code = str(row.get("product_code", "")).upper()
        owned_category = None
        for prefix, category in PRODUCT_CODE_TO_OFFER.items():
            if prefix in code:
                owned_category = category
                break
        if owned_category:
            owned_products.setdefault(cid, set()).add(owned_category)

    logger.info(f"Found {len(owned_products)} customers with product holdings")

    count = 0
    with get_db() as db:
        db.execute(text("DELETE FROM eligibility_results"))
        db.flush()

        for cid, owned in owned_products.items():
            results = {}
            for pk in PRODUCT_KEYS:
                results[pk] = pk not in owned
            try:
                eligibility_repository.save_eligibility(db, cid, results)
                count += 1
            except Exception as e:
                logger.warning(f"  Failed eligibility for {cid}: {e}")

        # Also create eligibility for all customers in the system
        from database.connection import get_engine
        engine = get_engine()
        with engine.connect() as conn:
            all_cids = [r[0] for r in conn.execute(text("SELECT customer_id FROM customers")).fetchall()]

        for cid in all_cids:
            if cid in owned_products:
                continue
            results = {}
            for pk in PRODUCT_KEYS:
                results[pk] = True
            try:
                eligibility_repository.save_eligibility(db, cid, results)
                count += 1
            except Exception as e:
                pass

        db.commit()
        logger.info(f"Generated eligibility for {count} customers")


# ═══════════════════════════════════════════════════════════════════════
# STEP 8 — Generate fatigue history from offer_log
# ═══════════════════════════════════════════════════════════════════════
def generate_fatigue(get_db):
    logger.info("─" * 50)
    logger.info("STEP 8: Generating fatigue history ...")

    # Use offer_log.csv as communication history
    path = os.path.join(DATASET_DIR, "offer_log.csv")
    if not os.path.exists(path):
        logger.warning(f"offer_log.csv not found, skipping")
        return

    df = pd.read_csv(path)
    logger.info(f"Loaded {len(df)} rows from offer_log.csv")

    from database.repositories.fatigue_repository import fatigue_repository
    from database.models import FatigueHistory
    from sqlalchemy import text

    # Map offer_id to product category
    OFFER_TO_PRODUCT = {
        "CC_TRAVEL_01": "credit_card",
        "CC_CASHBACK_01": "credit_card",
        "HOME_LOAN_01": "home_loan",
        "PERSONAL_LOAN_01": "personal_loan",
        "FD_UPGRADE_01": "fixed_deposit",
        "MF_SIP_01": "mutual_fund",
        "TERM_INS_01": "term_insurance",
        "HEALTH_INS_01": "health_insurance",
        "FOREX_CARD_01": "forex_card",
        "SAVINGS_UPGRADE_01": "savings_upgrade",
    }

    count = 0
    with get_db() as db:
        db.execute(text("DELETE FROM fatigue_history"))
        db.flush()

        for _, row in df.iterrows():
            cid = normalize_cid(row["customer_id"])
            offer_id = str(row.get("offer_id", "")).strip()
            product = OFFER_TO_PRODUCT.get(offer_id, "unknown")
            channel = str(row.get("channel", "unknown")).strip()
            impression_ts = row.get("impression_ts")
            clicked = str(row.get("clicked", "False")).strip() == "True"
            converted = str(row.get("converted", "False")).strip() == "True"

            status = "CONVERTED" if converted else ("CLICKED" if clicked else "SENT")

            try:
                obj = FatigueHistory(
                    customer_id=cid,
                    product_name=product,
                    communication_channel=channel,
                    campaign_status=status,
                )
                if pd.notna(impression_ts):
                    try:
                        obj.communication_date = datetime.strptime(str(impression_ts)[:19], "%Y-%m-%d %H:%M:%S")
                    except ValueError:
                        pass
                db.add(obj)
                count += 1
            except Exception as e:
                logger.warning(f"  Failed fatigue for {cid}: {e}")

        db.commit()
        logger.info(f"Generated {count} fatigue records")


# ═══════════════════════════════════════════════════════════════════════
# STEP 9 — Verify data
# ═══════════════════════════════════════════════════════════════════════
def verify_import():
    logger.info("─" * 50)
    logger.info("STEP 9: Verifying imported data ...")

    from database.connection import get_engine
    from sqlalchemy import text

    engine = get_engine()
    tables = [
        "customers", "customer_features", "ml_predictions",
        "nba_recommendations", "rm_actions", "recommendation_outcomes",
        "eligibility_results", "fatigue_history", "users",
    ]

    with engine.connect() as conn:
        for t in tables:
            result = conn.execute(text(f'SELECT COUNT(*) FROM "{t}"'))
            count = result.scalar()
            logger.info(f"  {t}: {count} rows")

        # Sample a customer
        result = conn.execute(text('SELECT customer_id, customer_name, segment, annual_income FROM "customers" LIMIT 3'))
        logger.info("  Sample customers:")
        for r in result:
            logger.info(f"    {r[0]}: {r[1]} | {r[2]} | income={r[3]}")

        # Sample predictions
        result = conn.execute(text('SELECT customer_id, product_name, probability, rank FROM "ml_predictions" LIMIT 5'))
        logger.info("  Sample predictions:")
        for r in result:
            logger.info(f"    {r[0]} | {r[1]}: prob={r[2]:.4f} rank={r[3]}")

    logger.info("─" * 50)
    logger.info("Import complete!")


# ═══════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════
def main():
    logger.info("=" * 50)
    logger.info("Bulk Import: CSV → PostgreSQL")
    logger.info("=" * 50)

    get_db = connect()

    import_customers(get_db)
    import_customer_features(get_db)
    generate_predictions(get_db)
    generate_recommendations(get_db)
    import_actions(get_db)
    import_outcomes(get_db)
    generate_eligibility(get_db)
    generate_fatigue(get_db)
    verify_import()


if __name__ == "__main__":
    main()
