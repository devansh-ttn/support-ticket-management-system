# Phase 10 — Production readiness

## P1 — Implement Phase 10
**Prompt (summary):** > Implement Phase 10 from `docs/phases/phase-10-production-readiness.md` on a branch stacked on the Phase 9 branch: startup validation, security headers, CORS allow-list, auth rate limiting, prod Dockerfiles and compose, CI additions, audits and secret scanning, docs, Makefile and `.env.example`. Read what exists first and only add what is missing. Verify with a throwaway compose project, run the audits for real, and do not touch the local `.env` or volumes.

**AI response:**
- Found that non-root runtime image, rate limiting and `--cov-fail-under` already existed. Added: `ENVIRONMENT`, `CORS_ALLOWED_ORIGINS`, pool settings and a production safety validator in `Settings`; a security-headers wrapper; CORS config; OpenAPI disabled in production; nginx web image with CSP; `docker-compose.prod.yml`; `.dockerignore`; healthchecks and graceful shutdown flags; CI audit, gitleaks, prod image build and compose validation; Dependabot; Makefile targets; architecture, runbook and contributing docs; tests for each.
- Smoke-booted the prod stack in a separate compose project (health, SPA, `/api` proxy, headers, login, 429, read-only non-root API, graceful stop, refusal to boot with a default seed password), then tore it down.

**Accepted:** Wrapping the whole app for headers, nginx proxying `/api` for same-origin cookies, a test that ties the CSP script hash to `index.html`, validating production config in `Settings`.
**Changed:** Pre-push now runs mypy and `tsc` as well as lint.
**Rejected:** Running the DB-backed test suite in pre-push (needs Docker Postgres; stays in `make test` and CI).
**Why:** Smallest diff that meets the phase without making pushes impractically slow.

## P2 — Corrections found while implementing
**Prompt (summary):** (Same session, no new prompt.) What failed or was wrong on the first attempt.

**AI response:**
- Security headers were first a Litestar middleware, and the 404 test failed: middleware does not run for unmatched routes. Moved to the outer `__call__` wrapper, the same lesson as Phase 9's request id.
- A test showed that pydantic's validation error echoes raw input, so a rejected `SEED_USER_PASSWORD` would be printed in the startup traceback. Fixed with `hide_input_in_errors=True` and a test.
- The first nginx config duplicated API security headers on `/api/`. Removed the nginx copies.
- Compose `env_file: .env` could not be pointed at the scratch env for the smoke test, so it became `${ENV_FILE:-.env}`.
- gitleaks reported one finding: a dummy password in `test_logging.py`. It is a false positive, listed by fingerprint in `.gitleaksignore`, not hidden.
- pip-audit and `pnpm audit --prod` found no vulnerabilities.
- Not done: Lighthouse/axe on built pages, 100k-ticket perf smoke, clean-clone hook check, full acceptance walk-through, fresh-clone run, `v1.0.0` tag, a real CI run, browser check of the CSP.

**Accepted:** Fixing causes, listing the false positive instead of disabling the rule.
**Changed:** Header design, compose env file handling, nginx headers.
**Rejected:** Claiming the unrun release items as done.
