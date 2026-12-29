# Phase 3 – Ticket CRUD

| | |
|---|---|
| **Status** | Not started |
| **Depends on** | Phase 2 |
| **Branch** | `phase-3-tickets` |
| **Requirements covered** | FR-5…14, §5.2 RBAC |

## Goal
Authenticated users can create, view, edit and (admin) delete tickets, with visibility and permissions enforced in the service layer.

## Scope
**In scope:** ticket model, repository, service, router, basic detail/create/edit UI, users endpoints (FR-5…8), terminal-edit guard.
**Out of scope:** list filtering and search (Phase 4), status changes and assignment rules (Phase 6, so status is `open` and unassigned on create).

## Tasks
### Backend
- [ ] `Ticket` model and migration. Enums `priority` and `status`. FKs to users. Indexes on `status, priority, assignee_id, creator_id, created_at`
- [ ] `TicketRepository` (get, add, update, delete, basic list by scope)
- [ ] `TicketService` with `Actor`: `create, get, update, delete`
- [ ] Visibility scope helper: user → `creator_id = me OR assignee_id = me`. Agent/admin → all
- [ ] Permission rules per matrix: users edit title, description and priority only on tickets they created. Invisible → `NotFoundError`
- [ ] Terminal guard: edits on closed/cancelled tickets raise `TicketNotEditableError` (409 `TICKET_NOT_EDITABLE`)
- [ ] Schemas: `TicketCreate`, `TicketUpdate` (partial), `TicketRead`. Creator comes from the actor
- [ ] Router `/api/v1/tickets` (POST, GET /{id}, PATCH /{id}, DELETE /{id}). Detail includes comment count
- [ ] Users router: `GET /users` (admin), `GET /users/{id}` (admin, agent), `GET /users/team` (any authenticated user: agents and admins), `POST/PATCH/DELETE /users` → 501 `NOT_IMPLEMENTED`
### Frontend
- [ ] Ticket detail page, create form and edit form
- [ ] Priority editable by the creator and by agent/admin. Assignee control arrives in Phase 6
- [ ] Delete button for admin with confirm dialog
- [ ] Query hooks and mutations with cache invalidation
### Tests
- [ ] RBAC matrix (role × ownership × action), at service level and over HTTP
- [ ] Validation boundaries. Creator spoofing attempt ignored or rejected
- [ ] Users endpoints per role. 501 stubs. Terminal edit rejected
- [ ] Frontend: form validation, role-conditional controls

## API / Schema Changes
Table `tickets`. Endpoints above (tickets and users). Enum types in DB.

## Risks & Notes
- Keep `status` and `assignedToId` writes out of the generic update schema, so Phase 6 is the only path.
- Decide enum storage (native PG enum vs. varchar + check). Prefer varchar + CHECK for easier migrations.

## Definition of Done
- [ ] RBAC matrix tests green
- [ ] A user cannot read, edit or delete another user's ticket (404)
- [ ] Forms validate like the server and show server errors
- [ ] Lint, types, tests, CI green. PR merged
