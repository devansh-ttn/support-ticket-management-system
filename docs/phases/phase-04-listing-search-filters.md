# Phase 4 – Listing, Search & Filters

| | |
|---|---|
| **Status** | Implemented on the working tree, not committed or merged. Backend (268 tests, 99% coverage), frontend (60 tests), lint and types pass. Comment count was added in Phase 5. Not done: the HTTP-level p95 on 100k rows (only DB-level `EXPLAIN ANALYZE` was run), manual 360/768/1280px browser checks, CI and merge. |
| **Depends on** | Phase 3 |
| **Branch** | `phase-4-listing` |
| **Requirements covered** | FR-20, FR-21, FR-28, NFR-5 |

## Goal
Users can browse their tickets (agents and admins, all tickets) with pagination, text search and status and priority filters, all within the visibility scope.

## Scope
**In scope:** list endpoint, query object, indexes, list UI with URL-synced state and header search.
**Out of scope:** stats (Phase 7), CSV (Phase 8), cursor pagination, custom sort options.

## Tasks
### Backend
- [x] `TicketFilter` and `Page` value objects. Query-param model: `page` (≥ 1), `pageSize` (default 50, **capped at 100**), `search`, `status`, `priority` (repeated or comma-separated)
- [x] Repository `list(scope, filter, page)` returning items and total. Default order `created_at desc` with `id` tie-breaker
- [x] Search on title and description with `ILIKE`. Escape `%` and `_`. Migration adds `pg_trgm` and GIN trigram indexes
- [x] Service applies visibility scope **before** filters
- [x] `GET /api/v1/tickets` returns `data: [...]` and `meta {page, pageSize, total, totalPages}`
- [x] Include comment count in list items without N+1 (aggregate join). Added in Phase 5 as a correlated count subquery in the same statement (`test_comments_api.py::test_comment_count_on_detail_list_and_after_comment`; `test_ticket_listing.py::test_listing_uses_a_constant_number_of_queries` still passes)
### Frontend
- [x] Ticket list page: table on desktop and cards on small screens (initial pass)
- [x] Debounced header search box, status and priority filter bar, pagination
- [x] State kept in the URL query string, restored on reload and back/forward
- [x] Skeleton, empty and error states. `keepPreviousData` to avoid flicker
### Tests
- [x] Pagination edges (first, last, beyond last, `pageSize` 0/negative → 422, 500 → capped to 100)
- [x] Empty result returns correct meta
- [x] Scope isolation with filters and search
- [x] Wildcard escaping. Multi-value filters. Stable ordering
- [x] Query-count guard against N+1
- [x] Frontend: debounce, URL sync, pagination

## API / Schema Changes
`GET /tickets` query contract. Migration for `pg_trgm` and indexes.

## Risks & Notes
- Check `EXPLAIN` on 100k seeded rows (dev script) before closing. Done once with a throwaway database (not committed as a script); see the Definition of Done line.
- `status` and `priority` are accepted repeated (`?status=a&status=b`) or comma-separated. Unknown values return 422 with a `{field, message}` entry. `pageSize` above 100 is clamped to 100; 0, negative or non-numeric returns 422. `search` is trimmed and limited to 100 characters (a decision of this phase; `requirements.md` sets no limit).
- `GET /tickets` returns a `PagedEnvelope` (`data` list plus `meta`), separate from `Envelope` so other responses do not gain a `meta: null`.
- Frontend: the home route (`AppShell`) now hosts the list, and the header search box navigates to `/` with `?search=`. Filter and page changes are history entries; search typing replaces the entry so back/forward does not step through every keystroke.

## Definition of Done
- [ ] All listing acceptance criteria ticked
- [ ] p95 < 300 ms on 100k tickets in the local check. DB level only: on 100k generated rows `EXPLAIN ANALYZE` gave 0.03 ms for the default page, 0.08 ms for status + priority, 2.9 ms for a search page and 83 ms for the search `count(*)` (sequential scan on a common term). No HTTP p95 was measured
- [x] Invalid params return 422 with field details
- [ ] Lint, types, tests, CI green. PR merged
