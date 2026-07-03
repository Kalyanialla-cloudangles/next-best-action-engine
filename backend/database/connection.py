"""
PostgreSQL connection management.
Additive layer — no existing CSV/Redis functionality is changed.
All DB operations fail silently so the app continues working even without PostgreSQL.
"""
import logging
from typing import Optional

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)

_engine: Optional[Engine] = None


def get_engine() -> Optional[Engine]:
    """Return the SQLAlchemy engine, or None if PostgreSQL is unavailable."""
    return _engine


def init_engine(database_url: str) -> Optional[Engine]:
    """Create and store the engine. Returns None on failure."""
    global _engine
    try:
        engine = create_engine(
            database_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
            pool_timeout=10,
            pool_recycle=1800,
            echo=False,
        )
        # Test connectivity
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        _engine = engine
        logger.info("PostgreSQL engine created successfully")
        return engine
    except Exception as e:
        logger.warning("PostgreSQL unavailable — persistence layer disabled: %s", e)
        _engine = None
        return None


def is_connected() -> bool:
    """Check whether the PostgreSQL engine is live."""
    if _engine is None:
        return False
    try:
        with _engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
