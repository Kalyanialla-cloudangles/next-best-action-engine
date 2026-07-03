"""
FastAPI dependency — extracts and validates the JWT from the Authorization header.
Returns the current authenticated user or raises 401.
"""
import logging
import os
import sys
from types import SimpleNamespace
from typing import Generator, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from nba_system.auth.jwt_utils import verify_token

logger = logging.getLogger(__name__)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def _ensure_db_path():
    backend_dir = os.path.normpath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
    )
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)


def get_db() -> Generator[Optional[Session], None, None]:
    """
    FastAPI dependency — yields a live DB session or None if PostgreSQL is unavailable.
    Callers should handle None gracefully — the app runs in CSV-only mode.
    """
    _ensure_db_path()
    db: Optional[Session] = None
    try:
        from database.session import get_session_factory
        factory = get_session_factory()
        if factory is not None:
            db = factory()
    except Exception as exc:
        logger.error("DB dependency error: %s", exc)

    try:
        yield db
    finally:
        if db is not None:
            db.close()


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    """
    Validates the Bearer JWT and returns the User ORM object.
    Falls back to JWT-only validation when PostgreSQL is unavailable.
    Raises 401 if the token is missing, invalid, or expired.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials — please log in again.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = verify_token(token)
    if payload is None:
        raise credentials_exception

    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    # If DB unavailable, trust the JWT payload (signature already verified)
    if db is None:
        return SimpleNamespace(
            id=int(payload.get("sub", 0)),
            email=payload.get("email", ""),
            full_name=payload.get("full_name", payload.get("email", "")),
            role=payload.get("role", "RM"),
        )

    _ensure_db_path()
    try:
        from database.models import User
        user = db.query(User).filter(User.id == int(user_id)).first()
        if user is None:
            raise credentials_exception
        return user
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("get_current_user error: %s", exc)
        raise credentials_exception
