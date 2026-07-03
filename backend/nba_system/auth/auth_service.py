"""
Authentication service — credential verification and password hashing.
"""
import logging
import os
import sys
from typing import Optional

logger = logging.getLogger(__name__)


def _ensure_db_path():
    backend_dir = os.path.normpath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
    )
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)


def hash_password(plain: str) -> str:
    """Hash a plaintext password with bcrypt."""
    import bcrypt
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    try:
        import bcrypt
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def authenticate_user(db, email: str, password: str) -> Optional[object]:
    """
    Authenticate by email + password.
    Returns the User ORM object on success, None on failure.
    """
    _ensure_db_path()
    try:
        from database.models import User
        user = db.query(User).filter(User.email == email).first()
        if user is None:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return user
    except Exception as e:
        logger.error("Authentication error: %s", e)
        return None
