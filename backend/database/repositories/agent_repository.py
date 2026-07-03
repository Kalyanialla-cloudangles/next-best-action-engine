"""
AgentRepository — data access only, zero business logic.
Handles JSONB storage and 24-hour cache lookups for Langflow agent output.
"""
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from database.models import AgentAnalysis

logger = logging.getLogger(__name__)

CACHE_TTL_HOURS = 24


class AgentRepository:

    def create(self, db: Session, data: Dict[str, Any]) -> AgentAnalysis:
        obj = AgentAnalysis(**data)
        db.add(obj)
        db.flush()
        return obj

    def update(self, db: Session, record_id: int, data: Dict[str, Any]) -> Optional[AgentAnalysis]:
        obj = db.query(AgentAnalysis).filter(AgentAnalysis.id == record_id).first()
        if obj is None:
            return None
        for k, v in data.items():
            setattr(obj, k, v)
        db.flush()
        return obj

    def delete(self, db: Session, record_id: int) -> bool:
        obj = db.query(AgentAnalysis).filter(AgentAnalysis.id == record_id).first()
        if obj is None:
            return False
        db.delete(obj)
        db.flush()
        return True

    def get_by_id(self, db: Session, record_id: int) -> Optional[AgentAnalysis]:
        return db.query(AgentAnalysis).filter(AgentAnalysis.id == record_id).first()

    def get_all(self, db: Session, limit: int = 100, offset: int = 0) -> List[AgentAnalysis]:
        return db.query(AgentAnalysis).offset(offset).limit(limit).all()

    def get_by_customer(self, db: Session, customer_id: str) -> List[AgentAnalysis]:
        return (
            db.query(AgentAnalysis)
            .filter(AgentAnalysis.customer_id == customer_id)
            .order_by(AgentAnalysis.generated_at.desc())
            .all()
        )

    def get_cached(self, db: Session, customer_id: str) -> Optional[Dict[str, Any]]:
        """
        Return the most recent analysis for this customer if it was generated
        within the last CACHE_TTL_HOURS hours, otherwise return None.
        This is used to avoid re-calling Langflow unnecessarily.
        """
        try:
            cutoff = datetime.now(tz=timezone.utc) - timedelta(hours=CACHE_TTL_HOURS)
            row = (
                db.query(AgentAnalysis)
                .filter(
                    AgentAnalysis.customer_id == customer_id,
                    AgentAnalysis.generated_at >= cutoff,
                )
                .order_by(AgentAnalysis.generated_at.desc())
                .first()
            )
            if row is None:
                return None
            return row.complete_response  # returns the stored JSONB dict
        except Exception as exc:
            logger.warning("Cache lookup failed for %s: %s", customer_id, exc)
            return None

    def save_analysis(self, db: Session, customer_id: str, result: Dict[str, Any]) -> None:
        """
        Persist the complete Langflow agent result as JSONB.
        Extracts structured fields where possible.
        """
        try:
            agent1 = result.get("agent1", {})
            agent2 = result.get("agent2", {})
            agent3 = result.get("agent3", {})

            obj = AgentAnalysis(
                customer_id=customer_id,
                recommended_product=agent1.get("recommended_product"),
                product_score=agent1.get("product_score"),
                executive_summary=agent1.get("executive_summary"),
                reason_codes=agent1.get("reason_codes"),
                customer_insights=agent1.get("customer_insights"),
                offer_headline=agent2.get("offer_headline"),
                offer_description=agent2.get("offer_description"),
                recommendation_story=agent2.get("recommendation_story"),
                channel_strategy=agent2.get("channel_strategy"),
                opening_script=agent3.get("opening_script"),
                talking_points=agent3.get("talking_points"),
                objection_pairs=agent3.get("objection_pairs"),
                follow_up=agent3.get("follow_up"),
                complete_response=result,  # full JSONB snapshot
            )
            db.add(obj)
            db.flush()
            logger.info("Agent analysis saved for customer %s", customer_id)
        except Exception as exc:
            logger.warning("Agent analysis save failed for %s: %s", customer_id, exc)


agent_repository = AgentRepository()
