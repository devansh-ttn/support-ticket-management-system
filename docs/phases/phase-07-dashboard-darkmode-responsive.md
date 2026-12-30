# Phase 7 – Dashboard, Kanban, Dark Mode & Responsive

| | |
|---|---|
| **Status** | Implemented; manual 360/768/1280px and theme checks not run, pointer/touch drag not exercised in a real browser (jsdom has no layout) |
| **Depends on** | Phases 4, 6 |
| **Branch** | `phase-7-dashboard` |
| **Requirements covered** | FR-22, FR-26…31 |

## Goal
A polished app experience: role-scoped dashboard stats, an agent/admin Kanban board with drag-and-drop, theming, and a layout that works from phone to desktop.

## Scope
**In scope:** stats endpoint and dashboard page, Kanban, theme system, responsive layout, accessibility pass.
**Out of scope:** real-time updates, custom reports, saved filters.

## Tasks
### Backend
- [x] `GET /api/v1/tickets/stats` (registered before `/{id}`), scoped to the actor's visible tickets. Fields: total, byStatus, byPriority _(`apps/api/tests/integration/test_ticket_stats.py`)_
- [x] Single aggregate query per grouping (no per-status loops) _(`test_stats_uses_two_aggregate_queries` (one GROUP BY for status, one for priority))_
- [x] Kanban data: reuse `GET /tickets` with a per-status page size. Optionally add an `ordering` column if manual card order is wanted (**decide, default: no**) _(reuses `GET /tickets?status=<s>&pageSize=100` per column; no ordering column (default))_
### Frontend
- [x] Dashboard page: stat cards and a status and priority breakdown (accessible charts with text alternatives) _(`apps/web/src/features/dashboard/dashboard.test.tsx`)_
- [x] Kanban page `/kanban` (RoleRoute agent/admin): column per status, `@dnd-kit` with mouse, touch and keyboard sensors _(`apps/web/src/features/kanban/kanban.test.tsx`; pointer and touch drag not exercised in jsdom, keyboard and screen-reader path is the per-card Move select plus dnd-kit KeyboardSensor)_
- [x] Drop → status mutation with optimistic move, rollback and toast on 400/403. Terminal cards are not draggable _(`kanban.test.tsx` (move, 400 and 403 rollback, terminal cards))_
- [x] Theme provider: light, dark, system. Persisted in localStorage. Inline pre-hydration script prevents flash. shadcn tokens for both themes _(`apps/web/src/features/theme/theme.test.tsx`; inline script in `apps/web/index.html`; no-flash on a real hard reload not checked in a browser)_
- [x] Responsive shell: collapsible sidebar or drawer, sticky header, list becomes cards below `md`, Kanban scrolls horizontally with snap on mobile _(drawer tested in `dashboard.test.tsx`; the list already switches table to cards below `md`; layout not visually checked)_
- [x] a11y: focus rings, aria-live announcements for drag moves, contrast check in both themes _(focus rings and aria-live announcements added; vitest-axe passes; contrast not measured)_
### Tests
- [x] Backend: stats per role against a fixture _(`test_ticket_stats.py`)_
- [x] Frontend: Kanban move calls the API with the right target, rollback on error, `user` can't reach `/kanban` _(`kanban.test.tsx`)_
- [x] Theme toggle and persistence _(`theme.test.tsx`)_
- [x] `vitest-axe` on dashboard, list and Kanban _(dashboard and Kanban: yes; list: already covered in `ticket-list.test.tsx`)_
### Manual
- [ ] Check at 360 / 768 / 1280px in light and dark

## API / Schema Changes
`GET /tickets/stats`. No migration expected.

## Notes on this implementation
- Decisions: no manual-order column (default). `/` is the dashboard (stats plus list, FR-27); the board is `/kanban`.
- Deviation: the phase says "toast"; there is no toast library, so rejected moves use an inline `role="alert"` banner (same as Phase 6). Moves the card's own `allowedTransitions` rule out are rejected client-side with the same banner; everything else goes to the server.
- Dependency added: `@dnd-kit/core` only (named in this doc).
- Not verified: manual 360/768/1280px in both themes, real pointer/touch drag, contrast ratios, no-flash on hard reload.

## Risks & Notes
- DnD on touch needs an activation delay or handle, to avoid blocking scroll.
- The server is the authority. The UI must tolerate any rejected move.

## Definition of Done
- [ ] Dashboard numbers match DB for each role
- [ ] Kanban works by mouse, touch and keyboard
- [ ] No theme flash on hard reload. Dark mode has no unreadable component
- [ ] Responsive and theme acceptance criteria ticked
- [ ] Lint, types, tests, CI green. PR merged
