# Phase 7 — Dashboard, Kanban, dark mode, responsive

## P1 — Implement Phase 7
**Prompt (summary):** > Implement Phase 7 from `docs/phases/phase-07-dashboard-darkmode-responsive.md` on a new branch stacked on the state-machine branch: stats endpoint, dashboard, Kanban that uses the Phase 6 status endpoint with optimistic move and rollback, dark mode, responsive shell, tests. Follow the project rules, keep the diff small, add only the dependency the phase names, and keep all gates green.

**AI response:**
- Backend: `GET /tickets/stats` registered next to the other ticket routes. The repository runs one `GROUP BY` per breakdown inside the actor's visibility scope. The service zero-fills every status and priority key. Tests cover staff, scoped users, an empty scope, 401, routing and a query-count check.
- Frontend:
  - Dashboard with stat cards and status and priority breakdowns. Bars are decorative and the labels and counts are real text.
  - `/kanban` behind `RoleRoute` for agent and admin. One list query per status column with `pageSize=100`. `@dnd-kit/core` with mouse, touch (250 ms delay) and keyboard sensors. Terminal cards are not draggable. A per-card "Move to" select gives a keyboard and screen-reader path and is what the tests drive.
  - `useMoveTicket` moves the card optimistically, snapshots the cached columns, and restores them on error.
  - Theme provider (light, dark, system), saved in localStorage, with an inline pre-hydration script in `index.html`.
  - Responsive sticky header with a drawer below `md`. The list already switches to cards below `md`.
- Tests: 17 new Vitest tests (theme, Kanban move, rollback on 400 and 403, terminal cards, role guard, axe on dashboard and board, drawer) and 6 new backend integration tests.

**Accepted:** The existing `/` route as the dashboard (stats plus list, FR-27) and `/kanban` as a separate page. No ordering column, as the phase doc defaults to.
**Changed:** The phase says "toast". There is no toast library, so rejected moves show an inline `role="alert"` banner, as in Phase 6.
**Rejected:** Adding a toast or chart library, and a manual card-order column.
**Why:** No new dependency beyond `@dnd-kit/core` and the smallest diff that meets the requirements.

## P2 — Corrections found while implementing
**Prompt (summary):** (Same session, no new prompt.) What failed on the first attempt.

**AI response:**
- mypy rejected the first repository version, which reused the list filter helper on multi-column selects. It now builds one explicit visibility clause and applies it to two `GROUP BY` statements.
- The first Kanban move test failed because the mock server kept returning the ticket in its old column on the refetch after the move. The mock now applies the move like the real server does.
- Long lines over the 100-character web style were wrapped by hand, as there is no formatter configured.
- Not done: manual 360/768/1280px and theme checks, a real hard-reload flash check, and real pointer or touch drags (jsdom has no layout, so tests drive the move through the select and unit-test `decideMove`). Contrast ratios were not measured. The responsive, Kanban drag and dark-mode acceptance lines therefore stay unticked.

**Accepted:** Fixing the mock and the code instead of loosening assertions.
**Changed:** Repository query shape, test server behaviour, line wrapping.
**Rejected:** Ticking the frontend acceptance lines that need a browser.
**Why:** A box is ticked only when a test or documented manual check verifies it.
