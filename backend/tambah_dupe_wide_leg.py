"""Tambah tiga kandidat dupe untuk Massimo Dutti Wide Leg Trousers (ID 3).

Jalankan dari folder backend dengan:
    python tambah_dupe_wide_leg.py

Skrip idempotent: aman dijalankan ulang, tidak membuat dupe/mapping/atribut
atau relasi produk yang sama berulang kali.
"""

from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).with_name("sql_app.db")
REFERENCE_PRODUCT_ID = 3

PRODUCTS = [
    {
        "brand_lokal": "Hookee Jogja",
        "nama_produk": "Celana Palazzo Wide Leg Moss Crepe",
        # Listing menampilkan rentang harga Rp139.000–Rp142.000.
        # Simpan harga mulai sebagai angka pembanding katalog.
        "harga": 139_000,
        "product_url": (
            "https://shopee.co.id/Celana-Palazzo-Wanita-Extra-Size--"
            "Wide-Leg-Moss-Crepe-Jatuh-Anti-Kusut-Kulot-Panjang-"
            "Fashion-Hookee-Jogja-i.4101433.52405156516"
        ),
        "attributes": {
            "warna": "hitam",
            # Moss crepe dinormalisasi ke kategori bahan crepe yang sudah ada.
            "bahan": "crepe",
            "fit": "wide leg",
            # Klasifikasi style aplikasi berdasarkan model palazzo; bukan label vendor.
            "style": "formal",
        },
    },
    {
        "brand_lokal": "MINIMAL",
        "nama_produk": "Hera Wide-Leg Trousers Black",
        "harga": 179_950,
        "product_url": (
            "https://minimal.id/products/"
            "minimal-hera-celana-panjang-lebar-black"
        ),
        "attributes": {
            "warna": "hitam",
            "bahan": "cotton-tencel blend",
            "fit": "wide leg",
            # Klasifikasi aplikasi dari detail lipit, belt loop, dan penutup kait/zip.
            "style": "formal",
        },
    },
    {
        "brand_lokal": "Heylocal",
        "nama_produk": "Easyday Culottes Black",
        "harga": 389_000,
        "product_url": (
            "https://www.heylocal.id/products/883845/easyday-culottes-black"
        ),
        "attributes": {
            "warna": "hitam",
            "bahan": "nylon-spandex",
            "fit": "wide leg",
            # Vendor menyebut penggunaan daily hingga semi-formal; diklasifikasikan casual.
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
               SET harga = ?, category_id = 2, product_url = ?
               WHERE id = ?""",
            (item["harga"], item["product_url"], dupe_id),
        )
        return dupe_id

    cursor = conn.execute(
        """INSERT INTO dupe_products
           (brand_lokal, nama_produk, harga, affiliate_url,
            category_id, image_url, product_url)
           VALUES (?, ?, ?, NULL, 2, NULL, ?)""",
        (
            item["brand_lokal"],
            item["nama_produk"],
            item["harga"],
            item["product_url"],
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
            "SELECT id, nama_produk, category_id FROM high_end_products WHERE id = ?",
            (REFERENCE_PRODUCT_ID,),
        ).fetchone()
        if not reference:
            raise RuntimeError("Produk referensi ID 3 tidak ditemukan.")
        if int(reference[2]) != 2:
            raise RuntimeError("Produk referensi ID 3 bukan kategori Bawahan (category_id=2).")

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

        print("Berhasil menambahkan/memastikan data dupe untuk:", reference[1])
        print("Produk referensi ID:", REFERENCE_PRODUCT_ID)
        print("\nData dupe yang terhubung:")
        for dupe_id, item in results:
            print(f"- ID {dupe_id}: {item['brand_lokal']} | {item['nama_produk']} | Rp{item['harga']:,}")

        total = conn.execute(
            "SELECT COUNT(*) FROM dupe_recommendations WHERE high_end_product_id = ?",
            (REFERENCE_PRODUCT_ID,),
        ).fetchone()[0]
        print(f"\nTotal dupe aktif terpetakan ke produk ID 3: {total}")
        print("Catatan: image_url masih NULL; gambar ilustrasi dapat ditambahkan setelah ini.")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
