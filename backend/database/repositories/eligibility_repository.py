"""
EligibilityRepository — data access only, zero business logic.
"""
import logging
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from database.models import EligibilityResult

logger = logging.getLogger(__name__)


class EligibilityRepository:

    def create(self, db: Session, data: Dict[str, Any]) -> EligibilityResult:
        obj = EligibilityResult(**data)
        db.add(obj)
        db.flush()
        return obj

    def update(self, db: Session, record_id: int, data: Dict[str, Any]) -> Optional[EligibilityResult]:
        obj = db.query(EligibilityResult).filter(EligibilityResult.id == record_id).first()
        if obj is None:
            return None
        for k, v in data.items():
            setattr(obj, k, v)
        db.flush()
        return obj

    def delete(self, db: Session, record_id: int) -> bool:
        obj = db.query(EligibilityResult).filter(EligibilityResult.id == record_id).first()
        if obj is None:
            return False
        db.delete(obj)
        db.flush()
        return True

    def get_by_id(self, db: Session, record_id: int) -> Optional[EligibilityResult]:
        return db.query(EligibilityResult).filter(EligibilityResult.id == record_id).first()

    def get_all(self, db: Session, limit: int = 100, offset: int = 0) -> List[EligibilityResult]:
        return db.query(EligibilityResult).offset(offset).limit(limit).all()

    def get_by_customer(self, db: Session, customer_id: str) -> List[EligibilityResult]:
        return (
            db.query(EligibilityResult)
            .filter(EligibilityResult.customer_id == customer_id)
            .order_by(EligibilityResult.evaluated_at.desc())
            .all()
        )

    def save_eligibility(self, db: Session, customer_id: str, results: Dict[str, bool]) -> None:
        """Save eligibility decisions for all products."""
        try:
            for product_name, eligible in results.items():
                obj = EligibilityResult(
                    customer_id=customer_id,
                    product_name=product_name,
                    eligible=eligible,
                    failure_reason=None if eligible else "Eligibility rule(s) not met",
                )
                db.add(obj)
            db.flush()
        except Exception as exc:
            logger.warning("Eligibility save failed for %s: %s", customer_id, exc)


eligibility_repository = EligibilityRepository()
