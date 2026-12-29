# Test Strategy

## 1. Goals
- Catch regressions in business rules (RBAC, state machine) at the cheapest layer.
- Prove the API contract (envelope, status codes, request id).
- Keep the suite fast enough to run on pre-push (< 60 s backend, < 30 s frontend unit).
- Backend coverage **≥ 70%** is a hard CI gate. It is a floor, not the goal.

## 2. Test Pyramid

| Layer | Backend | Frontend | Share |
|---|---|---|---|
| Unit | pytest on pure logic: state machine, permissions, CSV writer, JWT/password utils, schemas | Vitest on hooks, utils, zod schemas | ~50% |
| Integration | pytest + Litestar `AsyncTestClient` + real Postgres: routers → services → repositories | Vitest + Testing Library + MSW: pages and features | ~40% |
| End-to-end (smoke) | Compose stack plus a short scripted API flow in CI | Optional Playwright smoke: login → create ticket → move on Kanban | ~10% |

Mocking policy: **don't mock the database** in backend tests. Mock only the clock and external boundaries. Frontend mocks the network at the HTTP layer (MSW), not the modules.

## 3. Backend

**Tooling:** pytest, pytest-asyncio, pytest-cov, httpx via Litestar test client, `factory-boy` or small hand-written factories, `freezegun` or an injected clock.

**Database strategy (decided in Phase 1):** a real Postgres 18 (`scripts/test-backend.sh` starts a throwaway container on `localhost:5433`; CI uses its service container; override with `TEST_DATABASE_URL`). Tests never touch the dev database.
- `database_url` (session): creates the test DB if missing and runs Alembic `upgrade head` once.
- `db_connection` / `db_session` (per test): one connection with an outer transaction that is rolled back at teardown; sessions bind to it with `join_transaction_mode="create_savepoint"`, so code under test that commits only releases a savepoint.
- `client` (per test): the ASGI app built with `create_app(session_factory=...)` on that same connection, driven by `httpx.ASGITransport` on the test's event loop. Litestar's `AsyncTestClient` runs the app on its own portal thread/loop and an asyncpg connection cannot cross loops, so it is used only where no shared connection is needed (e.g. readiness with an unreachable DB).
- `scratch_database` (per test): an empty throwaway database for tests that really migrate, downgrade or commit (`test_migrations.py`, CLI seed tests), dropped afterwards.
- `test_migrations.py` checks upgrade → downgrade → upgrade and `alembic check` (no model/migration drift).

**Layout**
```
apps/api/tests/
  unit/         (domain, utils, schemas)
  integration/  (auth, tickets, comments, listing, csv, dashboard, errors, health)
  conftest.py   (app, db, client, actor/token factories)
```

**Must-have suites**
- **State machine:** parametrised full matrix (every from×to pair × role) against a hand-written expected table. Same-status no-op. Terminal immutability on edit and assign. Users get 403 on status change and assignment.
- **RBAC matrix:** parametrised `(role, action, ownership) → allowed/denied`. Services are called directly **and** via HTTP.
- **Auth:** register duplicates (case-insensitive), weak password, login failure doesn't reveal which field was wrong, refresh rotation, reuse detection revokes the family, logout, expired/tampered/wrong-type tokens, deactivated user.
- **Tickets and users:** CRUD happy and unhappy paths, assignee validation (missing → 404, `user` role → 403, unassign), creator not spoofable, 404 for invisible tickets, `/users` endpoints per role, 501 stubs.
- **Listing:** pagination bounds (`pageSize` capped at 100, invalid → 422), empty results, `search`, multi-value filters, scope isolation, SQL-wildcard escaping in `search` (`%`, `_`).
- **Comments:** visibility (404), allowed on terminal tickets, ordering, append-only, cascade delete.
- **CSV:** created-by-me scope for every role, headers-only when empty, quoting, BOM, injection prefixing, streaming test, route not shadowed by `/{id}`.
- **Stats:** `/tickets/stats` counts per role against a seeded fixture.
- **Error contract:** a test walks all registered routes and asserts the envelope on forced failures. Checks `X-Request-ID` on success, error, 404 and 500. Asserts no stack-trace leak.
- **Logging:** `structlog.testing.capture_logs` asserts request-id binding, request log fields, traceback on 5xx, and redaction of secrets. No `print` or direct stdlib `logging` in `app/` (Ruff `T20` and an AST check).
- **Architecture test:** import-linter or an AST test enforcing layer direction.
- **Migrations:** up, down, up. Model metadata matches migrations (`alembic check`).

**Commands**
```
uv run pytest -q
uv run pytest --cov=app --cov-report=term-missing --cov-fail-under=70
```

## 4. Frontend

**Tooling:** Vitest, @testing-library/react + user-event, MSW, jest-dom, `vitest-axe` for basic a11y checks.

**Must-have suites**
- Auth: login and register forms (validation and server errors), session restore on load, single-flight refresh on concurrent 401s, logout.
- Routing: protected route redirect and return-to, role guard (Kanban hidden from `user`).
- Tickets: create/edit forms (zod parity with server rules), list search debounce, filter-to-URL sync, pagination, empty/loading/error states.
- Comments: add and render.
- Kanban: move calls the API, optimistic update, **rollback + toast on 400/403**, terminal column behaviour, keyboard move.
- Theme: toggle, persistence, system preference.
- API client: envelope unwrapping, `ApiError` typing, network failure.
- Coverage is reported, with no hard gate initially (suggest 60% lines once stable).

**Commands:** `pnpm test`, `pnpm test:coverage`, `pnpm typecheck`, `pnpm lint`.

## 5. Static Checks (part of "tests")
- Ruff lint + format check, type checker (mypy strict on `app/`), ESLint 9, `tsc --noEmit`.
- Security: `pip-audit`, `pnpm audit --prod`, secret scanning in pre-commit (`detect-secrets` or `gitleaks`).

## 6. Test Data
- Deterministic factories (users per role, tickets in each status).
- Seed accounts are used only in smoke tests. Unit and integration tests create their own data.
- No test relies on execution order or wall-clock time.

## 7. Gates

| Gate | Runs | Blocks |
|---|---|---|
| pre-commit | Ruff, ESLint (staged files), formatting, secret scan | commit |
| pre-push | backend unit and integration, backend type check, `tsc`, Vitest | push |
| CI (PR) | everything above + coverage gate + builds + image build + audits | merge |
| CI (main) | same + compose smoke test | release |

## 8. Definition of "Tested" for a Phase
1. New logic has unit tests. New endpoints have integration tests covering success, validation, auth (401), RBAC (403/404) and error cases.
2. New UI behaviour has component tests for the happy path and one failure path.
3. Coverage for new backend code ≥ 80%. Overall stays ≥ 70%.
4. Phase acceptance-criteria boxes are ticked with a test reference.

## 9. Flakiness Policy
A flaky test is quarantined within one day and fixed within the sprint. No blanket retries in CI, except one retry for the Playwright smoke test if adopted.

## 10. Manual Checks (per release)
Responsive widths 360/768/1280 in both themes, keyboard-only pass through ticket creation and Kanban, screen-reader spot check on forms, cold-start `docker compose up` from a clean clone.
