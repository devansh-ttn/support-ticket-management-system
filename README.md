# Support Ticket Management System

Internal support ticket app with **JWT authentication** and **RBAC** (`ADMIN` / `AGENT` / `USER`): create, search/filter, comment, export CSV, and progress tickets through an enforced lifecycle state machine.

## Stack


| Layer            | Choice                                                            |
| ---------------- | ----------------------------------------------------------------- |
| Backend          | Python 3.13+, FastAPI, Async SQLAlchemy 2.0, Alembic, Pydantic v2 |
| Auth             | bcrypt (passlib), JWT HS256 (`python-jose`), OAuth2 Bearer        |
| Package manager  | **UV** (`uv sync` / `uv run`)                                     |
| Database         | PostgreSQL 16+                                                    |
| Frontend         | React 19, Vite, Tailwind CSS, Axios, TanStack Query               |
| Local full stack | Docker Compose                                                    |




## Quick start (Docker Compose — preferred)

```bash
cp .env.example .env
docker compose up --build
```


| Service               | URL                                                                                                       |
| --------------------- | --------------------------------------------------------------------------------------------------------- |
| Frontend              | [http://localhost:5173](http://localhost:5173)                                                            |
| Backend API / OpenAPI | [http://localhost:8000](http://localhost:8000) / [http://localhost:8000/docs](http://localhost:8000/docs) |
| Postgres (host)       | `localhost:5433` → container `5432` (`ticket_db`)                                                         |


On backend start: wait for Postgres → Alembic `upgrade head` → seed users → uvicorn (reload).

```bash
docker compose down          # stop
docker compose down -v       # stop + wipe DB volume (destructive)
```



### Seed credentials (local / Compose only)

Use these after migrate + seed (or after Compose first boot). **Dev defaults only — change before any shared environment.**


| Role         | Email               | Password        |
| ------------ | ------------------- | --------------- |
| Admin        | `admin@example.com` | `AdminPass123!` |
| Agent        | `agent@example.com` | `AgentPass123!` |
| Regular User | `user@example.com`  | `UserPass123!`  |


Login: `POST /api/v1/auth/login` (OAuth2 form `username`+`password`, or JSON `{ "email", "password" }`).  
Then call protected APIs with `Authorization: Bearer <access_token>`.

---



## Host development (step-by-step)



### 1. PostgreSQL via Docker (or local service)

**Option A — Compose Postgres only:**

```bash
cp .env.example .env
docker compose up postgres -d
```

Default host connection: `postgresql+asyncpg://postgres:postgres@localhost:5433/ticket_db`

**Option B — Local Postgres:** create DB `ticket_db`, then set `DATABASE_URL` in `src/backend/.env` to your host/port.

### 2. Backend: install, migrate, seed, run

```bash
cd src/backend
cp .env.example .env
# Ensure DATABASE_URL points at your Postgres (localhost:5433 for Compose PG)
# Set SECRET_KEY for JWT signing (dev default exists in .env.example)

uv sync
uv run alembic upgrade head
uv run -m app.db.seed
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

API: [http://localhost:8000/docs](http://localhost:8000/docs) — use **Authorize** with a token from `/api/v1/auth/login`.

### 3. Frontend: install and run Vite

```bash
cd src/frontend
npm install
# Optional: echo 'VITE_API_BASE_URL=http://localhost:8000/api/v1' > .env
npm run dev
```

UI: [http://localhost:5173](http://localhost:5173)  

> Note: UI may still use a pre-JWT active-user selector; backend requires Bearer tokens. Wire Axios interceptor / login next.



### 4. Run pytest

```bash
cd src/backend
uv run pytest -q
```

Integration tests use an isolated in-memory SQLite DB (no Postgres required for the suite). Auth/RBAC coverage lives in `tests/test_auth.py` and `tests/test_rbac.py`.

---



## Ticket state machine


| From                   | Allowed next               |
| ---------------------- | -------------------------- |
| `OPEN`                 | `IN_PROGRESS`, `CANCELLED` |
| `IN_PROGRESS`          | `RESOLVED`, `CANCELLED`    |
| `RESOLVED`             | `CLOSED`                   |
| `CLOSED` / `CANCELLED` | *(none)*                   |


Illegal transitions → HTTP **422** with `code: INVALID_STATE_TRANSITION`.  
Status changes: `PATCH /api/v1/tickets/{id}/status` with `{ "status": "…" }` (Admin, Agent, or ticket creator).

## Key API notes

- Base path: `/api/v1`
- Auth: `Authorization: Bearer <jwt>` on protected routes
- Public: `POST /api/v1/auth/login`
- Snake_case JSON (`assigned_to_id`, `search`, …)
- List filters: `status`, `priority`, `search` (USER auto-scoped to own tickets)
- CSV: `GET /api/v1/tickets/export/csv` (own tickets only)



## Repository layout

```text
├── docker-compose.yml
├── .env.example
├── *.md                      # Assessment artifacts
├── ai-prompts/
├── tool-specific/cursor-workflow/
├── database/
└── src/
    ├── backend/              # FastAPI (UV)
    └── frontend/             # React (npm)
```



## Documentation map


| Doc                                           | Purpose                             |
| --------------------------------------------- | ----------------------------------- |
| `database/setup-notes.md`                     | Postgres / Alembic / seed details   |
| `api-contract.md`                             | HTTP contract including Auth & RBAC |
| `data-model.md`                               | User auth fields + ERD              |
| `ui-flow.md`                                  | Frontend screens and UX             |
| `test-results.md`                             | Latest pytest outcomes              |
| `pr-description.md`                           | PR narrative                        |
| `reflection.md` / `final-ai-usage-summary.md` | Assessment reflection               |


### **Seed logins (local/dev)**


| **Email**           | **Password**    | **Role** |
| ------------------- | --------------- | -------- |
| `admin@example.com` | `AdminPass123!` | ADMIN    |
| `agent@example.com` | `AgentPass123!` | AGENT    |
| `user@example.com`  | `UserPass123!`  | USER     |


## Current status

Core ticket lifecycle, JWT auth, bcrypt password hashing, RBAC, pytest (35 passed), React UI, and Compose stack are implemented. Frontend JWT login UX is the remaining follow-up.