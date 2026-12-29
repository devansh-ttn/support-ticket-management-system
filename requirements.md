# Requirements – Support Ticket Management System

## 1. Purpose & Understanding
A full-stack helpdesk where **users** raise tickets, **agents** work and resolve them, and **admins** oversee the queue and team. Tickets follow a defined lifecycle (`open → in_progress → resolved → closed`, with `cancelled` as an alternate terminal state). The backend is the source of truth for authorization, validation and state transitions. The frontend provides a responsive dashboard with list and Kanban views, search and filters, comments and export.

The project ships incrementally in Phases 0–10, and every phase leaves the app runnable and testable. Production readiness (Docker, CI, structured errors and logging, coverage gate) is part of the deliverable.

## 2. Decisions Locked In
| Topic | Decision |
|---|---|
| Layout | `apps/api` (Litestar), `apps/web` (React), root infra files. pnpm for the frontend, uv for the backend |
| Database | PostgreSQL 18. **pgVector is dropped** (no feature needs it) |
| Token transport | Access JWT in SPA memory. Refresh token in an `httpOnly; Secure; SameSite=Strict` cookie scoped to `/api/v1/auth`. Refresh tokens rotate and are stored hashed |
| State machine | As in FR-16 (no backward moves) |
| API | REST at `/api/v1`, camelCase query params (`pageSize`) |

Items marked **(Assumption)** are not in the brief and are open to change.

## 3. Tech Stack
- **Frontend:** React, Vite, TypeScript (strict), TailwindCSS, shadcn/ui, React Router, TanStack Query, `@dnd-kit`. Tests: Vitest + Testing Library + MSW.
- **Backend:** Python 3.13, Litestar, uv, Pydantic v2, SQLAlchemy 2 (async), Alembic, **structlog** (structured logging). Tests: pytest, pytest-asyncio, pytest-cov.
- **Tooling:** Docker Compose, Ruff, ESLint 9 (flat config), pre-commit, GitHub Actions **(Assumption)**.

## 4. Architecture (NFR-1)
```
routers (HTTP, validation) → services (business rules, RBAC, state machine)
        → repositories (SQLAlchemy queries) → models (ORM)
```
- Routers hold no business logic or queries. Services take a typed `Actor` (id, role) and never import Litestar request objects. Repositories hold no authorization logic.
- Pydantic schemas are separate from ORM models.
- Domain exceptions (`NotFoundError`, `ForbiddenError`, `InvalidStatusTransitionError`, `TicketNotEditableError`, …) are raised in services and mapped to HTTP by global handlers.
- Frontend: feature folders, a thin typed API client, TanStack Query for server state, an auth context for the in-memory token.

## 5. Functional Requirements

### 5.1 Authentication & Users
| ID | Requirement |
|---|---|
| FR-1 | Users can register with name, email and password. New accounts always get role `user`. |
| FR-2 | Users can log in and receive JWT access and refresh tokens. |
| FR-3 | Users can refresh tokens (with rotation), log out (the session is invalidated server-side) and fetch their profile (`GET /auth/me`). |
| FR-4 | The system seeds default admin, agent and user accounts for development and demo. |
| FR-5 | Admins can list all users (`GET /users`). |
| FR-6 | Admins and agents can fetch a user by ID (`GET /users/{id}`). |
| FR-7 | Any authenticated user can list team members (agents and admins) for the assignment UI (`GET /users/team`). |
| FR-8 | User create, update and delete endpoints exist as stubs returning `501 NOT_IMPLEMENTED` (deferred). |

Session details: sessions persist in a `sessions` table. Only a hash of the refresh token is stored. Reusing a rotated refresh token revokes the whole family. Access TTL 15 min, refresh TTL 7 days (configurable). Passwords use argon2id. Deactivated users cannot log in **(Assumption)**.

### 5.2 Roles & RBAC
RBAC is enforced **in the service layer**.

| Action | user | agent | admin |
|---|---|---|---|
| Create ticket | ✔ | ✔ | ✔ |
| View ticket | created or assigned | all | all |
| Edit title, description, priority (non-terminal) | tickets they created **(Assumption)** | ✔ | ✔ |
| Change status | ✘ (403) | ✔ | ✔ |
| Assign / reassign / unassign | ✘ (403) | ✔ | ✔ |
| Comment | on visible tickets | ✔ | ✔ |
| `GET /users` | ✘ | ✘ | ✔ |
| `GET /users/{id}` | ✘ | ✔ | ✔ |
| `GET /users/team` | ✔ | ✔ | ✔ |
| Kanban UI | ✘ | ✔ | ✔ |
| Delete ticket | ✘ | ✘ | ✔ **(Assumption, see §9)** |

### 5.3 Tickets – CRUD & Visibility
| ID | Requirement |
|---|---|
| FR-9 | Any authenticated user can create a ticket with title, description and priority. New tickets start as `open` and are unassigned. |
| FR-10 | Users can view ticket detail including comment count and metadata. |
| FR-11 | Users can update title, description and priority on tickets they are allowed to edit. |
| FR-12 | **Users** see only tickets they created or are assigned to. |
| FR-13 | **Agents and admins** see all tickets. |
| FR-14 | Tickets in terminal states (`closed`, `cancelled`) cannot be edited (title, description, priority, assignment). |

Fields: `id` (UUID), `title` (3–200), `description` (1–5000), `priority` (`low|medium|high|urgent`, default `medium`), `status`, `creatorId`, `assignedToId` (nullable), `createdAt`, `updatedAt`.

### 5.4 Tickets – Workflow & Assignment
| ID | Requirement |
|---|---|
| FR-15 | Only agents and admins can change ticket status. |
| FR-16 | Transitions follow the server-enforced state machine below. |
| FR-17 | Invalid transitions return `400 INVALID_STATUS_TRANSITION`. |
| FR-18 | Only agents and admins can assign or reassign tickets. |
| FR-19 | Assignees must be agents or admins. Unassign is allowed (`assignedToId: null`). |

| From | Allowed to |
|---|---|
| open | in_progress, cancelled |
| in_progress | resolved, cancelled |
| resolved | closed, cancelled |
| closed | — (terminal) |
| cancelled | — (terminal) |

- Same-status update (e.g. `open → open`) is allowed as a no-op.
- Skipping states (e.g. `open → closed`) and any move out of a terminal state are rejected.
- Transition rules live in one pure, table-driven domain module.
- Concurrent updates: last write wins. There is no optimistic locking in v1.
- UI display labels: `resolved` is shown as "Pending" and `closed` as "Completed". API enum values stay unchanged **(per brief; confirm with the product owner)**.

### 5.5 Tickets – Listing, Search & Export
| ID | Requirement |
|---|---|
| FR-20 | List tickets with pagination (`page`, `pageSize`). Default `pageSize` is 50 and it is capped at 100. |
| FR-21 | Filter by `status`, `priority` and free-text `search` (server-side). |
| FR-22 | `GET /tickets/stats` returns total count and breakdown by status and priority. |
| FR-23 | Users can export a CSV of tickets **they created** (`GET /tickets/export`). |

- A `pageSize` above 100 is capped to 100 (not an error). Empty results return an empty list with correct pagination meta.
- `search` matches title and description, case-insensitive (`ILIKE`, wildcards escaped, trigram index).
- Filters apply inside the visibility scope. Default order: newest first.
- Stats are computed over the actor's visible tickets **(Assumption)**.
- Export applies to **created-by-me only, for every role**, including agents and admins. It does not include tickets that are only assigned. A user with no tickets gets a valid CSV with headers only.
- CSV: UTF-8 BOM, RFC 4180 quoting, streamed, and cells starting with `= + - @` are neutralised. The response is `text/csv` with `Content-Disposition: attachment`. Errors still use the envelope. `/tickets/stats` and `/tickets/export` are registered before `/tickets/{id}`.

### 5.6 Comments
| ID | Requirement |
|---|---|
| FR-24 | Users with visibility to a ticket can list its comments. |
| FR-25 | Users with visibility to a ticket can add comments. |

- Comments are append-only (no edit or delete). Body is 1–2000 chars, ordered oldest first, paginated.
- A ticket the user can't see returns `404 Ticket not found`.
- Commenting on terminal tickets is **allowed** (the brief restricts only edits in FR-14) **(Assumption; open question 5)**.

### 5.7 Frontend / UX
| ID | Requirement |
|---|---|
| FR-26 | Login and register pages. Dashboard and ticket routes are protected. |
| FR-27 | Dashboard shows a ticket list and Kanban with drag-and-drop status changes (admin and agent only). |
| FR-28 | Debounced header search and a filter bar wired to the list API. |
| FR-29 | Ticket create and detail pages with field-level validation. |
| FR-30 | Dark mode toggle with persisted preference (no flash on load). |
| FR-31 | Responsive layout with a mobile navigation drawer (usable from 360px). |
| FR-32 | Consistent error display (inline alerts, toasts) mapped from API error envelopes. |

Kanban: one column per status. Drop triggers the status endpoint with optimistic update, and rollback plus toast on rejection. Regular users get no drag affordance (the API would reject it anyway). Terminal cards can't be moved. Drag is keyboard-accessible. Also: skeletons, empty states, error boundary, accessible forms.

### 5.8 Operations
| ID | Requirement |
|---|---|
| FR-33 | `GET /health` (liveness) and `GET /health/ready` (DB check, 503 when the DB is down). |
| FR-34 | Schema is managed by Alembic. Migrations auto-upgrade on backend startup. |
| FR-35 | `docker compose up --build` starts Postgres, backend and frontend with hot reload. |

## 6. API Conventions (NFR-2, NFR-4)
- Success: `{ "success": true, "data": ..., "meta"?: ... }`. Failure: `{ "success": false, "error": { "code", "message", "details" } }`.
- Every response carries `X-Request-ID` (a valid inbound value is honoured, else generated). It is logged and included in error bodies.
- Error codes and statuses:

| Situation | Status | Code |
|---|---|---|
| Validation failure | 422 | `VALIDATION_ERROR` |
| Missing, expired or invalid token / bad refresh / logged-out session | 401 | `UNAUTHENTICATED` (login failure: `INVALID_CREDENTIALS`) |
| Role not permitted (status change, assign, user listing…) | 403 | `FORBIDDEN` |
| Ticket not visible or missing / comment on invisible ticket | 404 | `NOT_FOUND` ("Ticket not found", no information leak) |
| Assignee does not exist | 404 | `NOT_FOUND` ("Assignee not found") |
| Assignee has role `user` | 403 | `FORBIDDEN` |
| Invalid status transition | 400 | `INVALID_STATUS_TRANSITION` (details: from, to, allowed) |
| Edit of a terminal ticket | 409 | `TICKET_NOT_EDITABLE` **(Assumption on status/code)** |
| User create/update/delete stubs | 501 | `NOT_IMPLEMENTED` |
| Unexpected error | 500 | `INTERNAL_ERROR` (no stack trace or SQL leaked) |

## 7. Non-Functional Requirements
| ID | Requirement |
|---|---|
| NFR-1 | **Architecture:** clean architecture, business rules in services (§4). |
| NFR-2 | **API contract:** REST at `/api/v1`, envelope as in §6. |
| NFR-3 | **Security:** JWT signed with `SECRET_KEY`, hashed passwords, server-side RBAC, no secrets in source control, auth rate limiting, CORS allow-list. |
| NFR-4 | **Observability:** `X-Request-ID` on responses. All backend logging goes through **structlog** (JSON in production, console renderer in dev). Each log line carries the request id (bound via `structlog.contextvars`), plus method, path, status and duration for requests. Secrets, tokens, passwords and cookies are redacted. Stdlib and Litestar/uvicorn logs are routed through structlog. |
| NFR-5 | **Performance:** paginated list API, debounced frontend search, default page size 50 (cap 100). Indexes on status, priority, assignee, creator, created_at. |
| NFR-6 | **Reliability:** Postgres healthcheck in Compose. Readiness reports DB connectivity. |
| NFR-7 | **Testability:** pytest integration tests, Vitest unit tests, parametrised state-machine tests. |
| NFR-8 | **Quality gate:** backend coverage ≥ 70%. Ruff and ESLint on commit and push (pre-commit/pre-push) and in CI. |
| NFR-9 | **Deployability:** multi-stage Docker images, production backend as non-root, CI runs lint, tests and Docker build. |
| NFR-10 | **Maintainability:** conventional commits, one branch per phase, PR template with acceptance criteria, Cursor rules/skills for consistency. |
| NFR-11 | **Usability:** accessible shadcn/ui components, clear status labels mapped to API enum values (WCAG 2.1 AA target). |

## 8. Assumptions (from the brief)
1. Single tenant. 2. Email unique (case-insensitive), no OAuth. 3. English only. 4. No real-time notifications (TanStack Query refresh). 5. CSV export covers only tickets created by the current user. 6. Admin user CRUD is stubbed (`501`), implemented later. 7. Only `agent` and `admin` can be assignees. 8. Comments are append-only. 9. Seed users and password come from env (`SEED_USERS`, `SEED_USER_PASSWORD`). 10. Incremental phases, with Docker as the primary runtime.

My additions: password policy min 8 chars with a letter and a digit (max 128). Open self-registration. Users can edit only tickets they created. Terminal edit error is 409.

## 9. Open Questions for the Product Owner
1. Should a regular user see tickets assigned to them but not created by them? *(Now: yes.)*
2. Are "Pending" (resolved) and "Completed" (closed) the intended customer-facing labels?
3. Can regular users cancel their own open tickets? *(Now: no, only agents and admins change status.)*
4. Should agents and admins export all visible tickets rather than only their own? *(Now: own only.)*
5. Can users comment after a ticket is closed or cancelled? *(Now: yes.)*
6. Is a stricter password policy needed?
7. Open self-registration in production, or invite-only?
8. Is an audit trail of status and assignment changes required?
9. Are attachments in scope later?
10. Are SLAs or due dates needed?
11. Are email or in-app notifications needed?
12. Priorities and fields for full admin user CRUD?
13. **Not in the brief:** should admins be able to delete tickets? *(Now: yes, admin only, hard delete cascading to comments. The original requirement said "CRUD".)*

## 10. Edge Cases
| Area | Edge case | Expected behaviour |
|---|---|---|
| State machine | Skip states (`open → closed`) | 400 `INVALID_STATUS_TRANSITION` |
| State machine | Same status (`open → open`) | Allowed, no-op |
| State machine | Move out of a terminal state | Rejected |
| Editing | Edit title, description, priority or assignee on a closed or cancelled ticket | `TicketNotEditableError` |
| Authorization | User changes status | 403 |
| Authorization | User assigns a ticket | 403 |
| Authorization | User views another user's ticket (not assigned) | 404 "Ticket not found" |
| Assignment | Non-existent assignee | 404 "Assignee not found" |
| Assignment | Assignee has role `user` | 403 |
| Assignment | Assign on a terminal ticket | Not-editable error |
| Listing | `pageSize` > 100 | Capped at 100 |
| Listing | No matches | Empty list with correct meta |
| Comments | Comment on an invisible ticket | 404 "Ticket not found" |
| Auth | Expired access token | 401, the client refreshes or re-logs in |
| Auth | Invalid refresh token or logged-out session | 401 |
| Export | No created tickets | Valid CSV, headers only |
| Concurrency | Two agents drag the same card to different columns | Last write wins |
| Kanban | Regular user drags a card | No drag offered in the UI. The API rejects it |
| DB | Postgres not ready at startup | Readiness fails until the DB is up |
| Users admin | POST/PATCH/DELETE user | 501 `NOT_IMPLEMENTED` |

## 11. Out of Scope (v1)
Attachments, notifications, SLAs, audit-log UI, comment edit/delete, password reset, email verification, OAuth/SSO, i18n, websockets, semantic search.
