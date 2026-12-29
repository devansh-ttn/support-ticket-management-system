# Phase 9 – Error Handling Polish

| | |
|---|---|
| **Status** | Not started |
| **Depends on** | Phases 2–8 |
| **Branch** | `phase-9-errors` |
| **Requirements covered** | FR-32, NFR-2, NFR-4 |

## Goal
Every failure, anywhere in the stack, is consistent, traceable by request id and safe to show.

## Scope
**In scope:** envelope audit, exception hierarchy, global handlers, request-id and structured logging, frontend error UX.
**Out of scope:** external error tracking (e.g. Sentry) is optional and documented, not required.

*Note: the envelope and handlers are introduced early (Phase 0 to 2) as needed. This phase audits, completes and locks them with contract tests.*

## Tasks
### Backend
- [ ] Final `AppError` hierarchy and a code catalogue (`VALIDATION_ERROR, UNAUTHENTICATED, INVALID_CREDENTIALS, FORBIDDEN, NOT_FOUND, CONFLICT, INVALID_STATUS_TRANSITION (400), TICKET_NOT_EDITABLE (409), NOT_IMPLEMENTED (501), RATE_LIMITED, INTERNAL_ERROR`)
- [ ] Handlers for: `AppError`, Litestar validation errors (field-level `details`), `HTTPException`, 404, 405, 429, DB integrity errors (unique → 409), and a catch-all 500
- [ ] Request-id middleware: accept valid inbound `X-Request-ID` (length and charset limited), else generate. Echo on all responses including errors and streams. Put it in the error body and bind it with `structlog.contextvars` (cleared per request)
- [ ] Harden the structlog setup from Phase 0: access-log middleware emitting request id, user id, method, path, status and duration. 5xx logged with traceback server-side only (`exc_info`). JSON in prod, console in dev. No `print` or raw `logging` use in app code (checked by a Ruff rule such as `T20` plus review)
- [ ] Redaction structlog processor for `authorization`, `cookie`, `password`, `token` and `secret` keys
- [ ] Contract test enumerating all routes
### Frontend
- [ ] Typed `ApiError` (`status, code, message, details, requestId`)
- [ ] Global handling: 401 (refresh or logout), 403 page and toast, 404 page, 422 → map `details` to form fields, 5xx and network → toast with a request id for support
- [ ] React error boundary with a recovery action. Offline banner
- [ ] Remove any `console.error`-only error paths
### Tests
- [ ] Backend contract test: each route returns an envelope on 401, 403, 404, 422 and forced 500
- [ ] Request-id: generated, echoed, rejected if malformed, present in logs (captured with `structlog.testing.capture_logs`) and error body
- [ ] Redaction: a log call with a password or token field never emits the value
- [ ] No leakage: 500 body contains no traceback or SQL
- [ ] Frontend: field-error mapping, 401 flow, boundary rendering

## API / Schema Changes
Documented error code catalogue in `docs/api.md`.

## Risks & Notes
- Streaming responses can't change status after they start. Make sure the request id still appears in the headers, and log mid-stream failures.
- Validation `details` should be stable. Define its shape (`[{field, message, type}]`) and keep it.

## Definition of Done
- [ ] All error-handling acceptance criteria ticked
- [ ] Contract test covers 100% of registered routes
- [ ] Error catalogue documented
- [ ] Lint, types, tests, CI green. PR merged
