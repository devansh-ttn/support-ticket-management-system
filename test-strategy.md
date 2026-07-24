# Test Strategy

## Objectives
Prove API correctness, state-machine enforcement, filter/search behavior, comment creation, CSV ownership rules, and critical UI feedback paths.

## Test Pyramid
| Layer | Tooling | Focus |
|-------|---------|-------|
| Unit | Pytest | State-machine allow-list pure functions |
| Integration | Pytest + httpx/AsyncClient + test DB | HTTP endpoints, persistence, 422 paths |
| UI (smoke) | Manual / optional component tests | Loading/error/success, legal status options |

## Backend Requirements (Mandatory)
Per project rules:
1. Cover **100% of valid transitions** — assert success for all five:
   - OPEN → IN_PROGRESS
   - IN_PROGRESS → RESOLVED
   - RESOLVED → CLOSED
   - OPEN → CANCELLED
   - IN_PROGRESS → CANCELLED
2. Assert **HTTP 422** on illegal transitions (examples: OPEN → CLOSED, CLOSED → OPEN, RESOLVED → IN_PROGRESS, CANCELLED → OPEN).
3. Prefer async fixtures with isolated DB transactions or truncated tables per test.

## Integration Suites

### Users
- List seeded users returns expected count/shape.

### Tickets — Create
- Creates with status OPEN and timestamps.
- Rejects empty title/description.
- Rejects unknown assignee / acting user.

### Tickets — List/Filter
- Filter by status.
- Filter by priority.
- Search `q` matches title and description.
- Combined filters.

### Tickets — Detail / Patch
- Detail includes comments ordered by `createdAt`.
- Patch updates fields and assignee; clears assignee with null.
- Patch does not accept/change status.

### Tickets — Status
- Valid matrix (parametrized).
- Invalid matrix (parametrized) → 422 + stable error code/detail.

### Comments
- Creates comment linked to ticket.
- Rejects empty message.
- 404 when ticket missing.

### Export
- CSV content-type and headers.
- Only rows for acting user's `createdBy`.
- Empty CSV header-only when user has no tickets.

## Frontend Verification Checklist
- List loads and filters update results.
- Create navigates to detail.
- Illegal status control not offered; forced illegal call shows error.
- Comment appears after submit without full page reload.
- Export downloads for current acting user.

## Environments
| Env | Database | Notes |
|-----|----------|-------|
| Local dev | Docker PostgreSQL or local PG | `.env` from `.env.example`; deps via `uv sync` |
| Test | Dedicated test DB or transactional fixtures | Run with `uv run pytest`; never point at prod |

## How to Run Tests
```bash
cd src/backend
uv sync
uv run pytest -q
```

## Definition of Done for Testing Phase
- Mandatory state-machine tests green (`uv run pytest`).
- Core CRUD/filter/comment/export tests green.
- Results recorded in `test-results.md`.
- Failures/fixes logged in `debugging-notes.md` when applicable.
- Prompts logged in `ai-prompts/testing.md`.
