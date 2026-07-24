# Requirements Analysis

## 1. Problem Statement
Internal support teams need a lightweight system to track customer or operational issues from intake through resolution. The Support Ticket Management System provides authenticated ticket operations, threaded comments, searchable/filterable lists, CSV export of self-created tickets, a strict lifecycle state machine, and role-based access control (RBAC) so tickets move through well-defined statuses only by authorized principals.

## 2. Actors
| Actor | Description |
|-------|-------------|
| ADMIN | Full system access: user CRUD, all tickets, priority/assignee/status changes, comments. |
| AGENT | View all tickets; update assignee/status; add comments; list users for assignment. |
| USER | Create tickets; view/update own tickets; comment on own tickets; export own CSV. |
| System | Enforces JWT auth, password verification, validation, persistence, state transitions, and RBAC. |

> **Authentication is a core capability.** Clients obtain a JWT via `POST /api/v1/auth/login` and send `Authorization: Bearer <token>` on protected routes. Ticket/comment authorship is taken from the JWT principal (`sub` = user UUID)—not from spoofable request headers.

## 3. Core Capabilities (Implemented)

### Auth & Authorization (Core)
| Capability | Status |
|------------|--------|
| Password hashing (bcrypt) | Implemented |
| JWT access tokens (HS256, `sub` + `exp`) | Implemented |
| OAuth2 form + JSON login | Implemented |
| `GET /auth/me` current user | Implemented |
| RBAC roles `ADMIN` \| `AGENT` \| `USER` | Implemented |
| Route protection via `get_current_user` / `RequireRole` | Implemented |
| Admin-only user create/update | Implemented |
| Staff-only user directory (assignment dropdowns) | Implemented |

## 4. Functional Requirements

### FR-1: Authentication & Identity
- The system SHALL authenticate users with email + password.
- Passwords SHALL be stored only as bcrypt hashes (`hashed_password`); never returned by the API.
- Successful login SHALL return `{ access_token, token_type: "bearer" }`.
- `GET /api/v1/auth/me` SHALL return the authenticated user profile when a valid Bearer token is presented.
- Inactive users (`is_active=false`) SHALL NOT obtain tokens or access protected routes.
- Missing/invalid/expired tokens SHALL yield HTTP **401**.

### FR-2: User Directory & Admin User Management
- ADMIN and AGENT SHALL list users for assignment dropdowns (`GET /api/v1/users`).
- ADMIN SHALL create users (`POST /api/v1/users`) with hashed passwords and assigned roles.
- ADMIN SHALL get/update a user by id (`GET`/`PATCH /api/v1/users/{id}`), including role and `is_active`.
- USER role SHALL receive **403** when listing or mutating users.
- Each public user resource SHALL include: `id`, `name`, `email`, `role`, `is_active` (never `hashed_password`).

### FR-3: Ticket Creation
- An authenticated user SHALL create a ticket with `title`, `description`, `priority`, and optional `assigned_to_id`.
- On creation, status SHALL be `OPEN`.
- `created_by_id` SHALL be set from the JWT principal (not the request body).
- `created_at` and `updated_at` SHALL be set by the system.

### FR-4: Ticket Listing & Filtering
- Authenticated users SHALL list tickets with optional filters: `status`, `priority`, `search` (title/description).
- USER role SHALL only see tickets they created.
- ADMIN/AGENT SHALL see all tickets; optional `created_by_id` filter supported for staff.
- Unauthenticated list requests SHALL return **401**.

### FR-5: Ticket Detail
- Authenticated users SHALL retrieve a ticket by `id` when visibility rules allow (own ticket or staff).
- Unknown id → **404**; unauthorized visibility → **403**.

### FR-6: Ticket Update
- Authenticated users SHALL update mutable fields: `title`, `description`, `priority`, `assigned_to_id` when visibility allows.
- Status SHALL NOT change via general PATCH; use the dedicated status endpoint.
- `updated_at` SHALL refresh on successful update.

### FR-7: Status Transitions (State Machine + RBAC)
- Status changes SHALL use `PATCH /api/v1/tickets/{id}/status`.
- Allowed transitions:
  - `OPEN` → `IN_PROGRESS`
  - `IN_PROGRESS` → `RESOLVED`
  - `RESOLVED` → `CLOSED`
  - `OPEN` → `CANCELLED`
  - `IN_PROGRESS` → `CANCELLED`
- Callers MUST be ADMIN, AGENT, or the ticket creator; otherwise **403**.
- Illegal transitions SHALL return HTTP **422** with a clear error payload.
- Terminal states (`CLOSED`, `CANCELLED`) SHALL have no outbound transitions.

### FR-8: Comments
- Authenticated users SHALL add comments with a non-empty `message` when they can view the ticket.
- `created_by_id` SHALL be set from the JWT principal.
- Comments SHALL be immutable after creation (no edit/delete in scope).

### FR-9: CSV Export
- Authenticated users SHALL export tickets they created (`created_by_id` = current user) as CSV.
- Export SHALL NOT accept a client-supplied owner id (scoped to JWT user).

## 5. Entity Definitions

### 5.1 User
| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | UUID PK | Required, unique | Surrogate key |
| `name` | string | Required, non-empty | Display name |
| `email` | string | Required, unique, indexed | Login identity |
| `hashed_password` | string | Required | bcrypt hash; never in API responses |
| `role` | enum | `ADMIN`, `AGENT`, `USER` (default `USER`) | RBAC role |
| `is_active` | boolean | Default `true` | Inactive users cannot login |
| `created_at` | timestamptz | Required, system-set | Creation timestamp |

Seeded default accounts exist for local testing (see README). Admin may also create users at runtime.

### 5.2 Ticket
| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | UUID PK | Required, unique | Surrogate key |
| `title` | string | Required, 1–200 chars | Short summary |
| `description` | text | Required, non-empty | Full problem statement |
| `priority` | enum | `LOW`, `MEDIUM`, `HIGH`, `URGENT` | Default `MEDIUM` |
| `status` | enum | `OPEN`, `IN_PROGRESS`, `RESOLVED`, `CLOSED`, `CANCELLED` | Default `OPEN` |
| `assigned_to_id` | User FK (nullable) | Must reference existing user when set | Current assignee |
| `created_by_id` | User FK | Required | From JWT principal |
| `created_at` | timestamptz | Required, system-set | Creation timestamp |
| `updated_at` | timestamptz | Required, system-set | Last mutation timestamp |

### 5.3 Comment
| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | UUID PK | Required, unique | Surrogate key |
| `ticket_id` | Ticket FK | Required, cascade on ticket delete | Parent ticket |
| `message` | text | Required, non-empty | Comment body |
| `created_by_id` | User FK | Required | From JWT principal |
| `created_at` | timestamptz | Required, system-set | Creation timestamp |

## 6. Non-Functional Requirements

### NFR-1: Performance
- List and filter endpoints SHOULD return within interactive latency for seed-scale data (< 500 ms locally).
- Indexes SHALL support status, priority, ownership, and text-search access patterns.

### NFR-2: Reliability & Correctness
- State transitions MUST be enforced in the service layer (not only the UI).
- Database constraints MUST protect referential integrity for FKs.

### NFR-3: Maintainability
- Backend modules MUST follow layered architecture: `api` → `services` → `models`/`db`.
- Functions SHOULD stay under 30 lines with cyclomatic complexity under 5.
- Pydantic v2 schemas MUST validate all external inputs/outputs.

### NFR-4: Security & Configuration
- No credentials in source control; seed passwords documented only as local/dev defaults.
- JWT `SECRET_KEY` via environment (`.env` / `.env.example`).
- Passwords hashed with bcrypt; tokens signed HS256 with explicit `exp`.
- CORS and configuration via `.env` / `.env.example`.
- Input validation on all mutating endpoints; RBAC on privileged routes.

### NFR-5: Observability
- Structured logging (e.g. `structlog`) for request failures and invalid transitions.
- Clear HTTP error bodies for client handling (401 / 403 / 422).

### NFR-6: Testability
- Async pytest coverage for valid/invalid state transitions.
- Auth/JWT and RBAC integration tests (login, `/me`, 401/403 policies).
- API contract tests for list/filter/create/update/comment/export happy paths.

### NFR-7: Usability
- Frontend SHOULD surface loading, success, and error states for every async action.
- Invalid transition errors MUST be visible and actionable in the UI.
- Frontend JWT interceptor / ProtectedRoute may lag backend auth (tracked as follow-up).

## 7. Out of Scope
- Public self-registration (create user is Admin-only)
- Refresh tokens / OAuth social login
- Attachments / file uploads
- Email/Slack notifications
- Soft-delete or comment editing
- Real-time websockets
- Multi-tenant isolation

## 8. Success Criteria Summary
- Users authenticate with JWT; passwords stored hashed
- RBAC enforces ADMIN / AGENT / USER route policies
- Tickets creatable, listable, filterable, updatable, and viewable per role
- Status changes obey the state machine with 422 on violations and 403 when unauthorized
- Comments attach to tickets with JWT authorship
- CSV export returns tickets created by the authenticated user
- Assessment artifacts remain synchronized with implementation
