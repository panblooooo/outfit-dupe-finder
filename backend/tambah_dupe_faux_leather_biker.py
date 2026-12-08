"""Tambah tiga kandidat dupe untuk Zara Premium Faux Leather Biker Jacket (ID 8).

Letakkan file ini di folder backend, sejajar dengan sql_app.db, lalu jalankan:
    python tambah_dupe_faux_leather_biker.py

Skrip idempotent: aman dijalankan ulang. Produk, atribut, relasi atribut,
dan mapping rekomendasi yang sama tidak dibuat berulang kali.
Gambar dibiarkan NULL sampai aset gambar final tersedia.

Catatan klasifikasi:
- PU leather / faux synthetic leather dinormalisasi menjadi "kulit imitasi".
- "regular" pada dua model Ramones adalah klasifikasi internal dari
  ukuran/model standar listing, bukan label fit resmi penjual.
- Pada JNK x BINBIN, atribut fit tidak diisi karena detail potongannya tidak
  cukup jelas pada listing; style dicatat casual sesuai deskripsi produk.
"""

from pathlib import Path
import sqlite3
from typing import Any

DB_PATH = Path(__file__).with_name("sql_app.db")
REFERENCE_PRODUCT_ID = 8
CATEGORY_ID = 4  # Outer

PRODUCTS: list[dict[str, Any]] = [
    {
        "brand_lokal": "Dhiie's Jacket",
        "nama_produk": "Jaket Wanita Ramones Coklat Tua",
        "harga": 265_000,
        "product_url": (
            "https://www.blibli.com/p/jaket-wanita-ramones-terbaru-"
            "jaket-kulit-wanita-casual-dhiie-s-jacket/"
            "is--HEJ-70002-00212-00008"
        ),
        "attributes": {
            "warna": "cokelat tua",
            "bahan": "kulit imitasi",
            "fit": "regular",
            "style": "biker",
        },
    },
    {
        "brand_lokal": "JAKET KOELIT",
        "nama_produk": "Jaket Kulit Wanita Ramones Model Terbaru Style",
        "harga": 265_000,
        "product_url": (
            "https://www.blibli.com/p/jaket-kulit-wanita-ramones-"
            "model-terbaru-style/is--HEJ-70002-00014-00002"
        ),
        "attributes": {
            "warna": "hitam",
            "bahan": "kulit imitasi",
            "fit": "regular",
            "style": "biker",
        },
    },
    {
        "brand_lokal": "JNK x BINBIN",
        "nama_produk": "Jaket Kulit Wanita Faux Synthetic Leather Cokelat",
        "harga": 269_000,
        "product_url": (
            "https://shopee.co.id/"
            "SIAPKIRIM-JNK-x-BINBIN-Jaket-Kulit-Wanita-Coklat-Hitam-"
            "Faux-Synthetic-Leather-Jacket-Kasual-Lembut-"
            "i.1579898332.42118475272"
        ),
        "attributes": {
            "warna": "cokelat",
            "bahan": "kulit imitasi",
            "style": "casual",
        },
    },
]


def get_or_create_attribute(
    conn: sqlite3.Connection,
    tipe: str,
    nilai: str,
) -> int:
    row = conn.execute(
        """SELECT id FROM attributes
           WHERE tipe_atribut = ? AND LOWER(nilai_atribut) = LOWER(?)
           ORDER BY id LIMIT 1""",
        (tipe, nilai),
    ).fetchone()
    if row:
        return int(row[0])

    cursor = conn.execute(
        "INSERT INTO attributes (tipe_atribut, nilai_atribut, bobot) "
        "VALUES (?, ?, 0)",
        (tipe, nilai),
    )
    return int(cursor.lastrowid)


def get_or_create_dupe(
    conn: sqlite3.Connection,
    item: dict[str, Any],
) -> tuple[int, str]:
    row = conn.execute(
        """SELECT id FROM dupe_products
           WHERE product_url = ?
              OR (brand_lokal = ? AND nama_produk = ?)
           ORDER BY id LIMIT 1""",
        (item["product_url"], item["brand_lokal"], item["nama_produk"]),
    ).fetchone()

    if row:
        dupe_id = int(row[0])
        conn.execute(
            """UPDATE dupe_products
               SET brand_lokal = ?, nama_produk = ?, harga = ?,
                   category_id = ?, product_url = ?
               WHERE id = ?""",
            (
                item["brand_lokal"],
                item["nama_produk"],
                item["harga"],
                CATEGORY_ID,
                item["product_url"],
                dupe_id,
            ),
        )
        return dupe_id, "sudah ada / diperbarui"

    cursor = conn.execute(
        """INSERT INTO dupe_products
           (brand_lokal, nama_produk, harga, affiliate_url,
            product_url, category_id, image_url)
           VALUES (?, ?, ?, NULL, ?, ?, NULL)""",
        (
            item["brand_lokal"],
            item["nama_produk"],
            item["harga"],
            item["product_url"],
            CATEGORY_ID,
        ),
    )
    return int(cursor.lastrowid), "ditambahkan"


def ensure_product_attribute(
    conn: sqlite3.Connection,
    dupe_id: int,
    attribute_id: int,
) -> None:
    exists = conn.execute(
        """SELECT 1 FROM product_attributes
           WHERE product_type = 'dupe'
             AND product_id = ?
             AND attribute_id = ?
           LIMIT 1""",
        (dupe_id, attribute_id),
    ).fetchone()
    if not exists:
        conn.execute(
            """INSERT INTO product_attributes
               (product_type, product_id, attribute_id)
               VALUES ('dupe', ?, ?)""",
            (dupe_id, attribute_id),
        )


def main() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database tidak ditemukan: {DB_PATH}. "
            "Letakkan skrip di folder backend, sejajar dengan sql_app.db."
        )

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        reference = conn.execute(
            "SELECT id, nama_produk, category_id "
            "FROM high_end_products WHERE id = ?",
            (REFERENCE_PRODUCT_ID,),
        ).fetchone()
        if not reference:
            raise RuntimeError("Produk acuan Zara Faux Leather Biker Jacket ID 8 tidak ditemukan.")
        if int(reference[2]) != CATEGORY_ID:
            raise RuntimeError(
                f"Kategori produk acuan ID 8 adalah {reference[2]}, "
                f"bukan Outer (category_id={CATEGORY_ID})."
            )

        results: list[tuple[int, dict[str, Any], str]] = []
        with conn:
            for item in PRODUCTS:
                dupe_id, status = get_or_create_dupe(conn, item)

                for tipe, nilai in item["attributes"].items():
                    attribute_id = get_or_create_attribute(conn, tipe, nilai)
                    ensure_product_attribute(conn, dupe_id, attribute_id)

                conn.execute(
                    """INSERT OR IGNORE INTO dupe_recommendations
                       (high_end_product_id, dupe_product_id)
                       VALUES (?, ?)""",
                    (REFERENCE_PRODUCT_ID, dupe_id),
                )
                results.append((dupe_id, item, status))

        total = conn.execute(
            """SELECT COUNT(*) FROM dupe_recommendations
               WHERE high_end_product_id = ?""",
            (REFERENCE_PRODUCT_ID,),
        ).fetchone()[0]

        print(f"Produk acuan: {reference[1]} (ID {REFERENCE_PRODUCT_ID})")
        print("Data dupe yang ditambahkan/diperiksa:")
        for dupe_id, item, status in results:
            print(
                f"- ID {dupe_id}: {item['brand_lokal']} | "
                f"{item['nama_produk']} | Rp{item['harga']:,} ({status})"
            )
        print(f"\nTotal dupe aktif terpetakan ke produk ID 8: {total}")
        print("Catatan: image_url masih NULL; gambar dapat ditambahkan kemudian.")

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
