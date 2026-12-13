from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).with_name("sql_app.db")

PRODUCTS = [
    (
        5,
        "PARSELS",
        "Port Navy Boxy Work Jacket",
        "https://shopee.co.id/Parsels-Port-Navy-Boxy-Work-Jacket-Katun-Twill-i.313633714.29653350633?extraParams=%7B%7D",
    ),
    (
        6,
        "Hanoon Industries",
        "Fuelo Lions Work Jacket",
        "https://shopee.co.id/Hanoon-Industries-%E2%80%93-Work-Jacket-Boxy-Fit-Navy-Fuelo-Lions-i.458043024.24925147956",
    ),
    (
        7,
        "Wolfers Industries",
        "Heavennav Work Jacket",
        "https://shopee.co.id/Wolfers-Industries-Work-Jacket-Boxy-Vintage-Heavennav-Twill-Navy-i.370185901.26304125986",
    ),
]


def main():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database tidak ditemukan: {DB_PATH}")

    with sqlite3.connect(DB_PATH) as conn:
        for product_id, brand, name, url in PRODUCTS:
            row = conn.execute(
                "SELECT brand_lokal, nama_produk FROM dupe_products WHERE id = ?",
                (product_id,),
            ).fetchone()

            if row != (brand, name):
                raise RuntimeError(
                    f"Data ID {product_id} tidak cocok. "
                    f"Ditemukan: {row}"
                )

        for product_id, brand, name, url in PRODUCTS:
            conn.execute(
                "UPDATE dupe_products SET product_url = ? WHERE id = ?",
                (url, product_id),
            )
            print(f"Link diperbarui: ID {product_id} - {brand} - {name}")

    print("\nSemua link Work Jacket berhasil diperbarui.")


if __name__ == "__main__":
    main()
