# Pusaka Dairy Farm — Database architecture and API contracts

**A26-CS294 · Phase 2.8–2.12 · 16 December 2026 · Catalog implemented on `feat/database-foundation`**

**Implementation update:** migration `19e2b9e6585c` implements the three §3.1
tables on Neon `development`. FastAPI now serves both public catalog GET routes
in §5, and Next.js `/katalog` consumes them. The remaining 14 tables, tracking,
administration, publication workflow and other AI integrations remain proposals.
`POST /api/v1/chat` now supports stateless website consultation. Signed sessions,
durable history and idempotency keys are future work. See README for sources.
The list and detail routes only serve published records. Active links require
prior ownership verification by a maintainer. See [README](README.md) for setup.

**Recommendation:** use one PostgreSQL database behind FastAPI. Start with the
catalog and marketplace links. Keep site activity and imported marketplace sales
separate: a click is not a purchase, and daily store totals cannot establish who
bought a product. Share versioned inputs and results with the AI and data science
modules rather than making each service maintain its own copy of the data.

Only the foundation probes were live on the reviewed `main` snapshot. Branch
findings below refer to that baseline. No sample value represents a real price
or customer.

## 1. Repository snapshot and evidence

`git fetch origin` confirmed merge commit `d50e7dbc60e0ea7f6d4919af2218a4de8936c9d9`
for PR #3, with parents `bb7b7a4` and `9240df5`. Its tree matches the foundation
commit. Local `main` advanced by fast-forward from `bb7b7a4`. The new local
`feat/database-foundation` starts at `d50e7db`. No feature branches were merged.
All six GitHub heads were compared. Counts are commits unique to main / branch
at inspection time, not file counts.

| Ref (under `origin/`) | Tip | Main / branch | Evidence and consequences |
|---|---|---:|---|
| `main` | `d50e7db` | 0 / 0 | Under `backend/app/`: `factory.py`, `api/v1/{router,health}.py`, `core/{config,database}.py`, `models/base.py`. Synchronous SQLAlchemy + psycopg, no business models, only `.gitkeep` in Alembic versions. `contracts/` examples and YAML are empty. |
| `feat/fullstack-foundation` | `9240df5` | 1 / 0 | Merged. Next.js uses native fetch, not the older plan's Axios. Preserve raw probe responses. |
| `feat/diko-ai-services` | `8c864ae` | 8 / 5 | `backend/app/services/ai/{intent_classifier,sentiment_classifier,guardrails,weekly_metrics_loader}.py`; intent and sentiment prediction routers. Weekly loader uses `Pesanan Dibayar`. YAML includes routes not implemented on this branch. |
| `feat/faiz-rag-chatbot` | `336d050` | 8 / 12 | `backend/app/api/v1/{chat,reports,sentiment,telegram,whatsapp}.py`, `backend/scripts/ingest_knowledge_base.py`, `data/data_dictionary.md`. Adds Gemini/RAG, FAISS, summaries and integrations; dictionary describes local inputs, not evidence of available production data. |
| `feat/raky-dashboard` | `b360fb5` | 2 / 2 | `dashboard/app.py`, `dashboard/sales_forecaster.py`, cleaning and analysis notebooks. Streamlit reads `daily` and `sumber`. Reuse definitions, not a second web runtime. |
| `feat/raky-data-wrangling` | `e964a69` | 7 / 2 | `backend/app/services/ml/{sales_validator,sales_processor}.py`, `contracts/examples/sales/sales_summary_response.json`. Inspect full tree: earlier work entered via PR #1 and was reverted via PR #2; a merge-base-only diff misses the parsers. Do not restore tracked bytecode. |

Additional sources: [feature/owner map](docs/feature-and-techstack-mapping.md),
[forecasting code](notebooks/data-science/sales_forecaster.py),
[runtime setup](README.md). Inspect a branch file without checkout using
`git show <tip>:<path>`. Branch findings are static; no model training, workbook
processing or feature-branch runtime verification was performed.

**Integration decisions**

- Diko and Faizal have identical `contracts/openapi.yaml`, shared request/response
  examples and core Pydantic schemas. Their sentiment router and classifier
  differ. Choose one serving implementation after a common held-out evaluation;
  retain each model's version, training provenance and decision rules. Do not
  combine their predictions as separate customer reviews.
- Both AI manifests overlap on FastAPI, Uvicorn, Pydantic and scikit-learn.
  Diko explicitly needs joblib; Faizal lists HTTPX, NumPy and FAISS. Reconcile
  with main's pinned runtime and test dependencies, including HTTPX currently
  being development-only. Neither manifest replaces the foundation.
- `models_store` artifacts, knowledge files and private exports are external
  dependencies. Confirm availability and permission before ingestion. No
  automatic access to Seller Center, Meta Ads, or customer identities.

## 2. Boundaries and data flow

```mermaid
flowchart LR
  Web[Next.js visitor or admin] -->|REST /api/v1| API[FastAPI feature routers]
  API --> Core[Application services]
  Core -->|SQLAlchemy sessions| DB[(Neon PostgreSQL)]
  Core -->|Approved content and redacted inputs| AI[Intent, guardrails, RAG and sentiment]
  AI --> KB[Versioned knowledge files and FAISS index]
  Core --> DS[Import validation and forecasting]
  DS -->|Validated results| Core
  Web -->|Approved outbound link| Market[Shopee or Tokopedia]
```

- The browser gets only the API origin. No direct database access. One modular
  monolith, one migration history, no separate AI database or queue required.
- The database owns published offers, event facts, reviewed imports, inference
  provenance and report snapshots. Markdown remains the source for education,
  guides and FAQ until an editing workflow is required. No speculative CMS.
- Store one row per sellable package, not a product family plus an unused SKU
  hierarchy. No inventory, cart, payment, order ledger or customer accounts.
- Analytics are anonymous session estimates. Do not join chat content to buyer
  records. No demographic analysis without an authorized aggregate source.
- A report is a reproducible snapshot, not a live recalculation or a source of
  truth for sales. No medical diagnosis or treatment recommendations.

## 3. Proposed logical model

The 17 tables below describe the proposed end state, not one migration.
Each diagram line represents a foreign key. Optional cross-domain references
are for context, not proof of attribution. Forecasts and reports use **many**
input rows over a period, so they record a source fingerprint and snapshot
instead of pointing to a single daily sales row.

```mermaid
erDiagram
    products ||--o{ product_images : displays
    products o|--o{ marketplace_links : lists
    products o|--o{ interaction_events : prompted
    marketplace_links o|--o{ interaction_events : clicked
    chat_sessions ||--o{ chat_messages : contains
    chat_messages ||--o{ message_citations : cites
    products o|--o{ reviews : concerns
    reviews ||--o{ sentiment_results : classified
    sentiment_results ||--o| priority_alerts : triggers
    admin_users o|--o{ priority_alerts : handles
    admin_users ||--o{ sales_imports : uploads
    sales_imports ||--o{ sales_daily : supplies
    sales_daily ||--o{ sales_sources : attributes
    forecast_runs ||--|{ forecast_points : predicts
    admin_users ||--o{ weekly_reports : generates
```

### Common rules

- PostgreSQL `snake_case`. Unless a key is specified, add `id uuid PK` generated
  server-side and `created_at timestamptz` defaulting to the database clock.
  `?` means nullable; all other fields required. `→` means a UUID foreign key
  to `id`. `U(...)` means unique. `int` = integer; `ts` = timestamptz;
  `money` below means **bigint whole IDR**, not PostgreSQL's locale-specific
  money type. `prob` = numeric(6,5) between 0 and 1. Use finite numbers only.
- Store instants in UTC. Propose `Asia/Jakarta` for reporting, pending seller
  timezone confirmation. Preserve source calendar dates without UTC conversion.
  Use inclusive date inputs; translate timestamp queries to `[start, end + 1 day)`
  in business time. Weeks start Monday. Use text with named CHECK constraints
  for finite labels and reject unknown values at the boundary.
- Restrict parent deletion by default. Archive products and deactivate accounts.
  Cascade owned images, messages/citations, sales breakdowns and forecast points
  only with their parent. Erase review-derived records with the review. Preserve
  historical link identifiers; disable old listings rather than reassigning them.
  Index foreign keys used for joins unless covered by a leading unique key.
- Every mutation has one transaction owner. Never hold a transaction while
  waiting on Gemini, processing an upload or fitting a model. Use short reads,
  compute outside the session, then check the input fingerprint before publishing.

### 3.1 Catalog — recommended first implementation

| Table | Columns beyond defaults | Constraints and access |
|---|---|---|
| `products` | `code varchar(64)`, `slug varchar(120)`, `name varchar(160)`, `category varchar(80)`, `description text`, `volume_ml int?`, `packaging text?`, `storage text?`, `price_idr money?`, `price_note text?`, `highlights text[]`, `target_audience text[]`, `published_at ts?`, `archived_at ts?`, `updated_at ts` | U(code), U(slug); immutable code; lowercase hyphenated slug; positive volume and positive price when supplied. Arrays default empty. Public only if published by now and not archived. Index `(published_at DESC,id)` for non-archived rows. |
| `product_images` | `product_id → products`, `url text`, `alt_text varchar(255)`, `position int` | U(product_id,position), position ≥ 0; first is cover. Require meaningful alt text and approved asset origins. |
| `marketplace_links` | `product_id → products?`, `platform varchar(24)`, `url text`, `active boolean` | Platform `shopee` or `tokopedia`. A product FK denotes a listing; null denotes the official storefront. Partial U(product_id,platform) for active listings and separate partial U(platform) for active storefronts. Restrict product deletion; never set the FK to null on delete. |

#### Approved decision: product listing first, official storefront second (Option C)

Resolve each platform independently in FastAPI, once per product. Return at most
one destination per platform in the same `links` shape for list and detail views.
This allows products to share a storefront without duplicating its URL.

| Active approved listing for this product | Active approved storefront on same platform | Destination and example button |
|---|---|---|
| Yes | Either | `listing` — Beli di Shopee |
| No | Yes | `storefront` — Kunjungi toko di Shopee |
| No | No | Omit the platform and hide its button |

Use the equivalent labels for Tokopedia. Never substitute another product or
platform. Validate HTTPS, exact approved host, path and seller ownership before
activation. Reject URL credentials, arbitrary redirects and unapproved short links.
Disable stale destinations; availability means configured and active, not a live
stock check. An empty `links` array means no purchase button. Require at least
one resolved destination when publishing a buyable offer. The chatbot must use
the same resolver rather than stale URLs embedded in a knowledge file.

`null` price means “check marketplace”, never free. Faizal's historical importer
(`336d050`, `backend/scripts/ingest_knowledge_base.py:79`) formats null as a
number and defaults a missing price to zero. Before integration, handle both
as “Cek harga di marketplace” and omit absent volume rather than printing `None ml`.
Changing price or availability updates the catalog before any
RAG export. Map `products.code` to the ingestion script's `products[].id` so
`catalog-{id}` citations survive edits. Use owner-approved content for highlights
and audience; never invent stock, prices or benefits. Keep time-sensitive prices
out of static generated answers unless refreshed from the catalog.

### 3.2 Administration, activity and consultation

| Table | Columns beyond defaults | Constraints and access |
|---|---|---|
| `admin_users` | `email varchar(254)`, `password_hash text`, `active boolean`, `last_login_at ts?` | Unique `lower(email)`; proposed staff-only local login with Argon2id. If the team chooses managed auth, replace hash with unique provider subject before migration. |
| `interaction_events` | `event_id uuid`, `visit_id uuid`, `kind text`, `product_id → products?`, `link_id → marketplace_links?`, `occurred_at ts`, `campaign varchar(100)?` | U(event_id) for retry; `page_view` or `buy_click`; require product and resolved link for clicks, neither for page views. Preserve the originating product even for a shared storefront. Index `(kind,occurred_at,visit_id)`, `(product_id,occurred_at)` and `(link_id,occurred_at)`. Server receipt time is `created_at`. |
| `chat_sessions` | `channel text`, `visit_id uuid?`, `last_activity_at ts`, `closed_at ts?` | Web first; start on first accepted user turn. Index `(channel,last_activity_at)`. `visit_id` is a shared anonymous correlation value, not an event FK. |
| `chat_messages` | `session_id → chat_sessions`, `turn_id uuid`, `sequence int`, `role text`, `content text?`, `intent text?`, `confidence prob?`, `guardrail_action text?`, `model_version text?`, `fallback_used boolean`, `latency_ms int?` | U(session_id,sequence), U(session_id,turn_id,role); `user` or `assistant`; positive sequence, nonnegative latency. Partial index `(created_at,intent)` for user questions. Content nullable for blocked or erased messages. |
| `message_citations` | `message_id → chat_messages`, `chunk_id varchar(128)`, `source_title varchar(255)`, `kb_version text`, `relevance_score prob` | U(message_id,kb_version,chunk_id); assistant turns only. References versioned external chunks, not stored embeddings. |

Use server-generated random sessions bound to a signed, expiring browser context.
An ID alone cannot grant history access. Reserve one user turn per retry key,
serialize concurrent turns per session, and store the routing decision on the
user row. Return the assistant reply with its own model metadata. A failed call
may leave a user turn without an assistant; retry completes that turn. Never
persist client-submitted history as independent messages. Store blocked action
and counts without rejected text. Keep the existing six intent labels:
`nutrition_education`, `product_package_recommendation`, `dosage_and_serving_guide`,
`purchase_and_order_info`, `medical_restricted`, `out_of_context`. Guardrails:
`allowed`, `blocked_medical`, `blocked_out_of_context`, `blocked_injection`,
`blocked_invalid_input`, `fallback`. A fallback is not a blocked question.

### 3.3 Reviews and alerts

| Table | Columns beyond defaults | Constraints and access |
|---|---|---|
| `reviews` | `source text`, `source_key varchar(128)`, `product_id → products?`, `review_text varchar(1000)`, `rating smallint?`, `reviewed_at ts?`, `showcase_approved boolean` | U(source,source_key); rating 1–5; default approval false. Index `(reviewed_at DESC,id)`. Use a stable source-scoped key, not the author's identity. |
| `sentiment_results` | `review_id → reviews`, `model_version text`, `rules_version text`, `label text`, `confidence prob`, `scores jsonb`, `benefit_topics text[]`, `is_showcase_candidate boolean`, `is_current boolean` | U(review_id,model_version,rules_version), partial U(review_id) where current. Labels positive/neutral/negative; validate scores and ≤10 topics. Index `(label,created_at)` for current results. |
| `priority_alerts` | `result_id → sentiment_results`, `priority_level text`, `alert_reason varchar(255)`, `state text`, `handled_by → admin_users?`, `handled_at ts?` | U(result_id); low/medium/high; open/acknowledged/resolved. Handler and time required after acknowledgement. Index `(state,priority_level,created_at)`. |

Treat source review text as immutable per source revision. Replace the current
result atomically when reclassifying. Show only current alerts in the active
queue; preserve prior decisions for audit. Do not reopen a resolved complaint
just because the classifier ran again. A model candidate is not authorization
to publish a testimonial. Public training examples and synthetic reviews never
count as customer feedback or generate operational alerts.

### 3.4 Sales facts, forecasting and reporting

| Table | Columns beyond defaults | Constraints and access |
|---|---|---|
| `sales_imports` | `uploaded_by → admin_users`, `source text`, `format_version text`, `sha256 char(64)`, `is_synthetic boolean`, `row_count int`, `quality_summary jsonb` | U(source,sha256,format_version,is_synthetic); successful batches only. Exclude raw filenames, file contents and identities. |
| `sales_daily` | `import_id → sales_imports`, `tanggal date`, `status_pesanan text`, `penjualan_idr money`, `pesanan int`, `produk_diklik int`, `pengunjung int`, `pesanan_batal int?`, `penjualan_batal_idr money?`, `pesanan_retur int?`, `penjualan_retur_idr money?`, `hari_tidak_lengkap boolean`, `anomali_potensi_negatif boolean`, `is_current boolean` | Initially one real Shopee store only. U(import_id,tanggal,status_pesanan); partial U(status_pesanan,tanggal) where current. Nonnegative core amounts/counts. Synthetic runs only in isolated test datasets. |
| `sales_sources` | `daily_id → sales_daily`, `sumber text`, `penjualan_idr money`, `pesanan int?`, `tayangan int?`, `produk_diklik int?` | U(daily_id,sumber); breakdown of the matching day and status, never extra revenue. Nonnegative known values. |
| `forecast_runs` | `status_pesanan text`, `target text`, `train_start date`, `train_end date`, `model_name text`, `model_version text`, `input_hash char(64)`, `metrics jsonb` | U(status_pesanan,target,train_end,model_version,input_hash). Index `(status_pesanan,target,train_end DESC)`. Version identifies algorithm and parameters. |
| `forecast_points` | `run_id → forecast_runs`, `tanggal date`, `predicted_value numeric(20,4)`, `lower_80 numeric(20,4)?`, `upper_80 numeric(20,4)?` | U(run_id,tanggal); nonnegative forecast, both bounds absent or ordered around prediction. Exactly seven ascending future dates per completed run, enforced in service. |
| `weekly_reports` | `generated_by → admin_users`, `period_start date`, `period_end date`, `input_hash char(64)`, `model_version text`, `prompt_version text`, `locked_kpis jsonb`, `previous_kpis jsonb?`, `question_trends jsonb?`, `narrative jsonb` | End = start + 6 days. U(period_start,input_hash,model_version,prompt_version); index `(period_start DESC,created_at DESC)`. Immutable snapshots; schema-validate JSON before saving. |

No arbitrary JSON dump of raw workbook rows. Optional buyer cohorts, returns
and source measures need confirmed definitions. If a second store, marketplace
or mixed synthetic dataset is introduced, extend the daily key with a dataset
identifier **before** importing it. Both `forecast_runs` and `weekly_reports`
also require immutable `input_manifest jsonb` containing ordered `sales_daily.id`
versions, reporting windows, filters and metric-definition version. Reports
include current and comparison windows. A hash alone cannot recover replaced
rows. Forecast/report hashes cover sorted input
row versions, cutoffs, metric definitions and quality filters, not just filenames.
Retain the referenced sales versions for reproducibility. Never place joblib,
FAISS binaries, passwords or provider keys in result JSON.

## 4. Import contract and metric definitions

| Input | Adapter into common facts |
|---|---|
| Raky raw `.xlsx` | Map `Pesanan Dibuat` → `dibuat`, `Pesanan Siap Dikirim` → `siap_dikirim`, `Pesanan Dibayar` → `dibayar`; parse daily `DD-MM-YYYY` rows, excluding totals. |
| Raky cleaned `.csv` | Require `tanggal` (`YYYY-MM-DD`), `status_pesanan`, `penjualan_idr`, `pesanan`, `produk_diklik`, `pengunjung`. Accept documented optional quality and cancellation fields. |
| Dashboard `.xlsx` | `daily` → daily facts; `sumber` → breakdowns. The dashboard labels sources as created orders. Bind status-less rows to `dibuat` only for this verified format; otherwise reject ambiguous status. |
| Faizal dictionary | Treat `shopee_daily` and `asal_penjualan` as separate named sheets. Match sources on date **and** status. Validate actual headers before supporting a workbook version. |
| Diko report loader | Paid-only adapter. Reconcile totals with `dibayar`, never use it to overwrite other statuses or infer site visitors. |

**Import protocol:** authenticated upload, maximum 5 MiB following the validator;
validate extension, actual file format, decompressed size, headers, dates, types
and duplicate keys. Reject formula-dependent or ambiguous values. Validate a full
batch before writing. Return sanitized row/field errors; no raw data in logs.
An identical file returns the prior import, even if subsequently superseded.
For changed values overlapping current keys return `409` and require explicit
replacement with expected prior version IDs. In one transaction lock affected
keys in stable order, demote old versions and insert replacements and source
rows. On conflict or validation failure roll back the batch. Never silently
overwrite or add overlapping totals. No permanent storage of uploads by default.

**Interpretation rules**

1. `dibuat`, `siap_dikirim`, `dibayar` are alternative status views, not additive
   groups. Require an explicit dashboard status; use `dibayar` for weekly sales.
   Do not subtract returns twice. Reconcile gross vs net with the seller.
2. Preserve explicit `hari_tidak_lengkap` flags, even on nonzero days. Do not
   reuse `_finalize` at `e964a69` unchanged: reject invalid core values instead
   of coercing them to zero. Flag unverified all-zero days for review rather
   than automatically marking them incomplete. Exclude incomplete days from
   comparable totals and training. Preserve real
   zero days. Missing days are unknown, not zero. Report excluded dates and
   coverage; flag anomalies for review. Compute AOV = Σrevenue / Σorders and
   click conversion = 100 × Σorders / Σproduct clicks; zero denominator → null.
3. Website visitors = distinct `visit_id` with a page view in the period, not
   unique people. Website buy CTR = 100 × distinct such visits with a buy click
   in the same period / eligible visits. Return null for zero eligible visits.
   Expose `clicking_visits` separately from `buy_clicks` (distinct event IDs).
   Extend the strict `WeeklyMetrics` schema before passing `clicking_visits`
   to Faizal's report service. Replace its raw-click numerator: two clicks by
   one of four visits mean 25% CTR, not 50%. Unknown numerator means null.
   Store visits and Shopee `pengunjung` are different populations. Do not use
   Shopee product clicks as website `buy_clicks`.
4. Weekly `total_visitors` means website visits. Use separate marketplace metrics
   for summed daily marketplace visitors. Count distinct sessions with a user
   turn and those with `purchase_and_order_info` in period. Count current review
   classifications once per review and distinguish unclassified reviews. Keep
   unavailable metrics null; only a complete observed empty period yields zero.
5. Forecast adapter projects `tanggal,status_pesanan,penjualan_idr,pesanan` for
   one status with complete, unique, contiguous days. Target is `penjualan_idr`
   or `pesanan`. Require enough history for the chosen lag window, chronological
   validation and a nonempty holdout. Seven rows alone are insufficient. Return
   `422 INSUFFICIENT_HISTORY` for gaps or short series. Record validation MAE,
   RMSE, WMAPE and sMAPE separately from holdout metrics; missing scores are null.
6. Derive report KPIs in backend code, compare against the preceding seven days,
   then supply locked values to the generator. Reject invented figures. Keep
   narrative separate from numeric facts and label partial weeks.

## 5. REST contracts

All paths below are relative to `/api/v1`. The foundation router adds no prefix;
each feature owns its full prefix once. Never mount `/api/v1/api/v1/...`.
The running `/openapi.json` describes only mounted routes. Reconcile the AI YAML
with FastAPI after integration; do not advertise unmounted features as live.

### Shared conventions (proposed)

- UTF-8 JSON; multipart for file uploads. Reject unknown body fields, trim input,
  use ISO dates and RFC 3339 timestamps. UUIDs are strings. Use integer IDR within
  JavaScript's safe range. Optional data is null rather than fabricated.
- Follow the AI envelope `{"data":T,"meta":{...}}`; meta supports `request_id`,
  `latency_ms`, `fallback_used`, `model_version`. For new paginated resources
  use `data: {items,next_cursor}` with opaque stable keyset cursor and `limit`
  default 20, range 1–100. Preserve AI list responses as arrays. Existing probes
  keep raw responses. Add new error codes to the strict shared enum before use.
- `400` malformed cursor, `401` login required, `403` unauthorized action,
  `404` missing/unpublished, `409` version conflict, `413` upload too large,
  `415` unsupported format, `422` field/domain error, `429` rate/quota,
  `503` unavailable or upstream timeout, `500` generic unexpected error.
  Never send SQL, keys, raw provider exceptions or unredacted input.
- Proposed admin operations require authenticated active staff. Use short-lived
  signed HttpOnly Secure cookies, explicit approved browser origins, CSRF checks
  and credentialed fetch for staff writes. Current CORS permits GET and POST; extend
  narrowly when implementing writes. Anonymous endpoints need limits and abuse
  controls. No public admin signup. Authentication design requires review.

### Route inventory and minimum payloads

| Access / state | Method and path | Request → success |
|---|---|---|
| Live | `GET /health` | `200 {status:"ok",service:"pusaka-dairy-api",version}` |
| Live | `GET /health/ready` | `200 {status:"ready",database:"ready"}`; `503 not_ready` with `not_configured` or `unavailable` |
| Public, implemented | `GET /catalog/products` | `category?,limit?,cursor?` → 200 published summaries (`code,slug,name,category,volume_ml,price_idr,price_note,cover,links`), newest first, ID tie-breaker. Each link has `id,platform,destination,url`. |
| Public, implemented | `GET /catalog/products/{slug}` | 200 summary plus `description,packaging,storage,highlights[],target_audience[],images[]`; unknown or archived → 404 |
| Public proposal | `POST /tracking/events` | `event_id,visit_id,kind,occurred_at,product_code?,link_id?,campaign?` → 204 for accepted or exact replay; changed replay 409. For new clicks resolve `product_code` to ID and verify `link_id` matches the resolved listing or storefront. Navigation must work even if tracking fails. |
| Staff proposal | `POST /auth/login`, `GET /auth/me`, `POST /auth/logout` | Email/password → 200 staff identity + cookie; current identity → 200; logout → 204 and clear cookie. Generic login failures. |
| Staff proposal | `GET /tracking/stats` | `start,end` → 200 `total_visitors,total_chat_sessions,purchase_intent_sessions,buy_clicks,clicking_visits,buy_ctr_pct` |
| Staff proposal | `POST /sales/imports` | Multipart `file,format_version,replace?,expected_versions?` → 201 `id,row_count,excluded_dates,warnings`; exact replay 200 |
| Staff proposal | `GET /sales/summary` | `start,end,status_pesanan` → 200 `basis_status,coverage,kpi,tren_harian,pola_hari,funnel_status,insights`. Adapt Raky's top-level `meta` into domain coverage and basis; preserve independent status rows. |
| Staff proposal | `POST /forecast/runs`, `GET /forecast/runs/{id}` | `status_pesanan,target,train_end` → 201 run or 200 existing; GET → 200 model, dates, metrics, seven `tanggal,predicted_value,lower_80,upper_80` points |
| Staff proposal | `POST /reviews`, `GET /reviews` | `source,source_key,review_text,product_id?,rating?,reviewed_at?` → 201 unclassified review; GET by period/label → paginated list |
| Staff proposal | `PATCH /alerts/{id}` | `state,expected_state` → 200 updated alert; stale state 409. Return alert IDs via staff review detail/list, not by changing strict AI testimonial schemas. |
| Staff proposal | `POST /weekly-reports`, `GET /weekly-reports/{id}` | `period_start` (Monday) → backend aggregates and generates, 201 snapshot or 200 existing; GET → 200 stored KPIs, period, provenance and narrative |

### AI compatibility layer — branch contracts only

| Candidate route | Contract and integration rule |
|---|---|
| `POST /chat` | Public. `message` 1–500 characters, optional `session_id` ≤128 and `conversation_history` ≤20 turns (`role`, `content` 1–1000). Reply: `reply,intent?,confidence?,guardrail_action,citations[],suggested_cta?`. Preserve response shape; use signed browser context for session continuity and an `Idempotency-Key` header for turn retries. |
| `POST /intent/predict` | Internal/staff. `text` 2–500 → `intent,confidence,scores`. No history write for standalone predictions. |
| `POST /sentiment/predict`, `POST /sentiment/batch` | Internal/staff. `text` 2–1000, optional `review_id` ≤128; batch `items` 1–100 → prediction(s) with `label,confidence,scores,is_showcase_candidate,is_priority_alert,priority_level?,alert_reason?`. Preserve order; only the review workflow persists. |
| `GET /sentiment/showcase`, `GET /sentiment/priority-alerts` | Staff. Faizal has handlers, Diko's YAML alone does not implement them. `limit` → testimonial array (`id,text,label,confidence,benefit_topics,created_at?`), alerts add `priority_level,alert_reason`. Replace sample sources with current approved records. |
| `POST /reports/question-trends` | Internal. `period:{start,end}`, `questions` ≤5000 (`timestamp,message,predicted_intent?,guardrail_blocked`) → totals, blocked count, intent distribution, themes and recommendations. Compute blocked counts separately from sanitized text; never reconstruct rejected inputs. |
| `POST /reports/weekly-performance` | Internal. `period,current,previous?` → `period,locked_kpis,executive_summary,chatbot_and_conversion_evaluation,sentiment_and_alert_review,next_week_action_items`. Use backend facts, not browser-supplied financial metrics. |

Call internal services directly inside the monolith; do not expose them without
authorization. WhatsApp GET/POST and Telegram POST `/webhook` handlers under their
respective prefixes on Faizal's branch are deferred. Provider verification,
event deduplication and channel-specific retention must precede enablement.

### Example payloads — illustrative only

`GET /api/v1/catalog/products?limit=1` → `200`

```json
{
  "data": {
    "items": [{
      "code": "DEMO-01", "slug": "paket-demo", "name": "Paket contoh",
      "category": "susu", "volume_ml": 200, "price_idr": null, "price_note": "Cek harga di marketplace", "cover": null,
      "links": [
        {"id": "5014e120-32b3-4029-85c2-36eef11c75e1", "platform": "shopee", "destination": "listing", "url": "https://shopee.co.id/product/123/456"},
        {"id": "ad80fd1f-e412-46d0-8309-faaed2bac070", "platform": "tokopedia", "destination": "storefront", "url": "https://www.tokopedia.com/example-demo"}
      ]
    }],
    "next_cursor": null
  },
  "meta": {"request_id": "demo-01"}
}
```

`POST /api/v1/tracking/events` → `204` with no response body

```json
{
  "event_id": "976c062b-8289-4b79-9a24-9354ebc5a629",
  "visit_id": "201edd6c-5d8e-4c79-89dc-17505255805d",
  "kind": "buy_click",
  "product_code": "DEMO-01",
  "link_id": "ad80fd1f-e412-46d0-8309-faaed2bac070",
  "occurred_at": "2026-12-14T03:00:00Z"
}
```

`frontend/src/services/api.ts` skips JSON parsing on HTTP 204 and passes
`undefined` to the decoder. Tracking and logout are not implemented.

`POST /api/v1/forecast/runs` → `422` when the requested training window has gaps

```json
{
  "error": {"code": "INSUFFICIENT_HISTORY", "message": "Data harian belum lengkap.", "field": "train_end"},
  "meta": {"request_id": "demo-02"}
}
```

## 6. Privacy and operating controls

- Use the persistent, schema-only Neon `development` branch for future work.
  Verify the selected branch **and effective environment overrides** before any
  writes. Use pooled `DATABASE_URL` for FastAPI; Alembic must receive the reviewed
  direct development URI separately. Never copy credentials into frontend,
  source control, reports, screenshots or logs. Use separate least-privilege
  runtime and migration roles when provisioned.
- Collect only approved fields. No raw IP, phone, chat handles, names, payment
  details, query strings or full referrers in analytics. Bound campaign values
  and validate event timestamp skew. Redact personal and medical details before
  storage or external generation. Limit staff access and log actor, operation,
  object ID and outcome without contents.
- Proposed retention pending owner approval: discard upload bytes after parsing;
  keep redacted chat text for 30 days, anonymous event rows for 90 days, then
  retain only approved aggregates. Delete derived citations with erased content.
  Define review removal, report redaction, financial retention and backup policy
  before collecting real data. Treat request hashes and pseudonyms as sensitive.
- Existing empty tracked placeholders in `data/knowledge_base` and `data/synthetic`
  are guarded by a test, not protected by ignore rules. Approve public content
  and adjust that test deliberately before populating them. Never import model
  training corpora into operational review tables.

## 7. Review decisions and later delivery sequence

| Owner | Decision needed before implementation |
|---|---|
| Cokorda + business owner | Confirm sellable package IDs, canonical prices, approved marketplace domains, seller timezone, publication rules and retention. |
| Cokorda + Rafi | Confirm authentication approach, visit lifetime, consent, attribution window, CTR definition and staff permissions. |
| Raky + Rafi | Supply sanitized fixtures per workbook format, confirm source status, cancellation/return semantics, historical corrections and missing-day rules. |
| Andiko + Faizal | Select classifier and alert thresholds, approve model versions and KB inputs, reconcile YAML with mounted handlers and error codes. |
| Rafi + Andiko + Raky | Approve weekly KPI dictionary, storefront vs site visitors, partial-period policy, training minimum and evaluation thresholds. |

**Delivery sequence (catalog steps 1–2 implemented; later domains pending):**

1. Agree on contracts and fixtures. Start with `products`, `product_images` and
   `marketplace_links` under the existing `product.py` convention. Register
   mapped classes in Alembic metadata before autogeneration. Review generated SQL
   for unintended drops. Test upgrade and rollback on a disposable Neon child
   of development, not shared development or production.
2. Deliver public read-only catalog routes and sanitized seed data. Verify
   unpublished 404s, image order, duplicate slugs, malicious links, null prices,
   all three routing cases per platform, mixed destinations, uniqueness under
   concurrent activation, correct product attribution for shared storefronts,
   pagination and empty results. Add staff access before private workflows.
3. Add events and chat with duplicate-retry, cross-session denial, timeout,
   blocked-input privacy, citation provenance and midnight-boundary tests.
4. Add review/alert and sales workflows. Test reclassification, repeated imports,
   concurrent corrections, zero denominators, status separation and incomplete
   days against sanitized Raky/Diko fixtures. Validate PostgreSQL constraints on
   real PostgreSQL, not only SQLite.
5. Add forecast and weekly snapshots after input quality is established. Test
   chronological splits, seven future dates, locked KPI equality and stale input
   handling. Compare generated FastAPI OpenAPI with reviewed branch examples
   and frontend decoders before publishing any route.

**Next review gate:** approve actual product information and official seller
destinations before publishing. Resolve the remaining domain definitions before
adding any further tables or routes.
