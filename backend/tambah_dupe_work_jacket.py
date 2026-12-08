"""Tambah dua kandidat dupe untuk Uniqlo Work Jacket (produk acuan ID 1).

Letakkan file ini di folder backend, sejajar dengan sql_app.db, lalu jalankan:
    python tambah_dupe_work_jacket.py

Skrip idempotent: aman dijalankan ulang. Skrip tidak menggandakan produk,
atribut, relasi atribut, atau mapping rekomendasi yang sama.
Gambar produk dibiarkan NULL sampai aset gambar final tersedia.
"""

from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).with_name("sql_app.db")
REFERENCE_PRODUCT_ID = 1
CATEGORY_ID = 4  # Outer

PRODUCTS = [
    {
        "brand_lokal": "Timbre",
        "nama_produk": "Work Jacket Quilted Black Collar Brown",
        "harga": 419_000,
        "product_url": (
            "https://shopee.co.id/"
            "Timbre-Work-Jacket-Quilted-Black-Collar-Brown-"
            "i.147813110.25002903319"
        ),
        "attributes": {
            # Listing menyebut Black Collar Brown: badan hitam dengan kerah cokelat.
            "warna": ["hitam", "cokelat"],
            "bahan": "canvas marsoto",
            "fit": "boxy",
            # Klasifikasi style aplikasi berdasarkan tipe work jacket.
            "style": "utility",
        },
    },
    {
        "brand_lokal": "Klotho",
        "nama_produk": "Jett Work Jacket",
        "harga": 229_000,
        "product_url": (
            "https://shopee.co.id/"
            "KLOTHO-Jett-Work-Jacket-Work-Jacket-Pria-Zipper-Jacket-Pria-"
            "i.1090604913.56356335704"
        ),
        "attributes": {
            # Listing mencantumkan tiga pilihan warna.
            "warna": ["hitam", "cokelat", "charcoal"],
            "bahan": "cotton",
            "fit": "boxy",
            # Klasifikasi style aplikasi berdasarkan tipe work jacket.
            "style": "utility",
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
            f"Database tidak ditemukan: {DB_PATH}. "
            "Letakkan skrip ini di folder backend yang sama dengan sql_app.db."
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
            raise RuntimeError(
                "Produk referensi Uniqlo Work Jacket (ID 1) tidak ditemukan."
            )
        if int(reference[2]) != CATEGORY_ID:
            raise RuntimeError(
                "Produk referensi ID 1 bukan kategori Outer (category_id=4). "
                "Periksa database sebelum melanjutkan."
            )

        results = []
        with conn:
            for item in PRODUCTS:
                dupe_id = get_or_create_dupe(conn, item)

                for tipe, raw_values in item["attributes"].items():
                    values = raw_values if isinstance(raw_values, list) else [raw_values]
                    for nilai in values:
                        attribute_id = get_or_create_attribute(conn, tipe, nilai)
                        relation_exists = conn.execute(
                            """SELECT 1 FROM product_attributes
                               WHERE product_type = 'dupe'
                                 AND product_id = ?
                                 AND attribute_id = ?
                               LIMIT 1""",
                            (dupe_id, attribute_id),
                        ).fetchone()
                        if not relation_exists:
                            conn.execute(
                                """INSERT INTO product_attributes
                                   (product_type, product_id, attribute_id)
                                   VALUES ('dupe', ?, ?)""",
                                (dupe_id, attribute_id),
                            )

                mapping_exists = conn.execute(
                    """SELECT 1 FROM dupe_recommendations
                       WHERE high_end_product_id = ?
                         AND dupe_product_id = ?
                       LIMIT 1""",
                    (REFERENCE_PRODUCT_ID, dupe_id),
                ).fetchone()
                if not mapping_exists:
                    conn.execute(
                        """INSERT INTO dupe_recommendations
                           (high_end_product_id, dupe_product_id)
                           VALUES (?, ?)""",
                        (REFERENCE_PRODUCT_ID, dupe_id),
                    )
                results.append((dupe_id, item))

        print("Produk acuan:", reference[1], f"(ID {REFERENCE_PRODUCT_ID})")
        print("Data dupe yang ditambahkan/diperiksa:")
        for dupe_id, item in results:
            print(
                f"- ID {dupe_id}: {item['brand_lokal']} | "
                f"{item['nama_produk']} | Rp{item['harga']:,}"
            )

        total = conn.execute(
            "SELECT COUNT(*) FROM dupe_recommendations "
            "WHERE high_end_product_id = ?",
            (REFERENCE_PRODUCT_ID,),
        ).fetchone()[0]
        print(
            "\nTotal dupe aktif terpetakan ke Work Jacket ID 1:",
            total,
        )
        print("Catatan: image_url masih NULL; gambar dapat ditambahkan kemudian.")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
