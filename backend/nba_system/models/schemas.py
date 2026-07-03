from datetime import date, datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class OfferRecommendation(BaseModel):
    offer: str
    score: float
    probability: float
    profitability_weight: float
    risk_adjustment: float
    channel_affinity: float
    fatigue_penalty: float
    reason_codes: List[str]
    policy_action: Optional[str] = None
    policy_message: Optional[str] = None


class NBARecommendation(BaseModel):
    customer_id: str
    recommendation_timestamp: datetime
    top_offers: List[OfferRecommendation] = Field(default_factory=list)
    all_offers: List[OfferRecommendation] = Field(default_factory=list)
    customer_risk_segment: Optional[str] = None
    customer_age_cohort: Optional[str] = None
    recommended_channel: Optional[str] = None
    experiment_variant: Optional[str] = None
    experiment_id: Optional[int] = None
    total_offers_evaluated: int = 0
    offers_suppressed: int = 0
    elapsed_ms: float = 0.0


class HealthResponse(BaseModel):
    status: str
    version: str
    csv_data_loaded: bool
    cache_connected: bool
    models_loaded: int
    timestamp: datetime


class ModelScoreResponse(BaseModel):
    customer_id: str
    model_scores: Dict[str, float]
    model_probabilities: Dict[str, float]
    feature_count: int
    timestamp: datetime


class TrainingMetrics(BaseModel):
    model_name: str
    target_product: str
    training_date: datetime
    training_rows: int
    positive_labels: int
    negative_labels: int
    class_ratio: float
    feature_count: int
    train_metrics: Dict[str, float]
    validation_metrics: Dict[str, float]
    test_metrics: Dict[str, float]
    feature_importance: Dict[str, float]
    model_id: Optional[int] = None


class TrainingRequest(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    model_names: Optional[List[str]] = None
    force_retrain: bool = False


class CustomerRow(BaseModel):
    customer_id: str
    name: str
    segment: str
    relationship_value: str
    risk: str
    product_count: int


class CustomerListResponse(BaseModel):
    customers: List[CustomerRow]
    total: int


class CustomerFeatures(BaseModel):
    age: int
    tenure: int
    income: float
    segment: str
    gender: Optional[str] = None
    city: Optional[str] = None
    occupation: Optional[str] = None
    income_band: Optional[str] = None


class SpendFeatures(BaseModel):
    total_spend: float
    avg_spend: float
    txn_count: int


class ProductFeatures(BaseModel):
    product_count: int


class BehaviorFeatures(BaseModel):
    engagement_score: float
    digital_score: float
    recent_activity_score: int


class EnrichedFeatures(BaseModel):
    avg_monthly_income: float
    avg_monthly_spend: float
    avg_monthly_savings: float
    savings_rate: float


class FeaturesResponse(BaseModel):
    customer_id: str
    customer_features: CustomerFeatures
    spend_features: SpendFeatures
    product_features: ProductFeatures
    behavior_features: BehaviorFeatures
    enriched_features: Optional[EnrichedFeatures] = None
