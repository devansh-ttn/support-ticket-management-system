# AI Prompts — Design

## Logging Convention
For each design interaction capture: Prompt Text, AI Summary, Changes Accepted/Rejected, Rationale.

---

## Entry Template
### Entry N — YYYY-MM-DD
#### Prompt Text
```text
(paste prompt)
```
#### AI Summary
(one short paragraph)
#### Changes Accepted
| Change | Rationale |
|--------|-----------|
| | |
#### Changes Rejected
| Change | Rationale |
|--------|-----------|
| | |

---

## Entries

### Entry 0 — 2026-07-24 (Baseline from Planning)
#### Prompt Text
Design content was authored as part of the planning scaffold request (see `ai-prompts/planning.md` Entry 1): `design-notes.md`, `data-model.md`, `api-contract.md`, and `ui-flow.md`.

#### AI Summary
Established layered architecture, ERD, endpoint contracts, UI screens, and state-machine placement before code generation.

#### Changes Accepted
| Change | Rationale |
|--------|-----------|
| Separate PATCH vs status endpoints | Clearer enforcement boundary |
| UUID PKs + PostgreSQL enums | Strong typing at DB layer |
| Acting user via `X-User-Id` | Sufficient without full auth |

#### Changes Rejected
| Change | Rationale |
|--------|-----------|
| Status field on general update DTO | Would bypass dedicated transition API |

---

### Entry 1 — 2026-07-24 (Persistence Layer Implementation)

#### Prompt Text
```text
Implement the backend database persistence layer using Async SQLAlchemy 2.0,
Alembic, PostgreSQL, and seed data scripts.

1. Create app/core/config.py (BaseSettings + DATABASE_URL) and
   app/db/session.py (async engine, sessionmaker, get_db with transactions).
2. Define ORM models User, Ticket, Comment with enums, FKs, relationships.
3. Setup Alembic async env.py and initial migration
   (alembic versions + database/schema-or-migrations mirror).
4. Create seed scripts: database/seed-data/seed.py, seed.sql, and
   src/backend/app/db/seed.py (3–5 users, 3 tickets with comments).
5. Write database/setup-notes.md.
6. Log prompt and outcome into ai-prompts/design.md.
```

#### AI Summary
Implemented the async persistence stack: Pydantic Settings, async engine/session dependency, UUID ORM models with bidirectional relationships and PostgreSQL enums, async Alembic `env.py` plus `001_initial_schema` migration (mirrored under `database/schema-or-migrations/`), and idempotent Python/SQL seeders with four users and three tickets/comments. Unit tests for config/models/session/seed constants pass; migration + double-seed verified against a local Postgres 16 container.

#### Changes Accepted
| Change | Rationale |
|--------|-----------|
| UUID PKs + native PG enums | Matches `data-model.md` and type-safe status/priority |
| `get_db()` commit/rollback wrapper | Request-scoped transaction management as specified |
| Fixed seed UUIDs + upserts | Idempotent local demos; SQL dump stays aligned |
| Async Alembic `run_async_migrations` | Required for `asyncpg` URL |
| Thin `database/seed-data/seed.py` wrapper | Assessment path + canonical logic in `app/db/seed.py` |
| TDD unit tests in `tests/test_models.py` | Contract coverage without inventing API layer yet |

#### Changes Rejected
| Change | Rationale |
|--------|-----------|
| Importing models from `app.db.__init__` | Caused circular import; keep package init minimal |
| Relying only on Column `default=` for status/priority | Not applied on construction; added Ticket `__init__` setdefaults |
| Binding seed to port 5432 exclusively in docs | Kept `.env.example` on 5432; verification used 5433 to avoid host conflicts |

#### Verification
- `uv run pytest tests/test_models.py` → 7 passed
- `uv run alembic upgrade head` → `001_initial_schema`
- `uv run -m app.db.seed` twice → `users=4, tickets=3, comments=3` (idempotent)
