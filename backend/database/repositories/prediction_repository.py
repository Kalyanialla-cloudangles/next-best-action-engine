"""
PredictionRepository — data access only, zero business logic.
"""
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from database.models import MLPrediction

logger = logging.getLogger(__name__)


class PredictionRepository:

    def create(self, db: Session, data: Dict[str, Any]) -> MLPrediction:
        obj = MLPrediction(**data)
        db.add(obj)
        db.flush()
        return obj

    def update(self, db: Session, record_id: int, data: Dict[str, Any]) -> Optional[MLPrediction]:
        obj = db.query(MLPrediction).filter(MLPrediction.id == record_id).first()
        if obj is None:
            return None
        for k, v in data.items():
            setattr(obj, k, v)
        db.flush()
        return obj

    def delete(self, db: Session, record_id: int) -> bool:
        obj = db.query(MLPrediction).filter(MLPrediction.id == record_id).first()
        if obj is None:
            return False
        db.delete(obj)
        db.flush()
        return True

    def get_by_id(self, db: Session, record_id: int) -> Optional[MLPrediction]:
        return db.query(MLPrediction).filter(MLPrediction.id == record_id).first()

    def get_all(self, db: Session, limit: int = 100, offset: int = 0) -> List[MLPrediction]:
        return db.query(MLPrediction).offset(offset).limit(limit).all()

    def get_by_customer(self, db: Session, customer_id: str) -> List[MLPrediction]:
        return (
            db.query(MLPrediction)
            .filter(MLPrediction.customer_id == customer_id)
            .order_by(MLPrediction.prediction_timestamp.desc())
            .all()
        )

    def save_predictions(self, db: Session, customer_id: str, scores: Dict[str, float]) -> None:
        """Bulk-save ML prediction scores for a customer."""
        try:
            now = datetime.utcnow()
            for rank, (product_name, probability) in enumerate(
                sorted(scores.items(), key=lambda x: -x[1]), 1
            ):
                priority = "High" if probability >= 0.5 else "Medium" if probability >= 0.2 else "Low"
                obj = MLPrediction(
                    customer_id=customer_id,
                    product_name=product_name,
                    probability=round(probability, 6),
                    rank=rank,
                    priority=priority,
                    prediction_timestamp=now,
                )
                db.add(obj)
            db.flush()
        except Exception as exc:
            logger.warning("Prediction save failed for %s: %s", customer_id, exc)


prediction_repository = PredictionRepository()
