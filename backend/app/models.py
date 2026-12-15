
from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Integer,
    Float,
    Text,
    ForeignKey,
    DateTime,
    Boolean,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    nama_kategori: Mapped[str] = mapped_column(String(60), unique=True)
    deskripsi: Mapped[str | None] = mapped_column(Text, nullable=True)


class HighEndProduct(Base):
    __tablename__ = "high_end_products"

    id: Mapped[int] = mapped_column(primary_key=True)
    brand: Mapped[str] = mapped_column(String(80))
    nama_produk: Mapped[str] = mapped_column(String(160))
    harga: Mapped[int] = mapped_column(Integer)

    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id")
    )

    image_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    category: Mapped[Category] = relationship()


class DupeProduct(Base):
    __tablename__ = "dupe_products"

    id: Mapped[int] = mapped_column(primary_key=True)
    brand_lokal: Mapped[str] = mapped_column(String(80))
    nama_produk: Mapped[str] = mapped_column(String(160))
    harga: Mapped[int] = mapped_column(Integer)

    # Kolom lama dipertahankan untuk kompatibilitas database.
    # Tidak digunakan lagi sebagai sumber pendapatan.
    affiliate_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # URL halaman produk biasa, bukan URL affiliate.
    product_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id")
    )

    image_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    category: Mapped[Category] = relationship()


class Attribute(Base):
    __tablename__ = "attributes"

    id: Mapped[int] = mapped_column(primary_key=True)
    tipe_atribut: Mapped[str] = mapped_column(String(20))
    nilai_atribut: Mapped[str] = mapped_column(String(60))
    bobot: Mapped[float] = mapped_column(Float, default=0)


class ProductAttribute(Base):
    __tablename__ = "product_attributes"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_type: Mapped[str] = mapped_column(String(10))
    product_id: Mapped[int] = mapped_column(Integer)

    attribute_id: Mapped[int] = mapped_column(
        ForeignKey("attributes.id")
    )


class AffiliateClick(Base):
    """
    Data historis klik lama.
    Dipertahankan agar histori database tidak hilang.
    Tidak digunakan oleh model bisnis baru.
    """
    __tablename__ = "affiliate_clicks"

    id: Mapped[int] = mapped_column(primary_key=True)

    dupe_id: Mapped[int] = mapped_column(
        ForeignKey("dupe_products.id")
    )

    reference_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    clicked_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
    )


class DupeRecommendation(Base):
    __tablename__ = "dupe_recommendations"

    __table_args__ = (
        UniqueConstraint(
            "high_end_product_id",
            "dupe_product_id",
            name="uq_dupe_recommendation",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    high_end_product_id: Mapped[int] = mapped_column(
        ForeignKey("high_end_products.id")
    )

    dupe_product_id: Mapped[int] = mapped_column(
        ForeignKey("dupe_products.id")
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    plan: Mapped[str] = mapped_column(
        String(20),
        default="free",
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    email_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    email_verification_token_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    email_verification_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    premium_until: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
    )


class UserSession(Base):
    __tablename__ = "user_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    token_hash: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        index=True,
        nullable=False,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
    )


class UserWishlist(Base):
    __tablename__ = "user_wishlists"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "dupe_product_id",
            name="uq_user_wishlist"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
    )

    dupe_product_id: Mapped[int] = mapped_column(
        ForeignKey("dupe_products.id"),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    user: Mapped[User] = relationship()
    dupe_product: Mapped[DupeProduct] = relationship()



class UserSearchHistory(Base):
    __tablename__ = "user_search_histories"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
    )

    high_end_product_id: Mapped[int] = mapped_column(
        ForeignKey("high_end_products.id"),
        nullable=False
    )

    max_price: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    result_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    user: Mapped[User] = relationship()
    high_end_product: Mapped[HighEndProduct] = relationship()


class AISearchRateLimit(Base):
    """Counter kuota AI Smart Search per fingerprint klien dan jendela waktu."""

    __tablename__ = "ai_search_rate_limits"

    client_key: Mapped[str] = mapped_column(
        String(64),
        primary_key=True,
    )

    window_started_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    request_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )


class PaymentTransaction(Base):
    __tablename__ = "payment_transactions"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    order_id: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False
    )

    transaction_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    gross_amount: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False
    )

    payment_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    fraud_status: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True
    )

    snap_token: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    redirect_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    paid_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )
