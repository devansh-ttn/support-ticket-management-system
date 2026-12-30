# Phase 6 — State machine and assignment

## P1 — Implement Phase 6 state machine
**Prompt (summary):** > Implement Phase 6 from `docs/phases/phase-06-state-machine.md`: backend, frontend and tests, on a new branch stacked on the comments branch. Phase 3 already added assignment, so do not duplicate it. Decide from the docs whether ticket delete is in scope. Follow the project rules and neighbouring code, include a hand-written from x to x role matrix, and keep all gates green.

**AI response:**
- Backend:
  - Pure table-driven `app/domain/ticket_state.py` (`TRANSITIONS`, `can_transition`, `allowed_next`).
  - `TicketService.change_status`: visibility (404), then staff check (403), then same-status no-op, then table check, then persist. `InvalidStatusTransitionError` maps to 400 `INVALID_STATUS_TRANSITION` with `{from, to, allowed}`.
  - `PATCH /tickets/{id}/status` and `DELETE /tickets/{id}` (admin only, comments cascade).
  - `allowedTransitions` on every ticket payload, empty for users and terminal tickets.
- Frontend: `TicketControls` on the detail page (status select with only allowed next states, assignee picker from `/users/team` with an unassign option, admin delete with confirm, read-only message for terminal tickets, inline alert plus refetch on 400/403/409).
- Tests: 3 roles x 5 x 5 statuses matrix (75 cases) over HTTP and at service level against a hand-written table, an AST test that only `change_status` assigns `status`, terminal immutability across every write path, last write wins, delete matrix, 9 Vitest control tests and a 204 test.

**Accepted:** Keeping the assignment endpoint as `PUT` from Phase 3 rather than adding a second `PATCH` route. Implementing delete because `requirements.md` (permissions table, open question 13) puts admin delete in scope.
**Changed:** Phase doc says "toast"; the project has no toast library, so failures use an inline alert.
**Rejected:** Adding a toast dependency or an edit form just to match the phase wording.
**Why:** Smallest diff that satisfies the requirements, no new dependencies for a hypothetical need.

## P2 — Corrections found while implementing
**Prompt (summary):** (Same session, no new prompt.) What failed on the first attempt.

**AI response:**
- The first delete test failed: after a successful delete the page did not navigate. Two causes. `apiRequest` read `.data` of a null body on `204`, so the mutation reported an error; fixed in `lib/api.ts` with a 204 branch and a unit test. Separately, the hook removes the cached ticket on success, which unmounts the component, so a per-call `onSuccess` would never run; navigation now follows `mutateAsync()`.
- One tautological assertion in the terminal-immutability test (title compared to itself) was replaced with the original title.
- A muddled tail of the assign test was removed; unassign is covered by its own test.
- Not done: manual 360/768/1280px and theme checks, and concurrent (truly parallel) update testing, so the last-write-wins line only covers sequential writes. Status and assignment responses are not covered by any `updatedAt` precondition (out of scope for v1).

**Accepted:** Fixing root causes instead of loosening tests.
**Changed:** Test assertions and the API client as above.
**Rejected:** Ticking the Kanban and responsive lines, which belong to later phases or need manual checks.
**Why:** A box is ticked only when a test or documented check verifies it.
