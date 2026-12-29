#!/bin/sh
# Apply migrations (FR-34), seed dev accounts, then run the container command.
set -eu

alembic upgrade head
if [ "${SEED_ON_START:-true}" = "true" ]; then
  python -m app.cli seed
fi

exec "$@"
