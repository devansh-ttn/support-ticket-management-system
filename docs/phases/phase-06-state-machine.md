# Phase 6 – Ticket State Machine & Assignment

| | |
|---|---|
| **Status** | Implemented; manual 360/768/1280px and theme checks not run |
| **Depends on** | Phases 3, 5 |
| **Branch** | `phase-6-state-machine` |
| **Requirements covered** | FR-14…19 |

## Goal
Ticket status changes only through a server-enforced state machine, by agents and admins only. `closed` and `cancelled` are terminal and immutable.

## Scope
**In scope:** transition table, status endpoint, assignment endpoint rules, terminal immutability across all write paths, status UI.
**Out of scope:** Kanban drag-and-drop (Phase 7), status history or audit log, optimistic locking (last write wins in v1).

## Tasks
### Backend
- [x] `domain/ticket_state.py`: pure, table-driven `TRANSITIONS`, `can_transition(from, to)`, `allowed_next(status)`
  - open → in_progress, cancelled
  - in_progress → resolved, cancelled
  - resolved → closed, cancelled
  - closed and cancelled → none
- [x] `TicketService.change_status(actor, id, to)`: visibility (404) → role check (agent/admin, else 403) → same-status no-op → validate → persist
- [x] Invalid transition → `InvalidStatusTransitionError` → 400 `INVALID_STATUS_TRANSITION` with `{from, to, allowed}`
- [x] `PATCH /api/v1/tickets/{id}/status`
- [x] Assignment: `PUT /tickets/{id}/assignee` (built in Phase 3; kept as PUT, not PATCH, so `assignedToId` is never accepted by the generic update). Rules: assignee exists (404 "Assignee not found"), is agent or admin (403), `null` unassigns, terminal ticket → not-editable error
- [x] Terminal guard (`TicketNotEditableError` → 409 `TICKET_NOT_EDITABLE`) shared by update and assign. Admin delete stays allowed. Comments stay allowed
- [x] `TicketOut` includes `allowedTransitions` (empty for users and for terminal tickets)
### Frontend
- [x] Status control on ticket detail, shown to agent/admin only, listing only allowed next states. Labels: resolved = "Pending", closed = "Completed"
- [x] Assignee picker (agent/admin) from `/users/team`, with an unassign option
- [x] Read-only presentation for terminal tickets (disabled edit form, badge)
- [x] 400 and 403 handling: refetch plus toast
### Tests
- [x] Parametrised from×to matrix × role, using a hand-written expected matrix independent of the production table
- [x] Same-status no-op. Skip-state rejected. Terminal exits rejected
- [x] User attempting status change or assignment → 403
- [x] Assignment edge cases (missing user, `user`-role assignee, unassign, terminal ticket)
- [x] Terminal immutability on every write path
- [x] Last-write-wins sanity test: two sequential valid updates don't corrupt data
- [x] Frontend: only allowed options rendered, role-conditional controls

## Implementation notes
- Deviations: the status control, assignee picker and delete button live in `TicketControls.tsx`. There is no toast library in the project, so 400, 403 and 409 failures show an inline `role="alert"` message and the ticket is refetched. There is no edit form on the detail page yet, so "read-only presentation" is a message plus hidden controls for closed and cancelled tickets. Delete confirmation uses `window.confirm`.
- Admin ticket delete (`DELETE /api/v1/tickets/{id}`, 204, comments cascade) was listed in Phase 3 but never built. `requirements.md` (permissions table, open question 13) makes it in scope, so it is added here: 404 for invisible tickets, 403 for visible non-admins, allowed on terminal tickets.
- `apiRequest` now handles 204 responses (the only empty-body success).
- `TicketOut.from_ticket` now takes the actor so `allowedTransitions` is role-aware.
- Tests: `apps/api/tests/unit/test_ticket_state.py`, `apps/api/tests/unit/test_status_write_paths.py` (AST check that only `change_status` writes `status`), `apps/api/tests/integration/test_ticket_status.py` (full from x to x x role matrix over HTTP and at service level, allowed transitions, terminal immutability, last write wins, delete), `apps/web/src/features/tickets/ticket-controls.test.tsx`, `apps/web/src/lib/api.test.ts`.
- CI and merge are pending the PR.

## API / Schema Changes
Endpoints for status and assignment. `allowedTransitions` in the ticket payload.

## Risks & Notes
- Keep the table in one place. A second, hand-written matrix in tests catches accidental edits.
- Concurrency is intentionally last-write-wins. If this changes, add an `updatedAt` precondition later.

## Definition of Done
- [x] All workflow and assignment acceptance criteria ticked
- [x] No code path can set `status` except `change_status` (checked by test or review)
- [ ] Lint, types, tests, CI green. PR merged _(lint, types and tests pass locally; CI and merge pending)_
