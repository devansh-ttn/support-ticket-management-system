# UI Flow

## Personas & Entry
Users **sign in** with email/password (`POST /api/v1/auth/login`), receive a JWT stored in `localStorage` (`stms.accessToken`), then work tickets as that principal. Authorship for tickets/comments/CSV is taken from the JWT—not a simulated user selector.

```text
[Login] → [Ticket List] ⇄ [Create Ticket]
              │                └─ ADMIN → [Admin Users / Register]
              ▼
        [Ticket Detail]
        ├─ Edit fields / assignee (staff)
        ├─ Change status (legal next only)
        └─ Add comments
```

Unauthenticated access to protected routes redirects to `/login`. Wrong role → `/unauthorized`.

## Auth & Session
| Piece | Behavior |
|-------|----------|
| `AuthContext` | `user`, `token`, `isAuthenticated`, `loading`; `login`, `logout`, `register` |
| Hydration | On init, if token exists → `GET /auth/me` |
| Axios request interceptor | `Authorization: Bearer <token>` |
| Axios response interceptor | HTTP 401 → logout + redirect `/login` |
| `register(userData)` | Admin `POST /users` (no public self-signup) |

### Seed demo accounts
| Email | Password | Role |
|-------|----------|------|
| admin@example.com | AdminPass123! | ADMIN |
| agent@example.com | AgentPass123! | AGENT |
| user@example.com | UserPass123! | USER |

## Visual System
- Brand: **Ticket Desk** (Fraunces display + Source Sans 3 UI)
- Palette: cool ink slate surfaces with teal accent (`accent-600`)
- Atmosphere: soft dual radial gradients on page background
- Badges convey status/priority with color **and** text labels
- Navbar shows **name + role badge + Logout**

## Routes
| Path | Access |
|------|--------|
| `/login` | Public |
| `/unauthorized` | Authenticated (wrong role) |
| `/tickets` | Protected (all roles) |
| `/tickets/create` | Protected (all roles) |
| `/tickets/:ticketId` | Protected (all roles; visibility RBAC on API) |
| `/admin/users` | Protected (**ADMIN** only) |
| `/` | Redirect → `/tickets` |

## Screen — Login (`/login`)
Email + password form, client validation, `ErrorBanner` on 401/422. Success → navigate to intended path or `/tickets`.

## Screen — Ticket List (`/tickets`)
Navbar, FilterBar (`search` / status / priority), TicketList with badges. Export CSV scoped to JWT user. New Ticket → `/tickets/create`.

## Screen — Create Ticket (`/tickets/create`)
Title, description, priority; assignee dropdown for ADMIN/AGENT only. Submit → `POST /tickets` (no `created_by_id` in body).

## Screen — Ticket Detail (`/tickets/:id`)
Summary, StatusTransitionBar, edit form, comments (`POST` with `{ message }` only).

## Screen — Admin Users (`/admin/users`)
User directory + register form (name, email, password, role, active). Uses `AuthContext.register` → `POST /users`.

## Status badge colors
| Status | Style |
|--------|-------|
| OPEN | blue |
| IN_PROGRESS | yellow |
| RESOLVED | green |
| CLOSED | gray |
| CANCELLED | red |

## Status UX Rules
| Current | Enabled next actions |
|---------|----------------------|
| OPEN | Start Progress → IN_PROGRESS; Cancel → CANCELLED |
| IN_PROGRESS | Resolve → RESOLVED; Cancel → CANCELLED |
| RESOLVED | Close → CLOSED |
| CLOSED / CANCELLED | None |

API: `PATCH /api/v1/tickets/{id}/status`. 422 → error banner + refresh.

## Component Map
| Component | Responsibility |
|-----------|----------------|
| `AuthProvider` / `useAuth` | JWT session |
| `ProtectedRoute` | Auth + `allowedRoles` gate |
| `Navbar` | Identity, role badge, logout, nav actions |
| `LoginPage` | Credentials form |
| `AdminUsersPage` | Register + directory |
| `CreateTicketPage` | Create form |
| `StatusTransitionBar` | Legal transition buttons |
| `ExportCsvButton` | JWT-scoped CSV download |

## Error & Feedback Matrix
| Event | UI treatment |
|-------|--------------|
| Login failure | Error banner on login form |
| 401 mid-session | Interceptor logout → `/login` |
| Forbidden role | `/unauthorized` |
| Fetch / mutation error | `ErrorBanner` with API `detail` |
| Invalid transition | Banner + ticket refetch |
