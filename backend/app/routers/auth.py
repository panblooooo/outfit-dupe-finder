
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
from ..services.email_service import send_verification_email


router = APIRouter(
    prefix="/auth",
    tags=["Autentikasi"]
)

security = HTTPBearer(auto_error=False)

PASSWORD_ITERATIONS = 310_000
SESSION_DAYS = 7
VERIFICATION_HOURS = 24
RESEND_COOLDOWN_SECONDS = 60


# =========================
# REQUEST SCHEMAS
# =========================

class RegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=20, max_length=200)


class ResendVerificationRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)


# =========================
# TIME HELPERS
# =========================

def utc_now_naive():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def normalize_datetime(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value.astimezone(
            timezone.utc
        ).replace(tzinfo=None)

    return value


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


# =========================
# TOKEN HASHING
# =========================

def hash_token(token: str) -> str:
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


# =========================
# EMAIL VALIDATION
# =========================

def normalize_email(email: str) -> str:
    normalized = email.strip().lower()

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        normalized
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Format email tidak valid"
        )

    return normalized


# =========================
# EMAIL VERIFICATION HELPER
# =========================

def create_verification_token(user: models.User) -> str:
    token = secrets.token_urlsafe(32)

    user.email_verification_token_hash = hash_token(token)

    user.email_verification_expires_at = (
        utc_now_naive()
        + timedelta(hours=VERIFICATION_HOURS)
    )

    return token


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

    expires_at = normalize_datetime(user_session.expires_at)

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

    if not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email belum diverifikasi"
        )

    # Periksa masa berlaku Premium.
    if user.plan == "premium" and user.premium_until:
        premium_until = normalize_datetime(
            user.premium_until
        )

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
    email = normalize_email(payload.email)

    existing_user = db.scalar(
        select(models.User).where(
            models.User.email == email
        )
    )

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email sudah terdaftar"
        )

    user = models.User(
        email=email,
        password_hash=hash_password(payload.password),
        plan="free",
        is_active=True,
        email_verified=False
    )

    verification_token = create_verification_token(user)

    db.add(user)

    try:
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email sudah terdaftar"
        )

    # Email dikirim setelah data berhasil disimpan.
    try:
        send_verification_email(
            user.email,
            verification_token
        )

    except Exception:
        # Akun tetap tersimpan dalam status belum terverifikasi.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Akun berhasil dibuat, tetapi email verifikasi "
                "gagal dikirim. Silakan coba kirim ulang."
            )
        )

    return {
        "message": (
            "Registrasi berhasil. Silakan periksa email "
            "untuk melakukan verifikasi."
        ),
        "user": {
            "id": user.id,
            "email": user.email,
            "plan": user.plan,
            "email_verified": user.email_verified
        }
    }


# =========================
# VERIFY EMAIL
# =========================

@router.post("/verify-email")
def verify_email(
    payload: VerifyEmailRequest,
    db: Session = Depends(get_db)
):
    token_hash = hash_token(payload.token)

    user = db.scalar(
        select(models.User).where(
            models.User.email_verification_token_hash == token_hash
        )
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token verifikasi tidak valid atau sudah digunakan"
        )

    if user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email sudah diverifikasi"
        )

    expires_at = user.email_verification_expires_at

    if not expires_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token verifikasi tidak memiliki masa berlaku"
        )

    expires_at = normalize_datetime(expires_at)

    if expires_at <= utc_now_naive():
        user.email_verification_token_hash = None
        user.email_verification_expires_at = None
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Tautan verifikasi sudah kedaluwarsa. "
                "Silakan minta tautan baru."
            )
        )

    user.email_verified = True
    user.email_verification_token_hash = None
    user.email_verification_expires_at = None

    db.commit()

    return {
        "message": "Email berhasil diverifikasi. Silakan login.",
        "email_verified": True
    }


# =========================
# RESEND VERIFICATION EMAIL
# =========================

@router.post("/resend-verification")
def resend_verification(
    payload: ResendVerificationRequest,
    db: Session = Depends(get_db)
):
    email = normalize_email(payload.email)

    user = db.scalar(
        select(models.User).where(
            models.User.email == email
        )
    )

    # Pesan dibuat umum agar keberadaan akun tidak mudah ditebak.
    if not user or user.email_verified:
        return {
            "message": (
                "Apabila akun memerlukan verifikasi, "
                "tautan akan dikirim ke alamat email tersebut."
            )
        }

    now = utc_now_naive()

    old_expiry = user.email_verification_expires_at

    if old_expiry:
        old_expiry = normalize_datetime(old_expiry)

        # Waktu kirim sebelumnya diperkirakan dari masa berlaku token.
        previous_sent_at = (
            old_expiry - timedelta(hours=VERIFICATION_HOURS)
        )

        elapsed = (now - previous_sent_at).total_seconds()

        if elapsed < RESEND_COOLDOWN_SECONDS:
            remaining = max(
                1,
                int(RESEND_COOLDOWN_SECONDS - elapsed)
            )

            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    f"Tunggu {remaining} detik sebelum "
                    "meminta email verifikasi kembali."
                )
            )

    verification_token = create_verification_token(user)

    db.commit()

    try:
        send_verification_email(
            user.email,
            verification_token
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email verifikasi gagal dikirim. Silakan coba lagi."
        )

    return {
        "message": "Email verifikasi berhasil dikirim ulang."
    }


# =========================
# LOGIN
# =========================

@router.post("/login")
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db)
):
    email = normalize_email(payload.email)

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

    if not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Email belum diverifikasi. "
                "Silakan periksa inbox atau kirim ulang "
                "tautan verifikasi."
            )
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
            "plan": user.plan,
            "email_verified": user.email_verified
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
        "email_verified": user.email_verified,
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
            status_code=status.HTTP_401_UNAUTHORIZED,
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
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesi login tidak ditemukan"
        )

    db.delete(user_session)
    db.commit()

    return {
        "message": "Logout berhasil"
    }
