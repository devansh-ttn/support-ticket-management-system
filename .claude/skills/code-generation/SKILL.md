---
name: code-generation
description: Generate new backend (Litestar) or frontend (React) code that matches this project's layering, envelope and conventions. Use when adding endpoints, services, repositories, schemas, migrations, hooks, components or tests.
---

# Code generation

1. Read the phase doc in `docs/phases/`, the FR/NFR ids and acceptance-criteria lines. Stay in the current phase.
2. Find the closest existing feature and copy its structure and naming. Reuse existing helpers.
3. Backend order: model + Alembic migration (new revision, reversible) -> repository -> service (RBAC, rules, domain exceptions) -> schemas (camelCase aliases, trimmed, extra fields forbidden) -> router (envelope, no logic) -> tests.
4. Frontend order: zod schema + typed API client call -> TanStack Query hook in the feature folder -> component (no raw fetch) -> MSW-backed test. Handle loading, empty and error states.
5. Write tests with the code: 401, 403/404, 422 and happy path for endpoints; happy plus one failure path for UI.
6. Run the `ruff-lint` / `eslint-check` skills and the tests. Keep the diff minimal and end files with one newline.

Follow `.claude/rules/backend-standards.md` and `frontend-standards.md`.
