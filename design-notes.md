# Design Notes

## Architecture Overview
The system follows a classic layered full-stack design:

```text
React (Vite)  ──HTTP/JSON──►  FastAPI routers  ──►  Services  ──►  Async SQLAlchemy  ──►  PostgreSQL
     │                              │                  │
  Axios / RQ                   Pydantic v2        State machine
```

- **Backend** owns business rules (especially status transitions).
- **Frontend** is a thin interactive client: forms, filters, detail panes, and error surfacing.
- **Database** enforces referential integrity; enums constrain priority/status domains.

## Backend Design Decisions

### Layering
| Layer | Duty |
|-------|------|
| `api/` | HTTP parsing, dependency injection, status codes |
| `schemas/` | Pydantic v2 validation and serialization |
| `services/` | Business rules, orchestration, state machine |
| `models/` | SQLAlchemy ORM mapping |
| `db/` | Async engine/session lifecycle |
| `core/` | Settings, logging, shared exceptions |

### Acting User Strategy
Phase 3 implementation uses explicit `created_by_id` on create/comment bodies and `created_by_id` on CSV export (and optional list filter), referencing seeded users. No OAuth/JWT. Earlier drafts used an `X-User-Id` header; that may be restored later if the contract is re-aligned.

### State Machine Placement
Centralize transitions in `services/state_machine.py`:
- Pure function / table lookup for allow-list (`ALLOWED_TRANSITIONS`).
- `validate_status_transition` raises `HTTPException` 422 with detail
  `Invalid transition from {current} to {new}`.
- Global HTTP handler maps those to `code: INVALID_STATE_TRANSITION`.

### Update vs Status Endpoints
Separating `PATCH /tickets/{id}` (fields) from `PATCH /tickets/{id}/status` avoids accidental status overwrites and makes transition validation obvious at the API boundary.

### CSV Export
`csv.DictWriter` builds the document in the ticket service; the router returns `StreamingResponse` with `text/csv` and `Content-Disposition`. Filter strictly by `created_by_id`.

## Frontend Design Decisions

### Page Map
1. **Ticket List** — table/list with status, priority, and search controls; link to detail; create CTA.
2. **Create Ticket** — form with user selector for assignee; acting user selector for demo identity.
3. **Ticket Detail** — editable fields, status transition control (only legal next states enabled), comment thread + composer, export entry point from list/header for “my tickets”.

### State Handling
Every async interaction exposes:
- Loading indicator
- Success feedback (toast or inline)
- Error message (including 422 transition detail)

### Styling
Tailwind utility-first, mobile-first. Prefer clear hierarchy over decorative chrome. Lucide icons for actions (search, plus, send, download).

## Cross-Cutting Concerns
| Concern | Approach |
|---------|----------|
| Validation | Pydantic on input; HTML + client checks for UX only |
| Errors | Consistent JSON `detail` / `code`; frontend maps to UI |
| Logging | `structlog` for invalid transitions and 5xx |
| Config | pydantic-settings from env; root `.env.example` for Compose; backend `.env.example` for host UV |
| Tooling | UV (`pyproject.toml` / `uv.lock`); Docker Compose for Postgres + API + React |
| Migrations | Alembic via Compose entrypoint or `uv run alembic`; notes under `database/` |

## Alternatives Considered
| Option | Decision | Rationale |
|--------|----------|-----------|
| Sync SQLAlchemy | Rejected | Project standard is async + `asyncpg` |
| Status on PATCH | Rejected | Weakens state-machine clarity |
| Full auth system | Deferred | Out of assessment scope; seeded users suffice |
| Soft-deleted comments | Rejected | YAGNI; append-only comments |

## Open Implementation Details (Resolved for Planning)
- IDs: UUID primary keys.
- Search: `ILIKE` on title/description with optional `pg_trgm` indexes.
- Pagination: `skip`/`limit` on list endpoint.
- Default priority: `MEDIUM`; default status: `OPEN`.
