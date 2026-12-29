# Linting standards

- Backend: Ruff (lint + format check) and mypy strict on `app/`. Frontend: ESLint 9 (flat config), `tsc --noEmit`.
- Run the relevant checks before declaring work done. No phase merges with failing lint, types or tests.
- Gates: pre-commit (Ruff, ESLint on staged files, formatting, secret scan) blocks commits. pre-push (backend tests and type check, `tsc`, Vitest) blocks pushes. CI repeats everything and adds coverage, builds, Docker build and audits.
- Fix root causes. Don't add `# noqa`, `# type: ignore`, `eslint-disable` or `any` without a one-line reason, and never widen config to silence a rule.
- Don't bypass hooks (`--no-verify`).
- Match existing formatting. Don't reformat unrelated files.
