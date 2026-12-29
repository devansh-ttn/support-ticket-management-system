---
name: ruff-lint
description: Run and fix Ruff lint and format issues in the Python backend (apps/api). Use after backend edits or when Ruff fails in hooks or CI.
---

# Ruff lint

From `apps/api`:
```
uv run ruff check .          # lint
uv run ruff format --check . # format check
uv run ruff check --fix . && uv run ruff format .   # auto-fix
```
- Prefer fixing the code over suppressing. Add `# noqa: <rule>` only with a one-line reason, and don't change Ruff config to silence rules.
- Also run `uv run mypy app` (strict) when types changed.
- Re-run until clean, then `./scripts/lint.sh` for the full check.
