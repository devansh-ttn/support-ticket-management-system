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
cp .env.example .env        # then set POSTGRES_PASSWORD and SECRET_KEY
docker compose up --build   # or: make up
```

On start, the API container applies migrations (`alembic upgrade head`) and then seeds the dev accounts
(see [Database](#database)). If you change `POSTGRES_PASSWORD` after the first run, the old `pgdata` volume keeps the
previous password: run `docker compose down -v` (this deletes local DB data) to start clean.

- Web: <http://localhost:5173> (shows "API ok" when the backend is healthy)
- API: <http://localhost:8000/api/v1/health> (liveness), <http://localhost:8000/api/v1/health/ready> (DB check, 503 when down)

The web dev server proxies `/api` to the API, so the browser stays same-origin.

## Local development (without Docker)

Prerequisites: [uv](https://docs.astral.sh/uv/), Node 24+, pnpm 10.

```bash
cd apps/api && uv sync && uv run uvicorn app.main:app --reload --app-dir src
cd apps/web && pnpm install && pnpm dev
```

## Database

PostgreSQL 18 via async SQLAlchemy 2 (asyncpg). Schema is managed by Alembic (`apps/api/alembic.ini`, revisions in `apps/api/migrations/versions`).

```bash
make migrate                    # alembic upgrade head (also runs automatically on API start)
make revision m="add tickets"   # autogenerate a revision from model changes, then review and format it
make seed                       # idempotent: create any missing seed accounts
```

Rules: never edit a merged migration (add a new one), every migration must be reversible, and models must match
migrations (`alembic check`, enforced by tests). Run Alembic directly with
`docker compose run --rm api alembic <command>`, e.g. `downgrade -1`.

**Seed accounts** (development and demo only) come from `SEED_USERS` (`email:role:Full Name`, comma separated) with the shared
password `SEED_USER_PASSWORD`, which has no default: seeding fails without it. Defaults in `.env.example`:
`admin@example.com`, `agent@example.com`, `user@example.com`. Existing accounts are never modified. Set `SEED_ON_START=false` to skip seeding on start.

## Authentication

`POST /api/v1/auth/{register,login,refresh,logout}` and `GET /api/v1/auth/me`. Login returns a 15-minute access JWT
(kept in SPA memory) and sets a 7-day opaque refresh token as an `httpOnly; SameSite=Strict` cookie scoped to
`/api/v1/auth` (`Secure` unless `COOKIE_SECURE=false`). Refresh tokens rotate on every use and only their SHA-256 hash is
stored in `sessions`. Presenting an already-rotated token revokes the whole session family. `refresh` and `logout` need
the `X-Requested-With` header. Set `SECRET_KEY` (>= 32 chars, `openssl rand -hex 32`) in `.env`: the API refuses to start without it.

## Quality gates

```bash
make lint                      # Ruff, ESLint, mypy, tsc
make test                      # pytest against a throwaway Postgres (coverage >= 70%), Vitest
./scripts/test-backend.sh -q   # backend tests only; extra args go to pytest
make fmt                       # Ruff autofix + format
./scripts/setup-githooks.sh    # one-time: install pre-commit / pre-push hooks
```

## Configuration

Every variable is documented in [.env.example](.env.example). Key ones: `SECRET_KEY` (>= 32 chars, required), `POSTGRES_*`,
`ENVIRONMENT` (`production` enables startup safety checks and hides `/schema`), `COOKIE_SECURE`, `CORS_ALLOWED_ORIGINS`
(empty = same-origin only), `AUTH_RATE_LIMIT_PER_MINUTE`, `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `SEED_USERS`, `SEED_USER_PASSWORD`,
`SEED_ON_START`, `EXPORT_*`, `WEB_PORT`. OpenAPI docs: <http://localhost:8000/schema> in development only.

## Production-like run

```bash
cp .env.example .env    # set POSTGRES_PASSWORD and SECRET_KEY
make prod-up            # docker-compose.prod.yml: nginx web on :8080, non-root API, migrations on start
```

Details (deploy, rollback, backup, secret rotation): [docs/runbook.md](docs/runbook.md). Design: [docs/architecture.md](docs/architecture.md), API conventions: [docs/api.md](docs/api.md). Contributing: [CONTRIBUTING.md](CONTRIBUTING.md).

## Troubleshooting

- `password authentication failed` after changing `POSTGRES_PASSWORD`: the old volume keeps the old password (`docker compose down -v` deletes local data).
- API exits with `unsafe production configuration`: fix the named variable (never use the `.env.example` placeholders in production).
- `429` on login: `AUTH_RATE_LIMIT_PER_MINUTE` per client IP.
- Security checks: `make audit`.

## Layout

```
apps/api   Litestar: src/app/{routers,services,repositories,models,schemas,core,db}, migrations/, tests/
apps/web   React: src/{app,features,components/ui,lib}
docker/    Dockerfiles (multi-stage)
docs/      Phase plans, architecture, API conventions, runbook
```
