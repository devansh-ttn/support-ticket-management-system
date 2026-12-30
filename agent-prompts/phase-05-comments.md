## P1 — Implement Phase 5 comments
**Prompt (summary):** > Implement Phase 5 from `docs/phases/phase-05-comments.md`: backend, frontend, tests and migration. Also add the ticket comment count to list items (deferred from Phase 4, aggregate join, no N+1, keep the query-count guard passing) and to the detail. Follow the project rules and the neighbouring code. If the phase conflicts with `requirements.md`, pick `requirements.md` and record it. All lint, type and test gates must pass. Do not commit.

**AI response:**
- Backend:
  - `Comment` model and a reversible migration (FK to tickets with ON DELETE CASCADE, index on `(ticket_id, created_at)`).
  - `CommentRepository` loads author name and role in the same join as the comments (no N+1), oldest first with an `id` tie-break.
  - `CommentService` gets the ticket through `TicketService.get`, so an invisible or missing ticket is a 404 "Ticket not found". Terminal tickets accept comments.
  - `GET` and `POST /api/v1/tickets/{id}/comments`, body trimmed, 1-2000 characters, unknown fields (such as `authorId`) rejected, author taken from the token.
  - `commentCount` on ticket list (correlated count subquery in the same statement), detail, update and assign responses.
- Frontend:
  - Comment thread and composer on the ticket detail page (author, role badge, relative time), "load more" via an infinite query, plain-text rendering.
  - Optimistic append with rollback to the snapshot on error, and the typed text is put back in the box.
  - Comment count on the detail page and in the table and card list.
- Tests: 33 backend tests (integration and schema unit) (visibility, staff, assignee, terminal tickets, append-only, ordering, pagination, validation, N+1 guard, cascade, counts), 7 comment Vitest tests and 5 relative-time tests.

**Accepted:** The scope as the phase doc lists it, and the correlated subquery for the list count.
**Changed:** Nothing edited by hand after review.
**Rejected:** Nothing.
**Why:** The phase doc and `requirements.md` (FR-24, FR-25, FR-10) agree.

## P2 — Deviations and gaps found while implementing
**Prompt (summary):** (Same session, no new prompt.) Where the first attempt had to be fixed, and what is left open.

**AI response:**
- A `type: ignore[override]` on the repository list method was not needed (the method has a different name) and mypy flagged it, so it was removed.
- I ran Prettier with its default options over the frontend folders to tidy new files. This reformatted existing files to semicolons and double quotes, which the project does not use. I reverted the untouched files with git, re-ran Prettier with the project's style (no semicolons, single quotes, width 100), and checked that the diffs only contain this phase's edits.
- The admin-delete acceptance line stays open: there is no ticket DELETE endpoint yet. The cascade is tested at repository level only.
- Manual 360/768/1280px and theme checks of the thread UI were not run.
- `comments.updated_at` comes from the shared base class and is never written (append-only).

**Accepted:** Leaving the delete and manual-check lines unticked.
**Changed:** Reformatting damage reverted by hand.
**Rejected:** Ticking the admin-delete line from a repository-level cascade test.
**Why:** A box should only be ticked for what a test or a documented check verifies.
