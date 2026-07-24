# Acceptance Criteria

## AC-1: Repository Structure
- [x] Repository matches the required assessment layout (root artifacts, `ai-prompts/`, `tool-specific/cursor-workflow/`, `database/`, `src/backend/`, `src/frontend/`).
- [x] Lifecycle markdown artifacts exist and are well-formed (not empty stubs).

## AC-2: Authentication & Password Security
- [x] Passwords are stored only as bcrypt hashes (`hashed_password`); plaintext never persisted or returned.
- [x] `POST /api/v1/auth/login` accepts OAuth2 form (`username`/`password`) and JSON (`email`/`password`).
- [x] Valid credentials return HTTP **200** with `{ access_token, token_type: "bearer" }`.
- [x] Invalid credentials return HTTP **401**.
- [x] JWT access tokens use HS256 with explicit `sub` (user UUID) and `exp` claims.
- [x] `GET /api/v1/auth/me` returns the authenticated user for a valid Bearer token.
- [x] Missing or invalid Bearer tokens return HTTP **401** on protected routes.
- [x] Inactive users (`is_active=false`) cannot authenticate.

## AC-3: Role-Based Access Control (RBAC)
- [x] Supported roles: `ADMIN`, `AGENT`, `USER` (default `USER`).
- [x] FastAPI deps `get_current_user` and `RequireRole` enforce route protection.
- [x] `POST /api/v1/users` is Admin-only; Agent/User receive **403**.
- [x] `GET /api/v1/users` is Admin/Agent only; User receives **403**.
- [x] `GET`/`PATCH /api/v1/users/{id}` are Admin-only.
- [x] Ticket status changes require Admin, Agent, or ticket creator (else **403**).
- [x] USER list/detail visibility is scoped to self-created tickets.
- [x] Pytest covers auth login/JWT and RBAC 401/403/422 policy cases (`test_auth.py`, `test_rbac.py`).

## AC-4: Users (Seeded + Admin Management)
- [x] Seed data creates users with `id`, `name`, `email`, `hashed_password`, `role`, `is_active`.
- [x] Seed credentials documented for local testing (Admin / Agent / User).
- [x] Admin can create users with hashed passwords at runtime.
- [x] User API responses never include `hashed_password`.

## AC-5: Ticket Creation
- [x] `POST /api/v1/tickets` creates a ticket with status `OPEN` (Bearer required).
- [x] Required fields `title` and `description` are validated.
- [x] `priority` accepts `LOW | MEDIUM | HIGH | URGENT` and defaults to `MEDIUM` when omitted.
- [x] `created_by_id` is set from the JWT principal (not client-supplied).
- [x] Optional `assigned_to_id` references an existing user.
- [x] `created_at` and `updated_at` are populated.
- [x] Unauthenticated create returns **401**.

## AC-6: Ticket Listing & Filtering
- [x] `GET /api/v1/tickets` returns paginated ticket summaries (`items`, `total`, `skip`, `limit`).
- [x] Filtering by `status` works.
- [x] Filtering by `priority` works.
- [x] Search text `search` matches title and/or description case-insensitively.
- [x] Optional `created_by_id` filter is supported for staff; USER is scoped to own tickets.
- [x] Filters may be combined.
- [x] Unauthenticated list returns **401**.

## AC-7: Ticket Detail
- [x] `GET /api/v1/tickets/{id}` returns full ticket fields plus ordered comments when authorized.
- [x] Unknown id returns **404**.
- [x] USER cannot view another user's ticket (**403**).

## AC-8: Ticket Update
- [x] `PATCH /api/v1/tickets/{id}` updates title, description, priority, and assignee when authorized.
- [x] Assignee may be cleared with `null`.
- [x] Status cannot be changed via field PATCH (dedicated status route only).
- [x] `updated_at` changes on success.

## AC-9: Status State Machine
- [x] `PATCH /api/v1/tickets/{id}/status` applies only allowed transitions:
  - OPEN → IN_PROGRESS
  - IN_PROGRESS → RESOLVED
  - RESOLVED → CLOSED
  - OPEN → CANCELLED
  - IN_PROGRESS → CANCELLED
- [x] Illegal transitions (e.g. OPEN → CLOSED, CLOSED → OPEN) return **422**.
- [x] Unauthorized status attempts return **403**.
- [x] Pytest covers valid transitions (assert success) and representative illegal transitions (assert 422).

## AC-10: Comments
- [x] `POST /api/v1/tickets/{id}/comments` appends a comment; author from JWT.
- [x] `GET /api/v1/tickets/{id}/comments` lists comments ordered by creation time.
- [x] Comments appear on ticket detail ordered by creation time.
- [x] Empty message is rejected.

## AC-11: CSV Export
- [x] `GET /api/v1/tickets/export/csv` returns `text/csv` (Bearer required).
- [x] Only tickets created by the authenticated user are included.
- [x] Required ticket columns are present.

## AC-12: Frontend Experience
- [x] Users can list, filter/search, create, view, update, transition, and comment on tickets.
- [x] Loading, success, and error states are visible for async actions.
- [x] Invalid transition errors from the API are shown to the user.
- [x] Layout is usable on desktop and mobile viewports.
- [x] Frontend JWT storage, Axios interceptor, and `<ProtectedRoute>` (login, role gates, admin users).

## AC-13: Quality & Security
- [x] Backend uses FastAPI + Async SQLAlchemy + Pydantic v2 with typed schemas.
- [x] No secrets committed; `.env.example` documents `SECRET_KEY`, JWT, DB, and CORS variables.
- [x] Assessment artifacts remain synchronized with implemented Auth & RBAC behavior.
