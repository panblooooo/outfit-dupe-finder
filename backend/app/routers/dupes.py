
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

SORT_OPTIONS = [
    "similarity_desc",
    "price_asc",
    "price_desc"
]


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


def matches_attribute(attrs, attribute, selected_value):
    """Periksa apakah produk memiliki nilai atribut yang dipilih."""
    if not selected_value:
        return True

    values = attrs.get(attribute, [])

    return selected_value.strip().casefold() in {
        value.strip().casefold()
        for value in values
    }


def sort_ranked_results(ranked, sort_by):
    """Urutkan hasil rekomendasi berdasarkan pilihan pengguna."""

    if sort_by == "price_asc":
        ranked.sort(
            key=lambda item: (
                item[1].harga,
                -item[0],
                item[1].id
            )
        )

    elif sort_by == "price_desc":
        ranked.sort(
            key=lambda item: (
                -item[1].harga,
                -item[0],
                item[1].id
            )
        )

    else:
        ranked.sort(
            key=lambda item: (
                -item[0],
                item[1].harga,
                item[1].id
            )
        )

    return ranked


@router.get("/{product_id}/dupes")
def get_dupes(
    product_id: int,
    max_price: int = Query(..., gt=0),
    limit: int = Query(5, ge=1, le=5),
    min_score: float = Query(0.5, ge=0, le=1),

    sort_by: str = Query("similarity_desc"),

    warna: str | None = Query(None, max_length=60),
    bahan: str | None = Query(None, max_length=60),
    fit: str | None = Query(None, max_length=60),
    style: str | None = Query(None, max_length=60),

    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # =========================
    # VALIDASI SORTING
    # =========================

    if sort_by not in SORT_OPTIONS:
        raise HTTPException(
            status_code=422,
            detail="Pilihan pengurutan tidak valid"
        )

    # =========================
    # AKSES FILTER PREMIUM
    # =========================

    selected_filters = {
        "warna": warna,
        "bahan": bahan,
        "fit": fit,
        "style": style
    }

    has_attribute_filter = any(
        value is not None and value.strip()
        for value in selected_filters.values()
    )

    has_advanced_filter = (
        has_attribute_filter
        or sort_by != "similarity_desc"
        or min_score != 0.5
    )

    if current_user.plan != "premium" and has_advanced_filter:
        raise HTTPException(
            status_code=403,
            detail="Filter lanjutan hanya tersedia untuk pengguna Premium"
        )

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

    effective_limit = min(
        limit,
        max_recommendations
    )

    # =========================
    # AMBIL PRODUK DUPE TERPETAKAN
    # =========================

    D = models.DupeProduct
    R = models.DupeRecommendation

    candidates = db.scalars(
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
        for candidate in candidates
    ]

    attr_map = {
        candidate.id: attrs
        for candidate, attrs in pool
    }

    # Pilihan filter diambil dari seluruh kandidat yang memenuhi
    # kategori dan batas harga, bukan hanya 5 hasil teratas.
    available_filters = {
        attribute: sorted({
            value
            for _, attrs in pool
            for value in attrs.get(attribute, [])
        })
        for attribute in LABEL
    }

    # =========================
    # FILTER ATRIBUT PREMIUM
    # =========================

    filtered_pool = [
        (candidate, attrs)
        for candidate, attrs in pool
        if all(
            matches_attribute(attrs, attribute, selected_value)
            for attribute, selected_value in selected_filters.items()
        )
    ]

    # =========================
    # HITUNG COSINE SIMILARITY
    # =========================

    ref_attrs = attrs_of(db, "high_end", ref.id)
    vocab = build_vocab(all_attribute_pairs(db))

    # Ambil seluruh hasil yang memenuhi min_score terlebih dahulu.
    # Pembatasan jumlah hasil dilakukan setelah proses pengurutan.
    ranked = find_dupes(
        ref_attrs,
        filtered_pool,
        vocab,
        limit=len(filtered_pool),
        min_score=min_score
    )

    # =========================
    # URUTKAN HASIL
    # =========================

    ranked = sort_ranked_results(ranked, sort_by)

    ranked = ranked[:effective_limit]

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
    # SIMPAN RIWAYAT PREMIUM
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
            "min_score": min_score,
            "sort_by": sort_by,
            "filters": selected_filters,
            "available_filters": available_filters
        }
    }
