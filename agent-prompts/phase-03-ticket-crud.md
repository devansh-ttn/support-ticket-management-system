# Prompt log: phase-03-ticket-crud

## P1 — Implement Phase 3 tickets, visibility and assignment
**Prompt (summary):** > Implement ONLY Phase 3: ticket model and migration, repository/service/router, create/get/update, RBAC visibility (user: own or assigned; agent/admin: all), invisible tickets return 404. Validation: title 3–200, description 10–5000. Assign/unassign endpoint (assignee must be agent/admin; 404 for unknown user, 403 for invalid role) and `GET /users/team`. Frontend: ticket create form with field-level errors, detail page. Tests. Run phase-completion.

**AI response:**
- Read the phase doc, requirements and the Phase 2 code first, and copied the existing layering, envelope and test style.
- Backend:
  - `tickets` table with varchar and CHECK enums, plus indexes.
  - Repository, service, camelCase schemas that reject unknown fields, and routers for `/tickets` and `/users/team`.
  - `PUT /tickets/{id}/assignee` with `assignedToId: null` to unassign.
- Frontend: create form (react-hook-form and zod, server 422 mapped onto fields), detail page, and display labels for status.
- Tests: service-level RBAC matrix, HTTP matrix, schema boundaries and migration up/down/up. Backend 232 passing at 99% coverage, frontend 51 passing.

**Accepted:** The scope as listed, including pulling assignment forward from Phase 6.
**Changed:** Nothing edited by hand after review.
**Rejected:** Nothing.
**Why:** The prompt named endpoints, status codes and limits, so little needed guessing. The agent flagged the points the prompt and the docs disagreed on instead of choosing silently (see P2).

## P2 — Conflicts and gaps surfaced while implementing
**Prompt (summary):** (Same session, no new prompt.) Places where the prompt, the phase doc and `requirements.md` disagree, or where verification found problems.

**AI response:**
- Description minimum is 10 in the prompt but 1 in `requirements.md` FR-9. The agent followed the prompt and recorded the deviation in the phase doc.
- The phase doc lists delete, `GET /users`, `GET /users/{id}`, 501 stubs, an edit form and a comment count. The prompt did not ask for them, so they were left out and listed as open. The comment count has no table to count until Phase 5.
- Litestar warned about inferred path parameter types, and `{id:uuid}` made a malformed id return 404. Switched to `FromPath[uuid.UUID]` so a bad id returns 422, as the standards require.
- `docker compose up` could not start the API: the existing `db` volume rejects the password in `.env`. That is local state, so the agent left the volume and `.env` alone and verified a clean migration and live requests against a fresh local database instead.

**Accepted:** The 10-character description minimum, the narrower scope, and the local fresh-database check in place of the compose boot.
**Changed:** Nothing edited by hand after review.
**Rejected:** Nothing. The agent did not reset the compose volume or edit `.env`, to avoid destroying dev data.
**Why:** Honest record that the compose boot was not verified and that scope was deliberately narrower than the phase doc.
