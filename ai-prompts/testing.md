# AI Prompts — Testing

## Logging Convention
For each testing interaction capture: Prompt Text, AI Summary, Changes Accepted/Rejected, Rationale, commands run, and link to `test-results.md`.

---

## Entries

### Entry 0 — 2026-07-24 (Strategy Only)
#### Prompt Text
Implicit in planning scaffold: author `test-strategy.md` and initialize `test-results.md`.

#### AI Summary
Defined mandatory pytest coverage for all valid state transitions and illegal 422 cases, plus API and frontend verification checklists. No tests executed.

#### Changes Accepted
| Change | Rationale |
|--------|-----------|
| Parametrized valid/invalid transition matrices | Matches `.cursor/rules/03-state-machine-testing.mdc` |
| Async integration tests with isolated DB fixtures | Aligns with FastAPI async stack |

#### Changes Rejected
| Change | Rationale |
|--------|-----------|
| Claiming green test results without runs | Honesty / assessment integrity |

### Entry 1 — 2026-07-24 (Async pytest suites: state machine + tickets)

#### Prompt Text
Create pytest test suites with async support (`pytest-asyncio`, `httpx`) to rigorously verify state transitions, API endpoints, input validations, and database persistence.

Execute:
1. Configure `conftest.py` with isolated SQLite async in-memory DB (or PG), fixtures `async_client`, `seed_users`, `sample_ticket`
2. Write `test_state_machine.py` covering 5 valid + 4 invalid transitions
3. Write `test_tickets.py` for missing-field 422, priority/search filters, CSV export
4. Run `pytest -v src/backend/tests`
5. Capture results in `test-results.md`
6. Log in `ai-prompts/testing.md`

#### AI Summary
Delivered full async HTTP integration suite against in-memory SQLite:
- Fixtures override `get_db`, seed canonical users, create sample OPEN tickets via API
- Nine state-machine tests (all required valid/invalid cases) hit `PATCH /tickets/{id}/status`
- Four ticket tests cover validation, persistence/list, filters, and CSV ownership/format
- Result: **20 passed** (7 unit + 13 integration)

#### Changes Accepted
| Change | Rationale |
|--------|-----------|
| `httpx` + `aiosqlite` as UV dev dependencies | Required by prompt for AsyncClient + SQLite |
| SQLite PG type shim (ENUM/UUID) in conftest | Lets ORM models `create_all` without a Postgres test container |
| HTTP-level transition tests (not pure unit) | Matches “integration tests” / 200|422 assertions |

#### Changes Rejected
| Change | Rationale |
|--------|-----------|
| Running literally `pytest -v src/backend/tests` from `src/backend` cwd | Path not found; used `uv run --directory src/backend pytest -v tests` (same suite) |
| Dedicated Postgres testcontainer | Prompt allowed SQLite; SQLite is faster and isolated |

#### Commands Run
```bash
uv add --dev httpx aiosqlite
uv run --directory src/backend pytest -v tests
# 20 passed
```

#### Results
See `test-results.md` (2026-07-24 — Async API / state machine suite).

#### Key Files Touched
- `src/backend/tests/conftest.py`
- `src/backend/tests/test_state_machine.py`
- `src/backend/tests/test_tickets.py`
- `src/backend/pyproject.toml` / `uv.lock` / `requirements.txt` (via uv)
- `test-results.md`
- `ai-prompts/testing.md`

### Entry 2 — 2026-07-24 (Auth, JWT, RBAC integration tests)

#### Prompt Text
Create pytest integration tests for authentication, JWT token validation, and RBAC authorization policies.

Execute:
1. Update `conftest.py` with `admin_user` / `agent_user` / `regular_user` and `*_token_headers` fixtures
2. Expand `test_auth.py` for login success/failure and `/auth/me` token cases
3. Create `test_rbac.py` for USER 403 on list users, invalid transition 422/403, AGENT OPEN→IN_PROGRESS, unauthenticated 401
4. Run `pytest -v src/backend/tests`
5. Record in `test-results.md`
6. Log in `ai-prompts/testing.md`

#### AI Summary
- Added role-specific user + Bearer header fixtures on top of hashed seed users
- Rewrote `test_auth.py` around login + JWT `/me` validation (form/JSON, bad password, missing/invalid token)
- Added `test_rbac.py` covering staff-only user directory, status RBAC (422 for illegal creator transition, 403 for foreign ticket), agent happy-path transition, and anonymous ticket access
- Suite result: **35 passed** in ~27.5s

#### Changes Accepted
| Change | Rationale |
|--------|-----------|
| Named `admin_user` / `agent_user` / `regular_user` fixtures | Prompt-required clarity for RBAC cases |
| Dedicated `test_rbac.py` | Separates authorization policy tests from login/JWT |
| Kept legacy `auth_headers` map | Avoid churn in existing ticket/state-machine tests |

#### Changes Rejected
| Change | Rationale |
|--------|-----------|
| Claiming 400 for bad password | API returns **401**; asserted 401 per OAuth2/security practice |
| Running path literally from wrong cwd without UV | Used `uv run pytest -v tests` from `src/backend` (same suite) |

#### Commands Run
```bash
cd src/backend && uv run pytest -v tests
# 35 passed in 27.54s
```

#### Results
See `test-results.md` (2026-07-24 — Auth / JWT / RBAC suite, 35 passed).

#### Key Files Touched
- `src/backend/tests/conftest.py`
- `src/backend/tests/test_auth.py`
- `src/backend/tests/test_rbac.py`
- `test-results.md`
- `ai-prompts/testing.md`
