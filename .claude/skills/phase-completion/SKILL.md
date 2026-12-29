---
name: phase-completion
description: Verify the current phase is done and only then commit/push. Use when finishing a phase or before any commit or push of phase work.
---

# Phase completion

Work through these in order. Stop at the first failure, fix it, and restart from that step. Report each step's real result.

1. **Scope:** `git diff origin/main...HEAD` touches the current phase only (check `docs/phases/phase-NN-*.md`). Move or drop anything from other phases.
2. **Lint:** `./scripts/lint.sh` passes (Ruff + ESLint). Also type checks (`mypy`, `pnpm typecheck`).
3. **Backend tests:** `cd apps/api && uv run pytest --cov=app --cov-report=term-missing --cov-fail-under=70`.
4. **Frontend tests:** `cd apps/web && pnpm test`.
5. **App boots:** `docker compose up --build` starts db, api, web. `/health` and `/health/ready` return 200, and the web shell loads. Migrations upgrade cleanly.
6. **Docs updated:** phase doc Definition of Done and `acceptance-criteria.md` boxes ticked with a test reference; `README`, `docs/api.md`, `docs/architecture.md`, `.env.example` updated if affected.
7. **Only then** commit (see `git-commit-messages`) and push, and open the PR (see `pr-description`) if the user asks. Sync with `origin/main` first.

If a step can't run (tool missing, app not scaffolded yet), say so explicitly. Don't claim it passed.
