# Tool Workflow

## Primary Tooling
| Tool | Role |
|------|------|
| Cursor IDE + Agent | Scaffolding, implementation, audit, artifact sync |
| Cursor Rules (`.cursorrules`, `.cursor/rules/*.mdc`) | Enforce structure, UV, FastAPI/React patterns, state machine, artifact sync |
| Git | Feature branches; PR preparation (`pr-description.md`) |
| UV | Backend deps & runner (`uv sync`, `uv run pytest|uvicorn|alembic`) |
| Docker Compose | Local Postgres + backend + frontend |
| npm / Vite | Frontend toolchain |
| Alembic + PostgreSQL | Schema migrations and persistence |
| Pytest (async) + httpx | API / state-machine integration tests |
| Browser DevTools | CORS, network, UI error banners |

## Cursor AI prompt strategies
1. **Phase-scoped prompts** — One lifecycle phase per major prompt (plan → design → implement → test → review → docs). Log each in `ai-prompts/<phase>.md`.
2. **Mode tags** — e.g. `@agent Mode: Frontend Lead` / `Lead Architect` to set review vs build posture.
3. **Cite requirements** — Explicit checklist items (`[x] CSV export`) reduce invented scope.
4. **Accepted/Rejected logging** — Record what was kept vs deferred with rationale (prevents silent drift).
5. **Verify-after-edit** — After code changes, run `uv run pytest` / `npm run build` before updating status docs.
6. **Parallel exploration** — Use explore subagents for backend vs frontend audits, then merge findings into prioritized fixes.

## Rules usage
| Rule file | Effect |
|-----------|--------|
| `00-project-core.mdc` | Directory layout, SRP, complexity, typing |
| `01-backend-fastapi.mdc` | Router/service/schema patterns |
| `02-frontend-react.mdc` | Presentational components + API services |
| `03-state-machine-testing.mdc` | Transition coverage expectations |
| `04-artifacts-and-workflow.mdc` | Sync markdown when code/tests change |
| `.cursorrules` | Stack (UV, Compose, React 19, Postgres) |

## Context management
- Keep **live API shape** (snake_case, `PATCH …/status`, `search`) in working memory; treat older camelCase contract examples as historical.
- Prefer reading routers/schemas over assuming docs when they conflict.
- Limit chat context by summarizing audits into `code-review-notes.md` / `review-fixes.md` rather than re-pasting huge diffs.
- Seed UUIDs and `ALLOWED_TRANSITIONS` are canonical constants — do not invent alternate users/statuses.

## Validation techniques
| Layer | Command / check |
|-------|-----------------|
| Unit/integration | `cd src/backend && uv run pytest -q` |
| Frontend compile | `cd src/frontend && npm run build` |
| Compose boot | `docker compose up --build` → `/health`, UI load |
| State machine | Assert every valid edge + sample illegal 422s |
| CSV | Assert ownership filter + headers |
| CORS | Vite origin listed in `CORS_ORIGINS` |
| Artifact sync | AC checkboxes, `test-results.md`, prompt logs updated same session |

## Phase pipeline
```text
Planning → Design → Implementation → Testing → Debugging → Code Review → Documentation → PR
```

| Phase | Artifacts | Prompt log |
|-------|-----------|------------|
| Planning | requirements, AC, plan | `ai-prompts/planning.md` |
| Design | design-notes, data-model, api-contract, ui-flow | `ai-prompts/design.md` |
| Implementation | `src/`, `database/` | `ai-prompts/implementation.md` |
| Testing | test-strategy, test-results | `ai-prompts/testing.md` |
| Debugging | debugging-notes | `ai-prompts/debugging.md` |
| Code Review | code-review-notes, review-fixes | `ai-prompts/code-review.md` |
| Documentation | README, PR, reflection, AI summary | `ai-prompts/documentation.md` |

## Cursor workflow notes location
Detailed recipes: `tool-specific/cursor-workflow/`.

## Working agreements
- Never commit secrets; `.env.example` only.
- Do not invent DB data — use seed scripts.
- Smallest change that satisfies the phase goal.
- Log accepted/rejected AI suggestions with rationale.
