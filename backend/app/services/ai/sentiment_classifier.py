"""Sentiment classifier for testimonials, plus showcase and alert rules.

Labelled testimonials from the data team are not final yet, so the model
trains on the synthetic set in ``data/synthetic/sentiment_synthetic.csv``,
the same honest pattern as the intent classifier: training data in git,
model rebuilt on first use and cached in memory, no binary artifact.
Swap the CSV for real labelled data later and this module keeps working.

IndoBERT is compared in the notebook only. It is far too heavy for the
512 MB Render container, so production serving stays TF-IDF + Logistic
Regression.

The showcase and priority rules are pure functions over a prediction.
Reading testimonials from the database belongs to the dashboard work, so
nothing here touches storage.
"""

import csv
import os
import threading
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

from app.schemas.sentiment import (
    PriorityLevel,
    SentimentLabel,
    SentimentPrediction,
)

MODEL_VERSION = "sentiment-synthetic-v1"
_DATA_ENV = "SENTIMENT_DATA_PATH"
_DATA_RELATIVE = Path("data") / "synthetic" / "sentiment_synthetic.csv"

# Showcase is precision-first: a complaint must never reach the public
# testimonial wall. Priority alerts are recall-first: missing a quality
# complaint costs more than a false alarm nobody outside the team sees.
SHOWCASE_MIN_POSITIVE = 0.75
SHOWCASE_MAX_NEGATIVE = 0.10
SHOWCASE_MIN_WORDS = 3
ALERT_HIGH_NEGATIVE = 0.70
ALERT_MEDIUM_NEGATIVE = 0.45
ALERT_WATCH_NEGATIVE = 0.40
CRITICAL_KEYWORDS = (
    "basi",
    "asam",
    "kecut",
    "bocor",
    "pecah",
    "diare",
    "mules",
    "muntah",
    "menggumpal",
)

_lock = threading.Lock()
_pipeline: Pipeline | None = None


def _find_data_file() -> Path:
    override = os.environ.get(_DATA_ENV)
    if override:
        return Path(override)
    for parent in Path(__file__).resolve().parents:
        candidate = parent / _DATA_RELATIVE
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        "sentiment training data not found; expected data/synthetic/"
        "sentiment_synthetic.csv in the repository"
    )


def _load_rows() -> tuple[list[str], list[str]]:
    texts: list[str] = []
    labels: list[str] = []
    with _find_data_file().open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            texts.append(row["text"])
            labels.append(row["label"])
    if not texts:
        raise ValueError("sentiment training data is empty")
    return texts, labels


def build_pipeline() -> Pipeline:
    """Word features catch sentiment words, character features catch
    informal spellings that are common in marketplace reviews."""
    features = FeatureUnion(
        [
            ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
            (
                "char",
                TfidfVectorizer(
                    analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True
                ),
            ),
        ]
    )
    return Pipeline(
        [
            ("features", features),
            (
                "classifier",
                LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42),
            ),
        ]
    )


def _get_pipeline() -> Pipeline:
    global _pipeline
    if _pipeline is None:
        with _lock:
            if _pipeline is None:
                texts, labels = _load_rows()
                pipeline = build_pipeline()
                pipeline.fit(texts, labels)
                _pipeline = pipeline
    return _pipeline


_NEGATIONS = {"tidak", "tak", "nggak", "gak", "enggak", "bukan", "tanpa"}


def _critical_keywords(lowered: str) -> list[str]:
    """Quality keywords, ignoring negated mentions.

    "Kemasan aman tidak bocor" is praise, not a complaint, so a keyword
    directly preceded by a negation must not trigger a high alert.
    """
    words = lowered.replace(",", " ").replace(".", " ").split()
    found = []
    for index, word in enumerate(words):
        if word not in CRITICAL_KEYWORDS or word in found:
            continue
        window = words[max(0, index - 2) : index]
        if any(token in _NEGATIONS for token in window):
            continue
        found.append(word)
    return found


def _apply_rules(
    text: str, label: SentimentLabel, scores: dict[SentimentLabel, float]
) -> tuple[bool, bool, PriorityLevel | None, str | None]:
    positive = scores.get(SentimentLabel.POSITIVE, 0.0)
    negative = scores.get(SentimentLabel.NEGATIVE, 0.0)
    is_showcase = (
        label is SentimentLabel.POSITIVE
        and positive >= SHOWCASE_MIN_POSITIVE
        and negative <= SHOWCASE_MAX_NEGATIVE
        and len(text.split()) >= SHOWCASE_MIN_WORDS
    )
    lowered = text.lower()
    critical = _critical_keywords(lowered)
    if (label is SentimentLabel.NEGATIVE and negative >= ALERT_HIGH_NEGATIVE) or (
        negative >= ALERT_WATCH_NEGATIVE and critical
    ):
        reason = (
            f"Keluhan mutu terdeteksi ({', '.join(critical)}), "
            "perlu ditindaklanjuti."
            if critical
            else "Sentimen negatif dengan keyakinan tinggi, perlu ditindaklanjuti."
        )
        return is_showcase, True, PriorityLevel.HIGH, reason
    if (
        label is SentimentLabel.NEGATIVE and negative >= ALERT_MEDIUM_NEGATIVE
    ) or (label is SentimentLabel.NEUTRAL and negative >= ALERT_WATCH_NEGATIVE):
        return (
            is_showcase,
            True,
            PriorityLevel.MEDIUM,
            "Sentimen cenderung negatif, sebaiknya dicek admin.",
        )
    return is_showcase, False, None, None


def predict_sentiment(
    text: str, review_id: str | None = None
) -> SentimentPrediction:
    pipeline = _get_pipeline()
    probabilities = pipeline.predict_proba([text])[0]
    scores = {
        SentimentLabel(label): round(float(probability), 4)
        for label, probability in zip(pipeline.classes_, probabilities)
    }
    best = max(scores, key=lambda label: scores[label])
    is_showcase, is_alert, level, reason = _apply_rules(text, best, scores)
    return SentimentPrediction(
        review_id=review_id,
        label=best,
        confidence=scores[best],
        scores=scores,
        is_showcase_candidate=is_showcase,
        is_priority_alert=is_alert,
        priority_level=level,
        alert_reason=reason,
    )


def predict_sentiment_batch(
    items: list[tuple[str, str | None]],
) -> list[SentimentPrediction]:
    return [predict_sentiment(text, review_id) for text, review_id in items]
