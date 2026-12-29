# Phase 7 – Dashboard, Kanban, Dark Mode & Responsive

| | |
|---|---|
| **Status** | Not started |
| **Depends on** | Phases 4, 6 |
| **Branch** | `phase-7-dashboard-ui` |
| **Requirements covered** | FR-22, FR-26…31 |

## Goal
A polished app experience: role-scoped dashboard stats, an agent/admin Kanban board with drag-and-drop, theming, and a layout that works from phone to desktop.

## Scope
**In scope:** stats endpoint and dashboard page, Kanban, theme system, responsive layout, accessibility pass.
**Out of scope:** real-time updates, custom reports, saved filters.

## Tasks
### Backend
- [ ] `GET /api/v1/tickets/stats` (registered before `/{id}`), scoped to the actor's visible tickets. Fields: total, byStatus, byPriority
- [ ] Single aggregate query per grouping (no per-status loops)
- [ ] Kanban data: reuse `GET /tickets` with a per-status page size. Optionally add an `ordering` column if manual card order is wanted (**decide, default: no**)
### Frontend
- [ ] Dashboard page: stat cards and a status and priority breakdown (accessible charts with text alternatives)
- [ ] Kanban page `/kanban` (RoleRoute agent/admin): column per status, `@dnd-kit` with mouse, touch and keyboard sensors
- [ ] Drop → status mutation with optimistic move, rollback and toast on 400/403. Terminal cards are not draggable
- [ ] Theme provider: light, dark, system. Persisted in localStorage. Inline pre-hydration script prevents flash. shadcn tokens for both themes
- [ ] Responsive shell: collapsible sidebar or drawer, sticky header, list becomes cards below `md`, Kanban scrolls horizontally with snap on mobile
- [ ] a11y: focus rings, aria-live announcements for drag moves, contrast check in both themes
### Tests
- [ ] Backend: stats per role against a fixture
- [ ] Frontend: Kanban move calls the API with the right target, rollback on error, `user` can't reach `/kanban`
- [ ] Theme toggle and persistence
- [ ] `vitest-axe` on dashboard, list and Kanban
### Manual
- [ ] Check at 360 / 768 / 1280px in light and dark

## API / Schema Changes
`GET /tickets/stats`. No migration expected.

## Risks & Notes
- DnD on touch needs an activation delay or handle, to avoid blocking scroll.
- The server is the authority. The UI must tolerate any rejected move.

## Definition of Done
- [ ] Dashboard numbers match DB for each role
- [ ] Kanban works by mouse, touch and keyboard
- [ ] No theme flash on hard reload. Dark mode has no unreadable component
- [ ] Responsive and theme acceptance criteria ticked
- [ ] Lint, types, tests, CI green. PR merged
