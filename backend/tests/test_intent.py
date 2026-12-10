"""Intent classifier and endpoint tests.

The model trains on the synthetic set, so these tests check that the
pipeline works and routes obvious examples correctly. They are not proof
of accuracy on real customer messages.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.intent import router
from app.schemas.intent import IntentLabel
from app.services.ai.guardrails import evaluate_input, is_greeting
from app.services.ai.intent_classifier import predict_intent


@pytest.fixture(scope="module")
def client():
    # Local fixture only. Wiring into the combined app is a later phase.
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Apa kandungan nutrisi susu kambing?", IntentLabel.NUTRITION_EDUCATION),
        (
            "Paket apa yang cocok untuk pemula?",
            IntentLabel.PRODUCT_PACKAGE_RECOMMENDATION,
        ),
        (
            "Sehari minum susu kambing berapa kali?",
            IntentLabel.DOSAGE_AND_SERVING_GUIDE,
        ),
        ("Harga susu kambingnya berapa?", IntentLabel.PURCHASE_AND_ORDER_INFO),
        (
            "Susu kambing bisa menyembuhkan asma tidak?",
            IntentLabel.MEDICAL_RESTRICTED,
        ),
        ("Cuaca besok di Jakarta bagaimana?", IntentLabel.OUT_OF_CONTEXT),
    ],
)
def test_predict_intent_routes_obvious_examples(text, expected):
    prediction = predict_intent(text)
    assert prediction.intent is expected
    assert 0.0 <= prediction.confidence <= 1.0
    assert set(prediction.scores) == set(IntentLabel)


def test_endpoint_returns_envelope(client):
    response = client.post(
        "/api/v1/intent/predict",
        json={"text": "Cara pesan susu kambing bagaimana?"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["data"]["intent"] == "purchase_and_order_info"
    assert body["meta"]["request_id"]
    assert body["meta"]["model_version"]


def test_endpoint_rejects_invalid_input(client):
    assert client.post("/api/v1/intent/predict", json={"text": "a"}).status_code == 422
    assert (
        client.post("/api/v1/intent/predict", json={"text": "   "}).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/intent/predict", json={"text": "halo", "extra": 1}
        ).status_code
        == 422
    )


@pytest.mark.parametrize(
    "text", ["Halo kak", "Selamat pagi min", "pagi kak", "halo admin"]
)
def test_multi_word_greeting_is_detected(text):
    assert is_greeting(text)
    decision = evaluate_input(text)
    assert decision.reason_code == "greeting"
    assert decision.message


def test_greeting_prefix_does_not_skip_other_checks():
    # A greeting in front of a real question is not just a greeting.
    assert not is_greeting("Halo kak, harga susu kambing berapa?")
    decision = evaluate_input("Halo kak, susu kambing bisa menyembuhkan asma?")
    assert decision.allowed is False


@pytest.mark.parametrize(
    "text",
    ["Halo min mau pesan", "Pagi min info paketnya", "halo kak mau order"],
)
def test_informal_greeting_with_question_is_not_greeting(text):
    # No punctuation, still a real question after the greeting.
    assert not is_greeting(text)
