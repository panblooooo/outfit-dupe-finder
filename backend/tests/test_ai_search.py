
from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models
from app.database import Base
from app.routers.ai_search import SmartSearchRequest
from app.services import ai_search
from app.services.ai_search_rate_limit import consume_ai_search_request


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, autoflush=False)

    with session_factory() as session:
        yield session

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_validasi_kueri_menerima_panjang_2_sampai_120_karakter():
    assert SmartSearchRequest(query="ab").query == "ab"
    assert SmartSearchRequest(query="x" * 120).query == "x" * 120

    with pytest.raises(ValidationError):
        SmartSearchRequest(query="a")

    with pytest.raises(ValidationError):
        SmartSearchRequest(query="x" * 121)


def test_alias_atribut_indonesia_inggris_dicocokkan_dua_arah():
    assert ai_search._canonical_value(
        "Cotton",
        ["katun"],
        attribute="bahan",
    ) == "katun"

    assert ai_search._canonical_value(
        "potongan lebar",
        ["wide leg"],
        attribute="fit",
    ) == "wide leg"

    assert ai_search._was_attribute_mentioned(
        "jaket navy berbahan cotton",
        "warna",
        "navy",
    )

    assert ai_search._was_attribute_mentioned(
        "jaket navy berbahan cotton",
        "bahan",
        "katun",
    )


def test_validasi_atribut_tidak_menyimpulkan_workwear_dari_work_jacket():
    assert not ai_search._was_attribute_mentioned(
        "work jacket navy",
        "style",
        "workwear",
    )


def test_bahan_umum_cocok_dengan_bahan_majemuk():
    assert ai_search._attribute_value_matches(
        "bahan",
        "cotton",
        ["katun twill"],
    )

    assert ai_search._attribute_value_matches(
        "bahan",
        "katun",
        ["katun canvas"],
    )

    assert not ai_search._attribute_value_matches(
        "bahan",
        "cotton",
        ["wool blend"],
    )


def test_pencocokan_jenis_produk_mendukung_sinonim_hyphen_dan_typo():
    assert ai_search._matches_product_type(
        "Uniqlo Work Jacket",
        "jaket kerja",
    )

    assert ai_search._matches_product_type(
        "Massimo Dutti Wide Leg Trousers",
        "wide-leg pants",
    )

    assert ai_search._matches_product_type(
        "Uniqlo Work Jacket",
        "work jackte",
    )

    assert not ai_search._matches_product_type(
        "COS Knit Sweater",
        "jaket kerja",
    )


def test_keyword_brand_harus_terdapat_di_nama_produk():
    assert ai_search._matches_keywords(
        "Mango Pleated Midi Skirt",
        ["Mango"],
    )

    assert not ai_search._matches_keywords(
        "Mango Pleated Midi Skirt",
        ["Zara"],
    )


def test_ai_search_mencocokkan_produk_dengan_alias_database(db_session, monkeypatch):
    category = models.Category(nama_kategori="Outer")
    db_session.add(category)
    db_session.flush()

    attribute_values = [
        ("warna", "navy"),
        ("bahan", "katun twill"),
        ("fit", "boxy"),
        ("style", "workwear"),
    ]
    attributes = {}
    for attribute_type, value in attribute_values:
        attribute = models.Attribute(
            tipe_atribut=attribute_type,
            nilai_atribut=value,
        )
        db_session.add(attribute)
        db_session.flush()
        attributes[attribute_type] = attribute

    # Kosakata global juga dapat memuat istilah dari produk lain (misalnya
    # bahan cotton pada dupe), sementara produk acuan memakai "katun twill".
    db_session.add(
        models.Attribute(tipe_atribut="bahan", nilai_atribut="cotton")
    )

    work_jacket = models.HighEndProduct(
        brand="Uniqlo",
        nama_produk="Work Jacket",
        harga=799000,
        category_id=category.id,
    )
    unrelated_product = models.HighEndProduct(
        brand="COS",
        nama_produk="Knit Sweater",
        harga=1290000,
        category_id=category.id,
    )
    db_session.add_all([work_jacket, unrelated_product])
    db_session.flush()

    for attribute_type in ("warna", "bahan", "fit", "style"):
        db_session.add(
            models.ProductAttribute(
                product_type="high_end",
                product_id=work_jacket.id,
                attribute_id=attributes[attribute_type].id,
            )
        )
    db_session.commit()

    parsed = ai_search.SmartSearchInterpretation(
        category="Outer",
        product_type="jaket kerja",
        keywords=[],
        warna="Navy",
        bahan="Cotton",
        fit="boxy",
        style="workwear",
        summary="Jaket kerja navy berbahan cotton dengan potongan boxy.",
    )
    monkeypatch.setattr(
        ai_search,
        "_interpret_query",
        lambda query, categories, vocab: parsed,
    )

    result = ai_search.search_catalog_with_ai(
        db_session,
        "jaket kerja navy cotton boxy",
    )

    assert [item["nama_produk"] for item in result["data"]] == ["Work Jacket"]
    assert result["meta"]["interpretation"]["attributes"] == {
        "warna": "navy",
        "bahan": "cotton",
        "fit": "boxy",
    }
    assert result["meta"]["no_results"] is False


def test_ai_search_memberi_status_kosong_jika_produk_tidak_cocok(
    db_session,
    monkeypatch,
):
    category = models.Category(nama_kategori="Outer")
    db_session.add(category)
    db_session.commit()

    parsed = ai_search.SmartSearchInterpretation(
        category="Outer",
        product_type="biker jacket",
        keywords=[],
        warna=None,
        bahan=None,
        fit=None,
        style=None,
        summary="Mencari jaket biker.",
    )
    monkeypatch.setattr(
        ai_search,
        "_interpret_query",
        lambda query, categories, vocab: parsed,
    )

    result = ai_search.search_catalog_with_ai(db_session, "biker jacket")

    assert result["data"] == []
    assert result["meta"]["total"] == 0
    assert result["meta"]["no_results"] is True


def test_pembatasan_ai_search_disimpan_dan_di_reset_per_window(db_session):
    now = datetime(2026, 12, 16, 1, 0, tzinfo=timezone.utc)

    assert consume_ai_search_request(
        db_session,
        "fingerprint-test",
        limit=2,
        window_seconds=600,
        now=now,
    ) is None

    assert consume_ai_search_request(
        db_session,
        "fingerprint-test",
        limit=2,
        window_seconds=600,
        now=now + timedelta(seconds=1),
    ) is None

    retry_after = consume_ai_search_request(
        db_session,
        "fingerprint-test",
        limit=2,
        window_seconds=600,
        now=now + timedelta(seconds=2),
    )
    assert retry_after == 598

    retry_after_after_reset = consume_ai_search_request(
        db_session,
        "fingerprint-test",
        limit=2,
        window_seconds=600,
        now=now + timedelta(seconds=601),
    )
    assert retry_after_after_reset is None

    record = db_session.scalar(
        select(models.AISearchRateLimit).where(
            models.AISearchRateLimit.client_key == "fingerprint-test"
        )
    )
    assert record.request_count == 1
