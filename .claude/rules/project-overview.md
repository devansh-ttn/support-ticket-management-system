# Project overview

Support Ticket Management System: users raise tickets, agents work them, admins oversee the queue and team.
Source of truth: `requirements.md` (FR/NFR ids), `implementation-plan.md`, `acceptance-criteria.md`, `test-strategy.md`, `docs/phases/phase-NN-*.md`.

## Stack
- Backend: Python 3.13, Litestar, uv, Pydantic v2, SQLAlchemy 2 (async), Alembic, structlog, PostgreSQL 18 (no pgVector).
- Frontend: React, Vite, TypeScript (strict), Tailwind, shadcn/ui, React Router, TanStack Query, `@dnd-kit`, pnpm.
- Tooling: Docker Compose, Ruff, mypy, ESLint 9, pre-commit, GitHub Actions.

## Layout
- `apps/api` (Litestar: `src/app/{routers,services,repositories,models,schemas,core,db}`, `alembic.ini`, `migrations/`, `entrypoint.sh`, `tests/`)
- `apps/web` (`src/{app,features,components/ui,lib}`)
- `docs/` (`phases/`, `architecture.md`, `api.md`), `.github/workflows/ci.yml`, `docker-compose*.yml`, `Makefile`, `.env.example`
- Remote: `git@github.com:devansh-ttn/support-ticket-management-system.git`

## Architecture principles
- `routers -> services -> repositories -> models`. Business rules, RBAC and the state machine live in services. The backend is the source of truth.
- Lifecycle: `open -> in_progress -> resolved -> closed`; `cancelled` is an alternate terminal. No backward moves.
- Roles: `user`, `agent`, `admin`. REST at `/api/v1`.

## Phase awareness
- Work is delivered in Phases 0-10, one branch and one PR per phase. Don't start a phase until the previous Definition of Done is met.
- Each phase ships its own tests, docs and migration. Never defer tests.
- Don't build ahead into later phases. Out of scope for v1: attachments, notifications, SLAs, audit-log UI, comment edit/delete, password reset, email verification, OAuth, i18n, websockets, semantic search.

## Working rules
- Explore first, match existing patterns, keep the diff minimal, never commit secrets.
- Items marked "Assumption" or listed in the open questions of `requirements.md` are not settled. Don't silently change them.
