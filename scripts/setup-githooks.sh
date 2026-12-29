#!/usr/bin/env bash
# One-time setup: point git at the versioned hooks in .githooks/.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
git config core.hooksPath .githooks
chmod +x .githooks/* scripts/*.sh
echo "Git hooks installed (core.hooksPath=.githooks)."
