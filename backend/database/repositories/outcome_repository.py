"""
OutcomeRepository — data access only, zero business logic.
"""
import logging
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from database.models import RecommendationOutcome

logger = logging.getLogger(__name__)


class OutcomeRepository:

    def create(self, db: Session, data: Dict[str, Any]) -> RecommendationOutcome:
        obj = RecommendationOutcome(**data)
        db.add(obj)
        db.flush()
        return obj

    def update(self, db: Session, record_id: int, data: Dict[str, Any]) -> Optional[RecommendationOutcome]:
        obj = db.query(RecommendationOutcome).filter(RecommendationOutcome.id == record_id).first()
        if obj is None:
            return None
        for k, v in data.items():
            setattr(obj, k, v)
        db.flush()
        return obj

    def delete(self, db: Session, record_id: int) -> bool:
        obj = db.query(RecommendationOutcome).filter(RecommendationOutcome.id == record_id).first()
        if obj is None:
            return False
        db.delete(obj)
        db.flush()
        return True

    def get_by_id(self, db: Session, record_id: int) -> Optional[RecommendationOutcome]:
        return db.query(RecommendationOutcome).filter(RecommendationOutcome.id == record_id).first()

    def get_all(self, db: Session, limit: int = 100, offset: int = 0) -> List[RecommendationOutcome]:
        return db.query(RecommendationOutcome).offset(offset).limit(limit).all()

    def get_by_customer(self, db: Session, customer_id: str) -> List[RecommendationOutcome]:
        return (
            db.query(RecommendationOutcome)
            .filter(RecommendationOutcome.customer_id == customer_id)
            .order_by(RecommendationOutcome.updated_at.desc())
            .all()
        )

    def save_outcome(
        self,
        db: Session,
        customer_id: str,
        recommendation_id: Optional[str] = None,
        status: str = "PENDING",
        revenue_generated: float = 0.0,
    ) -> None:
        """Save outcome in addition to existing CSV write."""
        try:
            obj = RecommendationOutcome(
                customer_id=customer_id,
                recommendation_id=recommendation_id,
                status=status,
                revenue_generated=revenue_generated,
            )
            db.add(obj)
            db.flush()
        except Exception as exc:
            logger.warning("Outcome save failed for %s: %s", customer_id, exc)

    def update_by_recommendation_id(
        self,
        db: Session,
        recommendation_id: str,
        status: str,
        revenue_generated: Optional[float] = None,
    ) -> bool:
        """Update outcome status by recommendation_id."""
        try:
            obj = (
                db.query(RecommendationOutcome)
                .filter(RecommendationOutcome.recommendation_id == recommendation_id)
                .first()
            )
            if obj is None:
                return False
            obj.status = status
            if revenue_generated is not None:
                obj.revenue_generated = revenue_generated
            db.flush()
            return True
        except Exception as exc:
            logger.warning("Outcome update failed for %s: %s", recommendation_id, exc)
            return False


outcome_repository = OutcomeRepository()
