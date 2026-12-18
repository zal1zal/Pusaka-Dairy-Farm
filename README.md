# Pusaka Dairy Farm · A26-CS294

Development foundation for an Indonesian frozen pasteurized goat milk business.
The planned customer journey is education → consultation → marketplace referral.
The [homepage](http://localhost:3000) introduces the farm and links to the
[live catalog](http://localhost:3000/katalog), education, purchasing guide and FAQ.
Connection checks are at [local status](http://localhost:3000/status).
See [photo credits and replacement notes](docs/site-assets.md).
For the capstone demo, see the [Vercel and Render release guide](docs/deployment.md)
and [teammate branch audit](docs/branch-audit.md).
Purchases happen on the marketplace. There is no checkout or payment service.

| Directory | Responsibility |
| --- | --- |
| `frontend/src/app`, `components`, `services` | Next.js 16 App Router, React 19, strict TypeScript, Tailwind 4, browser REST client |
| `backend/app/api/v1`, `core`, `models` | FastAPI modular monolith, Pydantic Settings, SQLAlchemy 2 and psycopg 3 |
| `backend/alembic`, `backend/tests` | Catalog migration and offline pytest suite with optional isolated PostgreSQL checks |
| `contracts`, `notebooks`, `data`, `docs` | Planned contracts, research and supporting material; not loaded by the web app |

## Local setup

Use Node **24 LTS** with npm 11 and Python **3.13**. Version hints are in `.nvmrc`
and `backend/.python-version`. Use two terminals, each starting at the repository root.
The copy commands preserve existing environment files. Stop servers with Ctrl+C.

### macOS / Linux

Terminal 1:

```sh
cd backend
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp -n .env.example .env
python -m uvicorn app.main:app --reload --port 8000
```

Terminal 2 (skip `nvm use` if Node 24 is already active without nvm):

```sh
nvm use
cd frontend
npm ci
cp -n .env.example .env.local
npm run dev -- --hostname 127.0.0.1
```

### Windows PowerShell

Terminal 1 (direct interpreter paths avoid activation policy changes):

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Terminal 2 with Node 24 active:

```powershell
cd frontend
npm ci
if (!(Test-Path .env.local)) { Copy-Item .env.example .env.local }
npm run dev -- --hostname 127.0.0.1
```

Open **http://localhost:3000** using `localhost` for CORS. FastAPI serves
[liveness](http://localhost:8000/api/v1/health),
[readiness](http://localhost:8000/api/v1/health/ready),
[Swagger](http://localhost:8000/docs) and [OpenAPI](http://localhost:8000/openapi.json).

## Configuration

| File | Variable | Behavior |
| --- | --- | --- |
| `frontend/.env.local` | `NEXT_PUBLIC_API_URL` | Public backend origin only, default `http://localhost:8000`. Restart dev or rebuild after changes. |
| `backend/.env` | `APP_NAME` | OpenAPI title, default `Pusaka Dairy Farm API`. |
| `backend/.env` | `APP_ENV` | `development` (default), `test` or `production`. Set explicitly on a host. |
| `backend/.env` | `DEBUG` | Defaults to `false`. Production rejects true. HTTP tracebacks remain disabled in all modes. |
| `backend/.env` | `CORS_ORIGINS` | JSON array of exact origins, default `["http://localhost:3000"]`. Production requires explicit HTTPS origins. |
| `backend/.env` | `DATABASE_URL` | Private PostgreSQL URI. Optional locally, mandatory in production. |

Use host environment variables for production. Never place secrets in `NEXT_PUBLIC_*`,
examples, screenshots or chat. The root `.env.example` is not used by these apps.

### Neon CLI and local builds

The repository root contains `neon.ts` (Postgres only). With Node 24, run `npm ci`
at the root for Neon tooling and `npm --prefix frontend ci` for Next.js. `npm run build`
and `npm start` at the root build and serve Next.js on port 3000. Start FastAPI
separately as above. Stop the frontend dev server before starting this build.

The Neon CLI is separate from the npm dependencies. From the repository root,
install it and finish browser sign-in with an account that has project access:

```sh
npm i -g neon@latest
neon login
```

For a fresh checkout, replace `YOUR_PROJECT_ID` with the team's project ID and run
`neon link --project-id YOUR_PROJECT_ID --branch development`. On an already
linked checkout, run `neon checkout development`. Both commands pull credentials.
Confirm `neon status` shows `development` before starting the API. To refresh
credentials later, run `neon env pull` after checking the branch.

The shared `development` branch was created from the production schema only.
It has no expiry. The seven-day policy in `neon.ts` applies to new temporary
branches. Do not reset or recreate the shared branch as a setup step.

FastAPI reads the root `.env` if present, otherwise `.env.local`. `backend/.env`
overrides those values and process variables take highest priority. A blank
`DATABASE_URL=` explicitly disables the database. Restart FastAPI after switching
branches. Keep `.neon` and credentials local. Use a development branch for writes.

Web traffic uses the pooled `DATABASE_URL`. Alembic does not automatically load
the root Neon files. For future migrations supply a reviewed development branch's
direct `DATABASE_URL_UNPOOLED` value as `DATABASE_URL` to that process only.

### Connect a Neon development database manually

1. In the Neon console, select an authorized development project or create one within your plan. Choose a dedicated **development** branch, database and role. Confirm it is not production.
2. In **Connect**, choose a direct PostgreSQL connection for local use. Copy the URI privately, preserving `sslmode=require` (or stronger) and any `channel_binding` option.
3. Uncomment `DATABASE_URL=` in `backend/.env` and set it to the URI. Restart Uvicorn manually; environment file changes may not trigger reload.
4. Open the readiness link or run `curl -i http://localhost:8000/api/v1/health/ready` (`curl.exe` in PowerShell). HTTP 200 with `database: ready` means `SELECT 1` succeeded. Retry on the frontend with **Periksa lagi**.

`503 not_configured` means the URL is absent. `503 unavailable` means the probe failed:
check the project, branch, role, URI encoding, TLS options, connectivity and Neon wake-up time.
Liveness should still return 200. No tables or migrations are needed for this check.

## Tanya Pusaka

This integrates the web chat subset of `feat/faiz-rag-chatbot` at `336d050`.
Install the updated backend requirements and restart FastAPI. Open the chat
button on any customer page or try `POST /api/v1/chat` with
`{"message":"Bagaimana cara menyimpan susu kambing?"}` in Swagger.

By default, questions use Indonesian keyword routing, local NumPy embeddings,
and extractive replies from `backend/app/services/ai/website_knowledge.py`.
Prices use up to 100 recent published offers via the catalog service, not
the example packaging. Missing prices point to the marketplace. The current
website material is curated in code, not automatically synced from HTML.
No external model, trained intent dataset, FAISS file, or chat table is required.

For optional Gemini generation, configure **only** `CHAT_GEMINI_API_KEY` in
`backend/.env` and restart the API. This sends the current eligible question,
retrieved excerpts and prior topic labels to Gemini. Leave it unset for local
testing. The browser keeps messages in memory, sends at most four recent
non-blocked turns, and provides “Hapus chat”. The API does not persist turns.
Generation failures revert to local answers. Tests use a simulated provider.

## Read-only product catalog

`GET /api/v1/catalog/products` accepts an optional exact `category`, `limit` (1–100)
and `cursor`. Pass the returned `data.next_cursor` unchanged with the same filters.
`GET /api/v1/catalog/products/{slug}` includes full product details and ordered
images. See [the architecture](DATABASE_ARCHITECTURE.md) for examples and constraints.
The Next.js server and browser both need access to `NEXT_PUBLIC_API_URL` for
product detail and listing requests respectively. Filters apply to loaded items.
When a successful list response has no published products, `/katalog` shows
clearly marked, non-purchasable packaging examples from `frontend/src/components/catalog/examples.ts`.
These do not seed PostgreSQL. Remove the preview before public launch.

Optional public footer settings in `frontend/.env.local`: `PUSAKA_PUBLIC_WHATSAPP`
(international number, digits only) and `PUSAKA_PUBLIC_INSTAGRAM` (handle without `@`).
Only use verified, public business contact details. Rebuild after changes.
Search indexing remains disabled pending launch approval.

Missing, archived and future products return 404. Missing database or migration
returns 503; a configured catalog with no published rows returns an empty list.

Each platform uses its active product listing, then its active official storefront,
otherwise no button. An authorized maintainer must verify seller ownership before
activating a link. Supply canonical HTTPS URLs without shorteners, query strings
or fragments. Images must be served from `frontend/public/assets/` with paths like
`/assets/products/example.webp`. A missing price never displays as zero.
There are no public write endpoints, production seed data or click tracking here.

Revision `19e2b9e6585c` creates `products`, `marketplace_links` and `product_images`.
The shared Neon `development` branch already has this revision. For a **new,
isolated development database only**, verify its branch and direct connection,
then from `backend/` supply its direct URI as process-local `DATABASE_URL` and
run `python -m alembic upgrade head`, followed by `python -m alembic check`.
Alembic does not use the CLI checkout automatically. Downgrading to base **drops
catalog data** and is reserved for disposable test databases.

## Verification and troubleshooting

From `backend` with the virtual environment active (in PowerShell substitute `.\.venv\Scripts\python.exe` for `python`):

```sh
python -m pip check
python -m pytest -q
python -m alembic heads
```

Expect `19e2b9e6585c (head)`. The catalog suite defaults to an in-memory database.
For integration testing on an empty migrated, disposable Neon child, set
`CATALOG_TEST_DATABASE_URL` (direct URI), `CATALOG_TEST_ENDPOINT` (endpoint ID)
and `CATALOG_TEST_BRANCH_ID` (branch ID) in the test process only. Run
`python -m pytest -q tests/test_catalog_tracking.py`. It checks the endpoint
and branch identity before using transaction-scoped fixtures.
The backend suite runs offline and checks the six tracked placeholders under
`data/knowledge_base/` and `data/synthetic/`. Git ignores do not protect tracked
files. Leave those empty pending review; keep private inputs in ignored `data/raw/`.

From `frontend` with both servers running on the default ports and Google Chrome installed:

```sh
npm test
npm run lint
npm run typecheck
npm run build
```

The browser tests require the migrated catalog and use the default API origin unless
`NEXT_PUBLIC_API_URL` is exported in the test shell too. They test live responses
and intercept selected requests for synthetic product and failure scenarios.
If the browser cannot connect, check both ports, the exact browser origin, and the
API URL without `/api/v1`. If npm reports peer conflicts, confirm Node 24 and use
`npm ci` with the checked-in lockfile. Planned routes intentionally show a 404.
AI, analytics, customer features and deployment are outside this setup.
