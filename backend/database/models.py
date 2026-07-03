"""
SQLAlchemy ORM models for all 10 PostgreSQL tables.
These are purely additive — they do not replace any existing CSV or Redis logic.
"""
from datetime import datetime

from sqlalchemy import (
    BigInteger, Boolean, Column, DateTime, Float, Integer,
    String, Text, UniqueConstraint, func,
)
from sqlalchemy.dialects.postgresql import JSONB

from database.base import Base


class Customer(Base):
    """Customer master data — upserted from CSV on workspace load."""
    __tablename__ = "customers"

    customer_id = Column(String(50), primary_key=True)
    customer_name = Column(String(255), nullable=True)
    age = Column(Integer, nullable=True)
    gender = Column(String(20), nullable=True)
    occupation = Column(String(100), nullable=True)
    city = Column(String(100), nullable=True)
    segment = Column(String(50), nullable=True)
    relationship_tenure = Column(Integer, nullable=True)  # months
    annual_income = Column(Float, nullable=True)
    credit_score = Column(Integer, nullable=True)
    risk_grade = Column(String(20), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class CustomerFeature(Base):
    """Engineered ML feature outputs — saved after feature engineering completes."""
    __tablename__ = "customer_features"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    customer_id = Column(String(50), nullable=False, index=True)
    monthly_income = Column(Float, nullable=True)
    monthly_spend = Column(Float, nullable=True)
    monthly_savings = Column(Float, nullable=True)
    digital_engagement_score = Column(Float, nullable=True)
    product_relationship_score = Column(Float, nullable=True)
    credit_score = Column(Integer, nullable=True)
    risk_score = Column(Float, nullable=True)
    feature_version = Column(String(20), nullable=True, default="1.0")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class MLPrediction(Base):
    """XGBoost prediction outputs — one row per customer per product."""
    __tablename__ = "ml_predictions"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    customer_id = Column(String(50), nullable=False, index=True)
    product_name = Column(String(100), nullable=False)
    probability = Column(Float, nullable=False)
    rank = Column(Integer, nullable=True)
    priority = Column(String(20), nullable=True)
    model_version = Column(String(50), nullable=True, default="1.0")
    prediction_timestamp = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("customer_id", "product_name", "prediction_timestamp",
                         name="uq_ml_prediction_cust_product_ts"),
    )


class EligibilityResult(Base):
    """Eligibility rule decisions — saved after eligibility evaluation."""
    __tablename__ = "eligibility_results"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    customer_id = Column(String(50), nullable=False, index=True)
    product_name = Column(String(100), nullable=False)
    eligible = Column(Boolean, nullable=False, default=True)
    failure_reason = Column(Text, nullable=True)
    evaluated_at = Column(DateTime(timezone=True), server_default=func.now())


class FatigueHistory(Base):
    """Communication history used by fatigue rules."""
    __tablename__ = "fatigue_history"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    customer_id = Column(String(50), nullable=False, index=True)
    product_name = Column(String(100), nullable=False)
    communication_channel = Column(String(50), nullable=True)
    communication_date = Column(DateTime(timezone=True), server_default=func.now())
    campaign_status = Column(String(50), nullable=True, default="SENT")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class NBARecommendation(Base):
    """Final ranked recommendations — saved after NBA ranking completes."""
    __tablename__ = "nba_recommendations"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    customer_id = Column(String(50), nullable=False, index=True)
    recommended_product = Column(String(100), nullable=False)
    confidence = Column(Float, nullable=True)
    priority = Column(String(20), nullable=True)
    business_value = Column(Integer, nullable=True)
    recommended_channel = Column(String(50), nullable=True)
    recommendation_status = Column(String(30), nullable=True, default="ACTIVE")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AgentAnalysis(Base):
    """
    Complete Langflow 3-agent output stored as JSONB.
    Used for 24-hour caching — if a record exists for this customer within 24h,
    the cached result is returned instead of re-calling Langflow.
    """
    __tablename__ = "agent_analysis"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    customer_id = Column(String(50), nullable=False, index=True)
    recommended_product = Column(String(100), nullable=True)
    product_score = Column(Float, nullable=True)
    executive_summary = Column(Text, nullable=True)
    reason_codes = Column(JSONB, nullable=True)
    customer_insights = Column(JSONB, nullable=True)
    offer_headline = Column(Text, nullable=True)
    offer_description = Column(Text, nullable=True)
    recommendation_story = Column(Text, nullable=True)
    channel_strategy = Column(JSONB, nullable=True)
    opening_script = Column(Text, nullable=True)
    talking_points = Column(JSONB, nullable=True)
    objection_pairs = Column(JSONB, nullable=True)
    follow_up = Column(JSONB, nullable=True)
    complete_response = Column(JSONB, nullable=True)
    generated_at = Column(DateTime(timezone=True), server_default=func.now())


class RMAction(Base):
    """RM actions — saved in addition to existing CSV write."""
    __tablename__ = "rm_actions"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    customer_id = Column(String(50), nullable=False, index=True)
    rm_id = Column(String(50), nullable=True, default="RM_001")
    action_type = Column(String(50), nullable=False)
    notes = Column(Text, nullable=True)
    status = Column(String(30), nullable=True, default="Completed")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class RecommendationOutcome(Base):
    """Outcome tracking — saved in addition to existing CSV write."""
    __tablename__ = "recommendation_outcomes"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    customer_id = Column(String(50), nullable=False, index=True)
    recommendation_id = Column(String(100), nullable=True)
    status = Column(String(30), nullable=False, default="PENDING")
    revenue_generated = Column(Float, nullable=True, default=0.0)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class User(Base):
    """
    Authentication table — login and access control for NBA Banking Workspace.
    """
    __tablename__ = "users"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    employee_id = Column(String(50), nullable=True, unique=True, index=True)
    full_name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="RM")  # ADMIN, RM, MANAGER
    department = Column(String(100), nullable=True)
    status = Column(String(20), nullable=True, default="active")
    last_login = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
