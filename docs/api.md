# API reference: errors

Full endpoint documentation is the generated OpenAPI spec at `/schema` (Swagger at `/schema/swagger`). This page documents the conventions every endpoint shares.

## Envelope

Success: `{ "success": true, "data": ..., "meta"?: ... }`.

Failure:

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed",
    "details": [{ "field": "title", "message": "Field required", "type": "missing" }],
    "requestId": "7f0c2a9e4d8b4c1f9a3e5b6d7c8e9f01"
  }
}
```

CSV export is the only non-JSON success; its errors still use the envelope.

## Request id

Every response (errors and streams included) carries `X-Request-ID`. A valid inbound value (1-64 characters from `A-Za-z0-9._-`) is echoed, anything else is replaced by a generated id. The same id is `error.requestId`, and it is bound to every log line of the request. Quote it when reporting a problem.

## Error code catalogue

| Code | Status | When |
|---|---|---|
| `VALIDATION_ERROR` | 422 | Body, query or path failed validation. `details` is `[{field, message, type}]` |
| `UNAUTHENTICATED` | 401 | Missing, invalid or expired token; bad refresh; logged-out session |
| `INVALID_CREDENTIALS` | 401 | Login failure (same body for wrong password, unknown email and deactivated user) |
| `FORBIDDEN` | 403 | Role not permitted for the action |
| `NOT_FOUND` | 404 | Missing or invisible resource, or unknown route |
| `METHOD_NOT_ALLOWED` | 405 | Route exists but not for this method |
| `CONFLICT` | 409 | Generic conflict, including a unique-constraint race |
| `EMAIL_ALREADY_REGISTERED` | 409 | Registration with an existing email |
| `TICKET_NOT_EDITABLE` | 409 | Edit of a closed or cancelled ticket |
| `INVALID_STATUS_TRANSITION` | 400 | Status move not allowed. `details`: `from`, `to`, `allowed` |
| `BAD_REQUEST` | 400 | Malformed request (for example invalid JSON) |
| `RATE_LIMITED` | 429 | Too many login or register attempts |
| `NOT_IMPLEMENTED` | 501 | Reserved for stubbed endpoints (none are registered yet) |
| `SERVICE_UNAVAILABLE` | 503 | `/health/ready` while the database is unreachable |
| `INTERNAL_ERROR` | 500 | Anything unexpected. The body never contains a traceback or SQL |

`details.type` is a stable category: `missing`, `extra_forbidden` or `invalid`. Litestar does not expose the underlying validator error type, so it is derived from the message.

## Logging

Logs go through structlog (JSON when `LOG_FORMAT=json`, console otherwise). Each request emits one `request` line with `request_id`, `user_id`, `method`, `path`, `status` and `duration_ms`. Unhandled errors log a traceback with the request id, server-side only. Keys containing `authorization`, `cookie`, `password`, `token` or `secret` are replaced with `[REDACTED]`.
