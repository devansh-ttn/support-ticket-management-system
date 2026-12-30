# Phase 9 — Error handling and polish

## P1 — Implement Phase 9
**Prompt (summary):** > Implement Phase 9 from `docs/phases/phase-09-error-handling-polish.md` on a new branch stacked on the CSV export branch: backend error hierarchy and handlers, request-id and access log, redaction, the error-envelope contract test over all routes, the layering test, and frontend error UX (typed `ApiError`, toasts, 403/404 pages, error boundary, offline banner). Follow the project rules, keep the diff small, keep all gates green.

**AI response:**
- Backend: `core/request_context.py` (request id validation, `structlog.contextvars` binding, access-log line with request id, user id, method, path, status, duration), a `TicketApp` subclass that wraps `Litestar.__call__`, error bodies with `requestId`, handlers for integrity errors (unique violation to 409) and a catch-all 500 that logs the traceback server-side, `redact_sensitive` log processor, Ruff `T20`, `NotImplementedAppError`, `docs/api.md` with the code catalogue.
- Tests: contract test over every `/api/v1` route (401, 403, 404, 422, forced 500, plus 404/405/429/malformed JSON) with a hand-written route table that fails when a route is added without an entry, request-id tests, redaction tests, handler unit tests, an AST layering test.
- Frontend: `ApiError.requestId`, `lib/errors.ts` (shared 422-to-field mapping replacing two copies, global toast policy), `sonner` toaster, error boundary and route `errorElement`, 404 and 403 pages, offline banner, tests for each.

**Accepted:** Wrapping `Litestar.__call__` for the request context, a route table that must match the registered routes, `sonner` for toasts, keeping inline alerts next to the global toast.
**Changed:** `RoleRoute` now shows a 403 page instead of redirecting home (two existing tests updated). The login-failure test compared whole bodies, which now differ by request id, so it compares everything except `requestId`.
**Rejected:** A confirm dialog to replace `window.confirm` (the phase does not name one) and an external error tracker (optional per the phase).
**Why:** Smallest diff that satisfies the phase tasks without building into Phase 10.

## P2 — Corrections found while implementing
**Prompt (summary):** (Same session, no new prompt.) What failed or was wrong on the first attempt.

**AI response:**
- The first plan was a request-id middleware. Litestar runs its exception handlers outside user middleware, so 404s and auth failures would have had no header. Moving the logic to an outer `__call__` wrapper fixed it.
- Litestar's validation payload has no error type, so the documented `{field, message, type}` shape needed a derived `type`. This is stated in the phase doc and `docs/api.md`.
- The contract test first assumed the export route used the injected session. It streams from its own session, so the forced-500 case injects the fault at the service call instead of the session provider.
- `structlog.testing.capture_logs` (named in the phase) skips context binding and redaction, so logs are captured from the JSON output with `capsys`. The first attempt returned empty output because the stdout handler held an old stream; the handler now writes to the live `sys.stdout`.
- Adding `format_exc_info` to the console chain produced a structlog warning; it is now only in the JSON chain.
- A Vitest test was failing because sonner toasts are list items, which broke an existing `listitem` assertion. That assertion is now scoped to the comment thread. Toast state is module-global, so the "no toast on 404" test lives in its own file.
- Not done: a browser check at 360/768/1280px in both themes, a mid-stream failure test, and a real 501 route (none exists).

**Accepted:** Fixing the causes rather than loosening assertions.
**Changed:** Request-context design, contract test fault injection, log capture approach, two existing tests.
**Rejected:** Skipping the redaction test through `capture_logs`, and claiming the manual UI checks.
**Why:** A box is ticked only when a test or documented manual check verifies it.
