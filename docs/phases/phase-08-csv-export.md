# Phase 8 – CSV Export

| | |
|---|---|
| **Status** | Implemented; the manual Excel / Google Sheets check (incl. non-ASCII) was not run, and the export was exercised in tests only, not against a browser download |
| **Depends on** | Phase 4 |
| **Branch** | `phase-8-csv-export` |
| **Requirements covered** | FR-23 |

## Goal
A user can download the tickets they created as a safe, correctly formatted CSV, even for large sets.

## Scope
**In scope:** streaming endpoint, CSV writer, injection protection, export button.
**Out of scope:** other formats (XLSX, JSON), background or emailed exports, comment export.

## Tasks
### Backend
- [x] `TicketRepository.stream(creator_id, batch_size)` (tickets **created by** the caller only) using keyset batches or a server-side cursor _(`apps/api/tests/integration/test_ticket_export.py::test_streams_large_export_in_batches`, `::test_keyset_batches_do_not_skip_or_repeat_equal_timestamps`; also takes `ticket_filter`, `max_rows`, `statement_timeout_ms`)_
- [x] `csv_writer` utility: header row, RFC 4180 quoting, UTF-8 BOM, `\r\n`, injection guard (`= + - @`, tab and CR prefixes) _(`apps/api/tests/unit/test_csv_writer.py`; header row is written unguarded as trusted text)_
- [x] `TicketService.export_csv(actor, filter)` returns an async iterator. Scope: created-by-me for every role, assigned-only tickets excluded _(`apps/api/tests/integration/test_ticket_export.py::test_every_role_exports_only_tickets_it_created`)_
- [x] `GET /api/v1/tickets/export`, registered **before** `/{id}` to avoid route clash. Streamed response with `Content-Type` and `Content-Disposition` headers _(`apps/api/tests/integration/test_ticket_export.py::test_headers_and_content_type`, `::test_export_route_is_not_shadowed_by_ticket_id`; the handler owns its session because Litestar closes the injected one before a streamed body is sent)_
- [x] Error before streaming starts → normal envelope _(first chunk is read in the handler, so validation (`::test_invalid_filter_is_422_envelope`) and 401 (`::test_requires_authentication`) use the envelope; a database failure in the first batch takes the same path but has no dedicated test)_
- [x] Zero tickets → valid CSV with headers only _(`apps/api/tests/integration/test_ticket_export.py::test_zero_tickets_is_headers_only`)_
### Frontend
- [x] "Export CSV" button on the list page (exports my created tickets) _(`apps/web/src/features/tickets/ticket-list.test.tsx::export button downloads my tickets as CSV with the current filters`; exports with the list's current filters)_
- [x] Download via authenticated fetch → Blob → anchor (the access token is in memory, so a plain link won't carry it) _(same test; `apiDownload` in `apps/web/src/lib/api.ts`, with the single-flight 401 refresh)_
- [x] Loading and error toast states _(`ticket-list.test.tsx::export failure shows an error...`; no toast library, so an inline `role="alert"` and a disabled "Exporting…" button, as in Phases 6 and 7)_
### Tests
- [x] Scope: any role exports only tickets they created _(`apps/api/tests/integration/test_ticket_export.py::test_every_role_exports_only_tickets_it_created`)_
- [x] Headers-only when empty _(`apps/api/tests/integration/test_ticket_export.py::test_zero_tickets_is_headers_only`)_
- [x] Quoting of commas, quotes and newlines. BOM. Injection cases _(`apps/api/tests/unit/test_csv_writer.py`, `apps/api/tests/integration/test_ticket_export.py::test_quoting_and_injection_are_applied_to_cells`)_
- [x] Streaming: 5k+ rows without building the full list (memory or batching assertion) _(`apps/api/tests/integration/test_ticket_export.py::test_streams_large_export_in_batches`: 5200 rows, 6 queries, nothing held in the session after the first batch)_
- [x] Frontend: triggers download. Shows error on failure _(`ticket-list.test.tsx`, both export tests)_

## API / Schema Changes
One endpoint. No migration.

## Risks & Notes
- Excel opens a BOM file correctly. Injection prefix changes the cell value deliberately, so document it.
- Large exports hold a DB connection while streaming. Set a statement timeout and a max row cap (configurable).

## Definition of Done
- [x] All CSV acceptance criteria ticked (the three backend CSV lines; the frontend line is test-verified with a mocked download)
- [ ] Opens correctly in Excel and Google Sheets (manual check, including non-ASCII text)
- [ ] Lint, types, tests, CI green. PR merged

## Implementation notes
- Export columns: ID, Title, Description, Status, Priority, Created At, Updated At (ISO 8601). Open: the column set is not fixed by `requirements.md`.
- The export honours the list filters (`search`, `status`, `priority`) on top of the created-by-me scope, reusing the Phase 4 filter code. Pagination parameters do not apply.
- New settings (documented in `.env.example`): `EXPORT_MAX_ROWS` (default 100000) and `EXPORT_STATEMENT_TIMEOUT_MS` (default 30000). Keyset batches mean no connection is held on a server-side cursor between batches. The row cap has a service-level test; the setting is not exercised over HTTP.
- Neutralised cells get a leading `'`, so a ticket titled `=1+1` appears as `'=1+1` in the file. Intentional.
