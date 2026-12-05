import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("sql_app.db")
HIGH_END_PRODUCT_ID = 4
CATEGORY_ID = 4  # Outer

products = [
    {
        "brand_lokal": "HULM",
        "nama_produk": "Scarlett Semi Wool Blazer",
        "harga": 119000,
        "product_url": "https://shopee.co.id/Blazer-Semi-Wool-Wanita-Scarlett-Blazer-HULM-i.542683911.24711233602",
        "attributes": {
            "warna": "hitam",
            "bahan": "semi wool",
            "fit": "regular",
            "style": "formal",
        },
    },
    {
        "brand_lokal": "Cardinal",
        "nama_produk": "Blazer Wanita D0236J01A",
        "harga": 552500,
        "product_url": "https://cardinal.co.id/products/cardinal-blazer-wanita-d0236j01a",
        "attributes": {
            "warna": "hitam",
            "bahan": "polyviscose",
            "fit": "regular",
            "style": "formal",
        },
    },
    {
        "brand_lokal": "VALINO LADIES",
        "nama_produk": "Women's Black Collarless Blazer",
        "harga": 299950,
        "product_url": "https://valino.co.id/collections/women-clothing/products/womens-black-collarless-blazer?variant=48360476344574",
        "attributes": {
            "warna": "hitam",
            "bahan": "polyester",
            "fit": "regular",
            "style": "formal",
        },
    },
]


def get_or_create_attribute(conn, attr_type, value):
    row = conn.execute(
        "SELECT id FROM attributes WHERE tipe_atribut = ? AND nilai_atribut = ? LIMIT 1",
        (attr_type, value),
    ).fetchone()
    if row:
        return row[0]

    cur = conn.execute(
        "INSERT INTO attributes (tipe_atribut, nilai_atribut, bobot) VALUES (?, ?, ?)",
        (attr_type, value, 0.0),
    )
    return cur.lastrowid


def main():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database tidak ditemukan: {DB_PATH}. Letakkan skrip ini di folder yang sama dengan sql_app.db."
        )

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON")

        reference = conn.execute(
            "SELECT id, nama_produk, category_id FROM high_end_products WHERE id = ?",
            (HIGH_END_PRODUCT_ID,),
        ).fetchone()
        if not reference:
            raise RuntimeError("Produk acuan ID 4 tidak ditemukan.")
        if reference[2] != CATEGORY_ID:
            raise RuntimeError(
                f"Kategori produk acuan ID 4 adalah {reference[2]}, bukan {CATEGORY_ID}. Periksa kategori sebelum melanjutkan."
            )

        inserted_or_existing = []
        for product in products:
            existing = conn.execute(
                "SELECT id FROM dupe_products WHERE brand_lokal = ? AND nama_produk = ? LIMIT 1",
                (product["brand_lokal"], product["nama_produk"]),
            ).fetchone()

            if existing:
                dupe_id = existing[0]
                # Keep product metadata up to date without touching affiliate history.
                conn.execute(
                    "UPDATE dupe_products SET harga = ?, product_url = ?, category_id = ?, image_url = COALESCE(image_url, NULL) WHERE id = ?",
                    (product["harga"], product["product_url"], CATEGORY_ID, dupe_id),
                )
                status = "sudah ada"
            else:
                cur = conn.execute(
                    """INSERT INTO dupe_products
                    (brand_lokal, nama_produk, harga, affiliate_url, product_url, category_id, image_url)
                    VALUES (?, ?, ?, NULL, ?, ?, NULL)""",
                    (
                        product["brand_lokal"],
                        product["nama_produk"],
                        product["harga"],
                        product["product_url"],
                        CATEGORY_ID,
                    ),
                )
                dupe_id = cur.lastrowid
                status = "ditambahkan"

            for attr_type, value in product["attributes"].items():
                attribute_id = get_or_create_attribute(conn, attr_type, value)
                linked = conn.execute(
                    """SELECT 1 FROM product_attributes
                    WHERE product_type = 'dupe' AND product_id = ? AND attribute_id = ? LIMIT 1""",
                    (dupe_id, attribute_id),
                ).fetchone()
                if not linked:
                    conn.execute(
                        "INSERT INTO product_attributes (product_type, product_id, attribute_id) VALUES ('dupe', ?, ?)",
                        (dupe_id, attribute_id),
                    )

            conn.execute(
                "INSERT OR IGNORE INTO dupe_recommendations (high_end_product_id, dupe_product_id) VALUES (?, ?)",
                (HIGH_END_PRODUCT_ID, dupe_id),
            )
            inserted_or_existing.append((dupe_id, product["brand_lokal"], product["nama_produk"], product["harga"], status))

        conn.commit()

        print("Produk acuan:", reference[1], f"(ID {HIGH_END_PRODUCT_ID})")
        print("Data dupe yang terhubung:")
        for dupe_id, brand, name, price, status in inserted_or_existing:
            print(f"- ID {dupe_id}: {brand} | {name} | Rp{price:,} ({status})")

        total = conn.execute(
            "SELECT COUNT(*) FROM dupe_recommendations WHERE high_end_product_id = ?",
            (HIGH_END_PRODUCT_ID,),
        ).fetchone()[0]
        print("Total dupe aktif terpetakan ke produk ID 4:", total)
        print("Catatan: image_url masih NULL jika belum ada gambar lokal.")

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
