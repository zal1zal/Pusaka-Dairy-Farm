from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.factory import create_app

BLUEPRINT = Path(__file__).resolve().parents[2] / "render.yaml"


def test_render_starts_one_manual_service_with_access_to_repository_data():
    blueprint = yaml.safe_load(BLUEPRINT.read_text())
    assert blueprint and len(blueprint["services"]) == 1
    service = blueprint["services"][0]
    assert (service["type"], service["runtime"], service["plan"]) == ("web", "python", "free")
    assert service["autoDeployTrigger"] == "off"
    assert service.get("rootDir", ".") == "."
    assert "$PORT" in service["startCommand"]
    assert "preDeployCommand" not in service
    assert "alembic" not in service["buildCommand"] + service["startCommand"]


def test_render_production_settings_allow_only_the_configured_web_origin(monkeypatch):
    service = yaml.safe_load(BLUEPRINT.read_text())["services"][0]
    assert service["healthCheckPath"] == "/api/v1/health"
    for key in Settings.model_fields:
        monkeypatch.delenv(key.upper(), raising=False)
    inputs = {
        "DATABASE_URL": "postgresql://127.0.0.1:1/example?sslmode=require",
        "CORS_ORIGINS": '["https://demo.example.org"]',
    }
    for entry in service["envVars"]:
        key = entry["key"]
        if key in inputs:
            assert entry["sync"] is False and "value" not in entry
            monkeypatch.setenv(key, inputs[key])
        else:
            assert key not in {"CHAT_GEMINI_API_KEY", "ADMIN_ACCESS_KEY"}
            monkeypatch.setenv(key, entry["value"])

    settings = Settings(_env_file=None)
    assert settings.app_env == "production" and not settings.debug
    with TestClient(create_app(settings)) as client:
        response = client.get(service["healthCheckPath"])
        assert response.status_code == 200 and response.json()["status"] == "ok"
        for origin, allowed in [("https://demo.example.org", True), ("https://other.example.org", False)]:
            preflight = client.options("/api/v1/chat", headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            })
            assert preflight.headers.get("access-control-allow-origin") == (origin if allowed else None)
