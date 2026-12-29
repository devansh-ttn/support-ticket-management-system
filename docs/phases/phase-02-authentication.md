# Phase 2 – Authentication

| | |
|---|---|
| **Status** | In review |
| **Depends on** | Phase 1 |
| **Branch** | `phase-2-auth` |
| **Requirements covered** | FR-1…4, §5.2 (primitives), NFR-3 |

## Goal
Users can register, log in, stay logged in across reloads, refresh safely and log out. Every later endpoint can obtain a trusted `Actor` and check roles.

## Scope
**In scope:** auth API, session persistence, token rotation, auth guard, role helpers, frontend auth flow and route protection.
**Out of scope:** password reset, email verification, OAuth.

## Tasks
### Backend
- [x] `sessions` table (created in Phase 1) and migration `a3f1c5d2b7e9` adding the missing columns (token hash, family_id, user_agent, ip, expires_at, rotated_at, revoked_at)
- [x] Password hashing (argon2id) and password policy
- [x] JWT access tokens (`sub, role, jti, iat, exp`, type claim). Refresh tokens are opaque random values stored as SHA-256 hashes
- [x] `AuthService`: register, login, refresh (rotate + reuse detection → revoke family), logout, me
- [x] Routers: `POST /api/v1/auth/{register,login,refresh,logout}`, `GET /auth/me`
- [x] Refresh cookie: httpOnly, Secure (configurable for local http), SameSite=Strict, `Path=/api/v1/auth`
- [x] Authentication middleware or guard → `Actor(id, role)` injected into handlers
- [x] `require_roles(...)` helper and service-level `ensure_*` permission helpers
- [x] Rate limit on login and register
- [x] Constant-time, non-enumerating login failure (`INVALID_CREDENTIALS`)
### Frontend
- [x] Login and register pages (react-hook-form + zod), inline server errors
- [x] `AuthProvider`: in-memory access token, `useAuth`, silent refresh on load
- [x] API client with single-flight refresh on 401, then retry, else logout and redirect
- [x] `ProtectedRoute` and `RoleRoute`, return-to-intended-page
- [x] Header with the user's name/role and a logout button (no dropdown menu yet)
### Tests
- [x] Unit: JWT, hashing, policy. Integration: full lifecycle, rotation, reuse detection, logout, expiry, tamper, inactive user
- [x] Frontend: forms, session restore, concurrent-401 single refresh, protected redirect

## API / Schema Changes
Table `sessions`. Endpoints listed above. Env: `SECRET_KEY`, `ACCESS_TTL_MIN`, `REFRESH_TTL_DAYS`, `COOKIE_SECURE`, plus `AUTH_RATE_LIMIT_PER_MINUTE` (default 10 per IP, shared by login and register).

Notes on the implemented contract:
- `register` returns the profile (`201`); the SPA then calls `login`. Request/response use `name` (stored as `users.full_name`). Duplicate email: `409 EMAIL_ALREADY_REGISTERED`.
- `refresh` and `logout` read the cookie and require the `X-Requested-With` header (`403 FORBIDDEN` without it). `logout` is idempotent and revokes the whole family.
- Authentication is a Litestar middleware that is on by default. Public paths are listed in `core/auth.py::PUBLIC_PATHS`. It loads the user on every request, so deactivation and role changes apply immediately.
- Reuse of a rotated refresh token commits the family revocation before answering `401`.

## Risks & Notes
- CSRF: SameSite=Strict, a cookie path limited to the auth routes, and no cookie-authenticated state-changing routes other than refresh/logout. Refresh/logout also require a custom header (`X-Requested-With`).
- Never log tokens or passwords.

## Definition of Done
- [ ] Complete lifecycle works in the browser against compose _(API lifecycle verified against the running compose stack through the Vite proxy on 2026-12-29: register 201, duplicate 409, bad login 401, login 200 with the `HttpOnly; Secure; SameSite=Strict; Path=/api/v1/auth` cookie, `/auth/me` 200, refresh rotates, reuse of the old token 401 and revokes the family, seeded admin login 200, migrations at head. The browser click-through (forms, reload restore, logout) is still to be done by hand. Existing `.env` files need a `SECRET_KEY`, see `.env.example`)_
- [x] Rotation and reuse-detection tests pass
- [x] Only hashes stored. No tokens in logs _(hash storage tested; the code logs nothing auth-related. A log-redaction test lands with Phase 9)_
- [x] Auth-related acceptance criteria ticked
- [ ] Lint, types, tests, CI green. PR merged
