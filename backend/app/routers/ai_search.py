
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..database import get_db
from ..services.ai_search import search_catalog_with_ai
from ..services.ai_search_rate_limit import (
    DEFAULT_LIMIT,
    DEFAULT_WINDOW_SECONDS,
    consume_ai_search_request,
    get_client_fingerprint,
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/products",
    tags=["AI Smart Search"],
)


class SmartSearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=120)


@router.post("/ai-search")
def ai_smart_search(
    payload: SmartSearchRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    query = payload.query.strip()
    if len(query) < 2:
        raise HTTPException(
            status_code=422,
            detail="Masukkan minimal 2 karakter untuk pencarian.",
        )

    # Pembatasan disimpan di database sehingga tetap berlaku lintas instance
    # serverless, bukan hanya selama satu proses backend hidup.
    try:
        retry_after = consume_ai_search_request(
            db,
            get_client_fingerprint(request),
            limit=DEFAULT_LIMIT,
            window_seconds=DEFAULT_WINDOW_SECONDS,
        )
    except Exception as exc:
        logger.exception(
            "Pemeriksaan kuota AI Smart Search gagal: %s",
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=503,
            detail="AI Smart Search sedang tidak tersedia. Silakan coba kembali.",
        ) from exc

    if retry_after:
        raise HTTPException(
            status_code=429,
            detail=(
                "Batas 20 pencarian AI dalam 10 menit tercapai. "
                "Silakan coba kembali setelah beberapa menit."
            ),
            headers={"Retry-After": str(retry_after)},
        )

    try:
        return search_catalog_with_ai(db, query)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        # Catat detail teknis di terminal backend, tanpa membuka credential
        # atau informasi internal kepada browser.
        logger.exception("AI Smart Search gagal: %s", type(exc).__name__)
        raise HTTPException(
            status_code=502,
            detail="AI Smart Search sedang tidak dapat memproses pencarian. Periksa konfigurasi GROQ_API_KEY dan log backend.",
        ) from exc
