from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).with_name("sql_app.db")

def main():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database tidak ditemukan: {DB_PATH}")

    with sqlite3.connect(DB_PATH) as conn:
        columns = {
            row[1]
            for row in conn.execute("PRAGMA table_info(users)").fetchall()
        }

        migrations = [
            (
                "email_verified",
                "ALTER TABLE users ADD COLUMN email_verified "
                "BOOLEAN NOT NULL DEFAULT 1"
            ),
            (
                "email_verification_token_hash",
                "ALTER TABLE users ADD COLUMN "
                "email_verification_token_hash VARCHAR(64)"
            ),
            (
                "email_verification_expires_at",
                "ALTER TABLE users ADD COLUMN "
                "email_verification_expires_at DATETIME"
            ),
        ]

        for column, statement in migrations:
            if column not in columns:
                conn.execute(statement)
                print(f"Kolom ditambahkan: {column}")
            else:
                print(f"Kolom sudah tersedia: {column}")

    print("\nMigrasi email verification selesai.")

if __name__ == "__main__":
    main()
