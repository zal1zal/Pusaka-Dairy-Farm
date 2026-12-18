# Teammate branch audit · 18 December 2026

**Recommendation:** keep the current application and integrate selected modules with tests. The highest priority is a validated sales import. The dashboard and the research notebooks currently expect different columns. A second full dashboard or a second copy of the forecaster would add maintenance without fixing that mismatch.

Static comparison against GitHub `main` (`164e66ab`), admin `1de2210` and the local admin work in progress. Recheck uncommitted admin behavior after merge. No branch code was executed for this audit, and no model scores were reproduced. The checks below are acceptance criteria for later integration.

## What to reuse

| Branch and commit | Evidence | Decision |
| --- | --- | --- |
| `feat/raky-data-wrangling` · `e964a69` | `data/data_dictionary.md`, `backend/app/services/ml/sales_validator.py` and `sales_processor.py` describe Shopee exports. `_finalize` can convert invalid inputs to zero. | Adapt the column mapping and Indonesian number parsing. Retain missing-data flags and reject malformed rows. |
| `feat/raky-dashboard` · `b360fb5` | `dashboard/sales_forecaster.py` and `main:notebooks/data-science/sales_forecaster.py` share Git blob `9658064`. `dashboard/app.py` contains weekday and source analysis. | Use the copy on `main`. Adapt useful analysis in the authenticated dashboard; keep Streamlit separate. |
| `feat/diko-ai-services` · `8c864ae` | `backend/app/services/ai/sentiment_classifier.py` matches admin's file (`78700d4`). The six-class intent predictor, synthetic CSV, generator, tests and weekly metrics loader are additional candidates. | Keep the existing synthetic sentiment baseline. Test the intent predictor through the current chat service. |
| `feat/faiz-rag-chatbot` · `336d050` | `backend/app/services/ai/vector_store.py` matches `main` (`24ee052`). The AI branches share the intent classifier (`88eea3b`); both have empty `app/main.py` and `app/api/v1/router.py` under `backend/`. | Preserve the current API factory, catalog-backed chat, citations and guardrails. Review weekly report logic separately. Keep messaging webhooks disabled. |

## Recommended integration sequence

### 1. Sales import and privacy · Raky, Rafi, Cokorda

Agree on one sanitized fixture for each export. The `e964a69` analysis expects `shopee_daily` and `asal_penjualan`; the `b360fb5` workbooks use `daily` and `sumber`. The in-progress admin importer reads the first sheet or a CSV with these six fields:

| Source | Admin | Rule |
| --- | --- | --- |
| `tanggal` | `day` | ISO calendar date |
| `status_pesanan` | `status` | `dibuat` → `created`, `siap_dikirim` → `ready`, `dibayar` → `paid` |
| `penjualan_idr` | `revenue_idr` | whole rupiah; only paid totals count as revenue |
| `pesanan` | `orders` | nonnegative integer |
| `produk_diklik` | `product_clicks` | Shopee product clicks |
| `pengunjung` | `visitors` | Shopee store visitors |

Build an offline converter into `DailyRow` first. Test reordered headers, ambiguous separators, missing dates, genuine zeros, negatives and duplicate `(day, status)` keys. Reconcile daily and period totals against the approved fixture. The web importer rejects existing keys while the CLI replaces them; require explicit replacement authorization. Do not sum statuses: each uses its own event date. Keep website purchase-link CTR separate from Shopee orders divided by product clicks. Buyer demographics and acquisition sources need additional fields before reporting.

Use generated import identifiers and remove personal information from reviews before persistence. Agree on retention with the owner. Strip saved notebook outputs and inspect sample data before sharing. Keep raw exports private; the existing foundation test protects tracked placeholders.

### 2. Chat and sentiment · Andiko, Faizal, Rafi

- `predict_intent` returns `IntentPrediction`. Adapt it to `(prediction.intent, prediction.confidence)` for `RAGService.intent_predictor`. Review `data/synthetic/intent_synthetic.csv` and its generator together. Preserve local keyword fallback without bypassing guardrails when training data is missing. Test medical requests, off-topic prompts, price questions, empty catalog, citations and provider failure.
- Compare both sentiment pipelines on the same independently labelled, anonymized holdout. Admin uses `text/label`; the alternative expects `review_text/sentiment`. Verify negated complaints and missed negative alerts. Faizal's `backend/scripts/evaluate_sentiment_models.py` changes sample weights on refit; evaluate the exact deployed model and post-processing. Record per-class precision/recall, macro F1 and data sources. Notebook scores from different datasets are not comparable.
- Keep raw review text behind admin authentication. Require authenticated webhook requests, replay protection and privacy review before enabling messaging: WhatsApp POST needs signature verification and Telegram must reject requests when its secret is absent.

### 3. Forecasts and reports · Raky, Andiko, Cokorda

- Admin `forecastWeek` repeats the prior seven consecutive days. Label it as a baseline. For the research model, reject duplicates and gaps before training, require enough observations for validation, and reserve an untouched chronological test period outside model selection. Compare errors against the baseline. Expose status, target, training cutoff, version and sample size through an authenticated endpoint. Never load untrusted serialized models.
- Reconcile Diko's ISO-week aggregation with the dashboard's rolling seven-day windows in WIB. Use paid sales and actual tracked aggregates. Keep missing values distinct from zero. Test boundary dates, no traffic, and unavailable Gemini. Compare every generated figure against the database; the evaluation script's hardcoded examples are unsuitable as live inputs.

Review each integration independently against the merged dashboard before promotion. See the [demo release checks](deployment.md#4-before-the-demo).
