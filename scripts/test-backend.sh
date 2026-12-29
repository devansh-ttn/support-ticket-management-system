#!/usr/bin/env bash
# Run backend tests against a throwaway Postgres 18 container.
# Uses TEST_DATABASE_URL as-is when set (e.g. CI service container); otherwise starts
# a container on localhost:5433 and removes it afterwards. Extra args go to pytest.
# Default pytest args: coverage report with the 70% gate.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONTAINER="tickets-test-db"
PORT="${TEST_DB_PORT:-5433}"

if [ -z "${TEST_DATABASE_URL:-}" ]; then
  command -v docker >/dev/null || { echo "docker is required (or set TEST_DATABASE_URL)" >&2; exit 1; }
  docker rm -f "$CONTAINER" >/dev/null 2>&1 || true
  docker run -d --name "$CONTAINER" \
    -e POSTGRES_USER=tickets -e POSTGRES_PASSWORD=tickets -e POSTGRES_DB=tickets_test \
    -p "127.0.0.1:${PORT}:5432" postgres:18-alpine >/dev/null
  trap 'docker rm -f "$CONTAINER" >/dev/null 2>&1 || true' EXIT
  echo "==> Waiting for Postgres on localhost:${PORT}"
  for _ in $(seq 1 30); do
    docker exec "$CONTAINER" pg_isready -U tickets -d tickets_test >/dev/null 2>&1 && break
    sleep 1
  done
  docker exec "$CONTAINER" pg_isready -U tickets -d tickets_test >/dev/null
  export TEST_DATABASE_URL="postgresql+asyncpg://tickets:tickets@localhost:${PORT}/tickets_test"
fi

cd "$ROOT/apps/api"
if [ "$#" -eq 0 ]; then
  set -- --cov=app --cov-report=term-missing --cov-fail-under=70
fi
uv run pytest "$@"
