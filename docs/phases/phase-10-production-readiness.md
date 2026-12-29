# Phase 10 – Production Readiness

| | |
|---|---|
| **Status** | Not started |
| **Depends on** | Phases 0–9 |
| **Branch** | `phase-10-production` |
| **Requirements covered** | §6, §7, all documentation criteria |

## Goal
The system can be built, deployed, operated and handed over with confidence. Every acceptance criterion is verified.

## Scope
**In scope:** hardening, prod images and compose, CI completion, quality gates, documentation, release.
**Out of scope:** cloud-specific infrastructure (Terraform, Kubernetes), monitoring stack setup (only hooks and guidance).

## Tasks
### Security & Config
- [ ] Startup validation: refuse to boot in prod with a default or short `SECRET_KEY`, default seed passwords, `COOKIE_SECURE=false`, or wildcard CORS
- [ ] Security headers (CSP, `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`/frame-ancestors, HSTS at the proxy)
- [ ] CORS allow-list from env. Rate limits reviewed
- [ ] `pip-audit` and `pnpm audit --prod` in CI. Dependabot or Renovate config
- [ ] Disable OpenAPI UI and debug in production
### Docker & Deploy
- [ ] Multi-stage prod Dockerfiles. Non-root user, minimal base, no dev deps, `.dockerignore`
- [ ] Web built to static assets served by nginx (or Caddy), proxying `/api` to the API for same-origin cookies
- [ ] `docker-compose.prod.yml` with healthchecks, restart policies, resource limits, a migration job or entrypoint step, persistent DB volume
- [ ] Graceful shutdown. Connection pool sizing via env
### Quality Gates
- [ ] `--cov-fail-under=70` enforced in CI. Review the coverage report for untested critical paths (services should be well above 70%)
- [ ] CI workflow complete: lint (Ruff, ESLint), type checks, backend tests with a Postgres service, frontend tests, builds, Docker build, audits, dependency caching, required status checks on `main`
- [ ] Hooks verified from a clean clone (`make hooks`). Pre-push runs tests and types
- [ ] Lighthouse or axe pass on key pages
- [ ] Perf smoke: seed 100k tickets, check list and export latency and memory
### Documentation
- [ ] README (overview, quickstart, env table, commands, seeded dev credentials, troubleshooting)
- [ ] `docs/architecture.md`, `docs/api.md`, `CONTRIBUTING.md`, runbook (deploy, migrate, rollback, backup and restore, rotate secrets)
- [ ] OpenAPI examples reviewed
- [ ] All phase docs updated with final status
### Release
- [ ] Walk through every box in `acceptance-criteria.md` and tick it with evidence
- [ ] Fresh-clone test: clone → `cp .env.example .env` → `docker compose up` → login works
- [ ] Tag `v1.0.0`, changelog

## API / Schema Changes
None functional. Possible final index tuning migration.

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
