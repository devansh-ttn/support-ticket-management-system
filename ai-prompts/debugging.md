# AI Prompts — Debugging

## Logging Convention
For each debugging interaction capture: Prompt Text, AI Summary, Symptom, Root Cause, Fix Accepted/Rejected, Rationale, and cross-link to `debugging-notes.md`.

---

## Entries

### Entry 0 — 2026-07-24
No debugging sessions yet. Application runtime not started in the planning scaffold phase.

### Entry 1 — 2026-07-24 (Final audit debugging)
Cross-linked to `debugging-notes.md` entries for: SQLite ENUM/UUID compat, CORS Vite↔API, search LIKE escape, rollup ACL, CSV blob error parsing. Fixes applied during Lead Architect audit; suite green at 21 passed.

### Watchlist for Future Entries
- Alembic revision conflicts
- `export/csv` route shadowing
- Detached ORM instances on ticket detail
- Flaky async fixture teardown
- CORS misconfiguration between Vite and FastAPI
