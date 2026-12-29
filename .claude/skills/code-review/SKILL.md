---
name: code-review
description: Review a diff or PR in this repo for correctness, RBAC, layering, API contract, security and test gaps. Use when asked to review changes before commit or merge.
---

# Code review

Get the diff (`git diff origin/main...HEAD`) and read changed files in full context. Check in this order and report findings by severity (blocker / should-fix / nit) with `file:line`:

1. **Scope:** only the current phase; no unrelated changes.
2. **Correctness:** matches the FR/NFR and acceptance criteria; state machine and terminal-immutability respected; edge cases from `requirements.md` section 10.
3. **Authorization:** RBAC enforced in services, visibility scope applied (404 for invisible tickets), creator taken from the token.
4. **Layering:** no logic or queries in routers, no Litestar imports in services, no auth in repositories.
5. **API contract:** envelope, error codes/statuses, camelCase aliases, pagination cap, route order (`/stats`, `/export` before `/{id}`), `X-Request-ID`.
6. **Security:** no secrets, no leaks in errors, wildcard escaping, CSV injection, token handling.
7. **Migrations:** reversible, never edits an applied one, no model drift.
8. **Frontend:** TanStack Query for server state, no raw fetch, in-memory token, a11y, error mapping.
9. **Tests:** new behaviour covered, including failure paths. Nothing skipped or loosened.

Only report issues you verified. If none, say so plainly.
