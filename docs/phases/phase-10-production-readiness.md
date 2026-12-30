# Phase 10 – Production Readiness

| | |
|---|---|
| **Status** | Partially implemented. Ran locally: backend and frontend gates, prod image builds, prod compose smoke boot (nginx proxy, headers, login, rate limit, read-only non-root API, graceful stop, startup validation refusal), pip-audit, pnpm audit, gitleaks. Not done: Lighthouse/axe on built pages, 100k-ticket perf smoke, hooks from a clean clone, walk-through of every acceptance box, fresh-clone run, branch protection, `v1.0.0` tag and changelog (needs merges), CI run (workflow not yet executed on GitHub) |
| **Depends on** | Phases 0–9 |
| **Branch** | `phase-10-production-readiness` |
| **Requirements covered** | §6, §7, all documentation criteria |

## Goal
The system can be built, deployed, operated and handed over with confidence. Every acceptance criterion is verified.

## Scope
**In scope:** hardening, prod images and compose, CI completion, quality gates, documentation, release.
**Out of scope:** cloud-specific infrastructure (Terraform, Kubernetes), monitoring stack setup (only hooks and guidance).

## Tasks
### Security & Config
- [x] Startup validation: refuse to boot in prod with a default or short `SECRET_KEY`, default seed passwords, `COOKIE_SECURE=false`, or wildcard CORS _(`tests/unit/test_settings_safety.py`; also verified in the prod image)_
- [x] Security headers (CSP, `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`/frame-ancestors, HSTS at the proxy)
- [x] CORS allow-list from env. Rate limits reviewed _(login and register throttled; `test_security_hardening.py`)_
- [x] `pip-audit` and `pnpm audit --prod` in CI. Dependabot or Renovate config
- [x] Disable OpenAPI UI and debug in production
### Docker & Deploy
- [x] Multi-stage prod Dockerfiles. Non-root user, minimal base, no dev deps, `.dockerignore`
- [x] Web built to static assets served by nginx (or Caddy), proxying `/api` to the API for same-origin cookies
- [x] `docker-compose.prod.yml` with healthchecks, restart policies, resource limits, a migration job or entrypoint step, persistent DB volume
- [x] Graceful shutdown. Connection pool sizing via env
### Quality Gates
- [x] `--cov-fail-under=70` enforced in CI. Review the coverage report for untested critical paths (services should be well above 70%)
- [ ] CI workflow complete: lint (Ruff, ESLint), type checks, backend tests with a Postgres service, frontend tests, builds, Docker build, audits, dependency caching, required status checks on `main`
- [ ] Hooks verified from a clean clone (`make hooks`). Pre-push runs tests and types
- [ ] Lighthouse or axe pass on key pages
- [ ] Perf smoke: seed 100k tickets, check list and export latency and memory
### Documentation
- [x] README (overview, quickstart, env table, commands, seeded dev credentials, troubleshooting)
- [x] `docs/architecture.md`, `docs/api.md`, `CONTRIBUTING.md`, runbook (deploy, migrate, rollback, backup and restore, rotate secrets)
- [ ] OpenAPI examples reviewed
- [ ] All phase docs updated with final status
### Release
- [ ] Walk through every box in `acceptance-criteria.md` and tick it with evidence
- [ ] Fresh-clone test: clone → `cp .env.example .env` → `docker compose up` → login works
- [ ] Tag `v1.0.0`, changelog

## API / Schema Changes
None functional. Possible final index tuning migration.

## Implementation notes and deviations
- `ENVIRONMENT=production` triggers the checks. Wildcard CORS is rejected in every environment (credentials are enabled). Validation errors hide input values (`hide_input_in_errors`): pydantic otherwise echoes raw secrets in the startup traceback.
- Security headers wrap the whole app (like the request context) because Litestar middleware does not run for unmatched routes. HSTS is left to the TLS proxy.
- The web CSP allows the inline theme script by sha256 (`apps/web/nginx.conf`); `apps/web/src/csp-hash.test.ts` fails if `index.html` changes without updating it. Verified in the nginx image; not exercised in a browser.
- `docker-compose.prod.yml` runs migrations through the API entrypoint (no separate job). `--forwarded-allow-ips=*` is safe only because the API port is not published.
- Pre-push now also runs mypy and `tsc`. Tests stay in `make test` and CI because they need Docker Postgres. Deviation from "pre-push runs tests".
- Secret scan uses gitleaks (CI action; run locally via Docker). One false positive (dummy password in the redaction test) is listed in `.gitleaksignore` by fingerprint.
- `docs/runbook.md` and `CONTRIBUTING.md` added. Walk-through of OpenAPI examples not done.

## Risks & Notes
- A CSP that is too strict breaks shadcn/Tailwind inline styles. Test it in the prod build, not only in dev.
- Never ship seeded dev passwords to production. The startup check from this phase is the safety net.

## Definition of Done
- [ ] CI green on `main` with all gates required
- [ ] Coverage ≥ 70% (enforced)
- [ ] 100% of `acceptance-criteria.md` ticked
- [ ] Fresh-clone prod-like run succeeds using only the README
- [ ] Security checklist reviewed. No high/critical audit findings unresolved
- [ ] Release tagged and documented
