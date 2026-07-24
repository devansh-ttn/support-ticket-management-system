# Data Model

## 1. Overview
The Support Ticket Management System persists three core entities: **User**, **Ticket**, and **Comment**. Users authenticate with bcrypt-hashed passwords and JWT access tokens. Role-based access control uses `ADMIN`, `AGENT`, and `USER`. Tickets own a lifecycle status governed by an explicit state machine. Comments are append-only child records of tickets.

## 2. Entity-Relationship Diagram

```text
┌──────────────────────────────────┐
│              users               │
├──────────────────────────────────┤
│ PK  id               UUID        │
│     name             VARCHAR     │
│ UK  email            VARCHAR     │
│     hashed_password  VARCHAR     │
│     role             ENUM/VARCHAR│
│     is_active        BOOLEAN     │
│     created_at       TIMESTAMPTZ │
└──────────────┬───────────────────┘
               │
               │ 1
               │
     ┌─────────┴─────────┐
     │                   │
     │ created_by        │ assigned_to (0..1)
     │ 1                 │
     ▼ N                 ▼ N
┌──────────────────────────────────────────┐
│                 tickets                  │
├──────────────────────────────────────────┤
│ PK  id              UUID                 │
│     title           VARCHAR(200)         │
│     description     TEXT                 │
│     priority        ENUM                 │
│     status          ENUM                 │
│ FK  assigned_to_id  → users.id (NULL)    │
│ FK  created_by_id   → users.id           │
│     created_at      TIMESTAMPTZ          │
│     updated_at      TIMESTAMPTZ          │
└──────────────────┬───────────────────────┘
                   │ 1
                   │
                   │ ticket_id
                   ▼ N
┌──────────────────────────────────────────┐
│                comments                  │
├──────────────────────────────────────────┤
│ PK  id              UUID                 │
│ FK  ticket_id       → tickets.id         │
│     message         TEXT                 │
│ FK  created_by_id   → users.id           │
│     created_at      TIMESTAMPTZ          │
└──────────────────────────────────────────┘
```

### Cardinality Summary
| Relationship | Cardinality | Notes |
|--------------|-------------|-------|
| User → Tickets created | 1 : N | `tickets.created_by_id` NOT NULL |
| User → Tickets assigned | 1 : N | `tickets.assigned_to_id` NULLABLE |
| Ticket → Comments | 1 : N | `comments.ticket_id` NOT NULL |
| User → Comments authored | 1 : N | `comments.created_by_id` NOT NULL |

## 3. Enumerations

### UserRole
| Value | Meaning |
|-------|---------|
| `ADMIN` | Full system access; user CRUD |
| `AGENT` | All tickets; assignee/status/comments; list users |
| `USER` | Own tickets; comments on own tickets; own CSV export |

### Priority
| Value | Meaning |
|-------|---------|
| `LOW` | Minor / cosmetic |
| `MEDIUM` | Normal priority (default on create) |
| `HIGH` | Elevated impact |
| `URGENT` | Immediate attention required |

### Status
| Value | Terminal? | Meaning |
|-------|-----------|---------|
| `OPEN` | No | Newly created / awaiting work |
| `IN_PROGRESS` | No | Actively being worked |
| `RESOLVED` | No | Fix applied; awaiting close |
| `CLOSED` | Yes | Completed and closed |
| `CANCELLED` | Yes | Abandoned / no longer valid |

## 4. Relational Schema (PostgreSQL)

### 4.1 `users`
```sql
CREATE TABLE users (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name             VARCHAR(120) NOT NULL,
    email            VARCHAR(255) NOT NULL,
    hashed_password  VARCHAR(255) NOT NULL,
    role             VARCHAR(50)  NOT NULL DEFAULT 'USER',
    is_active        BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_users_email UNIQUE (email)
);
```

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | UUID | PK | Default `gen_random_uuid()` |
| `name` | VARCHAR(120) | NOT NULL | Display name |
| `email` | VARCHAR(255) | NOT NULL, UNIQUE | Login identity (indexed via unique constraint) |
| `hashed_password` | VARCHAR(255) | NOT NULL | bcrypt hash; never exposed in API responses |
| `role` | VARCHAR(50) | NOT NULL, default `USER` | Application enum `ADMIN` \| `AGENT` \| `USER` |
| `is_active` | BOOLEAN | NOT NULL, default `TRUE` | Inactive users cannot authenticate |
| `created_at` | TIMESTAMPTZ | NOT NULL, default `NOW()` | Creation timestamp |

Auth columns (`hashed_password`, `is_active`) added in Alembic revision `002_user_auth_fields` (mirrored under `database/schema-or-migrations/`).

### 4.2 `tickets`
```sql
CREATE TYPE ticket_priority AS ENUM ('LOW', 'MEDIUM', 'HIGH', 'URGENT');
CREATE TYPE ticket_status AS ENUM (
    'OPEN', 'IN_PROGRESS', 'RESOLVED', 'CLOSED', 'CANCELLED'
);

CREATE TABLE tickets (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title           VARCHAR(200) NOT NULL,
    description     TEXT NOT NULL,
    priority        ticket_priority NOT NULL DEFAULT 'MEDIUM',
    status          ticket_status NOT NULL DEFAULT 'OPEN',
    assigned_to_id  UUID NULL REFERENCES users(id) ON DELETE SET NULL,
    created_by_id   UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_tickets_title_len CHECK (char_length(title) BETWEEN 1 AND 200),
    CONSTRAINT ck_tickets_description_nonempty CHECK (char_length(description) > 0)
);
```

### 4.3 `comments`
```sql
CREATE TABLE comments (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ticket_id      UUID NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    message        TEXT NOT NULL,
    created_by_id  UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_comments_message_nonempty CHECK (char_length(message) > 0)
);
```

## 5. Indexes

| Index | Table | Columns / Expression | Purpose |
|-------|-------|----------------------|---------|
| `uq_users_email` | `users` | `email` | Unique identity / login lookup |
| `ix_tickets_status` | `tickets` | `status` | Filter by status |
| `ix_tickets_priority` | `tickets` | `priority` | Filter by priority |
| `ix_tickets_created_by_id` | `tickets` | `created_by_id` | Export “my tickets”; ownership queries |
| `ix_tickets_assigned_to_id` | `tickets` | `assigned_to_id` | Assignee workload views |
| `ix_tickets_created_at` | `tickets` | `created_at DESC` | Default list ordering |
| `ix_comments_ticket_id` | `comments` | `ticket_id` | Load comments for ticket detail |
| `ix_comments_created_at` | `comments` | `ticket_id, created_at` | Ordered comment threads |

```sql
CREATE INDEX ix_tickets_status ON tickets (status);
CREATE INDEX ix_tickets_priority ON tickets (priority);
CREATE INDEX ix_tickets_created_by_id ON tickets (created_by_id);
CREATE INDEX ix_tickets_assigned_to_id ON tickets (assigned_to_id);
CREATE INDEX ix_tickets_created_at ON tickets (created_at DESC);
CREATE INDEX ix_comments_ticket_created_at ON comments (ticket_id, created_at);
```

## 6. State Transition Constraints

### 6.1 Allowed Transitions
| From | To | Allowed |
|------|----|---------|
| `OPEN` | `IN_PROGRESS` | Yes |
| `OPEN` | `CANCELLED` | Yes |
| `IN_PROGRESS` | `RESOLVED` | Yes |
| `IN_PROGRESS` | `CANCELLED` | Yes |
| `RESOLVED` | `CLOSED` | Yes |
| Any other pair | — | **No** → HTTP 422 `INVALID_STATE_TRANSITION` |

### 6.2 Enforcement Rules
1. Initial status on insert is always `OPEN`.
2. Status mutations occur only via `PATCH /api/v1/tickets/{id}/status`.
3. Caller must be `ADMIN`, `AGENT`, or the ticket creator (else **403**).
4. Illegal transitions raise HTTP **422**.
5. Field updates (`PATCH`) must not modify `status`.

## 7. Integrity & Auth Rules
- Passwords are stored only as bcrypt hashes; never returned by the API.
- Inactive users (`is_active=false`) cannot obtain tokens.
- Ticket/comment authorship is taken from the JWT principal (`sub` = user UUID).
- Deleting a ticket cascades to its comments.
- `updated_at` is refreshed on every successful ticket mutation.

## 8. Mapping to Application Layers
| Concern | Location |
|---------|----------|
| ORM models | `src/backend/app/models/` |
| Password/JWT helpers | `src/backend/app/core/security.py` |
| Auth deps | `src/backend/app/api/deps.py` |
| Pydantic schemas | `src/backend/app/schemas/` |
| State machine | `src/backend/app/services/state_machine.py` |
| Alembic revisions | `src/backend/alembic/` and `database/schema-or-migrations/` |
| Seed scripts | `src/backend/app/db/seed.py` |
