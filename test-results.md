# Test Results

## Summary
| Suite | Status | Last run | Notes |
|-------|--------|----------|-------|
| Backend unit (models/config/session/seed) | Passed | 2026-07-24 | Includes `hashed_password` / `UserRole` |
| Backend auth (login, JWT `/me`) | Passed | 2026-07-24 | `test_auth.py` — 8 tests |
| Backend RBAC policies | Passed | 2026-07-24 | `test_rbac.py` — 6 tests |
| Backend integration (state machine) | Passed | 2026-07-24 | JWT headers required |
| Backend integration (tickets/filters/CSV/comments) | Passed | 2026-07-24 | Authorship from JWT |
| Frontend production build | Passed | 2026-07-24 | Pre-auth UI still uses active-user context |
| Compose / manual E2E | Manual | — | Re-seed after migration `002` |

**Overall backend suite:** **35 passed** (2026-07-24 auth/RBAC QA suite).

## Environment
| Item | Value |
|------|-------|
| Date | 2026-07-24 |
| Python | 3.14.4 |
| Pytest | 9.1.1 |
| Test DB | In-memory SQLite + PG ENUM/UUID compat shim |
| Frontend | Vite 7 production build |

## Commands
```bash
cd src/backend && uv run pytest -v tests
# ============================= 35 passed in 27.54s ==============================
```

Equivalent path form from repo root:
```bash
uv run --directory src/backend pytest -v tests
# (literal `pytest -v src/backend/tests` from repo root also works if venv is active)
```

## Auth / RBAC pass details (2026-07-24)
| Test | Result |
|------|--------|
| `test_login_valid_credentials_returns_access_token` | PASSED |
| `test_login_json_valid_credentials_returns_access_token` | PASSED |
| `test_login_invalid_password_returns_401` | PASSED |
| `test_auth_me_with_valid_token` | PASSED |
| `test_auth_me_missing_token_returns_401` | PASSED |
| `test_auth_me_invalid_token_returns_401` | PASSED |
| `test_login_then_me_round_trip` | PASSED |
| `test_admin_creates_user` | PASSED |
| `test_regular_user_cannot_list_all_users` | PASSED (403) |
| `test_regular_user_invalid_state_transition_returns_422` | PASSED |
| `test_regular_user_forbidden_on_foreign_ticket_status` | PASSED (403) |
| `test_agent_can_transition_open_to_in_progress` | PASSED |
| `test_unauthenticated_list_tickets_returns_401` | PASSED |
| `test_unauthenticated_ticket_create_returns_401` | PASSED |

## Coverage highlights
- Login OAuth2 form + JSON; `/auth/me` valid / missing / invalid JWT
- USER forbidden on `GET /users`; AGENT allowed
- USER illegal OPEN→CLOSED → 422; USER on foreign ticket status → 403
- AGENT OPEN→IN_PROGRESS → 200
- Unauthenticated ticket list/create → 401
- State-machine valid/invalid matrix + ticket CRUD/CSV/comments
