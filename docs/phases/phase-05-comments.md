# Phase 5 – Comments

| | |
|---|---|
| **Status** | Implemented on the working tree, not committed or merged. Backend (301 tests, 99% coverage), frontend (72 tests), ruff, mypy, eslint and tsc pass. Not done: manual 360/768/1280px browser check, CI and merge. |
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
- [x] `Comment` model and migration (FK `ticket_id` ON DELETE CASCADE, `author_id`, `body`, `created_at`). Index on `(ticket_id, created_at)`
- [x] `CommentRepository` (add, list paginated)
- [x] `CommentService`: loads the ticket through `TicketService` visibility (invisible → 404). Comments are allowed on terminal tickets (FR-14 restricts edits only)
- [x] Router: `POST /tickets/{id}/comments`, `GET /tickets/{id}/comments`
- [x] Schemas with body trim and length rules. Author comes from the actor
- [x] Author name included in the read schema (join, no N+1)
### Frontend
- [x] Comment thread and composer on ticket detail (author, relative time, role badge)
- [x] Optimistic append with rollback on error
- [x] Pagination or "load more" for long threads
### Tests
- [x] Visibility: user cannot comment on or read another user's ticket (404)
- [x] Commenting on a closed or cancelled ticket succeeds
- [x] Ordering, pagination, validation, cascade on ticket delete
- [x] Frontend: submit, error rollback, empty state

## API / Schema Changes
Table `comments` (migration `c4e8a1f06b72`, reversible, no model drift). Two endpoints: `GET` and `POST /api/v1/tickets/{id}/comments` (`page`, `pageSize`; default 50, capped at 100).
`TicketOut` gains `commentCount` (list: correlated count subquery in the same statement; detail, update and assign: one extra count query; create: 0). Comment read schema: `id`, `ticketId`, `authorId`, `authorName`, `authorRole`, `body`, `createdAt`.

## Implementation notes
- Tests: `apps/api/tests/integration/test_comments_api.py` (visibility 404, staff, assignee, terminal tickets, append-only, ordering, pagination, validation, N+1 guard, cascade on ticket delete, comment count), `apps/api/tests/unit/test_comment_schemas.py`, `apps/web/src/features/tickets/comments.test.tsx` (empty state, plain-text render, optimistic append, rollback, load more, load error), `apps/web/src/lib/relative-time.test.ts`.
- Cascade is verified at the repository level (`TicketRepository.delete`). There is no ticket DELETE endpoint yet, so the admin-delete acceptance line stays open.
- `comments` also carries `updated_at` from the shared `Base`. It is never changed (append-only); dropping it was not worth a special-case base class.
- The spec lists `created_at` only for the index. The index is `(ticket_id, created_at)`; ordering adds `id` as a tie-break.
- Optimistic append goes at the end of the last loaded page. With unloaded pages remaining it is placed before them until the refetch settles (minor, self-correcting).

## Risks & Notes
- Render comment text as plain text (React escaping). Never use `dangerouslySetInnerHTML`.

## Definition of Done
- [x] Comment acceptance criteria ticked
- [x] No N+1 on listing comments (`test_listing_comments_uses_a_constant_number_of_queries`)
- [ ] Lint, types, tests, CI green. PR merged
