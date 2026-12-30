## P1 — Implement Phase 4 listing, search and filters
**Prompt (summary):** > Implement Phase 4 from `docs/phases/phase-04-listing-search-filters.md`: backend, frontend, tests and migration. Follow the project rules and the neighbouring code. If the phase conflicts with `requirements.md`, pick `requirements.md` and record it. All lint, type and test gates must pass. Do not commit.

**AI response:**
- Backend:
  - `Page` and `TicketFilter` query objects, plus a parser for the query params.
  - `TicketRepository.list` returns the page and the total, ordered by `created_at desc, id desc`.
  - The service passes the visibility scope into the repository, and the filters only narrow within it.
  - `ILIKE` search on title and description with `%`, `_` and `\` escaped.
  - `GET /api/v1/tickets` with a `PagedEnvelope` (`meta` with `page`, `pageSize`, `total`, `totalPages`).
  - A migration adds `pg_trgm` and two GIN trigram indexes, and the model declares them so `alembic check` shows no drift.
- Frontend:
  - List with a table on desktop and cards on small screens.
  - Status and priority chip filters, pagination, and skeleton, empty and error states.
  - Debounced header search.
  - State kept in the URL, and `keepPreviousData`.
- Tests: 35 backend listing and query tests (pagination edges, 422 cases, scope isolation, wildcards, multi-value filters, ordering, query-count guard), a migration test for the indexes, and 9 Vitest tests (URL sync, debounce, filters, pagination with back/forward, empty and error states).
- Ran `EXPLAIN ANALYZE` on 100k generated rows in a throwaway database.

**Accepted:** The scope as the phase doc lists it.
**Changed:** Nothing edited by hand after review.
**Rejected:** Nothing.
**Why:** The phase doc and `requirements.md` agree on FR-20, FR-21 and FR-28.

## P2 — Deviations and gaps found while implementing
**Prompt (summary):** (Same session, no new prompt.) Where the phase doc could not be met as written, or where the first attempt had to be fixed.

**AI response:**
- The comment count was not built. There is no `comments` table until Phase 5, so an aggregate join has nothing to join. The phase doc records it as deferred, and a test shows the list runs a constant number of queries.
- The p95 on 100k rows was not measured over HTTP. Only DB-level `EXPLAIN ANALYZE` was run (0.03 ms default page, 2.9 ms search page, 83 ms for the search `count(*)` on a common term, which uses a sequential scan). The DoD line stays unticked.
- The acceptance line for the debounced search and filter bar stays unticked until the manual 360/768/1280px check.
- `search` is capped at 100 characters. `requirements.md` sets no limit, so this is a choice made here and written in the phase doc.
- Corrections during the work:
  - mypy inferred the wrong row type from `Select[tuple[Ticket]]`, so the repository helper uses `Select[Any]`.
  - Litestar flagged `Parameter(query=...)` as deprecated, so the router uses `QueryParameter`.
  - The first Retry test failed because the table and card layouts both render a link, so the test now expects two.
- The existing health-status tests needed the home route to keep its heading and status line. The list lives inside `AppShell`, and the test server has a default empty-list handler.

**Accepted:** The deferrals and the unticked lines as the honest state.
**Changed:** Nothing edited by hand after review.
**Rejected:** Ticking the p95 line from the DB-only numbers, and adding a seed script that was not asked for.
**Why:** A DoD box should only be ticked for what was measured.
