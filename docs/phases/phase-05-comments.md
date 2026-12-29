# Phase 5 – Comments

| | |
|---|---|
| **Status** | Not started |
| **Depends on** | Phase 3 |
| **Branch** | `phase-5-comments` |
| **Requirements covered** | FR-24, FR-25 |

## Goal
Participants can discuss a ticket through a chronological comment thread, with access derived from ticket visibility.

## Scope
**In scope:** comment model, API, thread UI.
**Out of scope:** edit, delete, mentions, attachments, internal-only notes.

## Tasks
### Backend
- [ ] `Comment` model and migration (FK `ticket_id` ON DELETE CASCADE, `author_id`, `body`, `created_at`). Index on `(ticket_id, created_at)`
- [ ] `CommentRepository` (add, list paginated)
- [ ] `CommentService`: loads the ticket through `TicketService` visibility (invisible → 404). Comments are allowed on terminal tickets (FR-14 restricts edits only)
- [ ] Router: `POST /tickets/{id}/comments`, `GET /tickets/{id}/comments`
- [ ] Schemas with body trim and length rules. Author comes from the actor
- [ ] Author name included in the read schema (join, no N+1)
### Frontend
- [ ] Comment thread and composer on ticket detail (author, relative time, role badge)
- [ ] Optimistic append with rollback on error
- [ ] Pagination or "load more" for long threads
### Tests
- [ ] Visibility: user cannot comment on or read another user's ticket (404)
- [ ] Commenting on a closed or cancelled ticket succeeds
- [ ] Ordering, pagination, validation, cascade on ticket delete
- [ ] Frontend: submit, error rollback, empty state

## API / Schema Changes
Table `comments`. Two endpoints.

## Risks & Notes
- Render comment text as plain text (React escaping). Never use `dangerouslySetInnerHTML`.

## Definition of Done
- [ ] Comment acceptance criteria ticked
- [ ] No N+1 on listing comments
- [ ] Lint, types, tests, CI green. PR merged
