# Prompt log: phase-00-scaffold-health

_Backfilled from the session, since the logging hook was added afterwards. Only prompts that drove work are kept; questions and meta prompts are omitted._

## 2026-12-29 (`phase-0-scaffold`) — backfilled

> Read @docs/phases/phase-00-scaffold-health.md  and the rules. Implement ONLY Phase 0 on branch phase-0-scaffold:
> - Monorepo: apps/web (Vite React TS Tailwind shadcn), apps/api (Litestar)
> - GET /api/v1/health returns 200
> - docker/ Dockerfiles (multi-stage), docker-compose.yml with postgres, backend, frontend
> - .env.example, .gitignore, .editorconfig, pyproject.toml (uv, ruff, pytest, coverage fail_under=70)
> - A health test (backend) and a smoke test (frontend)
> - GitHub Actions CI: lint, backend tests with Postgres service, frontend test+build, docker compose build
> - README quick start
> Explore first, keep the diff minimal, then run the phase-completion checklist and report results.

## 2026-12-29 (`phase-0-scaffold`) — backfilled

> CI green and the PR review.
> Running the hook-install step from the phase doc.

_(reply to the open items: CI green and PR review, hook installation)_

## 2026-12-29 (`phase-0-scaffold`) — backfilled

> Separate branch and PR (what I'd do): commit them as docs: add requirements, plan and phase docs, either on its own branch or straight to main if you prefer. It stays out of the Phase 0 review.

_(reply to: "Do you want option 1 or 2?" for the untracked planning docs)_
