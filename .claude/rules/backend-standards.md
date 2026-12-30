---
paths:
  - "apps/api/**"
---

# Backend standards

## Layering (checked by an import-lint/AST test)
- `routers -> services -> repositories -> models`, one direction only.
- Routers: HTTP and validation only. No business logic, no queries.
- Services: business rules, RBAC, state machine. They take a typed `Actor` (id, role) and never import Litestar request objects.
- Repositories: SQLAlchemy queries only. No authorization logic. Use the query-object pattern (`TicketFilter`, pagination).
- Pydantic schemas are separate from ORM models. Reject unknown body fields. Trim strings and reject whitespace-only.
- Status transitions live in one pure, table-driven domain module.
- OpenAPI naming: every controller sets `tags` to one Title Case name (`Auth`, `Health`, `Tickets`, `Users`) so endpoints group by router. Every handler has a Title Case `summary` and documents its error responses, so the spec is complete and consistent. Wire error `code` values stay `UPPER_SNAKE_CASE` (see Errors).

## Errors
- Raise domain exceptions in services (`NotFoundError`, `ForbiddenError`, `InvalidStatusTransitionError`, `TicketNotEditableError`, ...). Global handlers map them to HTTP.

| Situation | Status | Code |
|---|---|---|
| Validation | 422 | `VALIDATION_ERROR` (each field in `details`) |
| Bad/expired token, bad refresh | 401 | `UNAUTHENTICATED` (login: `INVALID_CREDENTIALS`) |
| Role not permitted, assignee role `user` | 403 | `FORBIDDEN` |
| Missing or invisible ticket | 404 | `NOT_FOUND` ("Ticket not found", no leak); missing assignee: "Assignee not found" |
| Invalid transition | 400 | `INVALID_STATUS_TRANSITION` (details: from, to, allowed) |
| Edit of terminal ticket | 409 | `TICKET_NOT_EDITABLE` |
| User create/update/delete stubs | 501 | `NOT_IMPLEMENTED` |
| Unexpected | 500 | `INTERNAL_ERROR` (no stack trace or SQL) |
| 404/405/429 | | enveloped too |

## Response envelope and conventions
- Success: `{ "success": true, "data": ..., "meta"?: ... }`. Failure: `{ "success": false, "error": { "code", "message", "details" } }`. Never return a bare body. CSV is the only exception, and its errors still use the envelope.
- JSON and query params are camelCase through Pydantic aliases (`pageSize`, `assignedToId`); Python code stays snake_case.
- Pagination meta: `page`, `pageSize`, `total`, `totalPages`. Default `pageSize` 50, capped at 100 (not an error). Path ids must be UUIDs (422, not 500).
- Every response carries `X-Request-ID` (echo a valid inbound one, else generate). Log with **structlog** only (no `print`, no ad-hoc `logging.getLogger` calls in app code; get loggers via `structlog.get_logger()`). Bind the request id with `structlog.contextvars`, emit JSON in production, and include the id in error bodies. Redact secrets, tokens, passwords and cookies.
- Register `/tickets/stats` and `/tickets/export` before `/tickets/{id}`.
- Visibility: users see tickets they created or are assigned to; agents and admins see all. Filters and stats stay inside that scope.

## Migrations
- Alembic only. Never edit a migration once applied or merged. Add a new revision to change the schema.
- Every migration is reversible (tested up, down, up) and reviewed for locking. Models and migrations must have no drift (`alembic check`).
- Migrations auto-upgrade on startup. Seeding is idempotent.
