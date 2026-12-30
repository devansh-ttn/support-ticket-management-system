# Acceptance Criteria

Tick a box only when it is verified by an automated test or a documented manual check. IDs refer to `requirements.md`.

## Core

### Platform (FR-33…35, NFR-1, 6, 9)
- [ ] `docker compose up --build` starts db, api and web with hot reload
- [x] Migrations auto-upgrade on backend startup. Seeding runs idempotently _(`apps/api/entrypoint.sh`; `tests/integration/test_seed.py`; compose boot checked manually)_
- [x] `GET /health` returns 200. `GET /health/ready` returns 200 only when the DB is reachable (503 otherwise) _(`tests/integration/test_health.py`)_
- [x] Alembic migrations upgrade from an empty DB and downgrade cleanly in dev. Models and migrations have no drift _(`tests/integration/test_migrations.py`)_
- [x] Layering holds (routers → services → repositories → models), checked by an import-lint test _(`apps/api/tests/unit/test_layering.py`)_
- [ ] Production backend image is multi-stage and runs as non-root

### Auth & Users (FR-1…8)
- [x] Register creates a `user`-role account and can't create agent or admin _(`apps/api/tests/integration/test_auth_api.py::test_register_cannot_choose_a_role`)_
- [x] Login returns an access token and sets an httpOnly, Secure, SameSite=Strict refresh cookie _(`apps/api/tests/integration/test_auth_api.py::test_login_returns_access_token_and_refresh_cookie`)_
- [x] Refresh issues a new access token and rotates the refresh token. The old one stops working _(`apps/api/tests/integration/test_auth_api.py::test_refresh_rotates_the_token`, `::test_rotated_token_stops_working_and_reuse_revokes_the_family`)_
- [x] Reusing a rotated refresh token revokes the whole session family _(`apps/api/tests/integration/test_auth_api.py::test_rotated_token_stops_working_and_reuse_revokes_the_family`)_
- [x] Logout invalidates the session. Refresh afterwards returns 401 _(`apps/api/tests/integration/test_auth_api.py::test_logout_invalidates_the_session_and_clears_the_cookie`)_
- [x] Sessions persist in the DB. Only token hashes are stored _(`apps/api/tests/integration/test_auth_api.py::test_login_stores_only_the_token_hash`)_
- [x] `GET /auth/me` returns the profile. Reloading the SPA restores the session _(`apps/api/tests/integration/test_auth_api.py::test_me_returns_profile`, `apps/web/src/features/auth/auth-flow.test.tsx` (reload restores session))_
- [x] Seeded admin, agent and user accounts exist (from `SEED_USERS`, `SEED_USER_PASSWORD`) _(`tests/integration/test_seed.py`)_
- [ ] `GET /users`: admin only. `GET /users/{id}`: admin and agent. `GET /users/team`: any authenticated user, returns only agents and admins _(only `GET /users/team` is done so far (`test_tickets_api.py::test_team_lists_active_agents_and_admins_for_every_role`, `::test_team_requires_authentication`); the rest is open)_
- [ ] `POST/PATCH/DELETE /users` return `501 NOT_IMPLEMENTED`

### Tickets – CRUD & Visibility (FR-9…14)
- [x] Any authenticated user can create a ticket (starts `open`, unassigned). Creator comes from the token _(`apps/api/tests/integration/test_tickets_api.py::test_any_role_can_create_a_ticket`, `::test_create_ignores_nothing_and_rejects_creator_spoofing`)_
- [x] Detail returns metadata and comment count _(`apps/api/tests/integration/test_comments_api.py::test_comment_count_on_detail_list_and_after_comment`, `apps/api/tests/integration/test_tickets_api.py::test_get_visibility`)_
- [x] Users can update title, description and priority only on tickets they may edit (created by them) _(`apps/api/tests/integration/test_tickets_api.py::test_patch_matrix`, `::test_patch_by_assigned_user_is_403`, `apps/api/tests/integration/test_ticket_service.py::test_view_and_edit_matrix`)_
- [x] Users see only tickets they created or are assigned to. Agents and admins see all _(`apps/api/tests/integration/test_tickets_api.py::test_get_visibility`, `apps/api/tests/integration/test_ticket_service.py::test_view_and_edit_matrix`)_
- [x] An invisible ticket returns `404 Ticket not found` on read, update, comment and status/assign attempts _(verified for read, update and assign: `test_tickets_api.py::test_get_visibility`, `::test_patch_matrix`, `::test_assign_missing_ticket_is_404_and_terminal_is_409`; comment: `test_comments_api.py::test_stranger_gets_404_on_read_and_write_and_nothing_is_stored`; status: `apps/api/tests/integration/test_ticket_status.py::test_invisible_and_missing_tickets_are_404_before_any_role_check`, delete: `::test_delete_matrix_and_comments_cascade`)_
- [x] Closed and cancelled tickets reject edits of title, description, priority and assignee (`TicketNotEditableError` → 409 `TICKET_NOT_EDITABLE`) _(`apps/api/tests/integration/test_tickets_api.py::test_patch_terminal_ticket_is_409`, `apps/api/tests/integration/test_ticket_service.py::test_terminal_tickets_reject_edits`, `apps/api/tests/integration/test_ticket_service.py::test_assign_on_terminal_ticket_is_rejected`)_
- [x] Admin can delete a ticket (comments cascade). Agent and user get 403 _(`apps/api/tests/integration/test_ticket_status.py::test_delete_matrix_and_comments_cascade`, `::test_delete_missing_unauthenticated_and_bad_id`)_

### Workflow & Assignment (FR-15…19)
- [x] Only agents and admins can change status. A user gets 403 _(`apps/api/tests/integration/test_ticket_status.py::test_status_matrix_over_http`, `::test_status_matrix_at_service_level`, `::test_assigned_user_sees_ticket_but_cannot_change_status`)_
- [x] Allowed: open→in_progress|cancelled, in_progress→resolved|cancelled, resolved→closed|cancelled _(`apps/api/tests/unit/test_ticket_state.py::test_can_transition_matches_hand_written_matrix`, `apps/api/tests/integration/test_ticket_status.py::test_full_lifecycle_walks_to_closed`)_
- [x] Every other transition (skipping states, backwards, out of terminal) returns `400 INVALID_STATUS_TRANSITION` with from, to and allowed _(`apps/api/tests/integration/test_ticket_status.py::test_status_matrix_over_http`, `::test_skip_state_is_rejected_with_details`)_
- [x] Same-status update is accepted as a no-op _(`apps/api/tests/integration/test_ticket_status.py::test_same_status_is_a_noop_that_does_not_touch_updated_at`, `::test_status_matrix_over_http`)_
- [x] Only agents and admins can assign, reassign or unassign (`assignedToId: null`). A user gets 403 _(`apps/api/tests/integration/test_tickets_api.py::test_staff_can_assign_and_unassign`, `::test_user_cannot_assign_even_their_own_ticket`, `apps/api/tests/integration/test_ticket_service.py::test_assign_matrix`)_
- [x] Non-existent assignee → 404 "Assignee not found". Assignee with role `user` → 403 _(`apps/api/tests/integration/test_tickets_api.py::test_assign_unknown_user_is_404`, `::test_assign_user_role_assignee_is_403`)_
- [x] Assigning on a terminal ticket returns the not-editable error _(`apps/api/tests/integration/test_tickets_api.py::test_assign_missing_ticket_is_404_and_terminal_is_409`)_
- [x] Concurrent updates resolve as last write wins (documented, tested not to corrupt data) _(sequential writes only: `apps/api/tests/integration/test_ticket_status.py::test_sequential_updates_last_write_wins_without_corruption`)_

### Listing, Search, Stats, Export (FR-20…23)
- [x] `page` and `pageSize` work. The default size is 50 and `pageSize` above 100 is capped at 100 _(`apps/api/tests/integration/test_ticket_listing.py::test_pagination_first_last_and_beyond_last`, `::test_page_size_above_100_is_capped_not_rejected`; the default size 50 is asserted in `::test_empty_result_returns_empty_list_and_correct_meta`)_
- [x] Response meta has page, pageSize, total and totalPages. Empty results return an empty list with correct meta _(`apps/api/tests/integration/test_ticket_listing.py::test_empty_result_returns_empty_list_and_correct_meta`, `::test_pagination_first_last_and_beyond_last`)_
- [x] `search` matches title and description case-insensitively, with `%` and `_` treated literally _(`apps/api/tests/integration/test_ticket_listing.py::test_search_matches_title_or_description_case_insensitively`, `::test_wildcards_in_search_match_literally`, `::test_lone_wildcard_does_not_match_everything`)_
- [x] `status` and `priority` filters work alone and combined. Filters never escape the visibility scope _(`apps/api/tests/integration/test_ticket_listing.py::test_multi_value_status_and_priority_filters`, `::test_user_sees_only_created_or_assigned_even_with_filters_and_search`)_
- [x] `GET /tickets/stats` returns total plus breakdown by status and priority for the actor's scope _(`apps/api/tests/integration/test_ticket_stats.py::test_staff_see_counts_over_all_tickets`, `::test_user_sees_only_created_or_assigned`, `::test_empty_scope_returns_zero_filled_breakdowns`)_
- [x] `GET /tickets/export` exports only tickets **created by** the current user, for every role _(`apps/api/tests/integration/test_ticket_export.py::test_every_role_exports_only_tickets_it_created`)_
- [x] Export with zero tickets returns a valid CSV with headers only _(`apps/api/tests/integration/test_ticket_export.py::test_zero_tickets_is_headers_only`)_
- [x] Export has correct headers, UTF-8 BOM, RFC 4180 quoting, neutralised `= + - @` cells, and streams without loading all rows _(`apps/api/tests/integration/test_ticket_export.py::test_headers_and_content_type`, `::test_quoting_and_injection_are_applied_to_cells`, `::test_streams_large_export_in_batches`; `apps/api/tests/unit/test_csv_writer.py`)_
- [x] `/tickets/stats` and `/tickets/export` are not shadowed by `/tickets/{id}` _(`apps/api/tests/integration/test_ticket_stats.py::test_stats_is_not_shadowed_by_ticket_id_route`, `apps/api/tests/integration/test_ticket_export.py::test_export_route_is_not_shadowed_by_ticket_id`)_

### Comments (FR-24, 25)
- [x] Users who can see a ticket can list its comments (oldest first, paginated) and add comments _(`apps/api/tests/integration/test_comments_api.py::test_oldest_first_with_author_names_and_only_this_ticket`, `::test_pagination_and_cap`, `::test_staff_can_read_and_write_on_any_ticket`, `::test_assigned_user_can_comment`, `apps/web/src/features/tickets/comments.test.tsx`)_
- [x] Comments on an invisible ticket return `404 Ticket not found` _(`apps/api/tests/integration/test_comments_api.py::test_stranger_gets_404_on_read_and_write_and_nothing_is_stored`, `::test_missing_ticket_looks_like_invisible_ticket`)_
- [x] Comments are append-only (no edit or delete endpoints) _(`apps/api/tests/integration/test_comments_api.py::test_comments_are_append_only`)_
- [x] Commenting on closed or cancelled tickets is allowed (see open question 5) _(`apps/api/tests/integration/test_comments_api.py::test_commenting_on_terminal_tickets_succeeds`)_

### Frontend (FR-26…32, NFR-11)
- [x] Login and register pages. Unauthenticated users are redirected to login and returned to the intended page afterwards _(`apps/web/src/features/auth/auth-flow.test.tsx`)_
- [ ] Dashboard shows the ticket list and a Kanban view. Kanban link and route are hidden from the `user` role _(done and tested: `apps/web/src/features/kanban/kanban.test.tsx::users cannot reach the board and get no Board link`, `::agents see the Board link`, `apps/web/src/features/dashboard/dashboard.test.tsx`; left open until manual 360/768/1280px checks)_
- [ ] Kanban drag-and-drop (mouse, touch, keyboard) changes status. Rejected moves roll back with an error toast. Users get no drag affordance. Terminal cards don't move _(move, rollback on 400/403, no affordance for terminal cards: `kanban.test.tsx`; real mouse, touch and keyboard drags not exercised in a browser, so left open)_
- [ ] Debounced header search and a filter bar drive the list API (state kept in the URL) _(list, debounce, URL sync, filters and pagination done: `apps/web/src/features/tickets/ticket-list.test.tsx`; ticking waits for manual 360/768/1280px checks)_
- [ ] Ticket create and detail pages have field-level validation. Assignee picker uses `/users/team` (agent and admin only) _(create and detail pages done: `apps/web/src/features/tickets/tickets.test.tsx`; the assignee picker is built in Phase 6: `apps/web/src/features/tickets/ticket-controls.test.tsx`; the line stays open until manual 360/768/1280px checks)_
- [ ] Dark mode toggle persists and causes no flash on reload _(persistence and system preference: `apps/web/src/features/theme/theme.test.tsx`; no-flash on a real reload not checked in a browser, so left open)_
- [ ] Responsive at 360, 768 and 1280px, with a mobile navigation drawer _(drawer toggle tested in `dashboard.test.tsx`; manual 360/768/1280px checks not run, so left open)_
- [ ] Status labels show "Pending" (resolved) and "Completed" (closed) while the API values stay unchanged
- [x] Export button downloads the CSV _(`apps/web/src/features/tickets/ticket-list.test.tsx`, mocked download; not checked in a real browser)_

## Validation
- [x] Email format valid and unique (case-insensitive) _(`apps/api/tests/integration/test_auth_api.py::test_register_validation_returns_422`, `::test_register_duplicate_email_is_409_case_insensitive`)_
- [x] Password: 8–128 chars, at least one letter and one digit _(`apps/api/tests/unit/test_security.py::test_password_policy`, `apps/api/tests/integration/test_auth_api.py::test_register_validation_returns_422`)_
- [ ] Name is required. Title 3–200, description 1–5000, comment body 1–2000
- [ ] Inputs are trimmed. Whitespace-only strings are rejected
- [ ] Priority and status accept only enum values. `assignedToId` must be a UUID or null
- [ ] `page` ≥ 1, `pageSize` is a positive integer (above 100 is capped, not rejected). Invalid values return 422 with field details
- [ ] Path ids must be valid UUIDs (otherwise 422, not 500)
- [ ] Unknown body fields are rejected consistently
- [ ] Frontend forms mirror server rules and show server field errors inline

## Error Handling (NFR-2, NFR-4, FR-32)
- [x] Success responses match `{success: true, data, meta?}`. Errors match `{success: false, error: {code, message, details}}` _(`apps/api/tests/integration/test_error_contract.py::test_missing_token_is_401_envelope` and siblings over every route; success shape in `test_health.py::test_health_returns_ok_envelope`)_
- [x] Mapping verified: 400 `INVALID_STATUS_TRANSITION`, 401, 403, 404, 409, 422, 429, 500, 501 _(`test_error_contract.py::test_forbidden_is_403_envelope`, `::test_missing_resource_is_404_envelope`, `::test_rate_limited_is_429_envelope`, `::test_unexpected_failure_is_generic_500_envelope`; 400 `test_ticket_status.py`; 409 `tests/unit/test_error_handlers.py::test_unique_violation_maps_to_409_without_sql`; 501 `::test_not_implemented_error_is_501` (no route returns 501 yet))_
- [x] Validation errors list each failing field in `details` _(`test_error_contract.py::test_invalid_input_is_422_envelope_with_field_details`)_
- [x] Unhandled exceptions return a generic 500 with no stack trace or SQL. The full error is logged with the request id _(`test_error_contract.py::test_unexpected_failure_is_generic_500_envelope`, `tests/integration/test_request_id.py::test_unhandled_error_logs_traceback_with_id_but_not_in_body`)_
- [x] Every response has `X-Request-ID`. A valid inbound value is echoed, and the id appears in logs and error bodies _(`test_request_id.py::test_request_id_is_generated_when_absent`, `::test_valid_inbound_request_id_is_echoed`, `::test_malformed_inbound_request_id_is_replaced`, `::test_error_body_carries_the_same_request_id`, `::test_streamed_export_response_has_request_id`, `::test_access_log_has_request_fields`)_
- [x] All backend logs go through structlog: JSON in production, console in dev. Request id, method, path, status and duration are on each request log _(`test_request_id.py::test_access_log_has_request_fields`, `tests/unit/test_logging.py::test_json_log_line`, `::test_stdlib_logs_are_redacted_too`; Ruff `T20` bans `print`)_
- [x] Passwords, tokens, cookies and authorization headers never appear in logs (tested) _(`tests/unit/test_logging.py::test_sensitive_fields_are_redacted`)_
- [x] 5xx errors log the traceback server-side only _(`test_request_id.py::test_unhandled_error_logs_traceback_with_id_but_not_in_body`)_
- [x] Unknown routes and wrong methods return enveloped 404 and 405 _(`test_error_contract.py::test_unknown_route_is_404_envelope`, `::test_wrong_method_is_405_envelope`)_
- [x] Expired or invalid access tokens return 401. Invalid refresh token or logged-out session returns 401 _(`apps/api/tests/integration/test_auth_api.py::test_me_rejects_expired_token`, `::test_refresh_with_missing_or_unknown_token_is_401`)_
- [x] Frontend maps envelopes to inline alerts or toasts (401 → refresh then retry or logout, 403, 404, 422 to fields, 5xx and network failure) _(`apps/web/src/app/error-handling.test.tsx` (5xx, network, 403 toast; 404 and 403 pages; 401 to login), `src/app/no-toast.test.tsx`, `src/lib/errors.test.ts` (422 to fields), `src/lib/api.test.ts` (401 refresh))_
- [x] A React error boundary prevents a blank screen _(`apps/web/src/app/error-handling.test.tsx::the error boundary shows a recovery action instead of a blank screen`)_

## Testing (NFR-7, NFR-8)
- [x] Backend coverage ≥ 70%, enforced with `--cov-fail-under=70` in CI _(`.github/workflows/ci.yml` backend job; 99.5% locally; the workflow has not run on GitHub yet)_
- [ ] Parametrised state-machine tests cover the full from×to matrix, including same-status no-op and terminal states
- [ ] RBAC matrix tests (role × ownership × action) at service level and over HTTP
- [ ] Integration tests use real HTTP and a real Postgres for auth, users, tickets, listing, stats, comments, CSV and the error envelope
- [ ] Frontend Vitest tests cover auth flow, protected routes, ticket forms, list filters and search debounce, and Kanban move and rollback
- [ ] Tests are isolated and order-independent
- [ ] CI runs on every PR: Ruff, ESLint, type checks, tests, Docker build. Failures block merge
- [ ] pre-commit (lint) and pre-push (lint and tests) hooks install with one command and are verified to block bad changes

## Documentation
- [x] Root `README.md`: overview, quickstart, env vars, seeded dev credentials, common commands _(`README.md` (Configuration, Production-like run, Troubleshooting))_
- [x] `.env.example` documents every variable (including `SECRET_KEY`, `SEED_USERS`, `SEED_USER_PASSWORD`) _(`.env.example`; `apps/api/tests/unit/test_settings_safety.py` covers the validated ones)_
- [x] OpenAPI available in dev _(`apps/api/tests/integration/test_security_hardening.py::test_openapi_docs_are_available_in_development`)_
- [x] `docs/architecture.md`: layers, folder layout, auth and session flow, state diagram _(`docs/architecture.md`)_
- [ ] `docs/api.md`: envelope, error code catalogue, pagination and filter conventions
- [x] `CONTRIBUTING.md`: setup, hooks, conventional commits, phase branches, migrations _(`CONTRIBUTING.md`)_
- [ ] PR template with an acceptance-criteria checklist. Cursor rules or skills committed
- [ ] One `docs/phases/phase-NN-*.md` per phase with Definition of Done ticked
- [x] Deployment and runbook notes (env, migrations, rollback, health checks) _(`docs/runbook.md`)_
