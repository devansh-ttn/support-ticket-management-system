# API Contract

> **Auth cutover (2026-07-24):** JWT Bearer replaces `X-User-Id`. Ticket/comment authorship comes from the authenticated principal. Field names are snake_case.

## Base URL
`/api/v1`

## Conventions
- Content type: `application/json` unless noted (login also accepts OAuth2 form).
- **Authentication header (all protected endpoints):**

```http
Authorization: Bearer <access_token>
```

  Obtain `<access_token>` from `POST /api/v1/auth/login`. Missing/invalid/expired tokens → **401**. Insufficient role → **403**.
- Timestamps: ISO-8601 UTC.
- Identifiers: UUID strings.
- Enum values: uppercase (`ADMIN` | `AGENT` | `USER`, priorities, statuses).
- Error envelope:

```json
{
  "detail": "Human-readable message",
  "code": "OPTIONAL_MACHINE_CODE",
  "errors": []
}
```

## Enums

**Role:** `ADMIN` | `AGENT` | `USER`

**Priority:** `LOW` | `MEDIUM` | `HIGH` | `URGENT`

**Status:** `OPEN` | `IN_PROGRESS` | `RESOLVED` | `CLOSED` | `CANCELLED`

---

## Auth

### Login
`POST /api/v1/auth/login`

Accepts either:
- `application/x-www-form-urlencoded`: `username` (email) + `password` (OAuth2)
- `application/json`: `{ "email"|"username", "password" }`

#### Response `200`
```json
{
  "access_token": "<jwt>",
  "token_type": "bearer"
}
```

JWT claims: `sub` = user UUID, `exp` = expiry. Inactive / bad credentials → **401**.

### Current user
`GET /api/v1/auth/me` — Bearer required

#### Response `200`
```json
{
  "id": "11111111-1111-1111-1111-111111111111",
  "name": "Alice Admin",
  "email": "admin@example.com",
  "role": "ADMIN",
  "is_active": true,
  "created_at": "2026-07-24T09:00:00Z"
}
```

---

## Users

### Create user (Admin only)
`POST /api/v1/users`

```json
{
  "name": "New Agent",
  "email": "new.agent@example.com",
  "password": "NewAgentPass1!",
  "role": "AGENT",
  "is_active": true
}
```

`201` → `UserRead` (never includes `hashed_password`). Duplicate email → **409**.

### List users (Admin / Agent)
`GET /api/v1/users` → `UserRead[]`

### Get user (Admin only)
`GET /api/v1/users/{id}`

### Update user (Admin only)
`PATCH /api/v1/users/{id}` — optional `name`, `email`, `password`, `role`, `is_active`

---

## Tickets

All ticket routes require:

```http
Authorization: Bearer <access_token>
```

Unauthenticated calls return **401**.

### Create
`POST /api/v1/tickets`

**Headers:** `Authorization: Bearer <token>` (required)

```json
{
  "title": "Cannot reset password",
  "description": "Reset link returns 500 for SSO users.",
  "priority": "HIGH",
  "assigned_to_id": "22222222-2222-2222-2222-222222222222"
}
```

`created_by_id` is set from the JWT user. Response `201` → full ticket resource.

### List / filter
`GET /api/v1/tickets`

| Param | Notes |
|-------|-------|
| `status`, `priority`, `search` | Optional filters |
| `created_by_id` | Staff only; ignored/overridden for `USER` (always own) |
| `skip`, `limit` | Pagination (default 50, max 100) |

### Export CSV (own tickets)
`GET /api/v1/tickets/export/csv`

Exports rows where `created_by_id == current_user.id`.  
`Content-Type: text/csv; charset=utf-8`

### Get / update / status
- `GET /api/v1/tickets/{id}` — USER may only view own tickets
- `PATCH /api/v1/tickets/{id}` — mutable fields only (not status)
- `PATCH /api/v1/tickets/{id}/status` — `{ "status": "IN_PROGRESS" }`  
  Allowed for **ADMIN**, **AGENT**, or ticket creator. Illegal transition → **422** `INVALID_STATE_TRANSITION`.

### Comments
- `POST /api/v1/tickets/{id}/comments` — `{ "message": "..." }` (author = JWT user)
- `GET /api/v1/tickets/{id}/comments`

---

## Seed credentials (local/dev only)
| Email | Password | Role |
|-------|----------|------|
| `admin@example.com` | `AdminPass123!` | ADMIN |
| `agent@example.com` | `AgentPass123!` | AGENT |
| `user@example.com` | `UserPass123!` | USER |

## Endpoint Summary

| Method | Path | Auth |
|--------|------|------|
| `POST` | `/api/v1/auth/login` | Public |
| `GET` | `/api/v1/auth/me` | Any authenticated |
| `POST` | `/api/v1/users` | ADMIN |
| `GET` | `/api/v1/users` | ADMIN, AGENT |
| `GET` | `/api/v1/users/{id}` | ADMIN |
| `PATCH` | `/api/v1/users/{id}` | ADMIN |
| `POST` | `/api/v1/tickets` | Authenticated |
| `GET` | `/api/v1/tickets` | Authenticated (USER scoped) |
| `GET` | `/api/v1/tickets/export/csv` | Authenticated (own) |
| `GET` | `/api/v1/tickets/{id}` | Authenticated (visibility rules) |
| `PATCH` | `/api/v1/tickets/{id}` | Authenticated (visibility rules) |
| `PATCH` | `/api/v1/tickets/{id}/status` | ADMIN/AGENT/creator |
| `POST` | `/api/v1/tickets/{id}/comments` | Authenticated (visibility rules) |
| `GET` | `/api/v1/tickets/{id}/comments` | Authenticated (visibility rules) |
