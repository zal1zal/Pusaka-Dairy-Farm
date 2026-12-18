# Pusaka demo release: Vercel, Render and Neon

Use this procedure for an approved **capstone demo**. The checked-in configuration creates no accounts or databases. Release from a reviewed revision of `main` containing [render.yaml](../render.yaml) and [frontend/vercel.json](../frontend/vercel.json). Record the commit, previous working deployments and database revision before each release.

[Vercel Hobby](https://vercel.com/legal/terms) is limited to personal or noncommercial use. Confirm eligibility for the demo and use a suitable commercial plan before promoting the farm's products to customers. [Render Free](https://render.com/docs/free) sleeps after 15 idle minutes and is intended for testing. Allow about a minute to wake up. Reassess capacity, access controls and cost before a business launch.

## 1. Prepare the database

Use the existing Neon project and an approved, isolated demo branch with sanitized data. Never point an internet-facing demo at a shared development or production database. Check the project, branch, endpoint, database name and role in the Neon console. Preserve TLS options. Use the [pooled URL](https://neon.com/docs/connect/connection-pooling) for the API and a direct URL to the same database for authorized migrations.

From `backend/` with Python 3.13 and the release dependencies installed, inspect `python -m alembic heads` and the migration files first. Confirm a single expected head. At `164e66ab` it is `19e2b9e6585c`; check again for any newer release. Rehearse changes on a disposable branch and confirm a recovery point before migrating the demo.

Only the designated migration operator runs the following with the verified direct URI injected privately as `DATABASE_URL_UNPOOLED` in their shell. Alembic reads `DATABASE_URL`, so each command supplies it explicitly. Stop on any error or unexpected revision. Keep the URI out of command history, Git and screenshots.

```sh
DATABASE_URL="${DATABASE_URL_UNPOOLED:?missing direct URL}" python -m alembic current
DATABASE_URL="${DATABASE_URL_UNPOOLED:?missing direct URL}" python -m alembic upgrade head
DATABASE_URL="${DATABASE_URL_UNPOOLED:?missing direct URL}" python -m alembic check
DATABASE_URL="${DATABASE_URL_UNPOOLED:?missing direct URL}" python -m alembic current
```

Expect no new upgrade operations and `current` at the reviewed head. Builds and server startup never run migrations.

## 2. Start FastAPI on Render

1. Choose a stable Vercel production domain for the demo. If it is unknown, start with `["https://pending.invalid"]` for CORS and replace it after Vercel assigns the domain.
2. Create a [Blueprint](https://render.com/docs/blueprint-spec) from the repository's `main` branch using `render.yaml`. Verify a single free Python service in Singapore. Keep the repository root available: the startup command enters `backend/`, and the upcoming admin classifier also needs `data/synthetic/`. Keep private spreadsheets, credentials and unreviewed notebook outputs out of Git.
3. Supply `DATABASE_URL` (pooled, least-privilege runtime role) and `CORS_ORIGINS` (JSON array, e.g. `["https://pusaka-demo.vercel.app"]`) in Render. Use actual HTTPS origins without paths, wildcards or credentials. The Blueprint sets `APP_ENV=production`, `DEBUG=false` and Python 3.13.18. No additional Postgres service is needed.
4. Blueprint creation starts an initial deploy. Subsequent code releases use **Manual Deploy** on Render. For manual control over Blueprint changes too, turn off Blueprint Auto Sync in its settings. Review configuration changes separately. Update `sync: false` values in the service environment and redeploy; a later Blueprint sync won't refresh them.
5. Copy the actual HTTPS service origin from Render. Verify the three endpoints below before connecting the UI. Leave `CHAT_GEMINI_API_KEY` unset to use local answers. Only add it on Render after reviewing the [chat data flow](../README.md#tanya-pusaka), provider quota and public request controls.

## 3. Connect Next.js on Vercel

Import the same repository. Select **Root Directory `frontend/`**, Next.js, Node 24.x, npm and production branch `main`. Leave the build settings to `frontend/vercel.json`. The build checks the API address before compiling. For local reproduction from `frontend/`:

```sh
npm ci
NEXT_PUBLIC_API_URL=https://api.example.org node scripts/check-api-origin.mjs
NEXT_PUBLIC_API_URL=https://api.example.org npm run build
```

Set `NEXT_PUBLIC_API_URL` in Vercel to the actual Render **origin** (e.g. `https://pusaka-dairy-api.onrender.com`). Use a lowercase DNS name, no `/api/v1`, query, fragment, credentials or whitespace. The check verifies syntax; verify the destination yourself. Next.js embeds the value during build, so rebuild after changes. Never put database credentials, admin keys or Gemini keys into `NEXT_PUBLIC_*`. Set optional `PUSAKA_PUBLIC_WHATSAPP` and `PUSAKA_PUBLIC_INSTAGRAM` only for approved business contacts.

After deployment, compare the actual Vercel origin with `CORS_ORIGINS` and correct it on Render if needed. Give previews their own `NEXT_PUBLIC_API_URL`, isolated API/data and explicitly allowed stable preview origin, or leave them disabled. Never share demo admin secrets with untrusted preview builds. For later releases, coordinate Vercel's Git deployments with the manual API deployment: keep API changes compatible with the old UI and hold promotion of the new UI until the API checks pass.

## 4. Before the demo

Open the API a couple of minutes before presenting. The browser timeout is 10 seconds, shorter than a cold start. Set `API` and `WEB` to the real public origins, without trailing slashes:

```sh
curl -fsS --max-time 90 "$API/api/v1/health"
curl -fsS "$API/api/v1/health/ready"
curl -fsS -o /dev/null -w '%{http_code}\n' "$API/api/v1/catalog/products?limit=1"
curl -i -X OPTIONS "$API/api/v1/chat" -H "Origin: $WEB" \
  -H 'Access-Control-Request-Method: POST' -H 'Access-Control-Request-Headers: content-type'
```

- Expect `status: ok`, then `database: ready`, then HTTP 200. Liveness alone checks the process. Readiness checks connectivity; a catalog 503 after readiness succeeds warrants checking migrations and grants. Retry after a cold start. The preflight should return 200 and `Access-Control-Allow-Origin` equal to `$WEB`.
- On a phone and desktop, open `/status`, `/katalog`, a product detail and “Tanya Pusaka”. Ask “Bagaimana cara menyimpan susu kambing?” and check the cited answer. Check approved marketplace destinations without placing orders. An empty catalog shows illustrative packaging; verify at least one approved product for a real purchase-link demonstration.
- **After admin merges:** recheck the migration head and required permissions. Set a matching random `ADMIN_ACCESS_KEY` privately on Render and the Vercel server; set `ADMIN_API_URL` to the trusted Render origin. Redeploy both. Check an unauthenticated request is denied, then test login, one synthetic sales import, a synthetic review, reporting and logout. Confirm the synthetic classifier CSV is present. Never use identifiable reviews or real sales files for rehearsal.

## Recovery

Stop promotion if any check fails. Restore the last compatible Vercel deployment and Render deploy, verify the environment values, then repeat the checks. A code rollback leaves database changes in place. If the old version cannot use the migrated schema, keep traffic off the affected feature and have the database owner review a forward fix or restore into an isolated branch. Avoid automatic downgrades: reverting to base drops catalog data.
