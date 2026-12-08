"""Ganti kandidat dupe yang melewati batas harga untuk Uniqlo Ultra Light Down Jacket (ID 7).

Menonaktifkan mapping EIGER Women Beet River 1.0 Insulation dari rekomendasi
produk ID 7 (data produk dan atributnya tetap disimpan), lalu memastikan
ALLTREK Puffer Jacket ARMOUR Blue XL terdaftar sebagai penggantinya.

Jalankan dari folder backend:
    python tambah_pengganti_dupe_ultra_light_down.py

Skrip idempotent: aman dijalankan ulang dan tidak menggandakan produk,
atribut, relasi atribut, maupun mapping rekomendasi.
"""

from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).with_name("sql_app.db")
REFERENCE_PRODUCT_ID = 7
CATEGORY_ID = 4  # Outer
REPLACED_BRAND = "EIGER"
REPLACED_NAME_FRAGMENT = "beet river"

REPLACEMENT = {
    "brand_lokal": "ALLTREK",
    "nama_produk": "Puffer Jacket ARMOUR Synthetic Goose Down Insulated Blue XL",
    "harga": 295_000,
    "product_url": (
        "https://www.alltrekoutdoor.com/products/"
        "alltrek-puffer-jacket-armour-synthetic-goose-down-insulated"
    ),
    "attributes": {
        # Varian yang dipilih penjual: Blue XL. Tidak dinormalisasi menjadi navy.
        "warna": "blue",
        # Shell resmi: Nylon 15D DWR. Insulasi synthetic goose down tidak
        # menjadi atribut tersendiri karena skema saat ini hanya memakai 4 atribut.
        "bahan": "nylon",
        # Klasifikasi internal dari bentuk jaket dan tabel ukuran; penjual tidak
        # menyebut label fit secara eksplisit.
        "fit": "regular",
        # Klasifikasi internal: jaket insulated untuk camping, hiking, dan travel.
        "style": "utility",
    },
}


def get_or_create_attribute(conn: sqlite3.Connection, tipe: str, nilai: str) -> int:
    row = conn.execute(
        """SELECT id FROM attributes
           WHERE tipe_atribut = ? AND LOWER(nilai_atribut) = LOWER(?)
           ORDER BY id LIMIT 1""",
        (tipe, nilai),
    ).fetchone()
    if row:
        return int(row[0])

    cursor = conn.execute(
        "INSERT INTO attributes (tipe_atribut, nilai_atribut, bobot) VALUES (?, ?, 0)",
        (tipe, nilai),
    )
    return int(cursor.lastrowid)


def get_or_create_dupe(conn: sqlite3.Connection, item: dict) -> tuple[int, str]:
    row = conn.execute(
        """SELECT id FROM dupe_products
           WHERE product_url = ?
              OR (LOWER(brand_lokal) = LOWER(?) AND LOWER(nama_produk) = LOWER(?))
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
                item["brand_lokal"], item["nama_produk"], item["harga"],
                CATEGORY_ID, item["product_url"], dupe_id,
            ),
        )
        return dupe_id, "sudah ada/diperbarui"

    cursor = conn.execute(
        """INSERT INTO dupe_products
           (brand_lokal, nama_produk, harga, affiliate_url,
            category_id, image_url, product_url)
           VALUES (?, ?, ?, NULL, ?, NULL, ?)""",
        (
            item["brand_lokal"], item["nama_produk"], item["harga"],
            CATEGORY_ID, item["product_url"],
        ),
    )
    return int(cursor.lastrowid), "ditambahkan"


def main() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database tidak ditemukan: {DB_PATH}. Letakkan skrip di folder backend, sejajar dengan sql_app.db."
        )

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        reference = conn.execute(
            "SELECT id, nama_produk, category_id FROM high_end_products WHERE id = ?",
            (REFERENCE_PRODUCT_ID,),
        ).fetchone()
        if not reference:
            raise RuntimeError("Produk acuan ID 7 tidak ditemukan.")
        if int(reference[2]) != CATEGORY_ID:
            raise RuntimeError(
                f"Produk acuan ID 7 bukan kategori Outer (category_id={CATEGORY_ID})."
            )

        # Cari kandidat EIGER yang melewati batas harga. Hanya hapus mapping-nya,
        # jangan menghapus produk, atribut, atau data lainnya.
        old_rows = conn.execute(
            """SELECT id, nama_produk FROM dupe_products
               WHERE LOWER(brand_lokal) = LOWER(?)
                 AND LOWER(nama_produk) LIKE ?""",
            (REPLACED_BRAND, f"%{REPLACED_NAME_FRAGMENT}%"),
        ).fetchall()

        removed_mappings = 0
        with conn:
            for old_id, old_name in old_rows:
                cursor = conn.execute(
                    """DELETE FROM dupe_recommendations
                       WHERE high_end_product_id = ? AND dupe_product_id = ?""",
                    (REFERENCE_PRODUCT_ID, int(old_id)),
                )
                removed_mappings += cursor.rowcount
                print(f"Mapping lama dinonaktifkan: ID {old_id} | {old_name}")

            dupe_id, status = get_or_create_dupe(conn, REPLACEMENT)

            for tipe, nilai in REPLACEMENT["attributes"].items():
                attribute_id = get_or_create_attribute(conn, tipe, nilai)
                conn.execute(
                    """INSERT OR IGNORE INTO product_attributes
                       (product_type, product_id, attribute_id)
                       VALUES ('dupe', ?, ?)""",
                    (dupe_id, attribute_id),
                )

            conn.execute(
                """INSERT OR IGNORE INTO dupe_recommendations
                   (high_end_product_id, dupe_product_id)
                   VALUES (?, ?)""",
                (REFERENCE_PRODUCT_ID, dupe_id),
            )

        total = conn.execute(
            "SELECT COUNT(*) FROM dupe_recommendations WHERE high_end_product_id = ?",
            (REFERENCE_PRODUCT_ID,),
        ).fetchone()[0]
        still_saved = conn.execute(
            """SELECT COUNT(*) FROM dupe_products
               WHERE LOWER(brand_lokal) = LOWER(?) AND LOWER(nama_produk) LIKE ?""",
            (REPLACED_BRAND, f"%{REPLACED_NAME_FRAGMENT}%"),
        ).fetchone()[0]

        print("\nProduk acuan:", reference[1], f"(ID {REFERENCE_PRODUCT_ID})")
        print(
            f"Pengganti: ID {dupe_id} | {REPLACEMENT['brand_lokal']} | "
            f"{REPLACEMENT['nama_produk']} | Rp{REPLACEMENT['harga']:,} ({status})"
        )
        print("Mapping EIGER yang dilepas:", removed_mappings)
        print("Data produk EIGER tetap tersimpan:", still_saved)
        print("Total dupe aktif terpetakan ke ID 7:", total)
        print("Catatan: image_url pengganti masih NULL; foto lokal dapat ditambahkan kemudian.")

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
