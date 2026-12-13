import os
from pathlib import Path
from typing import Any

import midtransclient
from dotenv import load_dotenv


# Memuat backend/.env secara eksplisit
BACKEND_DIR = Path(__file__).resolve().parents[2]

load_dotenv(
    dotenv_path=BACKEND_DIR / ".env",
    override=False
)


# Konfigurasi Premium Outfit Dupe Finder
PREMIUM_PRICE = 10_000
PREMIUM_DURATION_DAYS = 30
PREMIUM_PRODUCT_NAME = "Outfit Dupe Finder Premium 30 Hari"


def get_snap_client():
    server_key = os.getenv("MIDTRANS_SERVER_KEY")

    if not server_key:
        raise RuntimeError(
            "MIDTRANS_SERVER_KEY belum dikonfigurasi."
        )

    is_production = (
        os.getenv("MIDTRANS_IS_PRODUCTION", "false")
        .strip()
        .lower() == "true"
    )

    return midtransclient.Snap(
        is_production=is_production,
        server_key=server_key
    )


def create_snap_transaction(
    order_id: str,
    customer_email: str
) -> dict[str, Any]:

    snap = get_snap_client()

    parameter = {
        "transaction_details": {
            "order_id": order_id,
            "gross_amount": PREMIUM_PRICE
        },
        "item_details": [
            {
                "id": "premium-30-days",
                "price": PREMIUM_PRICE,
                "quantity": 1,
                "name": PREMIUM_PRODUCT_NAME
            }
        ],
        "customer_details": {
            "email": customer_email
        }
    }

    transaction = snap.create_transaction(parameter)

    token = transaction.get("token")
    redirect_url = transaction.get("redirect_url")

    if not token or not redirect_url:
        raise RuntimeError(
            "Midtrans tidak mengembalikan token pembayaran."
        )

    return {
        "token": token,
        "redirect_url": redirect_url
    }