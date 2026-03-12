# PLAN - Roadmap Implementation Progress

Last updated: 2026-03-12 (Asia/Ho_Chi_Minh)

## Phase 1 Scope (Completed)

Implement Roadmap item #1 from `README.md`: build a web UI for support agents with search panel, citation viewer, and feedback form.

## Progress

- [x] Define implementation scope and milestones
- [x] Create frontend UI skeleton (HTML/CSS/JS)
- [x] Wire FastAPI route to serve UI and static assets
- [x] Connect UI actions to existing endpoints (`/query`, `/evaluate`, `/feedback`, `/ingest/sample`)
- [x] Add usage docs in README
- [x] Run tests/smoke checks
- [x] Auto commit changes

## Notes

- UI should be mobile-friendly and desktop-friendly.
- Keep API backward compatible.

## Implemented

- Added agent console page at `/agent` with:
  - query/search panel
  - citations viewer
  - evaluation metrics panel
  - feedback submission form
- Added frontend assets:
  - `app/templates/agent.html`
  - `app/static/agent.css`
  - `app/static/agent.js`
- Updated API server to serve static assets and agent page.
- Updated `README.md` to include UI usage and roadmap status.
- Added test for agent page endpoint.

## Validation

- Test command: `.venv/bin/pytest -q`
- Result: `4 passed`

---

## Phase 2 Scope (In Progress)

Implement Roadmap items #2 and #3:

- #2 Add auth + role-based access control for internal teams.
- #3 Add background ETL jobs to sync from ticketing/wiki systems on schedule.

## Phase 2 Progress

- [x] Define scope and permission matrix
- [x] Implement auth service (token-based)
- [x] Enforce RBAC on endpoints
- [x] Implement sync service and source/state files
- [x] Add scheduled background sync loop + manual sync endpoint
- [x] Update web UI to send auth token
- [x] Update README
- [x] Run tests/smoke checks
- [x] Auto commit changes

## Phase 2 Notes

- Backward compatibility: auth is disabled by default for local development.
- When auth is enabled, tokens map to roles: `viewer`, `agent`, `admin`.

## Phase 2 Implemented

- Added token-based auth service and user context endpoint (`GET /auth/me`).
- Added RBAC guards across ingest/query/feedback/evaluate/sync routes.
- Added sync service with source feeds and change-state tracking:
  - `app/data/sync_sources.json`
  - `app/data/external_sources/*.json`
  - `app/data/sync_state.json`
- Added scheduled sync loop (`SYNC_ENABLED`, `SYNC_INTERVAL_SECONDS`) and manual run endpoint (`POST /sync/run`).
- Extended agent UI with token input, `Who Am I`, and `Run Sync Now`.
- Updated README with auth/RBAC and sync ETL usage.

## Phase 2 Validation

- Test command: `.venv/bin/pytest -q`
- Result: `7 passed`
