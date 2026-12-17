"""Run offline by default. Optional Postgres tests require a disposable Neon child."""

import os
from base64 import urlsafe_b64encode
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.core.database import build_engine
from app.factory import create_app
from app.models.base import Base

PATH = "/api/v1/catalog/products"


@pytest.fixture
def app():
    with pytest.MonkeyPatch.context() as env:
        for key in Settings.model_fields:
            env.delenv(key.upper(), raising=False)
        yield create_app(Settings(_env_file=None))


def test_missing_database_is_not_an_empty_store(app):
    with TestClient(app) as client:
        res = client.get(PATH)
        assert res.status_code == 503
        assert res.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


@pytest.fixture
def database():
    url = os.getenv("CATALOG_TEST_DATABASE_URL")
    if url:
        engine = build_engine(Settings(_env_file=None, database_url=url, app_env="test"))
        # Never run fixtures against an implicit DATABASE_URL or shared branch.
        expected = os.environ["CATALOG_TEST_ENDPOINT"]
        if not expected.startswith("ep-") or engine.url.host.split(".")[0] != expected:
            pytest.fail("Test database endpoint mismatch")
        with engine.connect() as conn:
            if (
                conn.scalar(text("select current_setting('neon.branch_id')"))
                != os.environ["CATALOG_TEST_BRANCH_ID"]
            ):
                pytest.fail("Test branch mismatch")
    else:
        engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(engine)
    try:
        with engine.connect() as conn:
            transaction = conn.begin()
            try:
                yield sessionmaker(conn, join_transaction_mode="create_savepoint")
            finally:
                transaction.rollback()
    finally:
        engine.dispose()


@pytest.fixture
def client(app, database):
    with TestClient(app) as http:
        app.state.session_factory = database
        yield http


def offer(slug, **overrides):
    from app.models.product import Product

    values = dict(
        code=slug.upper(),
        slug=slug,
        name=slug,
        category="susu",
        description="Contoh",
        published_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
    )
    return Product(**(values | overrides))


def test_chat_retrieves_only_public_products(client, database, monkeypatch):
    monkeypatch.delenv("CHAT_GEMINI_API_KEY", raising=False)
    with database.begin() as db:
        db.add_all([offer("susu-demo", price_idr=25000), offer("private", published_at=None)])
    result = client.post("/api/v1/chat", json={"message": "Berapa harga produk susu kambing?"})
    assert result.status_code == 200
    reply = result.json()["data"]["reply"]
    assert "susu-demo" in reply and "25.000" in reply and "private" not in reply


def test_empty_and_unpublished(client, database):
    assert client.get(PATH).json()["data"] == {"items": [], "next_cursor": None}
    now = datetime.now(timezone.utc)
    with database.begin() as db:
        db.add_all(
            [
                offer("draft", published_at=None),
                offer("old", archived_at=now),
                offer("future", published_at=now + timedelta(days=1)),
            ]
        )
    assert not client.get(PATH).json()["data"]["items"]
    for slug in ["draft", "old", "future", "missing"]:
        assert client.get(f"{PATH}/{slug}").status_code == 404


def test_listing_wins_and_fallback_is_per_platform(client, database):
    from app.models.product import MarketplaceLink, ProductImage

    with database.begin() as db:
        p = offer("demo", highlights=["Beku"], target_audience=["Keluarga"])
        db.add_all([p, offer("other")])
        db.flush()
        db.add_all(
            [
                MarketplaceLink(platform="shopee", url="https://shopee.co.id/demo", active=True),
                MarketplaceLink(
                    platform="tokopedia", url="https://www.tokopedia.com/demo", active=True
                ),
                MarketplaceLink(
                    product_id=p.id,
                    platform="shopee",
                    active=True,
                    url="https://shopee.co.id/product/123/456",
                ),
                MarketplaceLink(
                    product_id=p.id,
                    platform="tokopedia",
                    active=False,
                    url="https://www.tokopedia.com/demo/inactive",
                ),
                ProductImage(
                    product_id=p.id, url="/assets/back.webp", alt_text="Belakang", position=1
                ),
                ProductImage(
                    product_id=p.id, url="/assets/front.webp", alt_text="Depan", position=0
                ),
            ]
        )
    item = client.get(f"{PATH}/demo").json()["data"]
    assert item["price_idr"] is None and item["highlights"] == ["Beku"]
    assert item["cover"] == item["images"][0]
    assert item["cover"]["alt_text"] == "Depan"
    assert [(x["platform"], x["destination"]) for x in item["links"]] == [
        ("shopee", "listing"),
        ("tokopedia", "storefront"),
    ]
    other = client.get(f"{PATH}/other").json()["data"]
    assert [x["destination"] for x in other["links"]] == ["storefront", "storefront"]
    assert other["links"][1]["id"] == item["links"][1]["id"]
    summaries = client.get(PATH).json()["data"]["items"]
    assert next(x for x in summaries if x["code"] == "DEMO")["links"] == item["links"]


def test_pagination_ties_filter_and_validation(client, database):
    with database.begin() as db:
        db.add_all([offer("a"), offer("b"), offer("c", category="lain")])
    params = {"category": "susu", "limit": 1}
    page = client.get(PATH, params=params).json()["data"]
    assert page["next_cursor"] and page["items"][0]["links"] == []
    params["cursor"] = page["next_cursor"]
    last = client.get(PATH, params=params).json()["data"]
    assert last["next_cursor"] is None
    assert {page["items"][0]["slug"], last["items"][0]["slug"]} == {"a", "b"}
    assert client.get(PATH, params={"cursor": "not-a-cursor"}).status_code == 400
    assert client.get(PATH, params={"limit": 101}).status_code == 422
    assert client.get(PATH, params={"unknown": 1}).status_code == 422


def test_cursor_must_use_canonical_timestamp_and_uuid(client):
    cursor = urlsafe_b64encode(b"2025-01-01|aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa").decode()
    assert client.get(PATH, params={"cursor": cursor}).status_code == 400


def test_invalid_imported_assets_are_omitted_without_hiding_product(client, database):
    from app.models.product import MarketplaceLink, ProductImage

    with database.begin() as db:
        p = offer("asset")
        db.add(p)
        db.flush()
        db.add_all(
            [
                ProductImage(
                    product_id=p.id, url="//invalid.test/a.png", alt_text="Unsafe", position=0
                ),
                ProductImage(product_id=p.id, url="/assets/b.webp", alt_text="Valid", position=1),
                MarketplaceLink(
                    product_id=p.id, platform="shopee", url="https://invalid.test", active=True
                ),
                MarketplaceLink(
                    platform="shopee", url="https://shopee.co.id/shop_demo", active=True
                ),
            ]
        )
    item = client.get(PATH).json()["data"]["items"][0]
    assert item["cover"]["position"] == 1
    assert item["links"][0]["destination"] == "storefront"
    assert client.get(f"{PATH}/asset").json()["data"]["images"] == [item["cover"]]


@pytest.mark.parametrize(
    "url",
    [
        "https://shopee.co.id.evil.invalid/demo",
        "https://user@shopee.co.id/demo",
        "http://shopee.co.id/demo",
        "https://shopee.co.id/redirect?url=other",
        "https://www.tokopedia.com/demo",
        "https://shopee.co.id/demo/other",
        "https://shopee.co.id/milk-i.123.456",
    ],
)
def test_unapproved_storefront_rejected(url):
    from app.schemas.catalog import MarketplaceLinkInput

    with pytest.raises(ValueError):
        MarketplaceLinkInput(platform="shopee", destination="storefront", url=url)


@pytest.mark.parametrize("scope", ["listing", "storefront"])
def test_only_one_active_link_per_scope(database, scope):
    from app.models.product import MarketplaceLink

    with database.begin() as db:
        product = offer("demo")
        db.add(product)
        db.flush()
        attrs = dict(
            product_id=product.id if scope == "listing" else None,
            platform="shopee",
            url="https://shopee.co.id/demo",
        )
        db.add_all([MarketplaceLink(**attrs, active=True), MarketplaceLink(**attrs, active=False)])
    with pytest.raises(IntegrityError), database.begin() as db:
        db.add(MarketplaceLink(**attrs, active=True))


def test_duplicate_slug_and_nonpositive_price_rejected(database):
    with database.begin() as db:
        db.add(offer("demo"))
    for duplicate in [offer("demo", code="OTHER"), offer("free", price_idr=0)]:
        with pytest.raises(IntegrityError), database.begin() as db:
            db.add(duplicate)
