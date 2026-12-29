# Phase 4 – Listing, Search & Filters

| | |
|---|---|
| **Status** | Not started |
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
- [ ] `TicketFilter` and `Page` value objects. Query-param model: `page` (≥ 1), `pageSize` (default 50, **capped at 100**), `search`, `status`, `priority` (repeated or comma-separated)
- [ ] Repository `list(scope, filter, page)` returning items and total. Default order `created_at desc` with `id` tie-breaker
- [ ] Search on title and description with `ILIKE`. Escape `%` and `_`. Migration adds `pg_trgm` and GIN trigram indexes
- [ ] Service applies visibility scope **before** filters
- [ ] `GET /api/v1/tickets` returns `data: [...]` and `meta {page, pageSize, total, totalPages}`
- [ ] Include comment count in list items without N+1 (aggregate join)
### Frontend
- [ ] Ticket list page: table on desktop and cards on small screens (initial pass)
- [ ] Debounced header search box, status and priority filter bar, pagination
- [ ] State kept in the URL query string, restored on reload and back/forward
- [ ] Skeleton, empty and error states. `keepPreviousData` to avoid flicker
### Tests
- [ ] Pagination edges (first, last, beyond last, `pageSize` 0/negative → 422, 500 → capped to 100)
- [ ] Empty result returns correct meta
- [ ] Scope isolation with filters and search
- [ ] Wildcard escaping. Multi-value filters. Stable ordering
- [ ] Query-count guard against N+1
- [ ] Frontend: debounce, URL sync, pagination

## API / Schema Changes
`GET /tickets` query contract. Migration for `pg_trgm` and indexes.

## Risks & Notes
- Check `EXPLAIN` on 100k seeded rows (dev script) before closing.

## Definition of Done
- [ ] All listing acceptance criteria ticked
- [ ] p95 < 300 ms on 100k tickets in the local check
- [ ] Invalid params return 422 with field details
- [ ] Lint, types, tests, CI green. PR merged
