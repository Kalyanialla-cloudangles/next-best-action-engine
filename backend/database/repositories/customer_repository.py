"""
CustomerRepository — data access only, zero business logic.
"""
import logging
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert as pg_insert

from database.models import Customer

logger = logging.getLogger(__name__)


class CustomerRepository:

    def create(self, db: Session, data: Dict[str, Any]) -> Customer:
        obj = Customer(**data)
        db.add(obj)
        db.flush()
        return obj

    def update(self, db: Session, customer_id: str, data: Dict[str, Any]) -> Optional[Customer]:
        obj = db.query(Customer).filter(Customer.customer_id == customer_id).first()
        if obj is None:
            return None
        for k, v in data.items():
            setattr(obj, k, v)
        db.flush()
        return obj

    def delete(self, db: Session, customer_id: str) -> bool:
        obj = db.query(Customer).filter(Customer.customer_id == customer_id).first()
        if obj is None:
            return False
        db.delete(obj)
        db.flush()
        return True

    def get_by_id(self, db: Session, customer_id: str) -> Optional[Customer]:
        return db.query(Customer).filter(Customer.customer_id == customer_id).first()

    def get_all(self, db: Session, limit: int = 100, offset: int = 0) -> List[Customer]:
        return db.query(Customer).offset(offset).limit(limit).all()

    def get_by_customer(self, db: Session, customer_id: str) -> Optional[Customer]:
        return self.get_by_id(db, customer_id)

    def upsert(self, db: Session, customer_id: str, data: Dict[str, Any]) -> None:
        """Upsert customer — insert or update on conflict."""
        try:
            stmt = pg_insert(Customer.__table__).values(customer_id=customer_id, **data)
            update_dict = {k: stmt.excluded[k] for k in data}
            stmt = stmt.on_conflict_do_update(
                index_elements=["customer_id"],
                set_=update_dict,
            )
            db.execute(stmt)
            db.flush()
        except Exception as exc:
            logger.warning("Customer upsert failed for %s: %s", customer_id, exc)


customer_repository = CustomerRepository()
