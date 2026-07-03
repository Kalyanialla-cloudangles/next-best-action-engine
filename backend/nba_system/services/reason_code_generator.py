import logging
from typing import Any, Dict, List, Tuple

from nba_system.models.workspace_schemas import ReasonCode

logger = logging.getLogger(__name__)

_NUMERIC_REASON_FEATURES = [
    "annual_income",
    "total_spend_30d",
    "txn_count_30d",
    "txn_count_90d",
    "digital_engagement_score",
    "credit_score",
    "relationship_days",
    "avg_txn_value",
    "total_spend_90d",
    "total_spend_180d",
    "digital_events_12m",
    "login_count",
    "active_days_12m",
    "mobile_app_pct",
    "days_since_last_txn",
    "spend_volatility",
]

_REASON_GENERATORS: Dict[str, Tuple[str, str]] = {
    "annual_income": ("annual_income", "income"),
    "total_spend_30d": ("total_spend_30d", "spend"),
    "txn_count_30d": ("txn_count_30d", "transaction activity"),
    "digital_engagement_score": ("digital_engagement_score", "digital engagement"),
    "digital_events_12m": ("digital_events_12m", "digital platform usage"),
    "credit_score": ("credit_score", "credit score"),
    "relationship_days": ("relationship_days", "relationship tenure"),
    "avg_txn_value": ("avg_txn_value", "average transaction value"),
    "mobile_app_pct": ("mobile_app_pct", "mobile app usage"),
    "active_days_12m": ("active_days_12m", "platform activity"),
    "login_count": ("login_count", "login frequency"),
    "spend_volatility": ("spend_volatility", "spend consistency"),
}

_CONFIDENCE_MAP = {
    3: 0.90,
    2: 0.75,
    1: 0.60,
    -1: 0.70,
    0: 0.50,
}


class ReasonCodeGenerator:

    def __init__(self):
        self._percentiles: Dict[str, Dict[str, float]] = {}
        self._compute_percentiles()

    def _compute_percentiles(self):
        try:
            from nba_system.services.csv_loader import csv_loader
            csv_loader.load_all()
            csv_loader.normalize_customer_ids()
            from nba_system.services.feature_engineering import feature_engineering

            features_list = []
            df = csv_loader.get_customers()
            if df is not None:
                ids = df["customer_id"].head(100).tolist()
                for cid in ids:
                    try:
                        f = feature_engineering.build_features_for_customer(cid)
                        features_list.append(f)
                    except Exception:
                        continue

            if features_list:
                import numpy as np
                keys = _NUMERIC_REASON_FEATURES
                for key in keys:
                    vals = []
                    for f in features_list:
                        v = f.get(key)
                        if v is not None and isinstance(v, (int, float)):
                            vals.append(float(v))
                    if vals:
                        arr = np.array(vals)
                        self._percentiles[key] = {
                            "p25": float(np.percentile(arr, 25)),
                            "p50": float(np.percentile(arr, 50)),
                            "p75": float(np.percentile(arr, 75)),
                            "p90": float(np.percentile(arr, 90)),
                            "p95": float(np.percentile(arr, 95)),
                            "mean": float(np.mean(arr)),
                        }
                        logger.debug(
                            "Computed percentiles for %s: p50=%.1f, p75=%.1f, p90=%.1f",
                            key, self._percentiles[key]["p50"],
                            self._percentiles[key]["p75"],
                            self._percentiles[key]["p90"],
                        )
        except Exception as e:
            logger.warning("Failed to compute dataset percentiles: %s", e)

    def _compare_to_population(self, val: float, key: str) -> Tuple[int, str]:
        stats = self._percentiles.get(key)
        if stats is None or val is None:
            return 0, ""

        if val >= stats["p95"]:
            return 3, "among top 5% of customers"
        elif val >= stats["p90"]:
            return 3, "among top 10% of customers"
        elif val >= stats["p75"]:
            return 2, "above the 75th percentile"
        elif val >= stats["p50"]:
            return 1, "above average"
        elif val <= stats["p25"]:
            return -1, "below the 25th percentile"
        return 0, "around the median"

    def generate(self, features: Dict[str, Any], scores: List[Tuple[str, float]]) -> List[ReasonCode]:
        reasons: List[ReasonCode] = []
        used_keys: set = set()

        for feat_key, (feature_field, label) in _REASON_GENERATORS.items():
            if len(reasons) >= 8:
                break

            raw = features.get(feature_field)
            if raw is None or not isinstance(raw, (int, float)):
                continue

            val = float(raw)
            level, desc = self._compare_to_population(val, feat_key)
            confidence = _CONFIDENCE_MAP.get(level, 0.5)

            if level >= 2:
                if feature_field == "spend_volatility" and level < 0:
                    reasons.append(ReasonCode(code=f"Stable {label} ({desc})", confidence=confidence))
                else:
                    reasons.append(ReasonCode(code=f"High {label} ({desc})", confidence=confidence))
                used_keys.add(feat_key)
            elif level <= -1:
                if feature_field == "days_since_last_txn":
                    reasons.append(ReasonCode(code=f"Low recent {label}", confidence=confidence))
                else:
                    reasons.append(ReasonCode(code=f"Low {label} ({desc})", confidence=confidence))
                used_keys.add(feat_key)

        top_offer = scores[0][0] if scores else None
        product_gap = self._check_product_gap(features, top_offer)
        if product_gap:
            reasons.append(ReasonCode(code=product_gap, confidence=0.85))

        cross_sell = self._check_cross_sell(features)
        if cross_sell:
            reasons.append(ReasonCode(code=cross_sell, confidence=0.80))

        if not reasons:
            reasons.append(ReasonCode(
                code="Customer profile matches product criteria based on behavioral analysis",
                confidence=0.50,
            ))

        return reasons[:8]

    @staticmethod
    def _check_product_gap(features: Dict[str, Any], top_offer: str) -> str:
        if not top_offer:
            return ""

        product_flags = {
            "credit_card": "has_credit_card",
            "personal_loan": "has_personal_loan",
            "home_loan": "has_home_loan",
            "fixed_deposit": "has_fixed_deposit",
            "mutual_fund": "has_mutual_fund",
        }

        display_names = {
            "credit_card": "Credit Card",
            "personal_loan": "Personal Loan",
            "home_loan": "Home Loan",
            "fixed_deposit": "Fixed Deposit",
            "mutual_fund": "Mutual Fund",
        }

        flag = product_flags.get(top_offer)
        if flag and int(features.get(flag, 0) or 0) == 0:
            name = display_names.get(top_offer, top_offer.replace("_", " ").title())
            return f"No existing {name} product"

        return ""

    @staticmethod
    def _check_cross_sell(features: Dict[str, Any]) -> str:
        cross_sell_flags = [
            ("cross_sell_credit_card_flag", "Credit Card"),
            ("cross_sell_mutual_fund_flag", "Mutual Fund"),
            ("cross_sell_fd_flag", "Fixed Deposit"),
            ("cross_sell_home_loan_flag", "Home Loan"),
            ("cross_sell_personal_loan_flag", "Personal Loan"),
        ]
        for flag, name in cross_sell_flags:
            if int(features.get(flag, 0) or 0) == 1:
                return f"Cross-sell opportunity for {name}"

        return ""


reason_code_generator = ReasonCodeGenerator()
