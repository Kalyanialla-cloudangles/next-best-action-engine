"""
FeatureRepository — data access only, zero business logic.
"""
import logging
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from database.models import CustomerFeature

logger = logging.getLogger(__name__)


class FeatureRepository:

    def create(self, db: Session, data: Dict[str, Any]) -> CustomerFeature:
        obj = CustomerFeature(**data)
        db.add(obj)
        db.flush()
        return obj

    def update(self, db: Session, record_id: int, data: Dict[str, Any]) -> Optional[CustomerFeature]:
        obj = db.query(CustomerFeature).filter(CustomerFeature.id == record_id).first()
        if obj is None:
            return None
        for k, v in data.items():
            setattr(obj, k, v)
        db.flush()
        return obj

    def delete(self, db: Session, record_id: int) -> bool:
        obj = db.query(CustomerFeature).filter(CustomerFeature.id == record_id).first()
        if obj is None:
            return False
        db.delete(obj)
        db.flush()
        return True

    def get_by_id(self, db: Session, record_id: int) -> Optional[CustomerFeature]:
        return db.query(CustomerFeature).filter(CustomerFeature.id == record_id).first()

    def get_all(self, db: Session, limit: int = 100, offset: int = 0) -> List[CustomerFeature]:
        return db.query(CustomerFeature).offset(offset).limit(limit).all()

    def get_by_customer(self, db: Session, customer_id: str) -> List[CustomerFeature]:
        return (
            db.query(CustomerFeature)
            .filter(CustomerFeature.customer_id == customer_id)
            .order_by(CustomerFeature.created_at.desc())
            .all()
        )

    def save_features(self, db: Session, customer_id: str, features: Dict[str, Any]) -> None:
        """Save a new feature snapshot for this customer."""
        try:
            obj = CustomerFeature(
                customer_id=customer_id,
                monthly_income=features.get("avg_monthly_income") or features.get("monthly_income"),
                monthly_spend=features.get("avg_monthly_spend") or features.get("monthly_spend"),
                monthly_savings=features.get("avg_monthly_savings") or features.get("monthly_savings"),
                digital_engagement_score=features.get("digital_engagement_score"),
                product_relationship_score=features.get("product_holding_score"),
                credit_score=features.get("credit_score"),
                risk_score=features.get("risk_score"),
            )
            db.add(obj)
            db.flush()
        except Exception as exc:
            logger.warning("Feature save failed for %s: %s", customer_id, exc)


feature_repository = FeatureRepository()
