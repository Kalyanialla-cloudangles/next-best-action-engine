"""
UserRepository — authentication preparation (no UI or route guards in this phase).
Includes bcrypt password hashing and JWT generation utilities.
"""
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from database.models import User

logger = logging.getLogger(__name__)

# ── Auth utilities ──────────────────────────────────────────────────────────


def _hash_password(plain: str) -> str:
    """Hash a plaintext password using bcrypt."""
    try:
        import bcrypt
        return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    except ImportError:
        logger.warning("bcrypt not installed — storing password as-is (unsafe)")
        return plain


def _verify_password(plain: str, hashed: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    try:
        import bcrypt
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except ImportError:
        return plain == hashed


def generate_jwt(user_id: int, email: str, role: str, secret: str = "nba-banking-secret", expires_hours: int = 24) -> str:
    """
    Generate a JWT token for the given user.
    For future auth use — no UI integration in this phase.
    """
    try:
        import jwt
        payload = {
            "sub": str(user_id),
            "email": email,
            "role": role,
            "iat": datetime.now(tz=timezone.utc),
            "exp": datetime.now(tz=timezone.utc) + timedelta(hours=expires_hours),
        }
        return jwt.encode(payload, secret, algorithm="HS256")
    except ImportError:
        logger.warning("PyJWT not installed — returning placeholder token")
        return f"token_{user_id}_{email}"


# ── Repository ──────────────────────────────────────────────────────────────

class UserRepository:

    def create(self, db: Session, data: Dict[str, Any]) -> User:
        password = data.pop("password", None)
        obj = User(**data)
        if password:
            obj.password_hash = _hash_password(password)
        db.add(obj)
        db.flush()
        return obj

    def update(self, db: Session, record_id: int, data: Dict[str, Any]) -> Optional[User]:
        obj = db.query(User).filter(User.id == record_id).first()
        if obj is None:
            return None
        password = data.pop("password", None)
        for k, v in data.items():
            setattr(obj, k, v)
        if password:
            obj.password_hash = _hash_password(password)
        db.flush()
        return obj

    def delete(self, db: Session, record_id: int) -> bool:
        obj = db.query(User).filter(User.id == record_id).first()
        if obj is None:
            return False
        db.delete(obj)
        db.flush()
        return True

    def get_by_id(self, db: Session, record_id: int) -> Optional[User]:
        return db.query(User).filter(User.id == record_id).first()

    def get_all(self, db: Session, limit: int = 100, offset: int = 0) -> List[User]:
        return db.query(User).offset(offset).limit(limit).all()

    def get_by_customer(self, db: Session, customer_id: str) -> Optional[User]:
        """Not applicable for users — returns None."""
        return None

    def get_by_email(self, db: Session, email: str) -> Optional[User]:
        return db.query(User).filter(User.email == email).first()

    def login(self, db: Session, email: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Verify credentials and return a JWT token dict.
        Returns None if credentials are invalid.
        For future auth use — no UI in this phase.
        """
        user = self.get_by_email(db, email)
        if user is None:
            return None
        if not _verify_password(password, user.password_hash):
            return None
        token = generate_jwt(user.id, user.email, user.role)
        return {
            "access_token": token,
            "token_type": "bearer",
            "user_id": user.id,
            "email": user.email,
            "role": user.role,
            "full_name": user.full_name,
        }


user_repository = UserRepository()
