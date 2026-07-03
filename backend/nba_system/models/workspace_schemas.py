from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class CustomerInfo(BaseModel):
    id: str = Field(..., description="Customer ID with prefix")
    name: str = Field(..., description="Customer full name")
    segment: str = Field(..., description="Customer segment classification")
    relationship_value: str = Field(..., description="Relationship value tier")
    risk_category: str = Field(..., description="Risk category (Low/Medium/High)")
    customer_since: int = Field(..., description="Year customer onboarded")
    product_count: int = Field(..., ge=0, description="Number of active products")
    gender: Optional[str] = Field(None, description="Customer gender")
    city: Optional[str] = Field(None, description="Customer city")
    occupation: Optional[str] = Field(None, description="Customer occupation")
    income_band: Optional[str] = Field(None, description="Income band classification")
    avg_monthly_income: Optional[str] = Field(None, description="Formatted average monthly income")


class ScoreItem(BaseModel):
    name: str = Field(..., description="Display name for the product/offer")
    key: str = Field(..., description="Machine-readable offer key")
    probability: float = Field(..., ge=0, le=1, description="Model prediction probability")
    rank: int = Field(..., ge=1, description="Rank among all scores (1=highest)")


class TopAction(BaseModel):
    offer: str = Field(..., description="Offer display name")
    priority: str = Field(..., description="Priority level: High/Medium/Low")
    probability: float = Field(..., ge=0, le=1, description="Acceptance probability")
    business_value: int = Field(..., ge=0, description="Estimated business value in currency units")
    channel: str = Field(..., description="Recommended communication channel")
    description: Optional[str] = Field(None, description="Brief offer description")


class ReasonCode(BaseModel):
    code: str = Field(..., description="The reason text")
    confidence: float = Field(..., ge=0, le=1, description="Confidence score for this reason")


class CustomerIntelligence(BaseModel):
    avg_monthly_income: str = Field(..., description="Formatted monthly income")
    avg_monthly_spend: str = Field(..., description="Formatted monthly spend")
    avg_monthly_savings: str = Field(..., description="Formatted monthly savings (income - spend)")
    savings_balance: str = Field(..., description="Formatted estimated total savings balance")
    digital_engagement_score: int = Field(..., ge=0, le=100, description="Digital engagement score")
    product_holding_score: int = Field(..., ge=0, le=100, description="Product holding score")
    credit_score: int = Field(..., ge=300, le=900, description="Credit score")
    risk_score: int = Field(..., ge=0, le=100, description="Composite risk score (0=low risk)")


class RecommendedChannel(BaseModel):
    channel: str = Field(..., description="Recommended channel name")
    reason: str = Field(..., description="Explanation for channel recommendation")


class ActionHistoryItem(BaseModel):
    action: str = Field(..., description="Action taken")
    date: str = Field(..., description="Date of action")
    detail: str = Field(..., description="Additional details")


class ActionLogCreate(BaseModel):
    customer_id: str = Field(..., description="Customer ID")
    action_type: str = Field(..., description="Type of action (CALL, EMAIL, MEETING, OPPORTUNITY, CONTACTED)")
    notes: str = Field(default="", description="RM notes")


class ActionLogEntry(BaseModel):
    action_id: str = Field(..., description="Unique action ID")
    customer_id: str = Field(..., description="Customer ID")
    action_type: str = Field(..., description="Type of action")
    action_date: str = Field(..., description="Date and time of action")
    rm_name: str = Field(..., description="RM who performed the action")
    notes: str = Field(default="", description="RM notes")
    status: str = Field(..., description="Action status")


class OutcomeCreate(BaseModel):
    customer_id: str = Field(..., description="Customer ID")
    product: str = Field(..., description="Product name")


class OutcomeUpdate(BaseModel):
    status: Optional[str] = Field(None, description="New outcome status (PENDING, CONTACTED, INTERESTED, REJECTED, NO_RESPONSE, CONVERTED)")
    revenue_generated: Optional[float] = Field(None, ge=0, description="Revenue generated from conversion")
    action_taken: Optional[str] = Field(None, description="Action taken description")


class OutcomeEntry(BaseModel):
    outcome_id: str
    customer_id: str
    product: str
    recommended_date: str
    recommended_score: float
    action_taken: str
    outcome_status: str
    conversion_date: str
    revenue_generated: float
    rm_name: str
    last_updated: str


class ConversionMetrics(BaseModel):
    total_recommendations: int
    pending: int
    contacted: int
    interested: int
    rejected: int
    no_response: int
    converted: int
    conversion_rate: float
    revenue_generated: float
    top_converting_product: str
    top_rm: str


class ModelPerformance(BaseModel):
    auc: float
    conversion_rate: float


class WorkspaceResponse(BaseModel):
    customer: CustomerInfo
    executive_summary: str = Field(..., description="AI-generated narrative summary")
    scores: List[ScoreItem] = Field(default_factory=list, description="All model scores ranked")
    top_actions: List[TopAction] = Field(default_factory=list, description="Top recommended actions")
    reason_codes: List[ReasonCode] = Field(default_factory=list, description="Explainability reason codes with confidence")
    customer_intelligence: CustomerIntelligence
    recommended_channel: RecommendedChannel
    action_history: List[ActionHistoryItem] = Field(default_factory=list, description="Recent actions taken")
    last_contact_date: str = Field("N/A", description="Last contact date with customer")
    last_action_taken: str = Field("N/A", description="Last action performed")
