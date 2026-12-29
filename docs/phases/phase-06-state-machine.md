# Phase 6 – Ticket State Machine & Assignment

| | |
|---|---|
| **Status** | Not started |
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
- [ ] `domain/ticket_state.py`: pure, table-driven `TRANSITIONS`, `can_transition(from, to)`, `allowed_next(status)`
  - open → in_progress, cancelled
  - in_progress → resolved, cancelled
  - resolved → closed, cancelled
  - closed and cancelled → none
- [ ] `TicketService.change_status(actor, id, to)`: visibility (404) → role check (agent/admin, else 403) → same-status no-op → validate → persist
- [ ] Invalid transition → `InvalidStatusTransitionError` → 400 `INVALID_STATUS_TRANSITION` with `{from, to, allowed}`
- [ ] `PATCH /api/v1/tickets/{id}/status`
- [ ] Assignment: `PATCH /tickets/{id}/assignee` (or `assignedToId` in update, agent/admin only). Rules: assignee exists (404 "Assignee not found"), is agent or admin (403), `null` unassigns, terminal ticket → not-editable error
- [ ] Terminal guard (`TicketNotEditableError` → 409 `TICKET_NOT_EDITABLE`) shared by update and assign. Admin delete stays allowed. Comments stay allowed
- [ ] `TicketRead` includes `allowedTransitions` (empty for users and for terminal tickets)
### Frontend
- [ ] Status control on ticket detail, shown to agent/admin only, listing only allowed next states. Labels: resolved = "Pending", closed = "Completed"
- [ ] Assignee picker (agent/admin) from `/users/team`, with an unassign option
- [ ] Read-only presentation for terminal tickets (disabled edit form, badge)
- [ ] 400 and 403 handling: refetch plus toast
### Tests
- [ ] Parametrised from×to matrix × role, using a hand-written expected matrix independent of the production table
- [ ] Same-status no-op. Skip-state rejected. Terminal exits rejected
- [ ] User attempting status change or assignment → 403
- [ ] Assignment edge cases (missing user, `user`-role assignee, unassign, terminal ticket)
- [ ] Terminal immutability on every write path
- [ ] Last-write-wins sanity test: two sequential valid updates don't corrupt data
- [ ] Frontend: only allowed options rendered, role-conditional controls

## API / Schema Changes
Endpoints for status and assignment. `allowedTransitions` in the ticket payload.

## Risks & Notes
- Keep the table in one place. A second, hand-written matrix in tests catches accidental edits.
- Concurrency is intentionally last-write-wins. If this changes, add an `updatedAt` precondition later.

## Definition of Done
- [ ] All workflow and assignment acceptance criteria ticked
- [ ] No code path can set `status` except `change_status` (checked by test or review)
- [ ] Lint, types, tests, CI green. PR merged
