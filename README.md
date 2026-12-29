# support-ticket-management-system

A small application for managing support tickets. Internal users create, update, comment on, search, and progress tickets through a defined lifecycle.

Requirements and plan: [requirements.md](requirements.md), [implementation-plan.md](implementation-plan.md), [docs/phases/](docs/phases/).

## Stack

- Backend: Python 3.13, Litestar, uv, Pydantic v2, structlog (`apps/api`)
- Frontend: React, Vite, TypeScript (strict), Tailwind, shadcn/ui, React Router, TanStack Query (`apps/web`)
- Infra: PostgreSQL 18, Docker Compose, GitHub Actions

## Quick start

Prerequisites: Docker with Compose.

```bash
cp .env.example .env        # then set POSTGRES_PASSWORD
docker compose up --build   # or: make up
```

- Web: <http://localhost:5173> (shows "API ok" when the backend is healthy)
- API: <http://localhost:8000/api/v1/health>

The web dev server proxies `/api` to the API, so the browser stays same-origin.

## Local development (without Docker)

Prerequisites: [uv](https://docs.astral.sh/uv/), Node 24+, pnpm 10.

```bash
cd apps/api && uv sync && uv run uvicorn app.main:app --reload --app-dir src
cd apps/web && pnpm install && pnpm dev
```

## Quality gates

```bash
make lint                      # Ruff, ESLint, mypy, tsc
make test                      # pytest (coverage >= 70%), Vitest
make fmt                       # Ruff autofix + format
./scripts/setup-githooks.sh    # one-time: install pre-commit / pre-push hooks
```

## Layout

```
apps/api   Litestar: src/app/{routers,services,repositories,models,schemas,core}, tests/
apps/web   React: src/{app,features,components/ui,lib}
docker/    Dockerfiles (multi-stage)
docs/      Phase plans
```
