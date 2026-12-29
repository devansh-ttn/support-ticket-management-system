---
name: eslint-check
description: Run and fix ESLint and TypeScript issues in the React frontend (apps/web). Use after frontend edits or when ESLint fails in hooks or CI.
---

# ESLint check

From `apps/web`:
```
pnpm lint            # ESLint 9 (flat config)
pnpm lint --fix      # auto-fix
pnpm typecheck       # tsc --noEmit
```
- Fix root causes. Avoid `eslint-disable` and `any`. If unavoidable, add a one-line reason.
- Don't loosen `eslint.config.*` to silence rules.
- Re-run until clean, then `./scripts/lint.sh` for the full check.
