# Phase 3 – Ticket CRUD

| | |
|---|---|
| **Status** | In progress: create/get/update, visibility, assign/unassign, `GET /users/team`, create and detail UI done. Delete, `GET /users`, `GET /users/{id}`, 501 stubs, edit form and comment count are not built yet |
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

## Implementation notes (this PR)
- Delivered: `tickets` table and migration (varchar + CHECK enums, indexes on status, priority, assignee, creator, created_at), `TicketRepository`, `TicketService` (create, get, update, assign), `POST /tickets`, `GET /tickets/{id}`, `PATCH /tickets/{id}`, `PUT /tickets/{id}/assignee` (body `{"assignedToId": uuid | null}`), `GET /users/team` (id, name, role; active agents and admins only), terminal-edit guard, create form and detail page.
- Assignment was pulled forward from Phase 6 at the user's request. The status state machine is still Phase 6.
- Description minimum is **10** characters (user's instruction), not the 1 in `requirements.md` FR-9 and the frontend standards. Both need aligning in `requirements.md` before merge.
- Deactivated users cannot be assigned (reported as "Assignee not found"). The requirements are silent on this.
- Not built (still in this phase): delete (admin), `GET /users`, `GET /users/{id}`, the 501 stubs, the edit form, the delete button and the comment count (no comments table until Phase 5).
