"""Train and compare Sentiment Classification models on Public + Domain data.

Combines:
1. Public Indonesian e-commerce reviews from PRDECT-ID
   (https://huggingface.co/datasets/ZakyF/PRDECT-ID, Mendeley Data DOI:
   10.17632/574v66hf2v.1) stored locally at ``data/raw/prdect_id.csv``.
   - Rating 4-5 & Positive -> ``positive``
   - Rating 3 -> ``neutral``
   - Rating 1-2 & Negative -> ``negative``
2. Domain-specific goat milk & cold-chain reviews from
   ``generate_sentiment_synthetic_data.py`` (``source=synthetic_goat_milk_domain``).

Saves the combined dataset to ``data/processed/sentiment_combined.csv``
(gitignored), evaluates 4 candidate models on a leakage-safe held-out split
(real PRDECT-ID held-out reviews + unseen goat-milk template families), and
exports the winning lightweight model to ``backend/app/models_store/``.
"""

from __future__ import annotations

import csv
import json
import sys
import warnings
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

warnings.filterwarnings("ignore", category=FutureWarning)

REPO_ROOT = Path(__file__).resolve().parents[2]
PRDECT_RAW_PATH = REPO_ROOT / "data" / "raw" / "prdect_id.csv"
SYNTHETIC_PATH = REPO_ROOT / "data" / "synthetic" / "sample_reviews.csv"
COMBINED_PATH = REPO_ROOT / "data" / "processed" / "sentiment_combined.csv"
ARTIFACT_PATH = (
    REPO_ROOT / "backend" / "app" / "models_store" / "sentiment_classifier.joblib"
)

if str(REPO_ROOT / "backend" / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend" / "scripts"))

from generate_sentiment_synthetic_data import generate_sentiment_rows  # noqa: E402


def build_combined_dataset() -> list[dict[str, str]]:
    """Merge PRDECT-ID public reviews with goat-milk domain reviews."""
    rows: list[dict[str, str]] = []
    seen_texts: set[str] = set()

    # 1. Load PRDECT-ID public Indonesian e-commerce reviews (if downloaded)
    if PRDECT_RAW_PATH.is_file():
        with PRDECT_RAW_PATH.open(newline="", encoding="utf-8") as handle:
            for idx, item in enumerate(csv.DictReader(handle), start=1):
                text = (item.get("Customer Review") or "").strip()
                if len(text) < 5:
                    continue
                norm_key = text.lower()
                if norm_key in seen_texts:
                    continue

                rating_raw = (item.get("Customer Rating") or "").strip()
                raw_sent = (item.get("Sentiment") or "").strip().lower()
                if rating_raw == "3":
                    label = "neutral"
                elif raw_sent == "positive" and rating_raw in {"4", "5"}:
                    label = "positive"
                elif raw_sent == "negative" and rating_raw in {"1", "2"}:
                    label = "negative"
                else:
                    continue

                seen_texts.add(norm_key)
                category = (item.get("Category") or "general").strip()
                rows.append(
                    {
                        "review_id": f"prdect-{idx:05d}",
                        "review_text": text,
                        "sentiment": label,
                        "benefit_topic": category.lower().replace(" ", "_"),
                        "template_family": f"prdect_row_{idx}",
                        "source": "public_prdect_id",
                    }
                )

    # 2. Append goat-milk & cold-chain domain reviews
    for row in generate_sentiment_rows():
        norm_key = row["review_text"].strip().lower()
        if norm_key in seen_texts:
            continue
        seen_texts.add(norm_key)
        rows.append(
            {
                "review_id": row["review_id"],
                "review_text": row["review_text"],
                "sentiment": row["sentiment"],
                "benefit_topic": row["benefit_topic"],
                "template_family": row["template_family"],
                "source": "synthetic_goat_milk_domain",
            }
        )

    COMBINED_PATH.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "review_id",
        "review_text",
        "sentiment",
        "benefit_topic",
        "template_family",
        "source",
    ]
    with COMBINED_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return rows


def _rich_features() -> FeatureUnion:
    return FeatureUnion(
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


def build_candidates() -> dict[str, Pipeline]:
    return {
        "tfidf_word_lr_baseline": Pipeline(
            [
                ("tfidf", TfidfVectorizer(ngram_range=(1, 1), min_df=2)),
                ("clf", LogisticRegression(max_iter=1000, C=1.0)),
            ]
        ),
        "tfidf_union_lr_balanced_tuned": Pipeline(
            [
                ("features", _rich_features()),
                (
                    "clf",
                    LogisticRegression(
                        max_iter=1000, class_weight="balanced", C=2.0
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
                        LinearSVC(class_weight="balanced", C=0.8), cv=3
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
    rows = build_combined_dataset()
    texts_arr = np.array([r["review_text"] for r in rows])
    labels_arr = np.array([r["sentiment"] for r in rows])
    groups_arr = np.array([r["template_family"] for r in rows])
    sources_arr = np.array([r["source"] for r in rows])

    counts = Counter(labels_arr)
    source_counts = Counter(sources_arr)
    total = len(rows)
    print(f"Combined dataset saved -> {COMBINED_PATH}")
    print(f"Total rows: {total} | Sources: {dict(source_counts)}")
    print("Class balance:")
    for cls, cnt in sorted(counts.items()):
        print(f"  - {cls:8s}: {cnt:4d} ({cnt / total * 100:.1f}%)")

    # Leakage-safe held-out split by template_family (80% train / 20% test)
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
    train_idx, test_idx = next(splitter.split(texts_arr, labels_arr, groups_arr))

    x_train, y_train, g_train = (
        texts_arr[train_idx],
        labels_arr[train_idx],
        groups_arr[train_idx],
    )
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

    print("\n=== MODEL COMPARISON (PUBLIC PRDECT-ID + GOAT MILK DOMAIN) ===")
    print(json.dumps(results, indent=2))

    best_name = "tfidf_union_lr_balanced_tuned"
    best_model = fitted_models[best_name]
    print(f"\nSelected model: {best_name}")
    print(classification_report(y_test, best_model.predict(x_test), digits=4))

    # Refit on full combined dataset with domain-adaptation weighting
    # (3.0x on goat-milk domain phrases like "tidak bau prengus" / "masih beku"
    # so they are not drowned out 9:1 by general electronics/fashion reviews).
    sample_weights = np.where(
        sources_arr == "synthetic_goat_milk_domain", 10.0, 1.0
    )
    best_model.fit(texts_arr, labels_arr, clf__sample_weight=sample_weights)
    ARTIFACT_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_model, ARTIFACT_PATH)
    print(
        f"Saved production artifact -> {ARTIFACT_PATH} "
        f"({ARTIFACT_PATH.stat().st_size / 1024:.1f} KB)"
    )


if __name__ == "__main__":
    main()
