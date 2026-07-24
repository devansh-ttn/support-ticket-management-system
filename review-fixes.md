# Review Fixes

Summary of refactoring and defect fixes applied during final audit (2026-07-24).

## Backend
| Change | Why |
|--------|-----|
| `validate_status_transition` → `AppError` with structured `errors` | Reliable machine code; matches contract envelope; removes fragile `detail.startswith` in `main.py` |
| `TicketSummary` + list load without comments | Smaller list payloads; avoids async lazy-load hazards |
| ILIKE escape + nonempty search term | Correct filter semantics |
| `_csv_safe` for title/description | Mitigate spreadsheet formula injection |
| CSV media type includes `charset=utf-8` | Contract alignment |
| Comment create/list API test | Close AC-8 coverage gap |
| Test typing / unused import cleanup | Hygiene |

## Frontend
| Change | Why |
|--------|-----|
| Hide list when query errors | Avoid contradictory empty-state messaging |
| Debounced search (300ms) | Reduce API chatter |
| Honest “Showing N of total” label | Pagination honesty without full pager UI |
| `getBlobApiErrorMessage` for CSV | User-visible 400/404/422 details |
| Export tooltip clarifies ownership filter | UX clarity |
| Consolidated `TicketDetailPage` imports | Cleanup |

## Docs / ops
| Change | Why |
|--------|-----|
| README host + Compose step-by-step | Submission AC for setup completeness |
| AC-1 checked; submission artifacts finalized | Assessment checklist |
| `test-results.md` updated to 21 passed | Evidence |

## Not changed (intentional)
- No user CRUD APIs (seed-only).
- No auth layer beyond seeded identity fields.
- Status still cannot be changed via general `PATCH` fields.
