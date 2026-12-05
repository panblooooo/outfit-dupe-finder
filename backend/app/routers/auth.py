
import hashlib
import re
import secrets

from datetime import datetime, timedelta, timezone

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status
)
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db


router = APIRouter(
    prefix="/auth",
    tags=["Autentikasi"]
)

security = HTTPBearer(auto_error=False)

PASSWORD_ITERATIONS = 310_000
SESSION_DAYS = 7


# =========================
# REQUEST SCHEMAS
# =========================

class RegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)


# =========================
# PASSWORD HASHING
# =========================

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_ITERATIONS
    )

    return (
        f"pbkdf2_sha256$"
        f"{PASSWORD_ITERATIONS}$"
        f"{salt.hex()}$"
        f"{hashed.hex()}"
    )


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations, salt_hex, expected_hash = (
            stored_hash.split("$")
        )

        if algorithm != "pbkdf2_sha256":
            return False

        calculated_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations)
        ).hex()

        return secrets.compare_digest(
            calculated_hash,
            expected_hash
        )

    except (ValueError, TypeError):
        return False


def hash_token(token: str) -> str:
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def utc_now_naive():
    return datetime.now(timezone.utc).replace(tzinfo=None)


# =========================
# AUTHENTICATION DEPENDENCY
# =========================

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db)
):
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Silakan login terlebih dahulu"
        )

    session_hash = hash_token(credentials.credentials)

    user_session = db.scalar(
        select(models.UserSession).where(
            models.UserSession.token_hash == session_hash
        )
    )

    if not user_session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesi login tidak valid"
        )

    now = utc_now_naive()

    expires_at = user_session.expires_at
    if expires_at.tzinfo is not None:
        expires_at = expires_at.astimezone(
            timezone.utc
        ).replace(tzinfo=None)

    if expires_at <= now:
        db.delete(user_session)
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesi login telah berakhir"
        )

    user = db.get(models.User, user_session.user_id)

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Akun tidak aktif atau tidak ditemukan"
        )

    # Periksa masa berlaku Premium.
    if user.plan == "premium" and user.premium_until:
        premium_until = user.premium_until

        if premium_until.tzinfo is not None:
            premium_until = premium_until.astimezone(
                timezone.utc
            ).replace(tzinfo=None)

        if premium_until <= now:
            user.plan = "free"
            user.premium_until = None
            db.commit()

    return user


# =========================
# REGISTER
# =========================

@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED
)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db)
):
    email = payload.email.strip().lower()

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email
    ):
        raise HTTPException(
            status_code=422,
            detail="Format email tidak valid"
        )

    existing_user = db.scalar(
        select(models.User).where(
            models.User.email == email
        )
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email sudah terdaftar"
        )

    user = models.User(
        email=email,
        password_hash=hash_password(payload.password),
        plan="free",
        is_active=True
    )

    db.add(user)

    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email sudah terdaftar"
        )

    return {
        "message": "Registrasi berhasil",
        "user": {
            "id": user.id,
            "email": user.email,
            "plan": user.plan
        }
    }


# =========================
# LOGIN
# =========================

@router.post("/login")
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db)
):
    email = payload.email.strip().lower()

    user = db.scalar(
        select(models.User).where(
            models.User.email == email
        )
    )

    if (
        not user
        or not verify_password(
            payload.password,
            user.password_hash
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email atau password salah"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Akun tidak aktif"
        )

    token = secrets.token_urlsafe(32)

    expires_at = (
        utc_now_naive()
        + timedelta(days=SESSION_DAYS)
    )

    user_session = models.UserSession(
        user_id=user.id,
        token_hash=hash_token(token),
        expires_at=expires_at
    )

    db.add(user_session)
    db.commit()

    return {
        "message": "Login berhasil",
        "access_token": token,
        "token_type": "bearer",
        "expires_at": expires_at.isoformat(),
        "user": {
            "id": user.id,
            "email": user.email,
            "plan": user.plan
        }
    }


# =========================
# CURRENT USER
# =========================

@router.get("/me")
def me(
    user: models.User = Depends(get_current_user)
):
    return {
        "id": user.id,
        "email": user.email,
        "plan": user.plan,
        "premium_until": (
            user.premium_until.isoformat()
            if user.premium_until
            else None
        )
    }


# =========================
# LOGOUT
# =========================

@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Token login tidak ditemukan"
        )

    user_session = db.scalar(
        select(models.UserSession).where(
            models.UserSession.token_hash
            == hash_token(credentials.credentials)
        )
    )

    if not user_session:
        raise HTTPException(
            status_code=401,
            detail="Sesi login tidak ditemukan"
        )

    db.delete(user_session)
    db.commit()

    return {
        "message": "Logout berhasil"
    }
