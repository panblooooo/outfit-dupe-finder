
import hashlib
import hmac
import os
import uuid

from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..routers.auth import get_current_user
from ..services.midtrans_service import (
    create_snap_transaction,
    PREMIUM_PRICE,
    PREMIUM_DURATION_DAYS,
)


router = APIRouter(
    prefix="/payments",
    tags=["Pembayaran"]
)


# ==================================
# CONFIGURATION
# ==================================

FRONTEND_RETURN_URL = os.getenv(
    "FRONTEND_RETURN_URL",
    "http://localhost:5173/"
)


# ==================================
# HELPER FUNCTIONS
# ==================================

def utc_now_naive():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def normalize_datetime(value):
    if value is None:
        return None

    if value.tzinfo is not None:
        return value.astimezone(
            timezone.utc
        ).replace(tzinfo=None)

    return value


def verify_midtrans_signature(payload: dict) -> bool:
    """
    Verifikasi signature notifikasi Midtrans.

    Formula:
    SHA512(
        order_id
        + status_code
        + gross_amount
        + Signature Secret Key
    )
    """

    signature_secret = os.getenv(
        "MIDTRANS_SIGNATURE_KEY"
    )

    if not signature_secret:
        raise RuntimeError(
            "MIDTRANS_SIGNATURE_KEY belum dikonfigurasi."
        )

    order_id = str(payload.get("order_id", ""))
    status_code = str(payload.get("status_code", ""))
    gross_amount = str(payload.get("gross_amount", ""))
    received_signature = str(
        payload.get("signature_key", "")
    )

    if not all([
        order_id,
        status_code,
        gross_amount,
        received_signature
    ]):
        return False

    signature_input = (
        order_id
        + status_code
        + gross_amount
        + signature_secret
    )

    expected_signature = hashlib.sha512(
        signature_input.encode("utf-8")
    ).hexdigest()

    return hmac.compare_digest(
        expected_signature,
        received_signature
    )


# ==================================
# CREATE PAYMENT
# ==================================

@router.post("/create")
def create_payment(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order_id = (
        f"ODF-{user.id}-{uuid.uuid4().hex}"
    )

    payment = models.PaymentTransaction(
        user_id=user.id,
        order_id=order_id,
        gross_amount=PREMIUM_PRICE,
        status="pending"
    )

    db.add(payment)
    db.commit()
    db.refresh(payment)

    try:
        snap_result = create_snap_transaction(
            order_id=order_id,
            customer_email=user.email
        )

        payment.snap_token = snap_result["token"]
        payment.redirect_url = snap_result["redirect_url"]

        db.commit()
        db.refresh(payment)

    except Exception:
        db.rollback()

        failed_payment = db.scalar(
            select(models.PaymentTransaction).where(
                models.PaymentTransaction.order_id == order_id
            )
        )

        if failed_payment:
            failed_payment.status = "creation_failed"
            db.commit()

        raise HTTPException(
            status_code=502,
            detail=(
                "Gagal membuat transaksi pembayaran. "
                "Silakan coba lagi."
            )
        )

    return {
        "message": "Transaksi berhasil dibuat",
        "order_id": payment.order_id,
        "gross_amount": payment.gross_amount,
        "snap_token": payment.snap_token,
        "redirect_url": payment.redirect_url
    }


# ==================================
# MIDTRANS NOTIFICATION WEBHOOK
# ==================================

@router.post("/notification")
def payment_notification(
    payload: dict,
    db: Session = Depends(get_db)
):
    # 1. Verifikasi signature.

    try:
        signature_valid = verify_midtrans_signature(
            payload
        )

    except RuntimeError:
        raise HTTPException(
            status_code=500,
            detail="Signature Secret Key belum dikonfigurasi."
        )

    if not signature_valid:
        raise HTTPException(
            status_code=403,
            detail="Signature notifikasi tidak valid."
        )

    # 2. Ambil informasi transaksi.

    order_id = str(payload.get("order_id", ""))
    status_code = str(payload.get("status_code", ""))
    gross_amount = str(payload.get("gross_amount", ""))

    transaction_status = str(
        payload.get("transaction_status", "")
    ).lower()

    fraud_status = str(
        payload.get("fraud_status", "")
    ).lower()

    transaction_id = payload.get("transaction_id")
    payment_type = payload.get("payment_type")

    # 3. Cari transaksi.

    payment = db.scalar(
        select(models.PaymentTransaction).where(
            models.PaymentTransaction.order_id == order_id
        )
    )

    if not payment:
        raise HTTPException(
            status_code=404,
            detail="Transaksi tidak ditemukan."
        )

    # 4. Verifikasi nominal.

    try:
        received_amount = Decimal(gross_amount)
        expected_amount = Decimal(payment.gross_amount)

    except (InvalidOperation, ValueError):
        raise HTTPException(
            status_code=400,
            detail="Nominal pembayaran tidak valid."
        )

    if received_amount != expected_amount:
        raise HTTPException(
            status_code=400,
            detail="Nominal pembayaran tidak sesuai."
        )

    # 5. Cegah pemrosesan ulang pembayaran sukses.

    if payment.paid_at is not None:
        return {
            "message": "Transaksi sudah diproses sebelumnya.",
            "order_id": order_id
        }

    # 6. Tentukan keberhasilan pembayaran.
    #
    # Settlement: pembayaran sudah diselesaikan.
    # Capture: harus memiliki fraud_status accept.

    is_success = (
        status_code == "200"
        and (
            transaction_status == "settlement"
            or (
                transaction_status == "capture"
                and fraud_status == "accept"
            )
        )
    )

    now = utc_now_naive()

    # 7. Cari pengguna.

    user = db.get(
        models.User,
        payment.user_id
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="Pengguna transaksi tidak ditemukan."
        )

    # 8. Siapkan perubahan transaksi.

    payment_update = {
        "transaction_id": transaction_id,
        "payment_type": payment_type,
        "fraud_status": fraud_status or None,
        "status": transaction_status or "unknown",
        "updated_at": now
    }

    if is_success:
        payment_update["paid_at"] = now

    # 9. Update transaksi secara kondisional.
    #
    # Mencegah webhook ganda mengaktifkan Premium
    # untuk order yang sama.

    result = db.execute(
        update(models.PaymentTransaction)
        .where(
            models.PaymentTransaction.id == payment.id,
            models.PaymentTransaction.paid_at.is_(None)
        )
        .values(**payment_update)
    )

    if result.rowcount == 0:
        db.rollback()

        return {
            "message": "Transaksi sudah diproses sebelumnya.",
            "order_id": order_id
        }

    # 10. Aktifkan Premium setelah pembayaran valid.

    if is_success:
        current_premium_until = normalize_datetime(
            user.premium_until
        )

        if (
            user.plan == "premium"
            and current_premium_until
            and current_premium_until > now
        ):
            start_date = current_premium_until
        else:
            start_date = now

        user.plan = "premium"

        user.premium_until = (
            start_date
            + timedelta(days=PREMIUM_DURATION_DAYS)
        )

    # 11. Simpan seluruh perubahan.

    db.commit()

    return {
        "message": "Notifikasi pembayaran berhasil diproses.",
        "order_id": order_id,
        "transaction_status": transaction_status,
        "premium_activated": is_success
    }


# ==================================
# PAYMENT RETURN / REDIRECTION
# ==================================

@router.get("/return")
def payment_return(
    request: Request
):
    """
    Mengarahkan pengguna kembali ke frontend Vue
    setelah meninggalkan halaman checkout Midtrans.

    Status pembayaran tetap ditentukan oleh webhook,
    bukan oleh endpoint redirect ini.
    """

    allowed_parameters = [
        "order_id",
        "status_code",
        "transaction_status",
        "transaction_id",
        "action"
    ]

    query_parameters = {}

    for key in allowed_parameters:
        value = request.query_params.get(key)

        if value:
            query_parameters[key] = value

    target_url = FRONTEND_RETURN_URL

    if query_parameters:
        separator = (
            "&" if "?" in target_url else "?"
        )

        target_url += (
            separator
            + urlencode(query_parameters)
        )

    return RedirectResponse(
        url=target_url,
        status_code=302
    )
