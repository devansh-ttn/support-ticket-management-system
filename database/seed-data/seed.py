#!/usr/bin/env python3
"""CLI wrapper that runs the backend async seeder from the assessment tree.

Prefer UV from repository workflows:

  uv run --directory src/backend -m app.db.seed

  # or from src/backend:
  uv run -m app.db.seed

This file remains for assessment-path discoverability under database/seed-data/.
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2] / "src" / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.db.seed import main  # noqa: E402

if __name__ == "__main__":
    main()
