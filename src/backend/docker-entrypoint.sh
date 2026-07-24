#!/bin/sh
set -eu

echo "[backend] syncing dependencies with UV..."
uv sync --frozen --no-dev

echo "[backend] waiting for database..."
uv run python - <<'PY'
import asyncio
import os
import sys

import asyncpg


async def wait_for_db(timeout_seconds: int = 60) -> None:
    url = os.environ.get(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@postgres:5432/ticket_db",
    )
    dsn = url.replace("postgresql+asyncpg://", "postgresql://", 1)
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_seconds
    last_error: Exception | None = None
    while loop.time() < deadline:
        try:
            conn = await asyncpg.connect(dsn)
            await conn.close()
            print("[backend] database is ready")
            return
        except Exception as exc:  # noqa: BLE001 — retry until timeout
            last_error = exc
            await asyncio.sleep(1)
    print(f"[backend] database not ready: {last_error}", file=sys.stderr)
    raise SystemExit(1)


asyncio.run(wait_for_db())
PY

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
  echo "[backend] running alembic migrations..."
  uv run alembic upgrade head
fi

if [ "${RUN_SEED:-true}" = "true" ]; then
  echo "[backend] seeding database..."
  uv run -m app.db.seed
fi

echo "[backend] starting uvicorn..."
exec uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
