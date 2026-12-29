# Phase 0 – Scaffold & Health

| | |
|---|---|
| **Status** | In progress (implemented, awaiting CI + review) |
| **Depends on** | — |
| **Branch** | `phase-0-scaffold` |
| **Requirements covered** | §3 stack, §5.9 health, §7 quality gates |

## Goal
A runnable monorepo skeleton: `docker compose up` serves a web shell that calls the API `/health`, with lint, test and hook tooling already wired.

## Scope
**In scope:** repo layout, backend and frontend skeletons, compose, tooling, hooks, minimal CI.
**Out of scope:** database models, auth, any business feature.

## Tasks
### Backend
- [x] `apps/api` uv project (Python 3.13), `pyproject.toml` with Ruff, mypy and pytest config
- [x] Litestar app factory in `src/app/main.py`, layered package folders (`routers, services, repositories, models, schemas, core`)
- [x] pydantic-settings config loaded from env, with `.env.example` (`LOG_LEVEL`, `LOG_FORMAT=json|console`)
- [x] structlog configured in `core/logging.py` (processors: contextvars merge, level, ISO timestamp, exception formatting, JSON or console renderer). Stdlib, uvicorn and Litestar loggers routed through it. Smoke test asserts a JSON log line
- [x] `GET /health` liveness
### Frontend
- [x] `apps/web` Vite + React + TS strict, pnpm
- [x] Tailwind, shadcn/ui init, React Router, TanStack Query provider
- [x] App shell page that fetches `/health` through the Vite proxy
- [x] ESLint 9 flat config, Vitest and Testing Library set up
### Infra
- [x] Dev Dockerfiles for api and web (hot reload)
- [x] `docker-compose.yml`: `db` (postgres:18, healthcheck), `api`, `web`, named volume
- [x] `Makefile` (`up`, `down`, `lint`, `test`, `fmt`)
- [ ] `.pre-commit-config.yaml` (pre-commit: Ruff, ESLint, hygiene, secret scan. pre-push: tests and types). Not done: the repo already ships `.githooks/` + `scripts/lint.sh`; decide which system to keep
- [x] `.github/workflows/ci.yml` running lint and tests
- [x] `.gitignore`, `.editorconfig`, README skeleton
### Tests
- [x] pytest smoke test for `/health`
- [x] Vitest smoke test for the app shell

## API / Schema Changes
`GET /api/v1/health` → `{success: true, data: {status: "ok"}}`.

## Risks & Notes
- Use a same-origin dev proxy now, so cookie auth in Phase 2 needs no CORS rework.
- Pin tool versions (uv lock, pnpm lock, Docker image tags).

## Definition of Done
- [x] `docker compose up` shows the web shell reporting API healthy (manual: API and proxied `:5173/api/v1/health` return the envelope; test: `apps/web/src/app/App.test.tsx`)
- [ ] `make lint` and `make test` pass locally (done) and in CI (pending)
- [ ] Hooks installed via `pre-commit install --install-hooks -t pre-commit -t pre-push` and demonstrably block a lint error
- [x] Layer folders and README quickstart exist
- [ ] CI green. PR reviewed and merged
