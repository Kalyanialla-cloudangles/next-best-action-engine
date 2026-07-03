"""
FatigueRepository — data access only, zero business logic.
"""
import logging
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from database.models import FatigueHistory

logger = logging.getLogger(__name__)


class FatigueRepository:

    def create(self, db: Session, data: Dict[str, Any]) -> FatigueHistory:
        obj = FatigueHistory(**data)
        db.add(obj)
        db.flush()
        return obj

    def update(self, db: Session, record_id: int, data: Dict[str, Any]) -> Optional[FatigueHistory]:
        obj = db.query(FatigueHistory).filter(FatigueHistory.id == record_id).first()
        if obj is None:
            return None
        for k, v in data.items():
            setattr(obj, k, v)
        db.flush()
        return obj

    def delete(self, db: Session, record_id: int) -> bool:
        obj = db.query(FatigueHistory).filter(FatigueHistory.id == record_id).first()
        if obj is None:
            return False
        db.delete(obj)
        db.flush()
        return True

    def get_by_id(self, db: Session, record_id: int) -> Optional[FatigueHistory]:
        return db.query(FatigueHistory).filter(FatigueHistory.id == record_id).first()

    def get_all(self, db: Session, limit: int = 100, offset: int = 0) -> List[FatigueHistory]:
        return db.query(FatigueHistory).offset(offset).limit(limit).all()

    def get_by_customer(self, db: Session, customer_id: str) -> List[FatigueHistory]:
        return (
            db.query(FatigueHistory)
            .filter(FatigueHistory.customer_id == customer_id)
            .order_by(FatigueHistory.communication_date.desc())
            .all()
        )

    def record_fatigue(self, db: Session, customer_id: str, product_name: str, channel: str) -> None:
        """Record a fatigue suppression event after fatigue rules evaluate."""
        try:
            obj = FatigueHistory(
                customer_id=customer_id,
                product_name=product_name,
                communication_channel=channel,
                campaign_status="SUPPRESSED",
            )
            db.add(obj)
            db.flush()
        except Exception as exc:
            logger.warning("Fatigue record failed for %s/%s: %s", customer_id, product_name, exc)


fatigue_repository = FatigueRepository()
