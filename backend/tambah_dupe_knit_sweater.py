"""Tambah tiga kandidat dupe untuk COS Knit Sweater (produk acuan ID 5).

Letakkan file ini di folder backend, sejajar dengan sql_app.db, lalu jalankan:
    python tambah_dupe_knit_sweater.py

Skrip idempotent: aman dijalankan ulang. Tidak menambahkan dupe, atribut,
atau mapping yang sama berulang kali. image_url dibiarkan NULL untuk saat ini.
"""

from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).with_name("sql_app.db")
REFERENCE_PRODUCT_ID = 5
CATEGORY_ID = 1  # Atasan

PRODUCTS = [
    {
        "brand_lokal": "RA Street",
        "nama_produk": "Cardigan Rajut Wanita Calle Cream",
        "harga": 149_000,
        "product_url": (
            "https://www.blibli.com/p/cardigan-rajut-wanita-lengan-panjang-"
            "calle-cream-ra-street/ps--RAS-70630-00375"
        ),
        "attributes": {
            # Normalisasi cream ke nilai warna katalog: krem.
            "warna": "krem",
            "bahan": "cotton",
            "fit": "regular",
            # Klasifikasi aplikasi berdasarkan deskripsi pemakaian sehari-hari.
            "style": "casual",
        },
    },
    {
        "brand_lokal": "Heymale",
        "nama_produk": "Vermont Knit Sweater Off White",
        "harga": 399_000,
        "product_url": (
            "https://heymale.id/products/842261/"
            "vermont-knit-sweater-off-white"
        ),
        "attributes": {
            # Normalisasi off-white ke nilai warna katalog: krem.
            "warna": "krem",
            "bahan": "cotton",
            "fit": "regular",
            "style": "casual",
        },
    },
    {
        "brand_lokal": "MINIMAL",
        "nama_produk": "Sameera Cardigan Off White",
        "harga": 399_900,
        "product_url": (
            "https://minimal.id/collections/jackets-cardigans/products/"
            "minimal-sameera-cardigan-wanita-lengan-panjang-kancing-snap-off-white"
        ),
        "attributes": {
            # Normalisasi off-white ke nilai warna katalog: krem.
            "warna": "krem",
            "bahan": "viscose-polyester-nylon",
            "fit": "regular",
            "style": "casual",
        },
    },
]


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


def get_or_create_dupe(conn: sqlite3.Connection, item: dict) -> int:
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
               SET harga = ?, category_id = ?, product_url = ?
               WHERE id = ?""",
            (item["harga"], CATEGORY_ID, item["product_url"], dupe_id),
        )
        return dupe_id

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
    return int(cursor.lastrowid)


def main() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database tidak ditemukan: {DB_PATH}. Letakkan skrip ini "
            "di folder backend yang sama dengan sql_app.db."
        )

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        reference = conn.execute(
            "SELECT id, nama_produk, category_id FROM high_end_products WHERE id = ?",
            (REFERENCE_PRODUCT_ID,),
        ).fetchone()
        if not reference:
            raise RuntimeError("Produk referensi COS Knit Sweater (ID 5) tidak ditemukan.")
        if int(reference[2]) != CATEGORY_ID:
            raise RuntimeError(
                "Produk referensi ID 5 bukan kategori Atasan (category_id=1). "
                "Periksa database sebelum melanjutkan."
            )

        results = []
        with conn:
            for item in PRODUCTS:
                dupe_id = get_or_create_dupe(conn, item)

                for tipe, nilai in item["attributes"].items():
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
                results.append((dupe_id, item))

        print("Produk acuan:", reference[1], f"(ID {REFERENCE_PRODUCT_ID})")
        print("Data dupe yang terhubung:")
        for dupe_id, item in results:
            print(
                f"- ID {dupe_id}: {item['brand_lokal']} | "
                f"{item['nama_produk']} | Rp{item['harga']:,}"
            )

        total = conn.execute(
            "SELECT COUNT(*) FROM dupe_recommendations WHERE high_end_product_id = ?",
            (REFERENCE_PRODUCT_ID,),
        ).fetchone()[0]
        print(f"Total dupe aktif terpetakan ke produk ID 5: {total}")
        print("Catatan: image_url tetap NULL; gambar dapat ditambahkan kemudian.")

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
