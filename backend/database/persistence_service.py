"""
PersistenceService — thin facade over all DB repositories.
All methods fail silently so zero existing functionality is affected.
This is the ONLY file that existing services import from the database layer.
"""
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


def _get_db():
    """Import lazily to avoid circular imports at module load time."""
    try:
        from database.session import get_db_session
        return get_db_session
    except Exception:
        return None


class PersistenceService:
    """
    Wraps every DB write in a try/except so no existing service breaks
    if PostgreSQL is unavailable or misconfigured.
    """

    # ── Customer ────────────────────────────────────────────────────────────

    def upsert_customer(self, customer_id: str, features: Dict[str, Any]) -> None:
        get_db = _get_db()
        if get_db is None:
            return
        try:
            from database.repositories.customer_repository import customer_repository
            data = {
                "customer_name": f"{features.get('first_name', '')} {features.get('last_name', '')}".strip() or None,
                "age": features.get("age"),
                "gender": features.get("gender"),
                "occupation": features.get("occupation"),
                "city": features.get("city"),
                "segment": features.get("risk_segment") or features.get("customer_segment"),
                "relationship_tenure": features.get("customer_tenure_days"),
                "annual_income": features.get("annual_income"),
                "credit_score": features.get("credit_score"),
                "risk_grade": features.get("risk_segment"),
            }
            with get_db() as db:
                if db is None:
                    return
                customer_repository.upsert(db, customer_id, data)
        except Exception as exc:
            logger.debug("upsert_customer skipped: %s", exc)

    # ── Features ────────────────────────────────────────────────────────────

    def save_features(self, customer_id: str, features: Dict[str, Any]) -> None:
        get_db = _get_db()
        if get_db is None:
            return
        try:
            from database.repositories.feature_repository import feature_repository
            with get_db() as db:
                if db is None:
                    return
                feature_repository.save_features(db, customer_id, features)
        except Exception as exc:
            logger.debug("save_features skipped: %s", exc)

    # ── ML Predictions ──────────────────────────────────────────────────────

    def save_predictions(self, customer_id: str, scores: Dict[str, float]) -> None:
        get_db = _get_db()
        if get_db is None:
            return
        try:
            from database.repositories.prediction_repository import prediction_repository
            with get_db() as db:
                if db is None:
                    return
                prediction_repository.save_predictions(db, customer_id, scores)
        except Exception as exc:
            logger.debug("save_predictions skipped: %s", exc)

    # ── Eligibility ─────────────────────────────────────────────────────────

    def save_eligibility(self, customer_id: str, results: Dict[str, bool]) -> None:
        get_db = _get_db()
        if get_db is None:
            return
        try:
            from database.repositories.eligibility_repository import eligibility_repository
            with get_db() as db:
                if db is None:
                    return
                eligibility_repository.save_eligibility(db, customer_id, results)
        except Exception as exc:
            logger.debug("save_eligibility skipped: %s", exc)

    # ── Fatigue ─────────────────────────────────────────────────────────────

    def record_fatigue(self, customer_id: str, product_name: str, channel: str = "unknown") -> None:
        get_db = _get_db()
        if get_db is None:
            return
        try:
            from database.repositories.fatigue_repository import fatigue_repository
            with get_db() as db:
                if db is None:
                    return
                fatigue_repository.record_fatigue(db, customer_id, product_name, channel)
        except Exception as exc:
            logger.debug("record_fatigue skipped: %s", exc)

    # ── Recommendations ─────────────────────────────────────────────────────

    def save_recommendations(self, customer_id: str, top_actions: List[Any]) -> None:
        get_db = _get_db()
        if get_db is None:
            return
        try:
            from database.repositories.recommendation_repository import recommendation_repository
            with get_db() as db:
                if db is None:
                    return
                recommendation_repository.save_recommendations(db, customer_id, top_actions)
        except Exception as exc:
            logger.debug("save_recommendations skipped: %s", exc)

    # ── Agent Analysis (with 24-hour cache) ─────────────────────────────────

    def get_cached_analysis(self, customer_id: str) -> Optional[Dict[str, Any]]:
        """
        Return cached agent analysis from DB if it's less than 24 hours old.
        Returns None if no valid cache exists or DB is unavailable.
        """
        get_db = _get_db()
        if get_db is None:
            return None
        try:
            from database.repositories.agent_repository import agent_repository
            from database.session import get_session_factory
            factory = get_session_factory()
            if factory is None:
                return None
            with factory() as db:
                return agent_repository.get_cached(db, customer_id)
        except Exception as exc:
            logger.debug("get_cached_analysis skipped: %s", exc)
            return None

    def save_agent_analysis(self, customer_id: str, result: Dict[str, Any]) -> None:
        get_db = _get_db()
        if get_db is None:
            return
        try:
            from database.repositories.agent_repository import agent_repository
            with get_db() as db:
                if db is None:
                    return
                agent_repository.save_analysis(db, customer_id, result)
        except Exception as exc:
            logger.debug("save_agent_analysis skipped: %s", exc)

    # ── RM Actions ───────────────────────────────────────────────────────────

    def save_rm_action(self, customer_id: str, action_type: str, notes: str = "") -> None:
        get_db = _get_db()
        if get_db is None:
            return
        try:
            from database.repositories.action_repository import action_repository
            with get_db() as db:
                if db is None:
                    return
                action_repository.save_action(db, customer_id, action_type, notes)
        except Exception as exc:
            logger.debug("save_rm_action skipped: %s", exc)

    # ── Outcomes ─────────────────────────────────────────────────────────────

    def save_outcome(
        self,
        customer_id: str,
        recommendation_id: Optional[str] = None,
        status: str = "PENDING",
        revenue_generated: float = 0.0,
    ) -> None:
        get_db = _get_db()
        if get_db is None:
            return
        try:
            from database.repositories.outcome_repository import outcome_repository
            with get_db() as db:
                if db is None:
                    return
                outcome_repository.save_outcome(db, customer_id, recommendation_id, status, revenue_generated)
        except Exception as exc:
            logger.debug("save_outcome skipped: %s", exc)

    def update_outcome_status(
        self,
        recommendation_id: str,
        status: str,
        revenue_generated: Optional[float] = None,
    ) -> None:
        get_db = _get_db()
        if get_db is None:
            return
        try:
            from database.repositories.outcome_repository import outcome_repository
            with get_db() as db:
                if db is None:
                    return
                outcome_repository.update_by_recommendation_id(db, recommendation_id, status, revenue_generated)
        except Exception as exc:
            logger.debug("update_outcome_status skipped: %s", exc)


# Singleton — imported by services
persistence = PersistenceService()
