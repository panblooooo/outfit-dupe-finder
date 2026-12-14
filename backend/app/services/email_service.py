import os
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")


def send_verification_email(to_email: str, token: str) -> None:
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_username = os.getenv("SMTP_USERNAME")
    smtp_password = os.getenv("SMTP_PASSWORD", "").replace(" ", "")
    sender = os.getenv("SMTP_FROM") or smtp_username
    frontend_url = os.getenv(
        "FRONTEND_URL",
        "https://outfit-dupe-finder-ina9.vercel.app"
    ).rstrip("/")

    if not all([smtp_host, smtp_username, smtp_password, sender]):
        raise RuntimeError("Konfigurasi SMTP belum lengkap.")

    verification_url = (
        f"{frontend_url}/verify-email?token={quote(token)}"
    )

    message = EmailMessage()
    message["Subject"] = "Verifikasi Email - Outfit Dupe Finder"
    message["From"] = sender
    message["To"] = to_email

    message.set_content(
        f"""Halo!

Terima kasih sudah mendaftar di Outfit Dupe Finder.

Silakan verifikasi alamat email kamu melalui tautan berikut:

{verification_url}

Tautan ini berlaku selama 24 jam.
Apabila kamu tidak merasa mendaftar, abaikan email ini.

Salam,
Outfit Dupe Finder
"""
    )

    message.add_alternative(
        f"""
        <html>
          <body style="font-family: Arial, sans-serif; color: #24304f;">
            <h2>Selamat datang di Outfit Dupe Finder!</h2>
            <p>Terima kasih sudah membuat akun.</p>
            <p>Silakan verifikasi alamat email kamu:</p>
            <p>
              <a href="{verification_url}"
                 style="display:inline-block;padding:12px 20px;
                 background:#1f3480;color:white;text-decoration:none;
                 border-radius:8px;">
                Verifikasi Email
              </a>
            </p>
            <p>Tautan berlaku selama 24 jam.</p>
            <p>Salam,<br>Outfit Dupe Finder</p>
          </body>
        </html>
        """,
        subtype="html"
    )

    context = ssl.create_default_context()

    with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()
        server.login(smtp_username, smtp_password)
        server.send_message(message)
