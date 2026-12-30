# Phase 9 – Error Handling Polish

| | |
|---|---|
| **Status** | Implemented; automated gates pass. Not run: manual UI check in a browser (360/768/1280px, both themes), mid-stream failure logging (no test), CI and merge |
| **Depends on** | Phases 2–8 |
| **Branch** | `phase-9-error-handling-polish` |
| **Requirements covered** | FR-32, NFR-2, NFR-4 |

## Goal
Every failure, anywhere in the stack, is consistent, traceable by request id and safe to show.

## Scope
**In scope:** envelope audit, exception hierarchy, global handlers, request-id and structured logging, frontend error UX.
**Out of scope:** external error tracking (e.g. Sentry) is optional and documented, not required.

*Note: the envelope and handlers are introduced early (Phase 0 to 2) as needed. This phase audits, completes and locks them with contract tests.*

## Tasks
### Backend
- [x] Final `AppError` hierarchy and a code catalogue (`VALIDATION_ERROR, UNAUTHENTICATED, INVALID_CREDENTIALS, FORBIDDEN, NOT_FOUND, CONFLICT, INVALID_STATUS_TRANSITION (400), TICKET_NOT_EDITABLE (409), NOT_IMPLEMENTED (501), RATE_LIMITED, INTERNAL_ERROR`) _(`core/errors.py`; catalogue in `docs/api.md`; the only new class is `NotImplementedAppError`, `RATE_LIMITED` comes from the framework 429 via the `HTTPException` handler)_
- [x] Handlers for: `AppError`, Litestar validation errors (field-level `details`), `HTTPException`, 404, 405, 429, DB integrity errors (unique → 409), and a catch-all 500 _(`tests/integration/test_error_contract.py`, `tests/unit/test_error_handlers.py`)_
- [x] Request-id middleware: accept valid inbound `X-Request-ID` (length and charset limited), else generate. Echo on all responses including errors and streams. Put it in the error body and bind it with `structlog.contextvars` (cleared per request) _(`core/request_context.py`, wired by `TicketApp.__call__` so unknown routes and middleware failures are covered; `tests/integration/test_request_id.py`)_
- [x] Harden the structlog setup from Phase 0: access-log middleware emitting request id, user id, method, path, status and duration. 5xx logged with traceback server-side only (`exc_info`). JSON in prod, console in dev. No `print` or raw `logging` use in app code (checked by a Ruff rule such as `T20` plus review) _(access log in `core/request_context.py`, Ruff `T20` added; `format_exc_info` now only in the JSON chain)_
- [x] Redaction structlog processor for `authorization`, `cookie`, `password`, `token` and `secret` keys _(`core/logging.py::redact_sensitive`; `tests/unit/test_logging.py`)_
- [x] Contract test enumerating all routes _(`test_error_contract.py::test_cases_cover_every_registered_route`)_
### Frontend
- [x] Typed `ApiError` (`status, code, message, details, requestId`) _(`lib/api.ts`; `lib/api.test.ts`)_
- [x] Global handling: 401 (refresh or logout), 403 page and toast, 404 page, 422 → map `details` to form fields, 5xx and network → toast with a request id for support _(QueryCache and MutationCache `onError` in `app/App.tsx` plus `lib/errors.ts`; `app/error-handling.test.tsx`)_
- [x] React error boundary with a recovery action. Offline banner _(`app/ErrorBoundary.tsx`, `app/OfflineBanner.tsx`)_
- [x] Remove any `console.error`-only error paths _(none existed: `grep console` over `apps/web/src` found no matches)_
### Tests
- [x] Backend contract test: each route returns an envelope on 401, 403, 404, 422 and forced 500 _(`test_error_contract.py`)_
- [x] Request-id: generated, echoed, rejected if malformed, present in logs (captured with `structlog.testing.capture_logs`) and error body _(`test_request_id.py`; logs captured from the JSON output with `capsys`, because `capture_logs` replaces the processor chain and would skip context binding and redaction)_
- [x] Redaction: a log call with a password or token field never emits the value _(`tests/unit/test_logging.py::test_sensitive_fields_are_redacted`)_
- [x] No leakage: 500 body contains no traceback or SQL _(`test_error_contract.py::test_unexpected_failure_is_generic_500_envelope`)_
- [x] Frontend: field-error mapping, 401 flow, boundary rendering _(`lib/errors.test.ts`, `lib/api.test.ts`, `app/error-handling.test.tsx`)_

## API / Schema Changes
Documented error code catalogue in `docs/api.md` (new file). Error bodies gain `error.requestId`; validation `details` items are `{field, message, type}`.

## Implementation notes and deviations
- Toasts use `sonner` (the shadcn/ui toast), a new dependency, because this phase names toasts. Existing inline `role="alert"` banners stay: toasts are the global fallback for network and 5xx failures (with the request id) and for 403 on page loads. 403 on a mutation stays inline to avoid double messages.
- The `window.confirm` on ticket delete is unchanged: this phase does not name a confirm dialog.
- `RoleRoute` now renders a 403 page instead of silently redirecting home, and unknown URLs render a 404 page.
- Litestar exposes only the key and message of a validation error, so `details[].type` is derived from the message (`missing`, `extra_forbidden`, `invalid`).
- `Litestar.__call__` is wrapped (`TicketApp`) rather than using middleware: Litestar runs its exception handlers outside user middleware, so middleware would miss 404s and framework errors.
- The log handler writes to the live `sys.stdout` so output redirection and test capture work.
- No route returns 501 yet (user stubs were never added); `NOT_IMPLEMENTED` is covered at handler level only.
- A mid-stream failure is not logged separately or tested; the access log line records the status already sent.
- Added the import-lint layering test (`tests/unit/test_layering.py`) required by the testing standards.

## Risks & Notes
- Streaming responses can't change status after they start. Make sure the request id still appears in the headers, and log mid-stream failures.
- Validation `details` should be stable. Define its shape (`[{field, message, type}]`) and keep it.

## Definition of Done
- [x] All error-handling acceptance criteria ticked _(see `acceptance-criteria.md`, Error Handling)_
- [x] Contract test covers 100% of registered routes _(`/api/v1` routes; the framework's `/schema` docs routes are excluded)_
- [x] Error catalogue documented _(`docs/api.md`)_
- [ ] Lint, types, tests, CI green. PR merged
