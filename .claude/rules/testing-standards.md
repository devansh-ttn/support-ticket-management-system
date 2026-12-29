# Testing standards

- Every change ships tests. New logic: unit tests. New endpoint: integration tests for success, validation (422), 401, RBAC (403/404) and error cases. New UI behaviour: happy path plus one failure path.
- Backend: pytest + pytest-asyncio + Litestar `AsyncTestClient` against **real Postgres**. Never mock the database; mock only the clock and external boundaries. Schema comes from Alembic `upgrade head`; each test runs in a rolled-back transaction. `test_migrations.py` covers up, down, up.
- Backend layout: `apps/api/tests/{unit,integration}` plus `conftest.py`.
- Required suites: full state-machine from x to x role matrix (parametrised against a hand-written table), RBAC matrix at service level and over HTTP, auth (rotation, reuse revokes family, logout, tampered tokens), listing/scope isolation/wildcard escaping, comments, CSV, stats, error-envelope contract over all routes, import-lint layering test.
- Frontend: Vitest + Testing Library + MSW (mock the network, not modules) + `vitest-axe`. Cover auth flow, protected routes, forms, list filters and debounce, Kanban move and rollback.
- Tests create their own data via factories, don't rely on seed accounts, execution order or wall-clock time.
- Coverage: backend >= 70% hard gate (`--cov-fail-under=70`), >= 80% on new code. Frontend reported only.
- Don't skip, delete or loosen a failing test to get green. Fix the cause. Flaky tests are quarantined within a day. No blanket CI retries.
- Commands: `uv run pytest -q`, `uv run pytest --cov=app --cov-report=term-missing --cov-fail-under=70`, `pnpm test`, `pnpm test:coverage`, `pnpm typecheck`, `pnpm lint`.
- A phase isn't done until its acceptance-criteria boxes are ticked with a test reference.
