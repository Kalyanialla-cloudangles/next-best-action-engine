from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class ModelConfig:
    name: str
    target_product: str
    training_view: str
    label_column: str = "label"
    eligibility_column: Optional[str] = None
    outcome_window_days: int = 30
    id_columns: List[str] = field(default_factory=lambda: ["customer_id", "snapshot_date"])
    feature_exclude: List[str] = field(default_factory=lambda: [
        "snapshot_date", "customer_id", "target_product", "target_type",
        "label", "snapshot_year", "snapshot_quarter", "is_holdout", "is_test",
        "is_recent", "snapshot_created_at",
        "first_name", "last_name", "email", "customer_segment"
    ])
    categorical_features: List[str] = field(default_factory=lambda: [
        "employment_type", "risk_segment", "credit_score_bucket",
        "age_cohort", "engagement_tier"
    ])
    params: Dict = field(default_factory=lambda: {
        "n_estimators": 500,
        "max_depth": 6,
        "learning_rate": 0.05,
        "subsample": 0.8,
        "colsample_bytree": 0.7,
        "min_child_weight": 5,
        "gamma": 0.1,
        "reg_alpha": 1.0,
        "reg_lambda": 2.0,
        "scale_pos_weight": None,
        "eval_metric": "auc",
        "early_stopping_rounds": 50,
        "random_state": 42,
        "verbosity": 0,
        "objective": "binary:logistic"
    })
    profitability_weight: float = 1.0
    risk_penalty_rate: float = 0.0
    alpha_exponent: float = 1.0


MODEL_CONFIGS: Dict[str, ModelConfig] = {
    "credit_card": ModelConfig(
        name="credit_card_model",
        target_product="credit_card",
        training_view="v_training_credit_card",
        eligibility_column="eligible_credit_card",
        outcome_window_days=30,
        profitability_weight=1.8,
        risk_penalty_rate=0.15,
        alpha_exponent=1.2,
    ),
    "personal_loan": ModelConfig(
        name="personal_loan_model",
        target_product="personal_loan",
        training_view="v_training_personal_loan",
        eligibility_column="eligible_personal_loan",
        outcome_window_days=60,
        profitability_weight=2.5,
        risk_penalty_rate=0.25,
        alpha_exponent=1.1,
    ),
    "home_loan": ModelConfig(
        name="home_loan_model",
        target_product="home_loan",
        training_view="v_training_home_loan",
        eligibility_column="eligible_home_loan",
        outcome_window_days=90,
        profitability_weight=4.0,
        risk_penalty_rate=0.30,
        alpha_exponent=1.0,
    ),
    "fixed_deposit": ModelConfig(
        name="fixed_deposit_model",
        target_product="fixed_deposit",
        training_view="v_training_fixed_deposit",
        eligibility_column="eligible_fixed_deposit",
        outcome_window_days=14,
        profitability_weight=0.8,
        risk_penalty_rate=0.0,
        alpha_exponent=0.9,
    ),
    "mutual_fund": ModelConfig(
        name="mutual_fund_model",
        target_product="mutual_fund",
        training_view="v_training_mutual_fund",
        eligibility_column="eligible_mutual_fund",
        outcome_window_days=30,
        profitability_weight=1.2,
        risk_penalty_rate=0.05,
        alpha_exponent=1.1,
    ),
    "retention": ModelConfig(
        name="retention_model",
        target_product="retention",
        training_view="v_training_retention",
        outcome_window_days=90,
        profitability_weight=3.0,
        risk_penalty_rate=0.0,
        alpha_exponent=1.3,
    ),
    "churn": ModelConfig(
        name="churn_model",
        target_product="churn",
        training_view="v_training_churn",
        outcome_window_days=90,
        profitability_weight=5.0,
        risk_penalty_rate=0.0,
        alpha_exponent=1.5,
    ),
}


OFFER_TYPE_MAP = {
    "credit_card": "credit_card",
    "personal_loan": "personal_loan",
    "home_loan": "home_loan",
    "fixed_deposit": "fixed_deposit",
    "mutual_fund": "mutual_fund",
    "retention": "retention",
    "churn": "churn",
}


REASON_CODE_MAP: Dict[str, Dict[str, str]] = {
    "credit_card": {
        "high_spend": "high_spend_score_gt_0.7",
        "salary_increase": "income_growth_gt_10pct",
        "travel_focus": "travel_spend_pct_gt_15",
        "low_utilization": "credit_utilization_pct_lt_30",
        "digital_engagement": "digital_events_12m_gt_50",
    },
    "personal_loan": {
        "high_emi_burden": "emi_to_income_ratio_pct_gt_40",
        "debt_consolidation": "active_loan_count_gt_2",
        "recent_inquiries": "loan_application_attempts_3m_gt_0",
        "good_credit": "credit_score_gt_700",
    },
    "home_loan": {
        "stable_income": "employment_type_in_salaried_business",
        "long_relationship": "relationship_days_gt_1095",
        "high_balance": "total_debits_12m_gt_500000",
        "age_eligible": "age_gt_25_and_lt_55",
    },
    "fixed_deposit": {
        "high_savings": "total_fd_amount_eq_0_and_income_gt_50000",
        "low_risk_appetite": "risk_segment_in_prime_near_prime",
        "matured_fd": "fd_count_gt_0_and_has_fixed_deposit_eq_1",
    },
    "mutual_fund": {
        "investment_ready": "has_mutual_fund_eq_0_and_income_gt_75000",
        "calculator_user": "calculator_usage_count_gt_5",
        "demat_holder": "has_demat_account_eq_1",
        "young_investor": "age_lt_40_and_income_gt_50000",
    },
    "retention": {
        "reduced_engagement": "days_since_last_txn_gt_30",
        "complaint_history": "complaint_count_12m_gt_0",
        "competition_risk": "negative_interaction_count_12m_gt_0",
    },
    "churn": {
        "low_activity": "days_since_last_activity_gt_14",
        "zero_transactions": "txn_count_12m_eq_0",
        "service_issues": "total_service_interactions_12m_gt_10",
    },
}


PROFITABILITY_WEIGHTS = {
    cfg.target_product: cfg.profitability_weight
    for cfg in MODEL_CONFIGS.values()
}

RISK_PENALTY_RATES = {
    cfg.target_product: cfg.risk_penalty_rate
    for cfg in MODEL_CONFIGS.values()
}

ALPHA_EXPONENTS = {
    cfg.target_product: cfg.alpha_exponent
    for cfg in MODEL_CONFIGS.values()
}
