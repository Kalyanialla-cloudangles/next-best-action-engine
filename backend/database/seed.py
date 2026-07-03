"""
Optional seed utility — inserts default users if none exist.
Called only when database is available and table is empty.
"""
import logging

from database.session import get_db_session
from database.models import User
from database.repositories.user_repository import user_repository

logger = logging.getLogger(__name__)


def seed_default_users() -> None:
    """Create default users if the users table is empty."""
    try:
        with get_db_session() as db:
            if db is None:
                return
            count = db.query(User).count()
            if count == 0:
                # Default RM user (existing)
                user_repository.create(db, {
                    "full_name": "Priya Mehta",
                    "email": "priya.mehta@nba-banking.com",
                    "password": "ChangeMe123!",
                    "role": "RM",
                })
                # Default admin user
                user_repository.create(db, {
                    "full_name": "Admin User",
                    "email": "admin@nbabanking.com",
                    "password": "Admin@123",
                    "role": "ADMIN",
                })
                logger.info("Default users seeded (RM + Admin)")
    except Exception as exc:
        logger.warning("Seed failed (non-critical): %s", exc)
