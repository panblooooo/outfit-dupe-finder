
import hashlib
import hmac
import math
import os

from datetime import datetime, timedelta, timezone

from sqlalchemy import case, delete
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from .. import models


DEFAULT_LIMIT = 20
DEFAULT_WINDOW_SECONDS = 10 * 60


def get_client_fingerprint(request) -> str:
    """Buat fingerprint IP tanpa menyimpan alamat IP mentah di database."""
    client_ip = request.client.host if request.client else "unknown"

    # Vercel menimpa X-Forwarded-For dengan IP publik klien.
    # Di luar Vercel, gunakan alamat peer dari koneksi ASGI agar header
    # yang dikirim bebas oleh klien tidak dapat dipakai untuk mengganti identitas.
    if os.getenv("VERCEL") == "1":
        forwarded_ip = (
            request.headers.get("x-vercel-forwarded-for")
            or request.headers.get("x-forwarded-for")
        )
        if forwarded_ip:
            client_ip = forwarded_ip.split(",", 1)[0].strip()

    secret = (
        os.getenv("AI_SEARCH_RATE_LIMIT_SECRET")
        or os.getenv("GROQ_API_KEY")
        or "outfit-dupe-finder-ai-search"
    )

    return hmac.new(
        secret.encode("utf-8"),
        client_ip.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def consume_ai_search_request(
    db,
    client_key: str,
    *,
    limit: int = DEFAULT_LIMIT,
    window_seconds: int = DEFAULT_WINDOW_SECONDS,
    now: datetime | None = None,
) -> int | None:
    """
    Catat satu pemakaian secara atomik dan kembalikan waktu tunggu (detik)
    jika kuota sudah habis. Mendukung SQLite lokal dan PostgreSQL Neon.
    """
    current_time = now or datetime.now(timezone.utc)
    if current_time.tzinfo is not None:
        current_time = current_time.astimezone(timezone.utc).replace(tzinfo=None)

    cutoff = current_time - timedelta(seconds=window_seconds)
    rate_limit_model = models.AISearchRateLimit
    dialect = db.get_bind().dialect.name

    if dialect == "postgresql":
        insert = postgres_insert
    elif dialect == "sqlite":
        insert = sqlite_insert
    else:
        raise RuntimeError(
            f"Database {dialect} belum didukung untuk pembatasan AI Smart Search."
        )

    statement = insert(rate_limit_model).values(
        client_key=client_key,
        window_started_at=current_time,
        request_count=1,
    )

    window_expired = rate_limit_model.window_started_at <= cutoff
    statement = statement.on_conflict_do_update(
        index_elements=[rate_limit_model.client_key],
        set_={
            "window_started_at": case(
                (window_expired, current_time),
                else_=rate_limit_model.window_started_at,
            ),
            "request_count": case(
                (window_expired, 1),
                else_=rate_limit_model.request_count + 1,
            ),
        },
    ).returning(rate_limit_model.request_count)

    try:
        request_count = db.execute(statement).scalar_one()

        # Bersihkan fingerprint yang sudah lama tidak aktif ketika sebuah
        # fingerprint baru memulai jendela kuotanya.
        if request_count == 1:
            db.execute(
                delete(rate_limit_model).where(
                    rate_limit_model.window_started_at
                    < current_time - timedelta(days=1)
                )
            )

        db.commit()
    except Exception:
        db.rollback()
        raise

    if request_count <= limit:
        return None

    record = db.get(rate_limit_model, client_key)
    if not record:
        return window_seconds

    reset_at = record.window_started_at + timedelta(seconds=window_seconds)
    remaining = (reset_at - current_time).total_seconds()
    return max(1, math.ceil(remaining))
