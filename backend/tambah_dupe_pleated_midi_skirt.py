"""Tambah tiga kandidat dupe untuk Mango Pleated Midi Skirt (produk acuan ID 6).

Letakkan file ini di folder backend, sejajar dengan sql_app.db, lalu jalankan:
    python tambah_dupe_pleated_midi_skirt.py

Skrip idempotent: aman dijalankan ulang. Gambar tidak diisi dulu (image_url NULL).
Harga yang tersimpan mengikuti halaman penjual/listing yang diperiksa pada 5 Desember 2026;
harga marketplace dapat berubah sewaktu-waktu.
"""

from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).with_name("sql_app.db")
REFERENCE_PRODUCT_ID = 6
CATEGORY_ID = 2  # Bawahan

PRODUCTS = [
    {
        "brand_lokal": "MINIMAL",
        "nama_produk": "Narala Rok Midi Beige",
        # PDP menampilkan Rp359.900 dan 1 unit tersisa (varian S/Beige).
        # Halaman koleksi menampilkan harga promo berbeda; gunakan harga PDP.
        "harga": 359_900,
        "product_url": (
            "https://minimal.id/collections/view-all/products/"
            "minimal-narala-rok-midi-beige"
        ),
        "attributes": {
            "warna": "beige",
            # Komposisi: 60% cotton, 36% nylon, 4% spandex.
            "bahan": "cotton-nylon-spandex",
            # Penjual menyebut model A-Line; juga mencantumkan Regular Fit.
            # Kolom fit proyek dipakai untuk bentuk/siluet.
            "fit": "a-line",
            # Klasifikasi internal katalog, bukan label resmi penjual.
            "style": "casual",
        },
    },
    {
        "brand_lokal": "MINEOLA",
        "nama_produk": "Juillet Beige Pleated Tulle Skirt",
        "harga": 251_300,
        "product_url": (
            "https://www.blibli.com/p/mineola-juillet-beige-pleated-tulle-skirt/"
            "ps--MIA-60110-00190"
        ),
        "attributes": {
            "warna": "beige",
            "bahan": "soft tulle",
            # Klasifikasi internal berdasarkan bentuk jatuh rok tulle berlipit;
            # halaman penjual menyebut pleated midi, tidak menyebut A-Line eksplisit.
            "fit": "a-line",
            # Penjual menggambarkan tampilannya elegan; klasifikasi internal.
            "style": "formal",
        },
    },
    {
        "brand_lokal": "MISSISSIPPI",
        "nama_produk": "A-Line Cotton Skirt Cream",
        # Halaman kategori menampilkan harga promo Rp316.000 (dari Rp395.000).
        "harga": 316_000,
        # Halaman kategori resmi, bukan halaman detail satu produk.
        "product_url": "https://mississippiladies.com/shop?category=skirts",
        "attributes": {
            # Cream dicatat sebagai krem, bukan beige, agar perbedaan warna terlihat.
            "warna": "krem",
            "bahan": "cotton",
            "fit": "a-line",
            # Klasifikasi internal katalog.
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
            category_id, image_url, product_url)
           VALUES (?, ?, ?, NULL, ?, NULL, ?)""",
        (
            item["brand_lokal"],
            item["nama_produk"],
            item["harga"],
            CATEGORY_ID,
            item["product_url"],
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
            raise RuntimeError("Produk referensi Mango Pleated Midi Skirt (ID 6) tidak ditemukan.")
        if int(reference[2]) != CATEGORY_ID:
            raise RuntimeError(
                "Produk referensi ID 6 bukan kategori Bawahan (category_id=2). "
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
        print(f"Total dupe aktif terpetakan ke produk ID 6: {total}")
        print("Catatan: image_url tetap NULL; gambar dapat ditambahkan kemudian.")

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
