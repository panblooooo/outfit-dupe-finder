
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from .auth import get_current_user


router = APIRouter(
    prefix="/history",
    tags=["Riwayat Pencarian Premium"]
)


def require_premium(user: models.User):
    if user.plan != "premium":
        raise HTTPException(
            status_code=403,
            detail="Riwayat pencarian hanya tersedia untuk pengguna Premium"
        )


# =========================
# LIHAT RIWAYAT PENCARIAN
# =========================

@router.get("")
def get_history(
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user)
):
    require_premium(user)

    rows = db.execute(
        select(
            models.UserSearchHistory,
            models.HighEndProduct
        )
        .join(
            models.HighEndProduct,
            models.UserSearchHistory.high_end_product_id
            == models.HighEndProduct.id
        )
        .where(models.UserSearchHistory.user_id == user.id)
        .order_by(models.UserSearchHistory.created_at.desc())
    ).all()

    return {
        "data": [
            {
                "id": history.id,
                "product_id": product.id,
                "brand": product.brand,
                "nama_produk": product.nama_produk,
                "harga": product.harga,
                "image_url": product.image_url,
                "kategori": (
                    product.category.nama_kategori
                    if product.category else "Fashion"
                ),
                "max_price": history.max_price,
                "result_count": history.result_count,
                "created_at": history.created_at.isoformat()
            }
            for history, product in rows
        ],
        "meta": {
            "count": len(rows),
            "plan": user.plan
        }
    }


# =========================
# HAPUS SATU RIWAYAT
# =========================

@router.delete("/{history_id}")
def delete_history(
    history_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user)
):
    require_premium(user)

    history = db.scalar(
        select(models.UserSearchHistory).where(
            models.UserSearchHistory.id == history_id,
            models.UserSearchHistory.user_id == user.id
        )
    )

    if not history:
        raise HTTPException(
            status_code=404,
            detail="Riwayat pencarian tidak ditemukan"
        )

    db.delete(history)
    db.commit()

    return {
        "message": "Riwayat pencarian berhasil dihapus"
    }


# =========================
# HAPUS SEMUA RIWAYAT
# =========================

@router.delete("")
def clear_history(
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user)
):
    require_premium(user)

    result = db.execute(
        delete(models.UserSearchHistory).where(
            models.UserSearchHistory.user_id == user.id
        )
    )

    deleted_count = result.rowcount or 0
    db.commit()

    return {
        "message": "Seluruh riwayat pencarian berhasil dihapus",
        "deleted_count": deleted_count
    }
