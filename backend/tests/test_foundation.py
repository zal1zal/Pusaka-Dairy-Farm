from pathlib import Path
from runpy import run_module

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool

from app.core import config
from app.factory import create_app


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch):
    for name in ("APP_NAME", "APP_ENV", "DEBUG", "DATABASE_URL", "CORS_ORIGINS"):
        monkeypatch.delenv(name, raising=False)


def test_application_entrypoint(monkeypatch):
    monkeypatch.setattr(config, "api_settings", lambda: config.Settings(_env_file=None))
    with TestClient(run_module("app.main")["app"]) as http:
        assert http.get("/api/v1/health/ready").json()["database"] == "not_configured"


def test_tracked_data_placeholders_contain_no_private_inputs():
    data = Path(__file__).resolve().parents[2] / "data"
    for name in (
        "knowledge_base/faq_pusaka_dairy.md",
        "knowledge_base/goat_milk_benefits.md",
        "knowledge_base/products_catalog.json",
        "synthetic/sample_ads_insights.csv",
        "synthetic/sample_reviews.csv",
        "synthetic/sample_sales.csv",
    ):
        path = data / name
        if path.exists():
            assert path.stat().st_size == 0, f"Review tracked data before sharing: {name}"


def test_api_reads_neon_env_without_retargeting_migrations(tmp_path):
    backend = tmp_path / "backend"
    backend.mkdir()
    (tmp_path / ".env.local").write_text("DATABASE_URL=postgresql://localhost/neon\n")
    assert config.api_settings(backend).database_url.get_secret_value().endswith("/neon")
    assert config.Settings(_env_file=backend / ".env").database_url is None
    (backend / ".env").write_text("DATABASE_URL=postgresql://localhost/dev\n")
    assert config.api_settings(backend).database_url.get_secret_value().endswith("/dev")
    (backend / ".env").write_text("DATABASE_URL=\n")
    assert config.api_settings(backend).database_url is None


@pytest.fixture
def client():
    settings = config.Settings(_env_file=None)
    with TestClient(create_app(settings)) as http:
        yield http


def test_live_without_database(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok", "service": "pusaka-dairy-api", "version": "0.1.0"
    }
    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 503
    assert ready.json() == {"status": "not_ready", "database": "not_configured"}


def test_openapi_routes_are_versioned_once(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert "/api/v1/health" in paths
    assert "/api/v1/health/ready" in paths
    assert not any("/api/v1/api/v1/" in path for path in paths)
    assert client.get("/health").status_code == 404
    assert client.get("/docs").status_code == 200


def test_only_configured_browser_origin(client):
    for origin, allowed in [("http://localhost:3000", True), ("https://other.invalid", False)]:
        response = client.get("/api/v1/health", headers={"Origin": origin})
        assert response.headers.get("access-control-allow-origin") == (origin if allowed else None)


@pytest.mark.parametrize("values", [
    {"app_env": "production"},
    {"app_env": "production", "debug": True, "database_url": "postgresql://localhost/test",
     "cors_origins": ["https://app.example.com"]},
    {"cors_origins": ["*"]},
    {"database_url": "sqlite:///test.db"},
    {"database_url": "postgresql://localhost/test?sslmode=disable"},
])
def test_reject_unsafe_settings(values):
    with pytest.raises(ValidationError):
        config.Settings(_env_file=None, **values)


def test_unreachable_database_does_not_leak_details():
    # Local closed port only. Never use a developer's configured database.
    settings = config.Settings(
        _env_file=None, database_url="postgresql://demo:secret-marker@127.0.0.1:1/example"
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/health/ready")
        assert response.status_code == 503
        assert response.json() == {"status": "not_ready", "database": "unavailable"}
        assert client.get("/api/v1/health").status_code == 200


def test_readiness_releases_connection_after_success(client):
    # Exercise real SELECT 1 and session cleanup, without any network or tables.
    engine = create_engine(
        "sqlite://", poolclass=QueuePool, connect_args={"check_same_thread": False}
    )
    try:
        client.app.state.session_factory = sessionmaker(engine)
        response = client.get("/api/v1/health/ready")
        assert response.status_code == 200
        assert response.json() == {"status": "ready", "database": "ready"}
        assert engine.pool.checkedout() == 0
    finally:
        engine.dispose()


def test_unexpected_error_is_sanitized():
    app = create_app(config.Settings(_env_file=None))

    @app.get("/fail")
    def fail():
        raise RuntimeError("secret-marker")

    with TestClient(app, raise_server_exceptions=False) as http:
        response = http.get("/fail")
        assert response.status_code == 500
        assert response.json()["error"]["code"] == "INTERNAL_ERROR"
        assert "secret-marker" not in response.text
