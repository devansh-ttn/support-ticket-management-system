# Implementation Plan

Each phase ends in a working, tested, mergeable increment. Details live in `docs/phases/`. Each phase gets its own branch and PR. A phase is not started until the previous Definition of Done is met.

## Target Layout
```
.
├── apps/
│   ├── api/            # Litestar: pyproject.toml, alembic/, src/app/{routers,services,repositories,models,schemas,core}, tests/
│   └── web/            # Vite React: src/{app,features,components/ui,lib}, tests via Vitest
├── docs/ (phases/, architecture.md, api.md)
├── .github/workflows/ci.yml
├── docker-compose.yml  (+ docker-compose.prod.yml)
├── .pre-commit-config.yaml
├── Makefile
├── .env.example
└── README.md
```

## Phase Overview
| # | Phase | Outcome | Depends on |
|---|---|---|---|
| 0 | Scaffold & health | Compose stack runs, `/health`, web shell, lint and test tooling | — |
| 1 | DB & migrations | Async SQLAlchemy, Alembic, base models, seed, test DB fixtures | 0 |
| 2 | Authentication | Register, login, refresh, logout, sessions, RBAC primitives, login UI | 1 |
| 3 | Ticket CRUD | Ticket model, service, RBAC, API, basic UI | 2 |
| 4 | Listing/search/filters | Pagination, search, filters, sort, list UI | 3 |
| 5 | Comments | Comments API and UI | 3 |
| 6 | State machine & assignment | Server-enforced transitions (agent/admin), assignment rules, terminal immutability, status UI | 3, 5 |
| 7 | Dashboard, Kanban, dark mode, responsive | `/tickets/stats`, DnD board, theme, responsive polish | 4, 6 |
| 8 | CSV export | Streaming export and button | 4 |
| 9 | Error handling polish | Envelope audit, handlers, request ids, FE error UX | 2–8 |
| 10 | Production readiness | Hardening, CI gates, Docker prod, docs, release | all |

Phases 4/5 and 7/8 can run in parallel if more than one developer is available.

## Phase 0 – Scaffold & Health
Monorepo skeleton. Backend: uv project, Litestar app factory, `/health`, settings (pydantic-settings), structlog configuration (JSON or console, stdlib logs routed through it). Frontend: Vite + TS strict + Tailwind + shadcn/ui init + Router + TanStack Query provider. Dockerfiles (dev) and compose with db, api, web and health checks. Ruff, ESLint 9, pytest and Vitest each running one smoke test. pre-commit config and Makefile. A basic CI workflow that runs lint and tests.
**Exit:** `docker compose up` shows the web shell calling `/health`. CI is green.

## Phase 1 – Database & Migrations
Async engine and session management, declarative base (UUID PKs, timestamps), Alembic async env, initial migration (users, sessions), `User` model and repository base, seed command for 3 roles, `/health/ready` with DB check, pytest fixtures (Postgres, per-test transaction rollback or schema reset).
**Exit:** `alembic upgrade head` and `downgrade base` both work. Seed is idempotent. Readiness check is tested.

## Phase 2 – Authentication
Password hashing, JWT utilities, sessions table with rotating hashed refresh tokens and family revocation, auth service, routers (`register|login|refresh|logout|me`), auth guard (middleware or dependency) yielding an `Actor`, role guard helpers, auth rate limit. Frontend: login and register pages, in-memory token store, auth context, refresh-on-load, single-flight 401 refresh interceptor, protected route and role guard.
**Exit:** full auth lifecycle works end to end. Reuse detection tested.

## Phase 3 – Ticket CRUD
Ticket model and migration (indexes), repository, service with RBAC (visibility scope, edit, assign, delete), schemas, router. Frontend: ticket detail page, create and edit forms (react-hook-form + zod), delete (admin), assignee picker backed by the users endpoints (`GET /users` admin, `GET /users/{id}` admin/agent, `GET /users/team` any authenticated user, create/update/delete stubs returning 501), terminal-edit guard (`TICKET_NOT_EDITABLE`), comment count in detail.
**Exit:** RBAC matrix tests pass. Users cannot see or touch others' tickets.

## Phase 4 – Listing, Search, Filters
Query-object pattern in repository (`TicketFilter`, pagination). `page`, `pageSize` (default 50, capped at 100), `search`, `status`, `priority`. Trigram index migration. Frontend: ticket list with debounced header search, filter bar, URL-synced state, pagination, skeletons and empty states.
**Exit:** filters verified inside visibility scope. A query-count test guards against N+1.

## Phase 5 – Comments
Comment model and migration, repository, service (visibility inherited from ticket), router, UI thread and form on the ticket detail page.
**Exit:** comment RBAC tests pass. Cascade delete is tested.

## Phase 6 – State Machine & Assignment
Pure table-driven transitions module (open→in_progress|cancelled, in_progress→resolved|cancelled, resolved→closed|cancelled), agent/admin-only `change_status` (same-status no-op, 400 `INVALID_STATUS_TRANSITION`), assignment rules (agent/admin assignees, unassign with null), terminal immutability across edit and assign paths (comments stay allowed). Concurrency is last-write-wins. Frontend: status control showing only `allowedTransitions`, assignee picker.
**Exit:** full from×to×role matrix tested. All write paths respect terminal states.

## Phase 7 – Dashboard, Kanban, Dark Mode, Responsive
`GET /tickets/stats`. Dashboard page (stat cards and simple charts). Kanban board with `@dnd-kit`, optimistic updates and rollback, keyboard support, role-guarded. Theme provider (light, dark, system, no-flash script). Responsive layout: nav drawer, card-style list on mobile, horizontal-scroll board. Accessibility pass.
**Exit:** manual check at 360, 768 and 1280px in both themes. Component tests for the Kanban move and rollback.

## Phase 8 – CSV Export
Streaming repository iterator (server-side cursor or batched keyset) over tickets **created by** the current user, CSV writer with injection protection, `GET /tickets/export` (registered before `/{id}`), export button.
**Exit:** large-set streaming test, injection and quoting tests.

## Phase 9 – Error Handling Polish
Audit every route against the envelope. Complete the exception hierarchy and global handlers (including 404, 405, 429, 500). Request-id middleware plus hardening of the structlog pipeline (access log, redaction, tracebacks). Frontend: error boundary, typed `ApiError`, toast mapping, field-error mapping into forms, offline and network states.
**Exit:** a contract test iterates over every route and asserts the envelope. No stack traces leak.

## Phase 10 – Production Readiness
Coverage gate ≥ 70% (target ≥ 85% on services). Multi-stage prod Dockerfiles (non-root, slim), `docker-compose.prod.yml`, nginx or static serving for the web app, security headers, CORS config, secrets validation at startup, dependency audit (`pip-audit`, `pnpm audit`), CI completed (lint, types, tests, build, image build, caching), hooks verified, README and docs finalised, runbook, load smoke test of list and export, release tag `v1.0.0`.
**Exit:** fresh clone to running prod-like stack following only the README. All acceptance criteria ticked.

## Cross-Cutting Rules
- Every phase includes its tests, docs and migration (no "tests later").
- Each migration is reviewed for reversibility and locking.
- Conventional Commits. Small PRs (< ~600 lines of diff where possible).
- No phase merges with failing lint, types or tests.

## Risks
| Risk | Mitigation |
|---|---|
| Refresh cookie plus CORS misconfiguration | Same-origin proxy in dev (Vite proxy / nginx) so cookies are first-party |
| Concurrent status changes | Accepted as last-write-wins (v1), documented |
| Async SQLAlchemy test isolation | Single fixture strategy decided in Phase 1 |
| CSV memory blowup | Streaming from Phase 8, tested |
| Scope creep (pgVector, notifications) | Listed as out of scope in `requirements.md` |
