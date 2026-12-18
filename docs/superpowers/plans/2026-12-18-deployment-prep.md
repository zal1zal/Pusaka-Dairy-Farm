# Demo deployment implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prepare an independently testable Vercel/Render demo and audit teammate branches.

**Architecture:** Vercel builds `frontend/` after checking its API origin. Render runs FastAPI from `backend/` with repository access so the admin classifier can later load `data/synthetic/sentiment_synthetic.csv`.

**Tech Stack:** Next.js, Node 24, Python 3.13, FastAPI, Alembic, Neon.

**Spec:** [Deployment preparation](../specs/2026-12-18-deployment-prep-design.md)

## Global Constraints

Manual Render releases, exact HTTPS CORS origins, `/api/v1/health` liveness, dummy local settings only. No external writes, migrations or dashboard edits.

## Review Focus

- Hosted builds must reject absent or local API origins.
- Paths, credentials and queries must fail without echoing secrets.
- A sleeping API needs a warm-up before the 10-second client timeout.
- Health may succeed with missing tables; verify catalog separately.
- Dashboard training data sits outside `backend/`; preserve repository access.

### Task 1: Vercel build

**Files:** `frontend/vercel.json`, `frontend/scripts/check-api-origin.mjs`, `frontend/tests/deployment.test.mjs`.
**Interface:** `NEXT_PUBLIC_API_URL` → Node process status 0 on a clean HTTPS origin, 1 otherwise.

- [x] Add `node:test` cases with `assert.equal(result.status, 1)` for missing, loopback, HTTP, path, credentials, query, fragment; require 0 for `https://api.example.org`.
- [x] Run `node --test tests/deployment.test.mjs` from `frontend/`; verify red.
- [x] Add the validator and run it before `npm run build` only in Vercel's build command.
- [x] Repeat the tests and run the hosted build command locally with a dummy URL, lint and typecheck. Commit verified files.

### Task 2: Render and handover

**Files:** `render.yaml`, `backend/tests/test_deployment.py`, `backend/requirements-dev.txt`, `docs/deployment.md`, `docs/branch-audit.md`.
**Interface:** Render Blueprint → production `Settings`, `app.main:app`, platform port.

- [x] Parse YAML in pytest, assert `service["autoDeployTrigger"] == "off"` and `service["healthCheckPath"] == "/api/v1/health"`; check repository access, port, private inputs, CORS and liveness with dummy settings.
- [x] Run `python -m pytest -q tests/test_deployment.py` from `backend/`; expect empty blueprint failure.
- [x] Configure a single free Python service, production mode, manual secrets, explicit backend working directory, no automatic migration.
- [x] Run `python -m pytest -q` and locally exercise the startup command, liveness and CORS. Validate provider schemas where available.
- [x] Document setup order, direct manual migrations, pre-demo warm-up, readiness, catalog, rollback and admin prerequisites. Verify branch overlaps by Git object IDs and document integration checks.
- [x] Review the diff, run `git diff --check` and commit only the prepared files.
