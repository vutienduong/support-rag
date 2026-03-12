# PLAN - Roadmap Next Step Implementation

Last updated: 2026-03-12 (Asia/Ho_Chi_Minh)

## Scope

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
