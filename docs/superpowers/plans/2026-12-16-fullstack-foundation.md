# Phase 0–1 execution checklist

Design: a browser status page probes versioned FastAPI endpoints. Only the server
can open a database session. Missing configuration affects readiness, not liveness.

- [x] Inspect status, audit, branch trees and incoming diff; fetch, fast-forward and branch.
- [x] Compare feature contracts, dependencies and private inputs without merging.
- [x] Check Node 24 and Python 3.13 compatibility; isolate dependencies and pin versions.
- [x] Configure the existing `frontend` App Router and preserve reserved routes as 404s.
- [x] Exercise missing application and missing health request with pytest and Chrome.
- [x] Compose `backend/app` settings, CORS, handlers and health router.
- [x] Wire session lifecycle, TLS and Alembic metadata; test offline SQL and cleanup.
- [x] Verify ignore rules and examples. Document secure Neon setup.
- [x] Connect `frontend/src/services/api.ts` to the page; test loading, failures and retry.
- [x] Run lint, typecheck, production build, HTTP probes and backend tests.
- [x] Verify live Neon readiness, SQL timeout and cleanup on persistent `development`.
- [x] Record commands, integration inventory and handoff in README and foundation report.
