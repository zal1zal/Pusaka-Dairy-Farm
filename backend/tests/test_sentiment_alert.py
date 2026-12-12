"""Sentiment classifier, showcase/alert rules, and endpoint tests.

The model trains on the synthetic set, so these tests check that the
pipeline and the rules work on obvious examples. They are not proof of
accuracy on real customer reviews.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.sentiment import router
from app.schemas.sentiment import PriorityLevel, SentimentLabel
from app.services.ai.sentiment_classifier import predict_sentiment


@pytest.fixture(scope="module")
def client():
    # Local fixture only. Wiring into the combined app is a later phase.
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Rasanya creamy dan tidak amis, anak saya suka", SentimentLabel.POSITIVE),
        ("Kirain bakal prengus, ternyata segar dan enak", SentimentLabel.POSITIVE),
        ("Rasanya biasa saja, standar susu kambing", SentimentLabel.NEUTRAL),
        ("Susunya asam dan basi, kemasan bocor, kecewa", SentimentLabel.NEGATIVE),
        ("Admin slow respon, pengiriman lama banget", SentimentLabel.NEGATIVE),
    ],
)
def test_predict_sentiment_obvious_examples(text, expected):
    prediction = predict_sentiment(text)
    assert prediction.label is expected
    assert 0.0 <= prediction.confidence <= 1.0
    assert set(prediction.scores) == set(SentimentLabel)


def test_showcase_candidate_is_strict():
    prediction = predict_sentiment(
        "Kirain bakal prengus, ternyata segar dan enak, bakal pesan lagi"
    )
    assert prediction.label is SentimentLabel.POSITIVE
    assert prediction.is_showcase_candidate is True
    assert prediction.is_priority_alert is False


def test_negative_quality_complaint_is_high_priority():
    prediction = predict_sentiment(
        "Susunya asam dan basi pas sampai, kemasan bocor, kecewa banget"
    )
    assert prediction.label is SentimentLabel.NEGATIVE
    assert prediction.is_priority_alert is True
    assert prediction.priority_level is PriorityLevel.HIGH
    assert prediction.alert_reason
    assert prediction.is_showcase_candidate is False


def test_neutral_review_is_not_alert_or_showcase():
    prediction = predict_sentiment("Rasanya biasa saja, standar susu kambing")
    assert prediction.is_priority_alert is False
    assert prediction.is_showcase_candidate is False
    assert prediction.priority_level is None


def test_predict_endpoint_envelope(client):
    response = client.post(
        "/api/v1/sentiment/predict",
        json={"text": "Rasanya enak dan segar, anak suka", "review_id": "r-1"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["data"]["label"] == "positive"
    assert body["data"]["review_id"] == "r-1"
    assert body["meta"]["model_version"] == "sentiment-synthetic-v1"
    assert body["meta"]["request_id"]


def test_batch_endpoint_matches_single(client):
    texts = [
        "Rasanya enak dan segar, anak suka",
        "Susunya basi dan kemasan bocor, kecewa banget",
    ]
    response = client.post(
        "/api/v1/sentiment/batch",
        json={"items": [{"text": text} for text in texts]},
    )
    assert response.status_code == 200
    labels = [item["label"] for item in response.json()["data"]]
    assert labels == [predict_sentiment(text).label.value for text in texts]


def test_empty_text_rejected(client):
    response = client.post("/api/v1/sentiment/predict", json={"text": "  "})
    assert response.status_code == 422


def test_negated_quality_keyword_is_not_high_alert():
    prediction = predict_sentiment(
        "Kemasan aman tidak bocor, susunya tidak asam, rasanya segar dan enak"
    )
    assert prediction.priority_level is not PriorityLevel.HIGH


def test_batch_whitespace_item_rejected(client):
    response = client.post(
        "/api/v1/sentiment/batch", json={"items": [{"text": "   "}]}
    )
    assert response.status_code == 422


def test_empty_batch_rejected(client):
    response = client.post("/api/v1/sentiment/batch", json={"items": []})
    assert response.status_code == 422
