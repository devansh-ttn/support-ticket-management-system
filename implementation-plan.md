# Implementation Plan

## Goal
Deliver a production-shaped Support Ticket Management System with FastAPI/PostgreSQL backend, React frontend, enforced ticket state machine, seed data, tests, and synchronized assessment artifacts.

## Phase 0 — Scaffolding (Current)
1. Create exact directory hierarchy.
2. Author structural lifecycle artifacts (`candidate-info`, requirements, data model, API contract, etc.).
3. Log planning prompt in `ai-prompts/planning.md`.
4. Document database setup expectations in `database/setup-notes.md`.

**Exit criteria:** All required paths and markdown artifacts exist with complete content.

## Phase 1 — Design Finalization
1. Confirm ERD, indexes, and state machine against `data-model.md`.
2. Lock OpenAPI-equivalent request/response shapes in `api-contract.md`.
3. Finalize UI screens and navigation in `ui-flow.md` / `design-notes.md`.
4. Capture design decisions and rejected alternatives in `ai-prompts/design.md`.

**Exit criteria:** Design docs consistent; no unresolved conflicts between API, model, and UI.

## Phase 2 — Database Foundation
1. Configure async SQLAlchemy engine/session (`app/db`).
2. Implement ORM models: `User`, `Ticket`, `Comment` + enums.
3. Create Alembic migration(s); mirror SQL/notes under `database/schema-or-migrations/`.
4. Write seed script for users (and optional sample tickets) under `database/seed-data/`.
5. Document runbooks in `database/setup-notes.md` using **UV-only** commands (`uv sync`, `uv run`).

**Exit criteria:** Fresh DB migrates cleanly; seeds idempotent or clearly documented; all install/run docs use UV (no pip).

## Phase 3 — Backend Services & API (Core Complete)
1. [x] Implement state machine module with allow-list; invalid → HTTP 422.
2. [x] Implement ticket, comment, and user services (SRP, <30 LOC functions).
3. [x] Expose routers for users/tickets/comments/export; register CSV export before `{id}`.
4. [x] Wire Pydantic v2 schemas and structured error handlers.
5. [x] Add `.env.example` for DB URL and CORS origins.
6. [ ] Manual smoke with `uv run uvicorn main:app --reload` against seeded DB.

**Exit criteria:** Manual smoke of each endpoint against seeded DB succeeds; illegal transitions return 422.

## Phase 4 — Backend Tests (Complete)
1. [x] Async pytest fixtures (DB session, client, seeded users, sample ticket).
2. [x] Cover all five valid status transitions (assert success).
3. [x] Cover illegal transitions (assert 422).
4. [x] Cover create validation, list/filter/search, persistence, CSV export.
5. [x] Record results in `test-results.md`; log prompts in `ai-prompts/testing.md`.

**Exit criteria:** Required state-machine coverage green; suite documented. **Met — later expanded to 35 passed with auth/RBAC.**

## Phase 4b — Authentication & RBAC (Complete)
1. [x] User model: `hashed_password`, `is_active`, `UserRole` (`ADMIN`/`AGENT`/`USER`).
2. [x] Security helpers + JWT settings; Alembic `002_user_auth_fields`.
3. [x] `get_current_user` / `RequireRole`; auth login (form+JSON) + `/auth/me`.
4. [x] Admin user CRUD; staff user list; JWT authorship on tickets/comments.
5. [x] Auth/RBAC pytest suites; sync requirements, API contract, data model, AC, README.

**Exit criteria:** Protected routes require Bearer JWT; RBAC policies tested. **Met — 2026-07-24.**

## Phase 5 — Frontend Application
1. Vite + React 19 + Tailwind scaffold under `src/frontend/`.
2. Types and Axios/React Query API services matching contract.
3. Pages: ticket list (filters/search), create, detail (update/status/comments), user selector.
4. CSV download action for current acting user.
5. Explicit loading / success / error UX; surface 422 transition messages.

**Exit criteria:** End-to-end happy path works in browser against local API. **Met — UI implemented (2026-07-24); verify against running Compose stack.**

## Phase 6 — Hardening & Review
1. Fix defects; log in `debugging-notes.md`.
2. Self code review → `code-review-notes.md` / `review-fixes.md`.
3. Complexity/typing pass; remove dead code.
4. Sync all artifacts with final behavior.

**Exit criteria:** Acceptance criteria checklist largely complete. **Met — 2026-07-24 audit + fixes.**

## Phase 7 — Documentation & Submission
1. Update README with setup/run/test instructions.
2. Draft `pr-description.md`, `reflection.md`, `final-ai-usage-summary.md`.
3. Open PR from feature branch (not directly to main).

**Exit criteria:** Reviewer can clone, migrate, seed, run, and test from docs alone. **Met for artifacts; open PR when ready.**

## Work Breakdown (Backend Modules)
| Module | Responsibility |
|--------|----------------|
| `app/core` | Settings, logging, exceptions |
| `app/db` | Engine, session dependency |
| `app/models` | ORM entities |
| `app/schemas` | Request/response DTOs |
| `app/services` | Business logic + state machine |
| `app/api` | FastAPI routers |
| `tests` | Async integration tests |

## Work Breakdown (Frontend Modules)
| Module | Responsibility |
|--------|----------------|
| `src/types` | Shared JSDoc/PropTypes or TS types |
| `src/services` | API client wrappers |
| `src/components` | Presentational UI pieces |
| `src/pages` | Route-level screens |
| `App.jsx` | Routing shell |

## Risks & Mitigations
| Risk | Mitigation |
|------|------------|
| Route clash `export/csv` vs `{id}` | Declare static path first |
| State rules drift UI vs API | Single source allow-list in service; UI reads same rules |
| Flaky async tests | Transaction-per-test fixtures; deterministic seeds |
| Artifact drift | Update markdown in same change set as code |

## Sequencing Rule
Do not implement ticket status mutation until the state-machine allow-list and exception mapping are in place and covered by failing-then-passing tests (TDD preferred for transitions).
