
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from .auth import get_current_user


router = APIRouter(
    prefix="/wishlist",
    tags=["Wishlist Premium"]
)


def require_premium(user: models.User):
    if user.plan != "premium":
        raise HTTPException(
            status_code=403,
            detail="Fitur Wishlist hanya tersedia untuk pengguna Premium"
        )


# =========================
# LIHAT WISHLIST
# =========================

@router.get("")
def get_wishlist(
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user)
):
    require_premium(user)

    rows = db.execute(
        select(
            models.UserWishlist,
            models.DupeProduct
        )
        .join(
            models.DupeProduct,
            models.UserWishlist.dupe_product_id
            == models.DupeProduct.id
        )
        .where(models.UserWishlist.user_id == user.id)
        .order_by(models.UserWishlist.created_at.desc())
    ).all()

    return {
        "data": [
            {
                "id": wishlist.id,
                "dupe_product_id": product.id,
                "brand_lokal": product.brand_lokal,
                "nama_produk": product.nama_produk,
                "harga": product.harga,
                "image_url": product.image_url,
                "product_url": product.product_url,
                "created_at": wishlist.created_at.isoformat()
            }
            for wishlist, product in rows
        ],
        "meta": {
            "count": len(rows),
            "plan": user.plan
        }
    }


# =========================
# TAMBAH WISHLIST
# =========================

@router.post("/{dupe_product_id}")
def add_wishlist(
    dupe_product_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user)
):
    require_premium(user)

    product = db.get(
        models.DupeProduct,
        dupe_product_id
    )

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Produk dupe tidak ditemukan"
        )

    existing = db.scalar(
        select(models.UserWishlist).where(
            models.UserWishlist.user_id == user.id,
            models.UserWishlist.dupe_product_id == dupe_product_id
        )
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Produk sudah ada di Wishlist"
        )

    wishlist = models.UserWishlist(
        user_id=user.id,
        dupe_product_id=dupe_product_id
    )

    db.add(wishlist)
    db.commit()
    db.refresh(wishlist)

    return {
        "message": "Produk berhasil ditambahkan ke Wishlist",
        "id": wishlist.id,
        "dupe_product_id": product.id
    }


# =========================
# HAPUS WISHLIST
# =========================

@router.delete("/{dupe_product_id}")
def delete_wishlist(
    dupe_product_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user)
):
    require_premium(user)

    wishlist = db.scalar(
        select(models.UserWishlist).where(
            models.UserWishlist.user_id == user.id,
            models.UserWishlist.dupe_product_id == dupe_product_id
        )
    )

    if not wishlist:
        raise HTTPException(
            status_code=404,
            detail="Produk tidak ditemukan di Wishlist"
        )

    db.delete(wishlist)
    db.commit()

    return {
        "message": "Produk berhasil dihapus dari Wishlist"
    }
