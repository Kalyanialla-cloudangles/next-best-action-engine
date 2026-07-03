"""
RecommendationRepository — data access only, zero business logic.
"""
import logging
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from database.models import NBARecommendation

logger = logging.getLogger(__name__)


class RecommendationRepository:

    def create(self, db: Session, data: Dict[str, Any]) -> NBARecommendation:
        obj = NBARecommendation(**data)
        db.add(obj)
        db.flush()
        return obj

    def update(self, db: Session, record_id: int, data: Dict[str, Any]) -> Optional[NBARecommendation]:
        obj = db.query(NBARecommendation).filter(NBARecommendation.id == record_id).first()
        if obj is None:
            return None
        for k, v in data.items():
            setattr(obj, k, v)
        db.flush()
        return obj

    def delete(self, db: Session, record_id: int) -> bool:
        obj = db.query(NBARecommendation).filter(NBARecommendation.id == record_id).first()
        if obj is None:
            return False
        db.delete(obj)
        db.flush()
        return True

    def get_by_id(self, db: Session, record_id: int) -> Optional[NBARecommendation]:
        return db.query(NBARecommendation).filter(NBARecommendation.id == record_id).first()

    def get_all(self, db: Session, limit: int = 100, offset: int = 0) -> List[NBARecommendation]:
        return db.query(NBARecommendation).offset(offset).limit(limit).all()

    def get_by_customer(self, db: Session, customer_id: str) -> List[NBARecommendation]:
        return (
            db.query(NBARecommendation)
            .filter(NBARecommendation.customer_id == customer_id)
            .order_by(NBARecommendation.created_at.desc())
            .all()
        )

    def save_recommendations(self, db: Session, customer_id: str, top_actions: List[Any]) -> None:
        """Persist final NBA recommendations after ranking is complete."""
        try:
            for action in top_actions:
                obj = NBARecommendation(
                    customer_id=customer_id,
                    recommended_product=getattr(action, "offer", str(action)),
                    confidence=getattr(action, "probability", None),
                    priority=getattr(action, "priority", None),
                    business_value=getattr(action, "business_value", None),
                    recommended_channel=getattr(action, "channel", None),
                    recommendation_status="ACTIVE",
                )
                db.add(obj)
            db.flush()
        except Exception as exc:
            logger.warning("Recommendation save failed for %s: %s", customer_id, exc)


recommendation_repository = RecommendationRepository()
