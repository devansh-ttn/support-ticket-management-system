# Phase 2 – Authentication

| | |
|---|---|
| **Status** | Not started |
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
- [ ] `sessions` table and migration (token hash, family_id, user_agent, ip, expires_at, rotated_at, revoked_at)
- [ ] Password hashing (argon2id) and password policy
- [ ] JWT access tokens (`sub, role, jti, iat, exp`, type claim). Refresh tokens are opaque random values stored as SHA-256 hashes
- [ ] `AuthService`: register, login, refresh (rotate + reuse detection → revoke family), logout, me
- [ ] Routers: `POST /api/v1/auth/{register,login,refresh,logout}`, `GET /auth/me`
- [ ] Refresh cookie: httpOnly, Secure (configurable for local http), SameSite=Strict, `Path=/api/v1/auth`
- [ ] Authentication middleware or guard → `Actor(id, role)` injected into handlers
- [ ] `require_roles(...)` helper and service-level `ensure_*` permission helpers
- [ ] Rate limit on login and register
- [ ] Constant-time, non-enumerating login failure (`INVALID_CREDENTIALS`)
### Frontend
- [ ] Login and register pages (react-hook-form + zod), inline server errors
- [ ] `AuthProvider`: in-memory access token, `useAuth`, silent refresh on load
- [ ] API client with single-flight refresh on 401, then retry, else logout and redirect
- [ ] `ProtectedRoute` and `RoleRoute`, return-to-intended-page
- [ ] Header with user menu and logout
### Tests
- [ ] Unit: JWT, hashing, policy. Integration: full lifecycle, rotation, reuse detection, logout, expiry, tamper, inactive user
- [ ] Frontend: forms, session restore, concurrent-401 single refresh, protected redirect

## API / Schema Changes
Table `sessions`. Endpoints listed above. Env: `SECRET_KEY`, `ACCESS_TTL_MIN`, `REFRESH_TTL_DAYS`, `COOKIE_SECURE`.

## Risks & Notes
- CSRF: SameSite=Strict, a cookie path limited to the auth routes, and no cookie-authenticated state-changing routes other than refresh/logout. Refresh/logout also require a custom header (`X-Requested-With`).
- Never log tokens or passwords.

## Definition of Done
- [ ] Complete lifecycle works in the browser against compose
- [ ] Rotation and reuse-detection tests pass
- [ ] Only hashes stored. No tokens in logs
- [ ] Auth-related acceptance criteria ticked
- [ ] Lint, types, tests, CI green. PR merged
