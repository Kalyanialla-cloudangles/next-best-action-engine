"""
SQLAlchemy session factory.
All callers must handle None engine gracefully — the app continues without PostgreSQL.
"""
import logging
from contextlib import contextmanager
from typing import Generator, Optional

from sqlalchemy.orm import Session, sessionmaker

from database.connection import get_engine

logger = logging.getLogger(__name__)

_SessionLocal: Optional[sessionmaker] = None  # type: ignore[type-arg]


def get_session_factory() -> Optional[sessionmaker]:  # type: ignore[type-arg]
    global _SessionLocal
    engine = get_engine()
    if engine is None:
        return None
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    return _SessionLocal


@contextmanager
def get_db_session() -> Generator[Optional[Session], None, None]:
    """
    Context manager that yields a DB session or None if PostgreSQL is unavailable.
    Usage:
        with get_db_session() as db:
            if db is None:
                return  # PostgreSQL not available, skip persistence
            ...
    """
    factory = get_session_factory()
    if factory is None:
        yield None
        return

    session: Session = factory()
    try:
        yield session
        session.commit()
    except Exception as exc:
        session.rollback()
        logger.warning("DB session rolled back: %s", exc)
        raise
    finally:
        session.close()
