#!/usr/bin/env bash
# Run Ruff (backend) and ESLint (frontend). Exits non-zero on any failure.
# Apps that don't exist yet (early phases) are skipped with a notice.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
status=0

echo "==> Ruff (apps/api)"
if [ -d "$ROOT/apps/api" ]; then
  (cd "$ROOT/apps/api" && uv run ruff check . && uv run ruff format --check .) || status=1
else
  echo "skipped: apps/api not found"
fi

echo "==> ESLint (apps/web)"
if [ -d "$ROOT/apps/web" ]; then
  (cd "$ROOT/apps/web" && pnpm lint) || status=1
else
  echo "skipped: apps/web not found"
fi

if [ "$status" -ne 0 ]; then
  echo "Lint failed." >&2
else
  echo "Lint passed."
fi
exit "$status"
