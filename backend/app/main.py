
import os

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from .database import Base, engine
from .routers import (
    products,
    dupes,
    auth,
    wishlist,
    history,
    payments,
    ai_search,
)


# Membuat tabel database yang belum tersedia.
Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="Outfit Dupe Finder API"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)


# ROUTERS
app.include_router(products.router)
app.include_router(dupes.router)
app.include_router(auth.router)
app.include_router(wishlist.router)
app.include_router(history.router)
app.include_router(payments.router)
app.include_router(ai_search.router)


# HEALTH CHECK
@app.get("/health")
def health():
    return {"status": "ok"}


# DIAGNOSTIK DATABASE SEMENTARA
@app.get("/_debug/database")
def database_debug(
    x_diagnostic_token: str = Header(...)
):
    expected_token = os.getenv("DB_DIAGNOSTIC_TOKEN")

    if not expected_token or x_diagnostic_token != expected_token:
        raise HTTPException(status_code=403, detail="Forbidden")

    try:
        with engine.connect() as conn:
            database = conn.execute(
                text("SELECT current_database()")
            ).scalar()

            schema = conn.execute(
                text("SELECT current_schema()")
            ).scalar()

            high_end = conn.execute(
                text("SELECT COUNT(*) FROM high_end_products")
            ).scalar()

            dupes_count = conn.execute(
                text("SELECT COUNT(*) FROM dupe_products")
            ).scalar()

        return {
            "status": "ok",
            "driver": engine.dialect.name,
            "database": database,
            "schema": schema,
            "high_end_products": high_end,
            "dupe_products": dupes_count
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Database check failed: {type(e).__name__}"
        )
