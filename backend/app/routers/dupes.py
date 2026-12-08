
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..services.catalog import attrs_of, all_attribute_pairs
from ..services.similarity import build_vocab, find_dupes
from .auth import get_current_user


router = APIRouter(
    prefix="/products",
    tags=["RF-004 sampai RF-007 Pencarian Dupe"]
)


LABEL = {
    "bahan": "Bahan",
    "warna": "Warna",
    "fit": "Potongan",
    "style": "Style"
}


def build_comparison(ref_attrs, dupe_attrs):
    """Matriks perbandingan atribut produk referensi dan dupe."""
    rows = []

    for tipe, label in LABEL.items():
        ref_values = sorted(ref_attrs.get(tipe, []))
        dupe_values = sorted(dupe_attrs.get(tipe, []))

        rows.append({
            "atribut": label,
            "referensi": ", ".join(ref_values),
            "dupe": ", ".join(dupe_values),
            "sama": ref_values == dupe_values
        })

    return rows


@router.get("/{product_id}/dupes")
def get_dupes(
    product_id: int,
    max_price: int = Query(..., gt=0),
    limit: int = Query(5, ge=1, le=5),
    min_score: float = Query(0.5, ge=0, le=1),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # =========================
    # AMBIL PRODUK REFERENSI
    # =========================

    ref = db.get(models.HighEndProduct, product_id)

    if not ref:
        raise HTTPException(
            status_code=404,
            detail="Produk referensi tidak ditemukan"
        )

    if max_price >= ref.harga:
        raise HTTPException(
            status_code=422,
            detail="max_price harus lebih kecil dari harga produk referensi"
        )

    # =========================
    # BATAS REKOMENDASI FREEMIUM
    # =========================

    max_recommendations = (
        5 if current_user.plan == "premium" else 2
    )

    # Pengguna tidak dapat melewati batas paket
    # hanya dengan mengubah parameter API.
    effective_limit = min(
        limit,
        max_recommendations
    )

    # =========================
    # AMBIL PRODUK DUPE TERPETAKAN
    # =========================

    D = models.DupeProduct
    R = models.DupeRecommendation

    cands = db.scalars(
        select(D)
        .join(R, R.dupe_product_id == D.id)
        .where(
            R.high_end_product_id == ref.id,
            D.category_id == ref.category_id,
            D.harga < ref.harga,
            D.harga <= max_price
        )
    ).all()

    # =========================
    # AMBIL ATRIBUT KANDIDAT
    # =========================

    pool = [
        (candidate, attrs_of(db, "dupe", candidate.id))
        for candidate in cands
    ]

    attr_map = {
        candidate.id: attrs
        for candidate, attrs in pool
    }

    # Atribut produk referensi
    ref_attrs = attrs_of(db, "high_end", ref.id)

    # =========================
    # HITUNG COSINE SIMILARITY
    # =========================

    vocab = build_vocab(all_attribute_pairs(db))

    ranked = find_dupes(
        ref_attrs,
        pool,
        vocab,
        limit=effective_limit,
        min_score=min_score
    )

    # =========================
    # SUSUN HASIL REKOMENDASI
    # =========================

    results = []

    for rank, (score, candidate) in enumerate(ranked, 1):
        candidate_attrs = attr_map[candidate.id]

        price_diff = ref.harga - candidate.harga

        results.append({
            "rank": rank,
            "id": candidate.id,
            "brand_lokal": candidate.brand_lokal,
            "nama_produk": candidate.nama_produk,
            "harga": candidate.harga,
            "image_url": candidate.image_url,

            # URL produk biasa, bukan link affiliate.
            "product_url": candidate.product_url,

            "attributes": candidate_attrs,

            "similarity": {
                "score": score,
                "percent": round(score * 100)
            },

            "price_diff": {
                "nominal": price_diff,
                "persen": round(
                    (price_diff / ref.harga) * 100
                )
            },

            "comparison": build_comparison(
                ref_attrs,
                candidate_attrs
            )
        })

    # =========================
    # SIMPAN RIWAYAT PENCARIAN PREMIUM
    # =========================

    if current_user.plan == "premium":
        history = models.UserSearchHistory(
            user_id=current_user.id,
            high_end_product_id=ref.id,
            max_price=max_price,
            result_count=len(results)
        )

        db.add(history)
        db.commit()
        
        
    # =========================
    # RESPONSE
    # =========================

    return {
        "data": {
            "reference": {
                "id": ref.id,
                "nama_produk": ref.nama_produk,
                "harga": ref.harga,
                "attributes": ref_attrs
            },
            "results": results
        },
        "meta": {
            "count": len(results),
            "max_price": max_price,
            "limit": effective_limit,
            "requested_limit": limit,
            "max_recommendations": max_recommendations,
            "plan": current_user.plan,
            "min_score": min_score
        }
    }
