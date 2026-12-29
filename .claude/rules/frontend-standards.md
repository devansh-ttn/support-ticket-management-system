---
paths:
  - "apps/web/**"
---

# Frontend standards

- TypeScript strict. Feature folders under `src/features`, shared UI in `src/components/ui` (shadcn/ui), helpers in `src/lib`.
- Server state: TanStack Query only. Don't copy server data into `useState` or a global store. Invalidate queries after mutations.
- Auth: `AuthContext` owns the access token **in memory only** (never localStorage/sessionStorage). Refresh on load, single-flight refresh on concurrent 401s, `ProtectedRoute` with return-to, role guard (Kanban hidden from `user`).
- No raw `fetch`/`axios` in components. All HTTP goes through the thin typed API client in `src/lib`, which unwraps the envelope and throws a typed `ApiError`. Query hooks live in the feature folder.
- Forms: react-hook-form + zod, mirroring server rules (title 3-200, description 1-5000, comment 1-2000, password 8-128 with a letter and a digit). Map server 422 `details` to inline field errors.
- Errors: inline alerts or toasts mapped from envelopes (401 refresh/logout, 403, 404, 422, 5xx, network). A top-level error boundary prevents a blank screen.
- Kanban: `@dnd-kit`, optimistic update with rollback and toast on rejection, keyboard accessible, no drag for `user`, terminal cards immovable. The status control shows only `allowedTransitions`.
- Display labels: `resolved` shows "Pending", `closed` shows "Completed". API enum values never change.
- UX: skeletons, empty states, accessible forms (WCAG 2.1 AA), dark mode with no flash, responsive from 360px with a mobile nav drawer. Debounce header search; keep list filters and pagination in the URL.
