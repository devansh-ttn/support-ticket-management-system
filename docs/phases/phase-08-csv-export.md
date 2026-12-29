# Phase 8 – CSV Export

| | |
|---|---|
| **Status** | Not started |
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
- [ ] `TicketRepository.stream(creator_id, batch_size)` (tickets **created by** the caller only) using keyset batches or a server-side cursor
- [ ] `csv_writer` utility: header row, RFC 4180 quoting, UTF-8 BOM, `\r\n`, injection guard (`= + - @`, tab and CR prefixes)
- [ ] `TicketService.export_csv(actor, filter)` returns an async iterator. Scope: created-by-me for every role, assigned-only tickets excluded
- [ ] `GET /api/v1/tickets/export`, registered **before** `/{id}` to avoid route clash. Streamed response with `Content-Type` and `Content-Disposition` headers
- [ ] Error before streaming starts → normal envelope
- [ ] Zero tickets → valid CSV with headers only
### Frontend
- [ ] "Export CSV" button on the list page (exports my created tickets)
- [ ] Download via authenticated fetch → Blob → anchor (the access token is in memory, so a plain link won't carry it)
- [ ] Loading and error toast states
### Tests
- [ ] Scope: any role exports only tickets they created
- [ ] Headers-only when empty
- [ ] Quoting of commas, quotes and newlines. BOM. Injection cases
- [ ] Streaming: 5k+ rows without building the full list (memory or batching assertion)
- [ ] Frontend: triggers download. Shows error on failure

## API / Schema Changes
One endpoint. No migration.

## Risks & Notes
- Excel opens a BOM file correctly. Injection prefix changes the cell value deliberately, so document it.
- Large exports hold a DB connection while streaming. Set a statement timeout and a max row cap (configurable).

## Definition of Done
- [ ] All CSV acceptance criteria ticked
- [ ] Opens correctly in Excel and Google Sheets (manual check, including non-ASCII text)
- [ ] Lint, types, tests, CI green. PR merged
