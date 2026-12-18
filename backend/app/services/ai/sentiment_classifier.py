"""Sentiment classification, showcase filtering, and priority alert service.

Trains the lightweight TF-IDF + balanced Logistic Regression pipeline once on
first use (matching ``intent_classifier.py``) and caches it in memory so the
service runs reliably both locally and on Render Free Tier (512 MB RAM) without
requiring committed binary artifacts or raw CSV files in git.

If ``SENTIMENT_DATA_PATH`` or ``data/synthetic/sample_reviews.csv`` exists
locally, training rows are loaded from that CSV. Otherwise, deterministic
synthetic seed rows are generated on the fly so deployment never fails.
"""

from __future__ import annotations

import csv
import os
import re
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.schemas.sentiment import (
    PriorityAlert,
    PriorityLevel,
    SentimentLabel,
    SentimentPrediction,
    Testimonial,
)

MODEL_VERSION = "sentiment-prdect-goatmilk-lr-v2"
_DATA_ENV = "SENTIMENT_DATA_PATH"
_DATA_CANDIDATES = (
    Path("data") / "processed" / "sentiment_combined.csv",
    Path("data") / "synthetic" / "sample_reviews.csv",
)
_ARTIFACT_PATH = Path(__file__).resolve().parents[2] / "models_store" / "sentiment_classifier.joblib"
_SHOWCASE_MIN_CONFIDENCE = 0.55

_lock = threading.Lock()
_pipeline: Any = None
_recent_showcase: list[Testimonial] = []
_recent_alerts: list[PriorityAlert] = []

_BENEFIT_TOPIC_PATTERNS: dict[str, tuple[str, ...]] = {
    "rasa_tidak_prengus": ("prengus", "gurih", "creamy", "enak", "segar", "rasa"),
    "pengiriman_cold_chain": ("beku", "dingin", "ice gel", "thermal", "kurir", "pengiriman", "cold chain"),
    "pencernaan": ("perut", "lambung", "pencernaan", "kembung", "enek"),
    "vitalitas": ("bugar", "stamina", "fit", "capek", "energi"),
    "tulang_sendi": ("tulang", "sendi", "kalsium", "lansia", "ibu", "orang tua"),
    "pet_care": ("kucing", "anjing", "anabul", "bulu"),
    "kemasan": ("botol", "segel", "kemasan", "packing", "bocor", "pecah"),
    "harga_paket": ("paket", "bundle", "harga", "worth it", "ongkir", "repeat order"),
}

_HIGH_SEVERITY_PATTERNS = (
    r"\bbasi\b",
    r"\basam\b",
    r"\bkecut\b",
    r"\bmenggumpal\b",
    r"\bcair total\b",
    r"\bhangat\b",
    r"\btidak dingin\b",
    r"\bbocor\b",
    r"\bpecah\b",
    r"\btumpah\b",
    r"\brembes\b",
    r"\bretak\b",
    r"\bmeluber\b",
)

_MEDIUM_SEVERITY_PATTERNS = (
    r"\bsalah kirim\b",
    r"\bkurang satu\b",
    r"\btidak sesuai\b",
    r"\blambat\b",
    r"\bterlalu lama\b",
    r"\bsangat lama\b",
    r"\bkomplain\b",
)


def _find_data_file() -> Path | None:
    override = os.environ.get(_DATA_ENV)
    if override:
        path = Path(override)
        if not path.is_file():
            raise FileNotFoundError(f"Configured {_DATA_ENV} not found: {path}")
        return path

    for parent in Path(__file__).resolve().parents:
        for rel_path in _DATA_CANDIDATES:
            candidate = parent / rel_path
            if candidate.is_file():
                return candidate
    return None


def _load_rows() -> tuple[list[str], list[str]]:
    data_path = _find_data_file()
    texts: list[str] = []
    labels: list[str] = []

    if data_path is not None:
        with data_path.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                texts.append(row["review_text"])
                labels.append(row["sentiment"])
    else:
        from scripts.generate_sentiment_synthetic_data import generate_sentiment_rows

        for row in generate_sentiment_rows():
            texts.append(row["review_text"])
            labels.append(row["sentiment"])

    if not texts:
        raise ValueError("sentiment training data is empty")
    return texts, labels


def build_pipeline() -> Any:
    """Word + character TF-IDF with balanced Logistic Regression for Indonesian reviews."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import FeatureUnion, Pipeline

    features = FeatureUnion(
        [
            (
                "word",
                TfidfVectorizer(
                    ngram_range=(1, 2), sublinear_tf=True, min_df=2, max_features=25000
                ),
            ),
            (
                "char",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    sublinear_tf=True,
                    min_df=3,
                    max_features=35000,
                ),
            ),
        ]
    )
    return Pipeline(
        [
            ("features", features),
            (
                "classifier",
                LogisticRegression(max_iter=1000, class_weight="balanced", C=2.0),
            ),
        ]
    )


def _get_pipeline() -> Any:
    global _pipeline
    if _pipeline is None:
        with _lock:
            if _pipeline is None:
                if not os.environ.get(_DATA_ENV) and _ARTIFACT_PATH.is_file():
                    import joblib

                    _pipeline = joblib.load(_ARTIFACT_PATH)
                else:
                    texts, labels = _load_rows()
                    pipeline = build_pipeline()
                    pipeline.fit(texts, labels)
                    _pipeline = pipeline
    return _pipeline


def _fallback_sentiment_scores(text: str) -> dict[SentimentLabel, float]:
    """Lightweight pure-Python lexicon fallback when scikit-learn is absent (e.g. Vercel)."""
    low = text.lower()
    pos_words = ("enak", "gurih", "segar", "mantap", "mantul", "cocok", "suka", "beku", "cepat", "rapi", "recommended", "repeat order", "bagus", "ramah")
    neg_words = ("kecewa", "basi", "asam", "kecut", "bocor", "pecah", "tumpah", "cair total", "hangat", "salah kirim", "kurang", "lambat", "parah", "kapok", "buruk")
    pos_hits = sum(1 for w in pos_words if w in low)
    neg_hits = sum(1 for w in neg_words if w in low)
    if neg_hits > pos_hits:
        return {SentimentLabel.NEGATIVE: 0.80, SentimentLabel.NEUTRAL: 0.12, SentimentLabel.POSITIVE: 0.08}
    if pos_hits > neg_hits:
        return {SentimentLabel.POSITIVE: 0.82, SentimentLabel.NEUTRAL: 0.12, SentimentLabel.NEGATIVE: 0.06}
    return {SentimentLabel.NEUTRAL: 0.66, SentimentLabel.POSITIVE: 0.20, SentimentLabel.NEGATIVE: 0.14}


def extract_benefit_topics(text: str) -> list[str]:
    """Deterministically extract mentioned product/service topics from a review."""
    lowered = text.lower()
    topics = [
        topic
        for topic, keywords in _BENEFIT_TOPIC_PATTERNS.items()
        if any(keyword in lowered for keyword in keywords)
    ]
    return topics[:10]


def _detect_alert_details(
    text: str, label: SentimentLabel
) -> tuple[bool, PriorityLevel | None, str | None]:
    lowered = text.lower()
    if any(re.search(pattern, lowered) for pattern in _HIGH_SEVERITY_PATTERNS):
        return (
            True,
            PriorityLevel.HIGH,
            "Indikasi kerusakan cold-chain, kemasan bocor/pecah, atau kualitas produk terganggu.",
        )
    if any(re.search(pattern, lowered) for pattern in _MEDIUM_SEVERITY_PATTERNS):
        if label == SentimentLabel.NEGATIVE:
            return (
                True,
                PriorityLevel.MEDIUM,
                "Keluhan ketepatan pesanan, keterlambatan pengiriman, atau respon layanan.",
            )
    if label == SentimentLabel.NEGATIVE:
        return (
            True,
            PriorityLevel.LOW,
            "Ulasan negatif pelanggan yang perlu ditinjau admin.",
        )
    return False, None, None


def predict_sentiment(
    text: str,
    review_id: str | None = None,
    record_result: bool = False,
) -> SentimentPrediction:
    """Classify one customer review and compute showcase / priority-alert flags."""
    try:
        pipeline = _get_pipeline()
        probabilities = pipeline.predict_proba([text])[0]
        scores = {
            SentimentLabel(label): round(float(probability), 4)
            for label, probability in zip(pipeline.classes_, probabilities)
        }
    except ImportError:
        scores = _fallback_sentiment_scores(text)
    best = max(scores, key=lambda label: scores[label])
    confidence = scores[best]

    is_alert, priority_level, alert_reason = _detect_alert_details(text, best)
    # Fail-safe for public UMKM dashboard: a severe spoilage/leakage complaint
    # must never be displayed with a "positive" badge alongside a HIGH alert.
    if is_alert and priority_level == PriorityLevel.HIGH and best == SentimentLabel.POSITIVE:
        best = SentimentLabel.NEGATIVE
        confidence = max(scores.get(SentimentLabel.NEGATIVE, 0.0), 0.75)

    is_showcase = (
        best == SentimentLabel.POSITIVE
        and confidence >= _SHOWCASE_MIN_CONFIDENCE
        and not is_alert
    )

    prediction = SentimentPrediction(
        review_id=review_id,
        label=best,
        confidence=confidence,
        scores=scores,
        is_showcase_candidate=is_showcase,
        is_priority_alert=is_alert,
        priority_level=priority_level,
        alert_reason=alert_reason,
    )

    if record_result:
        _record_prediction(text=text, prediction=prediction)

    return prediction


def _record_prediction(text: str, prediction: SentimentPrediction) -> None:
    now = datetime.now(timezone.utc)
    item_id = prediction.review_id or f"rev-{int(now.timestamp() * 1000)}"
    topics = extract_benefit_topics(text)

    with _lock:
        if prediction.is_showcase_candidate:
            _recent_showcase.insert(
                0,
                Testimonial(
                    id=item_id,
                    text=text,
                    label=prediction.label,
                    confidence=prediction.confidence,
                    benefit_topics=topics,
                    created_at=now,
                ),
            )
            del _recent_showcase[50:]

        if prediction.is_priority_alert and prediction.alert_reason:
            _recent_alerts.insert(
                0,
                PriorityAlert(
                    id=item_id,
                    text=text,
                    label=prediction.label,
                    confidence=prediction.confidence,
                    benefit_topics=topics,
                    created_at=now,
                    priority_level=prediction.priority_level or PriorityLevel.HIGH,
                    alert_reason=prediction.alert_reason,
                ),
            )
            del _recent_alerts[50:]


def list_showcase_testimonials(limit: int = 20) -> list[Testimonial]:
    """Return recent showcase-ready positive testimonials."""
    with _lock:
        return list(_recent_showcase[:limit])


def list_priority_alerts(limit: int = 20) -> list[PriorityAlert]:
    """Return recent negative/high-risk customer reviews needing follow-up."""
    with _lock:
        return list(_recent_alerts[:limit])


def reset_runtime_caches() -> None:
    """Clear in-memory showcase and alert caches (used in unit tests)."""
    with _lock:
        _recent_showcase.clear()
        _recent_alerts.clear()

