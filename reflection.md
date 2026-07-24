# Reflection

## AI productivity gains
Cursor Agent compressed the assessment lifecycle: scaffolding artifacts, generating modular FastAPI layers, Alembic/seed scripts, React screens, and keeping `ai-prompts/` / AC docs in sync. The largest gains were (1) consistent file layout against `.cursorrules`, (2) mechanical state-machine test matrix coverage, and (3) Compose/UV documentation that would otherwise be easy to drift. Human time stayed on architecture choices (snake_case vs draft camelCase, deferred auth, list vs detail schemas) and verification.

## Mistakes AI made (and corrections)
| Mistake | Impact | Correction |
|---------|--------|------------|
| Early `api-contract.md` camelCase / `X-User-Id` / `POST …/status` vs prompt snake_case / `PATCH` | Doc/code drift risk | Phase 3 note + implement live contract; frontend aligned to backend |
| Health-check shell left as “UI still evolving” in README after UI shipped | Misleading status | Final README rewrite |
| Search without LIKE escaping | Incorrect filters | Escape + nonempty strip |
| Transition errors via `HTTPException` + string prefix | Fragile error `code` | `AppError` with structured `errors` |
| List endpoint loading all comments | Payload bloat / async risk | `TicketSummary` + separate load options |
| Blob CSV error handling | Opaque UI errors | Parse blob JSON for `detail` |

## Context engineering strategies that worked
1. **Rules-first:** `.cursorrules` + `.cursor/rules/*.mdc` constrained structure, UV-only backend, state-machine gates, artifact sync.
2. **Phase prompt logs:** Every significant prompt recorded in `ai-prompts/<phase>.md` with accepted/rejected rationale — audit trail for reviewers.
3. **Single source of truth for transitions:** Backend `ALLOWED_TRANSITIONS` + mirrored frontend constants + pytest matrix.
4. **Verify before claim:** Re-run `uv run pytest` and `npm run build` after audit fixes; update `test-results.md` with evidence.
5. **Prefer smallest change:** Audit fixes targeted Important findings without rewriting auth or OpenAPI from scratch.

## Workflow reusability
Reusable for future assessments:
- Compose + UV + Vite template with `.env.example`
- Artifact sync rule (code ↔ markdown ↔ prompt logs)
- SQLite-compat pytest fixture pattern for Postgres models
- Error envelope + domain `AppError` pattern
- Frontend acting-user simulation for seed-only identity

## What I would do differently next time
- Generate OpenAPI early and treat it as contract source; regenerate markdown from it.
- Add contract tests (schemathesis or openapi-diff) against `api-contract.md`.
- Persist list filters in the URL from day one.
- Introduce a thin shared transition constants package consumed by tests and UI.

## Open questions for reviewers
- Prefer JWT acting-user header in a follow-up, or keep seed UUID fields for demo simplicity?
- Should list pagination UI be required at assessment grade, or is “Showing N of total” sufficient?
