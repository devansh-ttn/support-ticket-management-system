# Support Ticket Backend

FastAPI + Async SQLAlchemy persistence and API service.

## Preferred: Docker Compose

From the repository root:

```bash
cp .env.example .env
docker compose up --build backend postgres
# or full stack:
docker compose up --build
```

API: http://localhost:8000  
OpenAPI: http://localhost:8000/docs

The backend image uses **UV**. On start it syncs deps, waits for Postgres, migrates, seeds, then runs uvicorn with reload.

## Host UV workflow

Local development on the host still uses **[UV](https://docs.astral.sh/uv/)** exclusively (no pip).

```bash
docker compose up postgres -d   # optional DB
cd src/backend
cp .env.example .env            # DATABASE_URL host = localhost
uv sync
uv run alembic upgrade head
uv run -m app.db.seed
uv run uvicorn main:app --reload
uv run pytest -q
```

| Task | Command |
|------|---------|
| Install / refresh deps | `uv sync` |
| Run tests | `uv run pytest -q` |
| Migrate DB | `uv run alembic upgrade head` |
| Seed DB | `uv run -m app.db.seed` |
| Run API | `uv run uvicorn main:app --reload` |
| Export requirements snapshot | `uv export --no-hashes --format requirements-txt -o requirements.txt` |

## Layout
- `app/` — application package
- `alembic/` — async migrations
- `tests/` — pytest suite
- `Dockerfile` / `docker-entrypoint.sh` — Compose runtime
- `pyproject.toml` / `uv.lock` — dependency source of truth
