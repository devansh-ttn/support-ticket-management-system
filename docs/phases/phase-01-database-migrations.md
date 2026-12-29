# Phase 1 – Database & Migrations

| | |
|---|---|
| **Status** | Not started |
| **Depends on** | Phase 0 |
| **Branch** | `phase-1-database` |
| **Requirements covered** | §5.2 seeded accounts, §5.9 readiness, §6 reliability |

## Goal
Reliable persistence: async SQLAlchemy, Alembic migrations, a `users` table with seeded role accounts, and a test database strategy the rest of the project reuses.

## Scope
**In scope:** engine and session lifecycle, base model, Alembic, `users` (and `sessions` skeleton if convenient), seed command, readiness endpoint, test fixtures.
**Out of scope:** auth endpoints, ticket tables.

## Tasks
### Backend
- [ ] Async engine and `async_sessionmaker`, session provided per request via dependency, with commit/rollback policy in one place
- [ ] `Base` with UUID PK, `created_at`, `updated_at`, naming convention for constraints
- [ ] `Role` enum and `User` model (email unique on `lower(email)`, password_hash, full_name, role, is_active)
- [ ] Alembic async `env.py`, autogenerate config, initial migration
- [ ] `BaseRepository` (get, add, delete, list helpers) and `UserRepository`
- [ ] Idempotent seed (`python -m app.cli seed`) creating admin, agent, user from `SEED_USERS` and `SEED_USER_PASSWORD`. It runs automatically in compose after migration
- [ ] `GET /health/ready` (executes `SELECT 1`, returns 503 on failure)
- [ ] Backend runs `alembic upgrade head` automatically on startup (FR-34), then seed. Compose waits for the DB healthcheck
### Tests
- [ ] Session-scoped Postgres fixture (Alembic upgrade), per-test rollback fixture
- [ ] Migration test: up → down → up, and `alembic check` shows no drift
- [ ] Seed idempotency test
- [ ] Readiness test (up and simulated down)
### Docs
- [ ] README: migration workflow (`make migrate`, `make revision m="…"`)

## API / Schema Changes
Tables: `users`. Endpoint: `/health/ready`. Env: `DATABASE_URL`, `SEED_USERS`, `SEED_USER_PASSWORD`.

## Risks & Notes
- Pick the test isolation strategy here and document it in `test-strategy.md`.
- Seed passwords must never default to something usable in production. Fail startup in prod if defaults are detected (finalised in Phase 10).

## Definition of Done
- [ ] Fresh DB → `docker compose up` → three seeded accounts exist
- [ ] Re-running seed changes nothing
- [ ] Migrations reversible. No model/migration drift
- [ ] DB test fixtures documented and used by at least 3 tests
- [ ] Lint, types and tests green. CI green. PR merged
