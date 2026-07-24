# Cursor Workflow Notes

## Purpose
Capture Cursor-specific patterns used while delivering the Support Ticket Management System assessment.

## Project Rules to Keep Active
| Rule file | Enforce |
|-----------|---------|
| `.cursorrules` | Stack, modularity, typing, seeding, error handling |
| `.cursor/rules/00-project-core.mdc` | Directory layout & complexity limits |
| `.cursor/rules/01-backend-fastapi.mdc` | Async SQLAlchemy, Pydantic v2, DI |
| `.cursor/rules/02-frontend-react.mdc` | Components vs services, async UX states |
| `.cursor/rules/03-state-machine-testing.mdc` | Transition allow-list + pytest mandates |
| `.cursor/rules/04-artifacts-and-workflow.mdc` | Sync markdown when code/tests change |

## Recommended Agent Loop
1. Read relevant rule + artifact (e.g. `api-contract.md`) before generating code.
2. Implement the smallest vertical slice.
3. Run targeted verification (pytest / smoke).
4. Update `ai-prompts/<phase>.md` with accept/reject notes.
5. Update `test-results.md` or `debugging-notes.md` when applicable.

## Prompt Patterns That Worked
- **Constraint-forward prompts:** paste endpoint list + state transitions + “do not invent users CRUD”.
- **Artifact sync prompts:** “update X.md to match the code just written”.
- **Verification prompts:** “only claim pass after running pytest; paste output into test-results.md”.

## Anti-Patterns to Avoid
- Generating monolith routers or god-components
- Putting status changes on PATCH because “it’s convenient”
- Committing `.env` with real credentials
- Marking acceptance criteria done without evidence

## Local Command Cheatsheet
```bash
# Full stack (preferred)
cp .env.example .env
docker compose up --build

# Backend — UV on host (DB via Compose)
docker compose up postgres -d
cd src/backend
uv sync
uv run alembic upgrade head
uv run -m app.db.seed
uv run uvicorn main:app --reload
uv run pytest -q

# Frontend host-only
cd src/frontend
npm install
npm run dev
```

## Session Log

### 2026-07-24 — Planning Scaffold
- Created full directory hierarchy and lifecycle artifacts via Cursor Agent.
- Logged planning prompt in `ai-prompts/planning.md`.
- No application runtime started.
