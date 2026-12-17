"""Unit and API tests for Sentiment Classification, Showcase, and Priority Alerts."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1 import sentiment as sentiment_api
from app.schemas.sentiment import PriorityLevel, SentimentLabel
from app.services.ai.sentiment_classifier import (
    extract_benefit_topics,
    predict_sentiment,
    reset_runtime_caches,
)


@pytest.fixture(autouse=True)
def _clean_sentiment_caches():
    reset_runtime_caches()
    yield
    reset_runtime_caches()


def test_positive_review_marked_as_showcase_candidate() -> None:
    text = "Susunya gurih alami, tidak bau prengus sama sekali, dan sampai rumah masih beku pakai ice gel."
    prediction = predict_sentiment(text, review_id="rev-pos-1")

    assert prediction.label == SentimentLabel.POSITIVE
    assert prediction.confidence >= 0.55
    assert prediction.is_showcase_candidate is True
    assert prediction.is_priority_alert is False
    topics = extract_benefit_topics(text)
    assert "rasa_tidak_prengus" in topics
    assert "pengiriman_cold_chain" in topics


def test_neutral_review_is_neither_showcase_nor_alert() -> None:
    text = "Rasanya standar susu kambing pada umumnya, lumayan oke untuk dicoba pertama kali."
    prediction = predict_sentiment(text, review_id="rev-neu-1")

    assert prediction.label == SentimentLabel.NEUTRAL
    assert prediction.is_showcase_candidate is False
    assert prediction.is_priority_alert is False
    assert prediction.priority_level is None


def test_negative_cold_chain_review_triggers_high_priority_alert() -> None:
    text = "Kecewa banget, susu sampai sudah cair total, hangat, dan bau asam seperti basi."
    prediction = predict_sentiment(text, review_id="rev-neg-high")

    assert prediction.label == SentimentLabel.NEGATIVE
    assert prediction.is_showcase_candidate is False
    assert prediction.is_priority_alert is True
    assert prediction.priority_level == PriorityLevel.HIGH
    assert prediction.alert_reason is not None


def test_negative_order_issue_triggers_medium_priority_alert() -> None:
    text = "Jumlah botol yang dikirim kurang satu dari pesanan dan admin lambat membalas chat."
    prediction = predict_sentiment(text, review_id="rev-neg-med")

    assert prediction.label == SentimentLabel.NEGATIVE
    assert prediction.is_priority_alert is True
    assert prediction.priority_level == PriorityLevel.MEDIUM


def test_sentiment_fastapi_endpoints_end_to_end() -> None:
    app = FastAPI()
    app.include_router(sentiment_api.router)
    client = TestClient(app)

    # Single predict (positive -> showcase)
    res_pos = client.post(
        "/api/v1/sentiment/predict",
        json={
            "review_id": "api-pos-1",
            "text": "Susu kambingnya segar banget, tidak prengus, cocok untuk keluarga. Pasti repeat order!",
        },
    )
    assert res_pos.status_code == 200
    body_pos = res_pos.json()
    assert body_pos["data"]["label"] == "positive"
    assert body_pos["data"]["is_showcase_candidate"] is True
    assert body_pos["meta"]["model_version"] == "sentiment-prdect-goatmilk-lr-v2"

    # Batch predict (neutral + negative high-priority)
    res_batch = client.post(
        "/api/v1/sentiment/batch",
        json={
            "items": [
                {
                    "review_id": "api-neu-1",
                    "text": "Produk sesuai deskripsi, pengiriman standar sesuai estimasi.",
                },
                {
                    "review_id": "api-neg-1",
                    "text": "Botolnya bocor di jalan dan pecah, isi susu tumpah membasahi kardus.",
                },
            ]
        },
    )
    assert res_batch.status_code == 200
    batch_data = res_batch.json()["data"]
    assert len(batch_data) == 2
    assert batch_data[1]["label"] == "negative"
    assert batch_data[1]["is_priority_alert"] is True
    assert batch_data[1]["priority_level"] == "high"

    # Showcase list contains positive review
    res_show = client.get("/api/v1/sentiment/showcase")
    assert res_show.status_code == 200
    showcase_ids = [item["id"] for item in res_show.json()["data"]]
    assert "api-pos-1" in showcase_ids

    # Priority alerts list contains negative high-priority review
    res_alerts = client.get("/api/v1/sentiment/priority-alerts")
    assert res_alerts.status_code == 200
    alert_ids = [item["id"] for item in res_alerts.json()["data"]]
    assert "api-neg-1" in alert_ids

    # Validation error on empty text / unknown field
    res_invalid = client.post(
        "/api/v1/sentiment/predict",
        json={"text": "a", "unexpected": True},
    )
    assert res_invalid.status_code == 422

