"""Ganti kandidat JNK x BINBIN dengan jaket biker sintetis untuk Zara ID 8.

Letakkan file ini di folder backend, sejajar dengan sql_app.db, lalu jalankan:
    python tambah_pengganti_dupe_jaket_biker.py

Skrip idempotent: aman dijalankan ulang. Produk JNK x BINBIN tetap disimpan
sebagai data dupe, tetapi mapping rekomendasinya ke produk acuan ID 8 dilepas.
Produk pengganti ditambahkan/diperbarui dan dipetakan ke ID 8.

Sumber listing: Blibli, "Jaket Wanita Kulit Sintetis Bikers Motor".
Harga yang dicatat Rp318.400 pada saat pemeriksaan; harga dapat berubah.

Catatan kualitas data:
- Warna "cokelat tua", bahan PU-Leather, dan tipe biker mengikuti deskripsi listing.
- Atribut fit sengaja tidak diisi karena listing tidak memberi detail potongan.
- Listing berjudul jaket wanita, tetapi metadata kategori Blibli menandainya
  sebagai kategori Pria. Verifikasi varian/ukuran ke penjual sebelum pembelian.
- Brand diisi "No Brand" karena listing tidak mencantumkan merek.
"""

from pathlib import Path
import sqlite3
from typing import Any

DB_PATH = Path(__file__).with_name("sql_app.db")
REFERENCE_PRODUCT_ID = 8
CATEGORY_ID = 4  # Outer

OLD_PRODUCT = {
    "brand_lokal": "JNK x BINBIN",
    "nama_produk": "Jaket Kulit Wanita Faux Synthetic Leather Cokelat",
    "product_url": (
        "https://shopee.co.id/"
        "SIAPKIRIM-JNK-x-BINBIN-Jaket-Kulit-Wanita-Coklat-Hitam-"
        "Faux-Synthetic-Leather-Jacket-Kasual-Lembut-"
        "i.1579898332.42118475272"
    ),
}

REPLACEMENT: dict[str, Any] = {
    "brand_lokal": "No Brand",
    "nama_produk": "Jaket Wanita Kulit Sintetis Bikers Motor Cokelat Tua",
    "harga": 318_400,
    "product_url": (
        "https://www.blibli.com/p/jaket-wanita-kulit-sintetis-bikers-motor/"
        "ps--FAI-70123-01841"
    ),
    "attributes": {
        "warna": "cokelat tua",
        "bahan": "kulit imitasi",
        # Fit tidak dimasukkan karena tidak dinyatakan pada listing.
        "style": "biker",
    },
}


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

    cur = conn.execute(
        "INSERT INTO attributes (tipe_atribut, nilai_atribut, bobot) "
        "VALUES (?, ?, 0)",
        (tipe, nilai),
    )
    return int(cur.lastrowid)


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

    cur = conn.execute(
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
    return int(cur.lastrowid), "ditambahkan"


def ensure_product_attribute(
    conn: sqlite3.Connection,
    dupe_id: int,
    attribute_id: int,
) -> None:
    conn.execute(
        """INSERT OR IGNORE INTO product_attributes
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
            "SELECT id, nama_produk, category_id FROM high_end_products WHERE id = ?",
            (REFERENCE_PRODUCT_ID,),
        ).fetchone()
        if not reference:
            raise RuntimeError("Produk acuan Zara Faux Leather Biker Jacket ID 8 tidak ditemukan.")
        if int(reference[2]) != CATEGORY_ID:
            raise RuntimeError(
                f"Kategori produk acuan ID 8 adalah {reference[2]}, "
                f"bukan Outer (category_id={CATEGORY_ID})."
            )

        with conn:
            old_row = conn.execute(
                """SELECT id FROM dupe_products
                   WHERE product_url = ?
                      OR (brand_lokal = ? AND nama_produk = ?)
                   ORDER BY id LIMIT 1""",
                (OLD_PRODUCT["product_url"], OLD_PRODUCT["brand_lokal"], OLD_PRODUCT["nama_produk"]),
            ).fetchone()

            old_mapping_removed = False
            if old_row:
                cur = conn.execute(
                    """DELETE FROM dupe_recommendations
                       WHERE high_end_product_id = ? AND dupe_product_id = ?""",
                    (REFERENCE_PRODUCT_ID, int(old_row[0])),
                )
                old_mapping_removed = cur.rowcount > 0

            replacement_id, status = get_or_create_dupe(conn, REPLACEMENT)

            for tipe, nilai in REPLACEMENT["attributes"].items():
                attribute_id = get_or_create_attribute(conn, tipe, nilai)
                ensure_product_attribute(conn, replacement_id, attribute_id)

            conn.execute(
                """INSERT OR IGNORE INTO dupe_recommendations
                   (high_end_product_id, dupe_product_id)
                   VALUES (?, ?)""",
                (REFERENCE_PRODUCT_ID, replacement_id),
            )

        total = conn.execute(
            "SELECT COUNT(*) FROM dupe_recommendations WHERE high_end_product_id = ?",
            (REFERENCE_PRODUCT_ID,),
        ).fetchone()[0]

        print(f"Produk acuan: {reference[1]} (ID {REFERENCE_PRODUCT_ID})")
        print(
            "Mapping JNK x BINBIN:",
            "dilepas (data produk tetap disimpan)" if old_mapping_removed else "tidak ada / sudah dilepas",
        )
        print(
            f"Pengganti ID {replacement_id}: {REPLACEMENT['brand_lokal']} | "
            f"{REPLACEMENT['nama_produk']} | Rp{REPLACEMENT['harga']:,} ({status})"
        )
        print("Atribut yang dipetakan:", ", ".join(REPLACEMENT["attributes"].keys()))
        print("Atribut fit: tidak diisi (tidak tercantum di listing).")
        print(f"Total dupe aktif terpetakan ke produk ID 8: {total}")
        print("Catatan: image_url masih NULL jika belum ada gambar lokal.")

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
