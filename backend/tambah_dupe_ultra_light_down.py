"""Tambah tiga kandidat dupe untuk Uniqlo Ultra Light Down Jacket (produk acuan ID 7).

Letakkan file ini di folder backend, sejajar dengan sql_app.db, lalu jalankan:
    python tambah_dupe_ultra_light_down.py

Skrip idempotent: aman dijalankan ulang. Produk, atribut, relasi atribut,
dan mapping rekomendasi yang sama tidak dibuat berulang kali.
Gambar dibiarkan NULL sampai aset gambar lokal tersedia.

Harga yang dicatat mengikuti harga promo/listing resmi yang terlihat saat
pemeriksaan 8 Desember 2026; harga dan ketersediaan dapat berubah.
"""

from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).with_name("sql_app.db")
REFERENCE_PRODUCT_ID = 7
CATEGORY_ID = 4  # Outer

PRODUCTS = [
    {
        "brand_lokal": "ALLTREK",
        "nama_produk": "Stormweld Puffer Jacket Navy",
        "harga": 350_999,
        "product_url": (
            "https://www.alltrekoutdoor.com/products/"
            "alltrek-jaket-puffer-gorpcore-stormweld-synthetic-goose-down-insulated-outdoor-jacket"
        ),
        "attributes": {
            "warna": "navy",
            # Lapisan luar: Nylon 15D. Dinormalisasi ke nilai bahan nylon.
            "bahan": "nylon",
            # Klasifikasi internal berdasarkan foto dan deskripsi adjustable fit;
            # penjual tidak memberi label potongan regular secara eksplisit.
            "fit": "regular",
            # Dipakai untuk aktivitas urban sehari-hari maupun outdoor.
            "style": "casual",
        },
    },
    {
        "brand_lokal": "EIGER",
        "nama_produk": "Women Beet River 1.0 Insulation Jacket Blue",
        # Harga promo pada halaman kategori resmi EIGER (harga normal Rp819.000).
        "harga": 655_200,
        "product_url": (
            "https://www.eigeradventure.com/d/"
            "ws-beet-river-1-0-insulation?color=blue"
        ),
        "attributes": {
            # Varian pada halaman produk resmi adalah BLUE.
            "warna": "blue",
            # Material utama berupa nilon dengan insulasi sintetis.
            "bahan": "nylon",
            # Klasifikasi internal berdasarkan tampilan potongan pada foto produk.
            "fit": "regular",
            # Produk dijelaskan untuk aktivitas sehari-hari dan kegiatan outdoor ringan.
            "style": "casual",
        },
    },
    {
        "brand_lokal": "EIGER",
        "nama_produk": "Autra Insulated Jacket Black",
        # Harga promo pada katalog insulated resmi EIGER (harga normal Rp659.000).
        "harga": 461_300,
        "product_url": "https://www.eigeradventure.com/d/autra-insulated-jacket",
        "attributes": {
            "warna": "hitam",
            # Material utama: 100% nylon.
            "bahan": "nylon",
            # Detail penjual mencantumkan potongan regular fit.
            "fit": "regular",
            # Klasifikasi internal berdasarkan fungsi hiking, trekking, dan camping.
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
        """INSERT INTO attributes (tipe_atribut, nilai_atribut, bobot)
           VALUES (?, ?, 0)""",
        (tipe, nilai),
    )
    return int(cursor.lastrowid)


def get_or_create_dupe(
    conn: sqlite3.Connection,
    item: dict,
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
            "Letakkan skrip ini di folder backend, sejajar dengan sql_app.db."
        )

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        reference = conn.execute(
            """SELECT id, nama_produk, category_id
               FROM high_end_products WHERE id = ?""",
            (REFERENCE_PRODUCT_ID,),
        ).fetchone()

        if not reference:
            raise RuntimeError(
                "Produk acuan Uniqlo Ultra Light Down Jacket (ID 7) tidak ditemukan."
            )
        if int(reference[2]) != CATEGORY_ID:
            raise RuntimeError(
                f"Kategori produk acuan ID 7 adalah {reference[2]}, "
                f"bukan Outer (category_id={CATEGORY_ID})."
            )

        results = []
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

        print(f"\nTotal dupe aktif terpetakan ke produk ID 7: {total}")
        print("Catatan: image_url tetap NULL; gambar lokal dapat ditambahkan kemudian.")

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
