"""Intent classifier for routing consultation questions.

No labelled customer data exists yet, so the model trains on the synthetic
set in ``data/synthetic/intent_synthetic.csv``. Training happens once, on
first use, and the fitted pipeline is cached in memory. That keeps the
service honest and reproducible without committing a binary artifact:
the training data is in git, the model is rebuilt from it, and the same
code path runs locally and on Render.

Swap the CSV for real labelled data later and this module keeps working.
"""

import csv
import os
import threading
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

from app.schemas.intent import IntentLabel, IntentPrediction

MODEL_VERSION = "intent-synthetic-v1"
_DATA_ENV = "INTENT_DATA_PATH"
_DATA_RELATIVE = Path("data") / "synthetic" / "intent_synthetic.csv"

_lock = threading.Lock()
_pipeline: Pipeline | None = None


def _find_data_file() -> Path | None:
    override = os.environ.get(_DATA_ENV)
    if override:
        path = Path(override)
        if not path.is_file():
            raise FileNotFoundError(
                f"configured {_DATA_ENV} not found: {path}"
            )
        return path
    # Walk up from this file so the lookup works whether the process starts
    # in the repo root, in backend/, or inside Vercel/Render.
    for parent in Path(__file__).resolve().parents:
        candidate = parent / _DATA_RELATIVE
        if candidate.is_file():
            return candidate
    return None


def _load_rows() -> tuple[list[str], list[str]]:
    texts: list[str] = []
    labels: list[str] = []
    data_path = _find_data_file()
    if data_path is not None:
        with data_path.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                texts.append(row["text"])
                labels.append(row["intent"])
    else:
        from scripts.generate_intent_synthetic_data import build_rows

        for row in build_rows():
            texts.append(row["text"])
            labels.append(row["intent"])
    if not texts:
        raise ValueError("intent training data is empty")
    return texts, labels


def build_pipeline() -> Pipeline:
    """Word features catch keywords, character features catch typos and
    informal spellings that are common in chat messages."""
    features = FeatureUnion(
        [
            (
                "word",
                TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
            ),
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
                LogisticRegression(max_iter=1000, class_weight="balanced"),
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


def predict_intent(text: str) -> IntentPrediction:
    pipeline = _get_pipeline()
    probabilities = pipeline.predict_proba([text])[0]
    scores = {
        IntentLabel(label): round(float(probability), 4)
        for label, probability in zip(pipeline.classes_, probabilities)
    }
    best = max(scores, key=lambda label: scores[label])
    return IntentPrediction(
        intent=best, confidence=scores[best], scores=scores
    )
