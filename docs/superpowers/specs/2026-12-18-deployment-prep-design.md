# Pusaka deployment preparation

Prepare the capstone demo from GitHub `main` at `164e66ab` in a separate worktree while the admin dashboard evolves. Deliver reviewable settings, a launch and rollback guide, and a read-only audit of the four teammate branches. No publishing, service creation, secret changes, migrations, or teammate merges.

## Approaches

The team chose Vercel for Next.js and Render for FastAPI, keeping Neon. This gives Next.js managed builds and preview deployments, with two sets of environment settings to coordinate. Hosting both on Render would simplify account management but both free services could sleep. A checklist alone would leave deployment settings untested.

## Proposed configuration

- Use Vercel's Next.js defaults rooted at `frontend/`, Node 24. Validate the public HTTPS API origin at build time. Keep database and Gemini credentials on Render.
- Use one native Python 3.13 Render web service rooted at `backend/`, with automatic deployments off, the platform port, production settings, exact HTTPS CORS origins, and `/api/v1/health` for liveness. Treat free compute as demo-only.
- Document separate Neon runtime and migration connections, manual release order, browser checks, readiness and catalog checks, and rollback. Include the future admin secret and migration checks separately, after that feature merges.
- Verify locally with dummy settings, offline tests and a production frontend build. Report which checks still require a hosted environment. Record reuse decisions, conflicts and verification steps for the AI and data branches without importing them.
