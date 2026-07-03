"""
Auth-specific SQLAlchemy models — RefreshToken and LoginHistory.
These are in a separate file to avoid touching database/models.py.
"""
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, Column, DateTime, Integer, String, Text, func

from database.base import Base


class RefreshToken(Base):
    """Stores issued refresh tokens so they can be revoked on logout."""
    __tablename__ = "refresh_tokens"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    token = Column(Text, nullable=False, unique=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class LoginHistory(Base):
    """Records every login event for auditing."""
    __tablename__ = "login_history"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    login_time = Column(DateTime(timezone=True), server_default=func.now())
    logout_time = Column(DateTime(timezone=True), nullable=True)
    ip_address = Column(String(64), nullable=True)
    browser = Column(String(255), nullable=True)
    device = Column(String(255), nullable=True)
    status = Column(String(30), nullable=True, default="success")
