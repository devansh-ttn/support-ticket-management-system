# Database Setup Notes

## Overview
PostgreSQL is the system of record. Schema changes ship via Alembic under `src/backend/alembic/`. Assessment-facing migration mirrors and seed assets live under `database/schema-or-migrations/` and `database/seed-data/`.

**Preferred local path:** run Postgres (plus API/UI) with Docker Compose from the repository root.

## Prerequisites
- Docker Desktop / Docker Engine with Compose v2
- For host-only backend work: Python 3.13+ and **[UV](https://docs.astral.sh/uv/)**
- Copy root `.env.example` → `.env` (never commit `.env`)

> Backend package manager remains **UV only** (`uv sync`, `uv run`). Compose uses UV inside the backend image/entrypoint.

## Docker Compose (recommended)

```bash
# from repository root
cp .env.example .env
docker compose up --build
```

Compose services:
| Service | Role | Default port |
|---------|------|--------------|
| `postgres` | PostgreSQL 16 | `5433`→`5432` |
| `backend` | FastAPI + migrate/seed on boot | `8000` |
| `frontend` | Vite React | `5173` |

In-compose `DATABASE_URL` uses host **`postgres`** (service DNS name):

```text
DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/ticket_db
```

Host tools talking to the published DB use **`localhost`**:

```text
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5433/ticket_db
```

Backend startup (container entrypoint):
1. `uv sync --frozen --no-dev`
2. Wait for Postgres
3. `uv run alembic upgrade head` (when `RUN_MIGRATIONS=true`)
4. `uv run -m app.db.seed` (when `RUN_SEED=true`)
5. `uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload`

Useful commands:

```bash
docker compose up --build          # start stack
docker compose up postgres -d      # DB only
docker compose logs -f backend
docker compose down                # stop
docker compose down -v             # stop + delete postgres volume
```

## Host UV against Compose Postgres

```bash
docker compose up postgres -d
cd src/backend
cp .env.example .env   # ensure host=localhost in DATABASE_URL
uv sync
uv run alembic upgrade head
uv run -m app.db.seed
uv run uvicorn main:app --reload
```

## Install Backend Dependencies (UV, host)
```bash
cd src/backend
cp .env.example .env
uv sync
```

Refresh assessment-layout `requirements.txt`:

```bash
cd src/backend
uv export --no-hashes --format requirements-txt -o requirements.txt
```

## Run Migrations (host UV)
```bash
cd src/backend
uv run alembic upgrade head
```

Initial revision:
- Executable: `src/backend/alembic/versions/001_initial_schema.py`
- Assessment mirror: `database/schema-or-migrations/001_initial_schema.py`

## Seed Data
### Option A — Compose boot
Enabled by default via `RUN_SEED=true` in root `.env`.

### Option B — UV module
```bash
cd src/backend
uv run -m app.db.seed
```

### Option C — SQL dump
```bash
psql "postgresql://postgres:postgres@localhost:5433/ticket_db" \
  -f database/seed-data/seed.sql
```

### Seeded Users
| Name | Email | Role | UUID |
|------|-------|------|------|
| Alice Admin | alice.admin@example.com | ADMIN | `11111111-1111-1111-1111-111111111111` |
| Bob Support | bob.support@example.com | AGENT | `22222222-2222-2222-2222-222222222222` |
| Charlie User | charlie.user@example.com | USER | `33333333-3333-3333-3333-333333333333` |
| Dana Agent | dana.agent@example.com | AGENT | `44444444-4444-4444-4444-444444444444` |

Also seeds **3 tickets** and **3 comments**.

## Verify
```bash
# API health (Compose)
curl -s http://localhost:8000/health

# Host tests
cd src/backend
uv run pytest -q tests/test_models.py

psql "postgresql://postgres:postgres@localhost:5433/ticket_db" \
  -c "SELECT name, email, role FROM users ORDER BY name;"
```

Checklist:
- [ ] `docker compose up --build` brings up postgres, backend, frontend
- [ ] `GET /health` returns ok
- [ ] Seeded users visible via `GET /api/v1/users`
- [ ] Seed is re-runnable without duplicate-key failures

## Reset (Development Only — Destructive)
```bash
docker compose down -v
docker compose up --build
```

Or host UV:

```bash
cd src/backend
uv run alembic downgrade base
uv run alembic upgrade head
uv run -m app.db.seed
```

## Ownership
| Path | Contents |
|------|----------|
| `docker-compose.yml` / `.env.example` | Local full-stack runtime |
| `src/backend/Dockerfile` / `docker-entrypoint.sh` | Backend image + migrate/seed/boot |
| `src/frontend/Dockerfile` / `docker-entrypoint.sh` | Frontend image + Vite |
| `src/backend/pyproject.toml` / `uv.lock` | UV dependency source of truth |
| `src/backend/app/db/seed.py` | Idempotent async seeder |
| `database/seed-data/` | SQL dump + CLI wrapper |
