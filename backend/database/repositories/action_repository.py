"""
ActionRepository — data access only, zero business logic.
"""
import logging
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from database.models import RMAction

logger = logging.getLogger(__name__)


class ActionRepository:

    def create(self, db: Session, data: Dict[str, Any]) -> RMAction:
        obj = RMAction(**data)
        db.add(obj)
        db.flush()
        return obj

    def update(self, db: Session, record_id: int, data: Dict[str, Any]) -> Optional[RMAction]:
        obj = db.query(RMAction).filter(RMAction.id == record_id).first()
        if obj is None:
            return None
        for k, v in data.items():
            setattr(obj, k, v)
        db.flush()
        return obj

    def delete(self, db: Session, record_id: int) -> bool:
        obj = db.query(RMAction).filter(RMAction.id == record_id).first()
        if obj is None:
            return False
        db.delete(obj)
        db.flush()
        return True

    def get_by_id(self, db: Session, record_id: int) -> Optional[RMAction]:
        return db.query(RMAction).filter(RMAction.id == record_id).first()

    def get_all(self, db: Session, limit: int = 100, offset: int = 0) -> List[RMAction]:
        return db.query(RMAction).offset(offset).limit(limit).all()

    def get_by_customer(self, db: Session, customer_id: str) -> List[RMAction]:
        return (
            db.query(RMAction)
            .filter(RMAction.customer_id == customer_id)
            .order_by(RMAction.created_at.desc())
            .all()
        )

    def save_action(self, db: Session, customer_id: str, action_type: str, notes: str = "") -> None:
        """Save RM action in addition to existing CSV write."""
        try:
            obj = RMAction(
                customer_id=customer_id,
                action_type=action_type,
                notes=notes,
                status="Completed",
            )
            db.add(obj)
            db.flush()
        except Exception as exc:
            logger.warning("Action save failed for %s: %s", customer_id, exc)


action_repository = ActionRepository()
