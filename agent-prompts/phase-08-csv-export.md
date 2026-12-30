# Phase 8 — CSV export

## P1 — Implement Phase 8
**Prompt (summary):** > Implement Phase 8 from `docs/phases/phase-08-csv-export.md` on a new branch stacked on the dashboard branch: streamed `GET /tickets/export` for tickets the caller created, reusing the Phase 4 listing filter code, a CSV writer with injection protection, an export button, tests. Follow the project rules, keep the diff small, no new dependency, keep all gates green.

**AI response:**
- Backend: `core/csv_writer.py` (stdlib `csv`, CRLF, BOM constant, a `'` prefix for cells starting with `= + - @`, tab or CR). `TicketRepository.stream` pages with a keyset on `(created_at, id)`, detaches each batch from the session, stops at a configurable row cap and sets a statement timeout. `TicketService.export_csv` yields text chunks, scoped to `creator_id` for every role. The route is declared before `/{id}`. The handler reads the first chunk before returning the stream so early failures still use the error envelope.
- Frontend: `apiDownload` (authenticated fetch with the same single-flight 401 refresh), `exportTicketsCsv` (Blob, object URL, anchor), a mutation hook and an "Export CSV" button on the list that passes the current filters. Inline alert on failure.
- Tests: 21 unit test cases for the writer (parametrised), 14 backend integration test cases (roles, headers, empty, quoting and injection, filters, wildcard search, routing, row cap, 5200-row batching with a query count, equal-timestamp keyset), 2 Vitest tests.

**Accepted:** Keyset batches instead of a server-side cursor (no connection pinned between batches). Honouring the list filters in the export.
**Changed:** The scope helper in the repository gained an optional `creator_id` so the export reuses the filter code instead of copying it.
**Rejected:** A toast library (there is none; inline alert as in earlier phases), and a new column or format option.
**Why:** Smallest diff, no new dependency, and the filter and escaping logic stays in one place.

## P2 — Corrections found while implementing
**Prompt (summary):** (Same session, no new prompt.) What failed or was wrong on the first attempt.

**AI response:**
- The first route handler used the injected `db_session`. Reading Litestar's request flow showed dependency cleanup runs before the returned response is sent, so a streamed body would run on a closed session. The handler now opens its own session from the app's session factory and closes it when the stream ends or the first chunk fails. The tests share one rolled-back connection, so they cannot detect this on their own. It was found by reading the framework code and was not exercised against a real engine.
- A first service draft used an awkward `async for ... break ... else`. It was rewritten as a single loop plus an "only header" fallback.
- A placeholder test asserting a default setting was removed as worthless.
- The first frontend test called `fail()` with the wrong arguments (caught by `tsc`).
- Not done: opening the file in Excel or Google Sheets, and a real browser download. The Definition of Done manual check stays open.

**Accepted:** Fixing the session ownership instead of relying on the shared-connection tests passing.
**Changed:** Route handler, service loop, test file.
**Rejected:** Ticking the Excel/Sheets checkbox.
**Why:** A box is ticked only when a test or documented manual check verifies it.
