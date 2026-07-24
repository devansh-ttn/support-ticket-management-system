# AI Prompts — Implementation

## Logging Convention
For each implementation interaction capture: Prompt Text, AI Summary, Changes Accepted/Rejected, Rationale, and key files touched.

---

## Entries

### Entry 0 — 2026-07-24 (Phase Not Started)
#### Status
Directory scaffolding only (superseded by Entry 1 for persistence).

### Entry 1 — 2026-07-24 (Persistence Layer)
Logged primarily under `ai-prompts/design.md` Entry 1 (prompt requested design log). Summary of code delivered:
- `app/core/config.py`, `app/db/{base,session,seed}.py`
- `app/models/{enums,user,ticket,comment}.py`
- Alembic async `env.py` + `versions/001_initial_schema.py`
- `database/schema-or-migrations/001_initial_schema.py`
- `database/seed-data/{seed.py,seed.sql}`
- `tests/test_models.py` (7 passed)

### Entry 2 — 2026-07-24 (UV tooling standardization)
- Added `src/backend/pyproject.toml`, `uv.lock`, backend `README.md`
- Regenerated `requirements.txt` with `uv export`
- All local commands documented as `uv sync` / `uv run …`
- See also `ai-prompts/documentation.md` Entry 2

### Entry 3 — 2026-07-24 (Core API, Schemas, State Machine, CSV Export)

#### Prompt Text
Build the core FastAPI application, Pydantic v2 schemas, REST endpoints, CSV export, and the state machine transition engine.

Execute the following steps:
1. Create Pydantic v2 schemas in `src/backend/app/schemas/`:
   - `UserRead`
   - `TicketCreate` (title, description, priority, created_by_id, assigned_to_id)
   - `TicketUpdate` (title, description, priority, assigned_to_id)
   - `TicketStatusUpdate` (status)
   - `TicketRead` (includes nested User summaries)
   - `CommentCreate` (message, created_by_id)
   - `CommentRead`
2. Build Domain State Machine Service `src/backend/app/services/state_machine.py`:
   - Define `ALLOWED_TRANSITIONS` dictionary for OPEN / IN_PROGRESS / RESOLVED / CLOSED / CANCELLED
   - Create `validate_status_transition(current_status, new_status)` raising
     `HTTPException(status_code=422, detail=f"Invalid transition from {current_status} to {new_status}")`
3. Create API Routers in `src/backend/app/api/v1/`:
   - `routers/users.py`: GET `/users`
   - `routers/tickets.py`: POST/GET/PATCH tickets, PATCH status, GET export/csv
   - List filters: `status`, `priority`, `search`, `created_by_id`
   - CSV export via `csv.DictWriter` + `StreamingResponse` (`text/csv`, Content-Disposition)
   - `routers/comments.py`: POST/GET `/tickets/{id}/comments`
4. Main App Setup (`src/backend/main.py`): CORS middleware + global exception handlers
5. Update `ai-prompts/implementation.md` with complete prompt details

#### AI Summary
Implemented Phase 3 backend surface:
- Modular Pydantic v2 schemas with nested `UserRead` on tickets/comments
- Central state-machine allow-list with HTTP 422 invalid transitions
- Thin service layer (`users`, `tickets`, `comments`) + v1 routers under `/api/v1`
- CSV export filtered by `created_by_id` query param; static `/export/csv` registered before `/{id}`
- FastAPI app with CORS (`CORS_ORIGINS`), `AppError` / `HTTPException` / validation / catch-all handlers, `/health`

#### Changes Accepted
- All requested schemas, state machine, routers, main app wiring
- Supporting pieces: `app/core/exceptions.py`, ticket/comment/user services, `TicketListResponse`, `CORS_ORIGINS` in settings / `.env.example`

#### Changes Rejected / Deferred
- Full alignment to earlier `api-contract.md` camelCase + `X-User-Id` header style deferred in favor of this prompt’s snake_case body/query fields and `PATCH .../status`
- Pytest coverage for transitions deferred to Phase 4 testing prompt
- Frontend work deferred

#### Rationale
Prompt specified exact DTO fields, transition error shape, filter names (`search`, `created_by_id`), PATCH status method, and CSV mechanics. Implementation followed those instructions while keeping SRP modules and async SQLAlchemy session injection.

#### Key Files Touched
- `src/backend/app/schemas/{user,ticket,comment,__init__}.py`
- `src/backend/app/services/{state_machine,users,tickets,comments,__init__}.py`
- `src/backend/app/api/v1/routers/{users,tickets,comments}.py`
- `src/backend/app/api/v1/__init__.py`, `src/backend/app/api/deps.py`
- `src/backend/app/core/{config,exceptions}.py`
- `src/backend/main.py`
- `src/backend/.env.example`
- `ai-prompts/implementation.md`

#### Next Expected Prompts
1. Async pytest suite covering all valid/invalid status transitions + API happy paths
2. Align or officially revise `api-contract.md` / acceptance criteria for snake_case vs camelCase / header auth
3. React pages/services per `ui-flow.md`

### Entry 4 — 2026-07-24 (Docker Compose local stack)
#### Prompt Text
Update application to use Docker Compose for Python, React, and Postgres locally; update config, implementation, and docs.

#### AI Summary
Added Compose stack (`postgres`, `backend`, `frontend`), UV backend Dockerfile/entrypoint, minimal Vite React shell, root `.env.example`, and Compose-first documentation. Published Postgres on host port **5433** to avoid common local 5432 conflicts; in-network DB host remains `postgres:5432`.

#### Key Files
- `docker-compose.yml`, `.env.example`
- `src/backend/Dockerfile`, `docker-entrypoint.sh`
- `src/frontend/**` (Vite shell + Dockerfile)
- README / setup-notes / workflow docs

### Entry 5 — 2026-07-24 (Frontend React application)

#### Prompt Text
Implement a modern, responsive ReactJS application using Vite, Tailwind CSS, and Axios for managing support tickets.

Execute the following steps:
1. Initialize/Configure Vite React project in `src/frontend/`:
   - Configure Tailwind CSS in `tailwind.config.js` and `src/index.css`.
   - Setup API client in `src/services/api.js` pointing to `http://localhost:8000/api/v1`.
2. Build Components: Navbar, TicketList, FilterBar, CreateTicketModal, TicketDetailView,
   StatusTransitionBar, ExportCsvButton.
3. Implement UI error handling for backend 422/400 validation payloads.
4. Log progress in `ai-prompts/implementation.md` and UI design details in `ui-flow.md`.

#### AI Summary
Replaced the Compose health-check shell with a full ticket UI:
- Tailwind v4 config + themed `index.css` (ink/teal palette, Fraunces + Source Sans 3)
- Axios client defaulting to `/api/v1` (normalizes host-only `VITE_API_BASE_URL` values)
- Active-user context (seeded users) driving create/comment/export authorship
- List page with FilterBar + TicketList badges; CreateTicketModal with required-field validation
- Detail page with edit form, comment thread, StatusTransitionBar (legal transitions only)
- Shared `ErrorBanner` + `getApiErrorMessage` for 400/422 envelopes
- CSV export via blob download (`created_by_id` query param)
- Wired with React Router + TanStack Query

#### Changes Accepted
- All requested components and pages under `src/frontend/src/`
- Updated `ui-flow.md`, `implementation-plan.md` Phase 5, `acceptance-criteria.md` AC-10
- Compose / `.env.example` default `VITE_API_BASE_URL` includes `/api/v1`

#### Changes Rejected / Deferred
- Separate `/tickets/new` route (prompt specified modal)
- CamelCase / `X-User-Id` contract variants — frontend matches live snake_case API
  (`search`, `created_by_id`, `PATCH .../status`)

#### Rationale
Prompt listed exact components and UX rules; implementation follows the running backend schemas
rather than older camelCase draft examples in `api-contract.md`.

#### Key Files Touched
- `src/frontend/tailwind.config.js`, `src/frontend/src/index.css`, `src/frontend/index.html`
- `src/frontend/src/services/api.js`, `src/frontend/src/constants/tickets.js`
- `src/frontend/src/context/ActiveUserContext.jsx`
- `src/frontend/src/components/{Navbar,FilterBar,TicketList,CreateTicketModal,TicketDetailView,StatusTransitionBar,ExportCsvButton,ErrorBanner,Badges}.jsx`
- `src/frontend/src/pages/{TicketListPage,TicketDetailPage}.jsx`, `src/frontend/src/App.jsx`
- `ui-flow.md`, `ai-prompts/implementation.md`, `docker-compose.yml`, `.env.example`

### Entry 6 — 2026-07-24 (JWT Auth, Password Hashing, RBAC)

#### Prompt Text
Implement User Authentication, Password Hashing, JWT Token Management, and RBAC in the FastAPI backend.

Execute the following steps:
1. Update Dependencies: `passlib[bcrypt]`, `python-jose[cryptography]`, `python-multipart`
2. Update User Model: `hashed_password`, `is_active`, `role` enum ADMIN/AGENT/USER
3. Security utilities: `verify_password`, `get_password_hash`, `create_access_token`
4. Auth deps: `OAuth2PasswordBearer`, `get_current_user`, `RequireRole`
5. Auth & User routers: login (form+JSON), `/auth/me`, admin create user, staff list users
6. Secure ticket routes: JWT `created_by`, status RBAC, CSV scoped to current user
7. Seed hashed credentials for admin/agent/user
8. Alembic migration under `database/schema-or-migrations/`
9. Log into `ai-prompts/implementation.md`

Prior design decisions locked: Admin-only user create, JWT-only actor (no `X-User-Id`), UUID PKs, login accepts form+JSON, incremental approach A.

#### AI Summary
- Added auth stack via UV (`passlib`, `python-jose`, `python-multipart`, `email-validator`, pinned `bcrypt==4.0.1` for passlib compatibility)
- Extended `User` with `hashed_password`, `is_active`, `UserRole` enum; migration `002_user_auth_fields`
- `app/core/security.py` + JWT settings (`SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`)
- `get_current_user` / `RequireRole` in `app/api/deps.py`
- Routers: `auth.py` (login form/JSON, `/me`), expanded `users.py` (POST/GET/GET id/PATCH with RBAC)
- Tickets/comments take authorship from JWT; USER scoped to own tickets; status change for ADMIN/AGENT/creator; CSV export uses `current_user.id`
- Seeds: `admin@example.com` / `agent@example.com` / `user@example.com` with bcrypt hashes
- Tests: 27 passed including new `test_auth.py`

#### Changes Accepted
- All requested backend auth pieces + GET/PATCH user by id (Admin) from earlier contract
- JWT-only authorship (dropped body `created_by_id` on tickets/comments)
- Admin-only `POST /users` (no public registration)

#### Changes Rejected / Deferred
- Public registration flag
- Refresh tokens / permission tables
- Frontend JWT interceptor / ProtectedRoute (follow-up)

#### Rationale
Matches locked design (Approach A) and assessment auth rule; UV remains source of truth with `requirements.txt` regenerated via `uv export`.

#### Key Files Touched
- `src/backend/pyproject.toml`, `uv.lock`, `requirements.txt`
- `src/backend/app/models/{user,enums}.py`, `app/core/{security,config}.py`, `app/api/deps.py`
- `src/backend/app/api/v1/routers/{auth,users,tickets,comments}.py`
- `src/backend/app/services/{users,tickets,comments}.py`, `app/schemas/user.py`
- `src/backend/app/db/seed.py`, `alembic/versions/002_user_auth_fields.py`
- `database/schema-or-migrations/002_user_auth_fields.py`
- `src/backend/tests/{conftest,test_auth,test_tickets,test_state_machine,test_models}.py`
- `.env.example`, `src/backend/.env.example`
- `ai-prompts/implementation.md`

### Entry 7 — 2026-07-24 (Frontend JWT Auth Context & Protected Routes)

#### Prompt Text
Implement authentication flow, Auth Context, Login/Register pages, Axios request interceptors,
and protected routes in the ReactJS frontend.

1. Auth Context (`AuthContext.jsx`): user, token, isAuthenticated, loading; login/logout/register;
   JWT in localStorage; hydrate via GET `/auth/me`.
2. API interceptors: Bearer token on requests; 401 → logout + `/login`.
3. LoginPage, ProtectedRoute (roles), Navbar identity + logout.
4. Routes: `/login`, `/tickets`, `/tickets/create`, `/admin/users` (ADMIN).
5. Update `ui-flow.md` and log in `ai-prompts/implementation.md`.

#### AI Summary
- Replaced ActiveUser selector with JWT `AuthProvider`
- Axios Bearer + 401 handlers; auth helpers (`loginRequest`, `fetchCurrentUser`, `createUser`)
- Pages: Login, CreateTicket, AdminUsers (register via admin POST `/users`), Unauthorized
- ProtectedRoute with `allowedRoles`; App routing per prompt
- Ticket/comment/CSV payloads aligned to JWT authorship (no client `created_by_id`)
- Removed `ActiveUserContext` and `CreateTicketModal` (create is a dedicated page)

#### Changes Accepted
- All requested auth wiring and routes
- `register()` maps to admin `POST /users` (backend has no public signup)

#### Changes Rejected / Deferred
- Public self-registration page (backend Admin-only user create)

#### Key Files
- `src/frontend/src/context/AuthContext.jsx`, `services/{api,authStorage}.js`
- `components/{ProtectedRoute,Navbar,ExportCsvButton,TicketDetailView}.jsx`
- `pages/{LoginPage,CreateTicketPage,AdminUsersPage,UnauthorizedPage,TicketListPage,TicketDetailPage}.jsx`
- `App.jsx`, `ui-flow.md`, `ai-prompts/implementation.md`

