# Candidate Information

## Role
Senior Full-Stack Engineer

## Technology Stack
| Layer | Technologies |
|-------|----------------|
| Backend language | Python 3.13+ |
| Package manager | UV (`uv sync`, `uv run`) |
| Local runtime | Docker Compose (Postgres, FastAPI, React) |
| API framework | FastAPI |
| ORM / DB access | Async SQLAlchemy 2.0, `asyncpg` |
| Schema validation | Pydantic v2 |
| Migrations | Alembic |
| Database | PostgreSQL 16+ |
| Frontend | ReactJS 19+, Vite, Tailwind CSS |
| HTTP / data fetching | Axios / React Query |
| Icons | Lucide React |
| Testing | Pytest (async), frontend unit/integration as applicable |

## Assessment Scope
Build a Support Ticket Management System that allows internal users to create, update, comment on, search, filter, export, and progress support tickets through a defined lifecycle state machine.

## Deliverables
- Fully scaffolded repository matching the required assessment layout
- Backend API under `src/backend/`
- Frontend application under `src/frontend/`
- Database migrations and seed data under `database/`
- Lifecycle assessment artifacts at repository root and under `ai-prompts/`

## Constraints
- Users are seeded only (no user CRUD APIs)
- Ticket status changes must enforce the documented state machine
- Invalid transitions return HTTP 422
- Secrets must never be committed; use `.env.example` only
- Prefer modular, single-responsibility modules with strict typing
