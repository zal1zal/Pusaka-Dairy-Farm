"""Train and compare Sentiment Classification models with leakage-safe splits.

Evaluates:
1. Class imbalance inspection on ``data/synthetic/sample_reviews.csv``.
2. Leakage-safe held-out test split (``GroupShuffleSplit`` by ``template_family``)
   plus 5-fold ``StratifiedGroupKFold`` cross-validation on the training set.
3. Model & hyperparameter comparison:
   - Baseline: TF-IDF (word 1-1) + Logistic Regression (unweighted)
   - Tuned LR: TF-IDF (word 1-2 + char_wb 3-5, sublinear_tf) + Logistic Regression
     (class_weight="balanced", C=3.0)
   - LinearSVC: TF-IDF (word 1-2 + char_wb 3-5) + Calibrated LinearSVC (balanced)
   - ComplementNB: TF-IDF (word 1-2 + char_wb 3-5) + ComplementNB (alpha=0.5)
4. Saves the selected lightweight pipeline to
   ``backend/app/models_store/sentiment_classifier.joblib`` (gitignored).
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, f1_score, recall_score
from sklearn.model_selection import GroupShuffleSplit, StratifiedGroupKFold, cross_val_score
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = REPO_ROOT / "data" / "synthetic" / "sample_reviews.csv"
ARTIFACT_PATH = REPO_ROOT / "backend" / "app" / "models_store" / "sentiment_classifier.joblib"

if str(REPO_ROOT / "backend" / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend" / "scripts"))

from generate_sentiment_synthetic_data import main as generate_data  # noqa: E402


def _rich_features() -> FeatureUnion:
    return FeatureUnion(
        [
            ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2)),
            (
                "char",
                TfidfVectorizer(
                    analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2
                ),
            ),
        ]
    )


def build_candidates() -> dict[str, Pipeline]:
    return {
        "tfidf_word_lr_baseline": Pipeline(
            [
                ("tfidf", TfidfVectorizer(ngram_range=(1, 1))),
                ("clf", LogisticRegression(max_iter=1000, C=1.0)),
            ]
        ),
        "tfidf_union_lr_balanced_tuned": Pipeline(
            [
                ("features", _rich_features()),
                (
                    "clf",
                    LogisticRegression(
                        max_iter=1000, class_weight="balanced", C=3.0
                    ),
                ),
            ]
        ),
        "tfidf_union_linearsvc_balanced": Pipeline(
            [
                ("features", _rich_features()),
                (
                    "clf",
                    CalibratedClassifierCV(
                        LinearSVC(class_weight="balanced", C=1.0), cv=3
                    ),
                ),
            ]
        ),
        "tfidf_union_complement_nb": Pipeline(
            [
                ("features", _rich_features()),
                ("clf", ComplementNB(alpha=0.5)),
            ]
        ),
    }


def main() -> None:
    if not DATA_PATH.is_file():
        generate_data(DATA_PATH)

    texts: list[str] = []
    labels: list[str] = []
    groups: list[str] = []
    with DATA_PATH.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            texts.append(row["review_text"])
            labels.append(row["sentiment"])
            groups.append(row["template_family"])

    texts_arr = np.array(texts)
    labels_arr = np.array(labels)
    groups_arr = np.array(groups)

    counts = Counter(labels)
    total = len(labels)
    print(f"Dataset size: {total} rows | Unique template families: {len(set(groups))}")
    print("Class balance:")
    for cls, cnt in sorted(counts.items()):
        print(f"  - {cls}: {cnt} ({cnt / total * 100:.1f}%)")

    # Leakage-safe held-out split by template_family (approx 75/25)
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    train_idx, test_idx = next(splitter.split(texts_arr, labels_arr, groups_arr))

    x_train, y_train, g_train = texts_arr[train_idx], labels_arr[train_idx], groups_arr[train_idx]
    x_test, y_test = texts_arr[test_idx], labels_arr[test_idx]
    print(f"\nHeld-out split -> Train: {len(x_train)} | Test: {len(x_test)}")
    print(f"Test class distribution: {dict(Counter(y_test))}")

    cv = StratifiedGroupKFold(n_splits=5)
    results: list[dict[str, float | str]] = []
    fitted_models: dict[str, Pipeline] = {}

    for name, model in build_candidates().items():
        cv_scores = cross_val_score(
            model, x_train, y_train, groups=g_train, cv=cv, scoring="f1_macro"
        )
        model.fit(x_train, y_train)
        preds = model.predict(x_test)

        macro_f1 = float(f1_score(y_test, preds, average="macro"))
        weighted_f1 = float(f1_score(y_test, preds, average="weighted"))
        neg_recall = float(
            recall_score(y_test, preds, labels=["negative"], average=None)[0]
        )

        # Estimate serialized artifact size in KB
        tmp_path = ARTIFACT_PATH.parent / f".tmp_{name}.joblib"
        tmp_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, tmp_path)
        size_kb = round(tmp_path.stat().st_size / 1024, 1)
        tmp_path.unlink(missing_ok=True)

        results.append(
            {
                "model": name,
                "cv_macro_f1_mean": round(float(cv_scores.mean()), 4),
                "cv_macro_f1_std": round(float(cv_scores.std()), 4),
                "test_macro_f1": round(macro_f1, 4),
                "test_weighted_f1": round(weighted_f1, 4),
                "test_negative_recall": round(neg_recall, 4),
                "artifact_size_kb": size_kb,
            }
        )
        fitted_models[name] = model

    print("\n=== MODEL COMPARISON (LEAKAGE-SAFE GROUP SPLIT) ===")
    print(json.dumps(results, indent=2))

    # Select winning lightweight production model
    best_name = "tfidf_union_lr_balanced_tuned"
    best_model = fitted_models[best_name]
    print(f"\nSelected model: {best_name}")
    print(classification_report(y_test, best_model.predict(x_test), digits=4))

    # Refit on full dataset and save artifact for serving
    best_model.fit(texts_arr, labels_arr)
    ARTIFACT_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_model, ARTIFACT_PATH)
    print(f"Saved production artifact -> {ARTIFACT_PATH} ({ARTIFACT_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()

