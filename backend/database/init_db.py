"""
Database initialisation — called once on startup.
- Connects to PostgreSQL
- Creates all missing tables (never drops, never deletes data)
- Fails silently so the application continues without PostgreSQL
"""
import logging

from database.base import Base
from database.connection import get_engine, init_engine, is_connected
from database.models import (  # noqa: F401 — imported so metadata is populated
    AgentAnalysis,
    Customer,
    CustomerFeature,
    EligibilityResult,
    FatigueHistory,
    MLPrediction,
    NBARecommendation,
    RMAction,
    RecommendationOutcome,
    User,
)
from database.auth_models import (  # noqa: F401 — auth tables (add-on layer)
    LoginHistory,
    RefreshToken,
)

logger = logging.getLogger(__name__)


def initialise_database(database_url: str) -> bool:
    """
    Initialise the PostgreSQL database.
    Returns True if successful, False if PostgreSQL is unavailable.
    NEVER drops existing tables or deletes data.
    """
    engine = init_engine(database_url)
    if engine is None:
        logger.warning("Database init skipped — PostgreSQL not available")
        return False

    try:
        Base.metadata.create_all(engine, checkfirst=True)
        logger.info("All database tables created/verified (10 tables)")
        return True
    except Exception as exc:
        logger.warning("Database table creation failed: %s", exc)
        return False


def check_db_health() -> dict:
    """Return a simple health dict for monitoring."""
    connected = is_connected()
    return {
        "postgres_connected": connected,
        "status": "ok" if connected else "unavailable",
    }
