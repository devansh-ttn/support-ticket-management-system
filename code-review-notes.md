# Code Review Notes (Self-Review)

**Date:** 2026-07-24  
**Reviewer role:** Lead Architect & Competency Evaluator (self)  
**Scope:** Full backend + frontend + assessment artifacts  

## Strengths
- Clear layered backend: routers → services → models/schemas; state machine isolated in `state_machine.py`.
- Async SQLAlchemy 2.0 + Pydantic v2 + Alembic match stack requirements.
- Integration tests cover **all valid** status transitions and representative illegal ones (422).
- Frontend mirrors allow-list in UI buttons; still relies on server for truth.
- Compose-first DX with UV backend and documented host fallback.
- Artifact sync (`ai-prompts/`, AC, ui-flow) kept current with implementation.

## Findings & Improvements Made

| ID | Severity | Finding | Resolution |
|----|----------|---------|------------|
| CR-001 | Important | Invalid transition used `HTTPException` + string-prefix code mapping | Raise `AppError` with `INVALID_STATE_TRANSITION` + structured `errors[{from,to,allowed}]` |
| CR-002 | Important | List tickets eager-loaded full comment trees | Split list vs detail load options; `TicketSummary` without comments |
| CR-003 | Important | Search whitespace / LIKE wildcards | Strip empty terms; escape `%` `_` `\` |
| CR-004 | Important | CSV formula injection risk | Prefix risky cells with `'` |
| CR-005 | Minor | CSV `Content-Type` missing charset | `text/csv; charset=utf-8` |
| CR-006 | Important | List UI showed error + empty state | Render `TicketList` only when not in error |
| CR-007 | Important | Blob CSV errors opaque | `getBlobApiErrorMessage` |
| CR-008 | Minor | Undebounced search / unclear totals | 300ms debounce; “Showing N of total” |
| CR-009 | Minor | Unused imports / weak return types in tests | Cleaned; typed `_set_status` → `Response` |
| CR-010 | Important | No comment API test despite AC-8 | Added `test_comment_create_and_list` |

## Deferred (accepted risk)
- Full JWT/OAuth — out of assessment scope; acting user via body/query `created_by_id`.
- Full rewrite of historical camelCase sections in `api-contract.md` — Phase 3 note documents live snake_case; examples still partially draft.
- Optimistic locking on status — not required.
- Frontend URL-persisted filters — nice-to-have.

## Assessment
**Ready for submission** after final artifact pass. Core requirements verified: seed users, CRUD + state machine, persistence, tests, search/filter, CSV, README setup.
