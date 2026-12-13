
from pathlib import Path

from sqlalchemy import (
    MetaData,
    create_engine,
    select,
    text,
    func,
)
from sqlalchemy.engine import URL

from app.database import engine as neon_engine


# =====================================
# KONFIGURASI DATABASE
# =====================================

BACKEND_DIR = Path(__file__).resolve().parent
SOURCE_DB = BACKEND_DIR / "sql_app.db"

source_engine = create_engine(
    URL.create(
        drivername="sqlite",
        database=str(SOURCE_DB),
    )
)

# =====================================
# VALIDASI KONEKSI
# =====================================

if not SOURCE_DB.exists():
    raise FileNotFoundError(
        f"Database SQLite tidak ditemukan: {SOURCE_DB}"
    )

if neon_engine.dialect.name != "postgresql":
    raise RuntimeError(
        "Database tujuan bukan PostgreSQL. Migrasi dibatalkan."
    )

# =====================================
# REFLEKSI STRUKTUR TABEL
# =====================================

source_metadata = MetaData()
target_metadata = MetaData()

source_metadata.reflect(bind=source_engine)
target_metadata.reflect(bind=neon_engine)

source_tables = set(source_metadata.tables.keys())
target_tables = set(target_metadata.tables.keys())

if source_tables != target_tables:
    missing_target = sorted(source_tables - target_tables)
    missing_source = sorted(target_tables - source_tables)

    raise RuntimeError(
        "Struktur tabel SQLite dan Neon berbeda.\n"
        f"Tabel yang belum ada di Neon: {missing_target}\n"
        f"Tabel tambahan di Neon: {missing_source}"
    )

# =====================================
# URUTAN MIGRASI FOREIGN KEY
# =====================================

def get_migration_order():
    dependencies = {}

    for name in target_tables:
        table = target_metadata.tables[name]

        dependencies[name] = {
            fk.column.table.name
            for fk in table.foreign_keys
            if fk.column.table.name != name
            and fk.column.table.name in target_tables
        }

    ordered = []

    while dependencies:
        ready = sorted(
            name
            for name, required in dependencies.items()
            if not required
        )

        if not ready:
            raise RuntimeError(
                "Ditemukan siklus foreign key. "
                "Migrasi dibatalkan."
            )

        for name in ready:
            ordered.append(name)
            dependencies.pop(name)

        for required in dependencies.values():
            required.difference_update(ready)

    return ordered


# =====================================
# VALIDASI JUMLAH DATA SUMBER
# =====================================

migration_order = get_migration_order()

source_counts = {}

with source_engine.connect() as source_conn:
    for name in migration_order:
        table = source_metadata.tables[name]

        source_counts[name] = source_conn.execute(
            select(func.count()).select_from(table)
        ).scalar_one()

# =====================================
# VALIDASI DATABASE TUJUAN KOSONG
# =====================================

with neon_engine.connect() as target_conn:
    for name in migration_order:
        table = target_metadata.tables[name]

        count = target_conn.execute(
            select(func.count()).select_from(table)
        ).scalar_one()

        if count != 0:
            raise RuntimeError(
                f"Tabel Neon {name} tidak kosong "
                f"({count} baris). Migrasi dibatalkan."
            )

# =====================================
# VALIDASI KESESUAIAN KOLOM
# =====================================

for name in migration_order:
    source_columns = set(
        source_metadata.tables[name].columns.keys()
    )

    target_columns = set(
        target_metadata.tables[name].columns.keys()
    )

    if source_columns != target_columns:
        raise RuntimeError(
            f"Kolom tabel {name} berbeda.\n"
            f"SQLite: {sorted(source_columns)}\n"
            f"Neon: {sorted(target_columns)}"
        )

# =====================================
# MIGRASI DATA
# =====================================

print("Database tujuan: PostgreSQL Neon")
print("Database sumber: SQLite lokal")
print("\nUrutan migrasi:")

for name in migration_order:
    print(f"- {name}: {source_counts[name]} baris")

print("\nMemulai migrasi...\n")

target_counts = {}

# Satu transaksi: jika ada kegagalan,
# seluruh perubahan pada Neon akan di-rollback.
with (
    source_engine.connect() as source_conn,
    neon_engine.begin() as target_conn
):
    for name in migration_order:
        source_table = source_metadata.tables[name]
        target_table = target_metadata.tables[name]

        rows = [
            dict(row)
            for row in source_conn.execute(
                select(source_table)
            ).mappings()
        ]

        if rows:
            target_conn.execute(
                target_table.insert(),
                rows
            )

        target_counts[name] = len(rows)

        print(
            f"Berhasil disalin: {name} "
            f"({len(rows)} baris)"
        )

    # =================================
    # RESET AUTO-INCREMENT SEQUENCES
    # =================================

    print("\nMenyesuaikan sequence ID...")

    for name in migration_order:
        table = target_metadata.tables[name]
        primary_keys = list(table.primary_key.columns)

        if len(primary_keys) != 1:
            continue

        primary_key = primary_keys[0]

        if primary_key.type.python_type is not int:
            continue

        sequence = target_conn.execute(
            text(
                """
                SELECT pg_get_serial_sequence(
                    :table_name,
                    :column_name
                )
                """
            ),
            {
                "table_name": name,
                "column_name": primary_key.name,
            }
        ).scalar_one_or_none()

        if not sequence:
            continue

        max_id = target_conn.execute(
            select(func.max(primary_key))
        ).scalar_one()

        target_conn.execute(
            text(
                """
                SELECT setval(
                    CAST(:sequence_name AS regclass),
                    :sequence_value,
                    :is_called
                )
                """
            ),
            {
                "sequence_name": sequence,
                "sequence_value": max_id if max_id is not None else 1,
                "is_called": max_id is not None,
            }
        )

        print(f"Sequence disesuaikan: {name}")

# =====================================
# VERIFIKASI HASIL
# =====================================

print("\n=== VERIFIKASI MIGRASI ===")

with neon_engine.connect() as target_conn:
    total_rows = 0

    for name in migration_order:
        table = target_metadata.tables[name]

        actual_count = target_conn.execute(
            select(func.count()).select_from(table)
        ).scalar_one()

        expected_count = source_counts[name]

        if actual_count != expected_count:
            raise RuntimeError(
                f"Jumlah data tidak cocok pada tabel {name}: "
                f"SQLite={expected_count}, Neon={actual_count}"
            )

        total_rows += actual_count

        print(
            f"{name}: {actual_count} baris "
            f"[LULUS]"
        )

print("\n================================")
print("MIGRASI SQLITE KE NEON BERHASIL")
print(f"Total data dipindahkan: {total_rows} baris")
print("================================")

source_engine.dispose()
