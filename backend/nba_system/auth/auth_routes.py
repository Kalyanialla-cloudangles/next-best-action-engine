"""
Authentication API routes — all under prefix /api/v1/auth
These are NEW routes only. No existing routes are modified.
"""
import logging
import os
import sys
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr

from nba_system.auth.auth_service import authenticate_user, hash_password
from nba_system.auth.dependencies import get_current_user, get_db
from nba_system.auth.jwt_utils import create_access_token, create_refresh_token, verify_token

logger = logging.getLogger(__name__)

auth_router = APIRouter()


# ── Pydantic schemas ─────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: dict


class RefreshRequest(BaseModel):
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class SignupRequest(BaseModel):
    full_name: str
    email: str
    password: str
    role: str = "RM"
    department: Optional[str] = None


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None


# ── Helper ───────────────────────────────────────────────────────────────────

def _ensure_db(db):
    """Raise 503 if the DB session is None (PostgreSQL unavailable)."""
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication requires PostgreSQL — please ensure the database is running.",
        )


def _ensure_db_path():
    backend_dir = os.path.normpath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
    )
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)


def _save_refresh_token(db, user_id: int, token: str):
    """Save refresh token to DB (fails silently)."""
    try:
        _ensure_db_path()
        from database.auth_models import RefreshToken
        from datetime import timedelta
        expires = datetime.now(tz=timezone.utc) + timedelta(days=7)
        rt = RefreshToken(
            user_id=user_id,
            token=token,
            expires_at=expires,
            revoked=False,
        )
        db.add(rt)
        db.commit()
    except Exception as e:
        logger.debug("Could not save refresh token: %s", e)


def _revoke_refresh_token(db, token: str):
    """Mark refresh token as revoked (fails silently)."""
    try:
        _ensure_db_path()
        from database.auth_models import RefreshToken
        rt = db.query(RefreshToken).filter(RefreshToken.token == token).first()
        if rt:
            rt.revoked = True
            db.commit()
    except Exception as e:
        logger.debug("Could not revoke refresh token: %s", e)


def _is_refresh_token_valid(db, token: str) -> bool:
    """Check DB that refresh token exists and is not revoked (defaults True if DB unavailable)."""
    try:
        _ensure_db_path()
        from database.auth_models import RefreshToken
        rt = db.query(RefreshToken).filter(
            RefreshToken.token == token,
            RefreshToken.revoked == False,
        ).first()
        return rt is not None
    except Exception:
        # If DB unavailable, trust the JWT signature alone
        return True


def _record_login(db, user_id: int, request: Request):
    """Record login history (fails silently)."""
    try:
        _ensure_db_path()
        from database.auth_models import LoginHistory
        ip = request.client.host if request.client else "unknown"
        ua = request.headers.get("user-agent", "")
        lh = LoginHistory(
            user_id=user_id,
            ip_address=ip,
            browser=ua[:255],
            status="success",
        )
        db.add(lh)
        db.commit()
    except Exception as e:
        logger.debug("Could not record login history: %s", e)


# ── Routes ───────────────────────────────────────────────────────────────────

@auth_router.post("/signup", response_model=LoginResponse, tags=["Authentication"])
async def signup(payload: SignupRequest, request: Request, db=Depends(get_db)):
    """Register a new employee account, then immediately log them in."""
    try:
        _ensure_db(db)
        _ensure_db_path()
        from database.models import User

        # Check if email already exists
        existing = db.query(User).filter(User.email == payload.email.strip().lower()).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists. Please log in.",
            )

        # Validate password strength
        if len(payload.password) < 8:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Password must be at least 8 characters long.",
            )

        # Create user
        new_user = User(
            full_name=payload.full_name.strip(),
            email=payload.email.strip().lower(),
            password_hash=hash_password(payload.password),
            role=payload.role,
            department=payload.department,
            status="active",
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        # Auto-login: issue tokens immediately
        token_data = {"sub": str(new_user.id), "email": new_user.email, "role": new_user.role}
        access_token = create_access_token(token_data)
        refresh_token_str = create_refresh_token(token_data)

        _save_refresh_token(db, new_user.id, refresh_token_str)
        _record_login(db, new_user.id, request)

        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token_str,
            user={
                "id": new_user.id,
                "email": new_user.email,
                "full_name": new_user.full_name,
                "role": new_user.role,
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Signup error: %s", e, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable. Please ensure PostgreSQL is running.",
        )


@auth_router.post("/login", response_model=LoginResponse, tags=["Authentication"])
async def login(payload: LoginRequest, request: Request, db=Depends(get_db)):
    """Authenticate with email + password, returns access + refresh tokens."""
    try:
        _ensure_db(db)
        user = authenticate_user(db, payload.email, payload.password)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

        token_data = {"sub": str(user.id), "email": user.email, "role": user.role}
        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)

        _save_refresh_token(db, user.id, refresh_token)
        _record_login(db, user.id, request)

        # Update last_login if column exists
        try:
            user.last_login = datetime.now(tz=timezone.utc)
            db.commit()
        except Exception:
            pass

        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user={
                "id": user.id,
                "email": user.email,
                "full_name": user.full_name,
                "role": user.role,
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Login error: %s", e, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable. Please ensure PostgreSQL is running.",
        )


@auth_router.post("/logout", tags=["Authentication"])
async def logout(payload: LogoutRequest, db=Depends(get_db)):
    """Revoke the refresh token."""
    _ensure_db(db)
    if payload.refresh_token:
        _revoke_refresh_token(db, payload.refresh_token)
    return {"message": "Logged out successfully"}


@auth_router.post("/refresh", tags=["Authentication"])
async def refresh_token(payload: RefreshRequest, db=Depends(get_db)):
    """Exchange a valid refresh token for a new access token."""
    _ensure_db(db)
    token_payload = verify_token(payload.refresh_token)
    if token_payload is None or token_payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    if not _is_refresh_token_valid(db, payload.refresh_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked",
        )

    token_data = {
        "sub": token_payload["sub"],
        "email": token_payload["email"],
        "role": token_payload["role"],
    }
    new_access_token = create_access_token(token_data)
    return {"access_token": new_access_token, "token_type": "bearer"}


@auth_router.get("/me", tags=["Authentication"])
async def get_me(current_user=Depends(get_current_user)):
    """Return the currently authenticated user's info."""
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
    }


@auth_router.put("/change-password", tags=["Authentication"])
async def change_password(
    payload: ChangePasswordRequest,
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    """Change the current user's password."""
    _ensure_db(db)
    from nba_system.auth.auth_service import verify_password
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password changed successfully"}
