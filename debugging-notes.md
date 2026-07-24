# Debugging Notes

## Purpose
Capture defects discovered during implementation/testing, root cause analysis, and resolutions.

## Log Format
Date, Symptom, Repro, Root Cause, Fix, Verification, Related files.

---

## Entries

### 2026-07-24 — SQLite vs PostgreSQL ENUM/UUID in pytest
- **Symptom:** Async integration tests failed on `create_all` / insert when using the real PostgreSQL ENUM and `UUID` column types against in-memory SQLite.
- **Repro:** Point pytest engine at `sqlite+aiosqlite://` and call `Base.metadata.create_all` with production models unchanged.
- **Root Cause:** SQLAlchemy emitted Postgres-native ENUM/UUID DDL that SQLite cannot execute; UUID affinity also differed.
- **Fix:** `tests/conftest.py` `_sqlite_type_compat()` temporarily sets `native_enum=False` on ENUM columns and swaps `postgresql.UUID` for portable `Uuid(as_uuid=True)` during schema create, then restores originals.
- **Verification:** `uv run pytest -q` → **21 passed**.
- **Related files:** `src/backend/tests/conftest.py`, `src/backend/app/models/*`

### 2026-07-24 — CORS blocked Vite → FastAPI during local UI bring-up
- **Symptom:** Browser console `CORS policy` / network failed when React on `:5173` called API on `:8000`.
- **Repro:** Run backend without `CORS_ORIGINS` including the Vite origin; open Ticket Desk and load users/tickets.
- **Root Cause:** FastAPI CORSMiddleware origins defaulted empty or mismatched; browser enforces same-origin unless allowed.
- **Fix:** `CORS_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]` in settings / `.env.example` / Compose; explicit origin list (not `*`) with credentials enabled for local Vite.
- **Verification:** Frontend fetch of `/api/v1/users` and ticket list succeeds from http://localhost:5173.
- **Related files:** `src/backend/main.py`, `src/backend/app/core/config.py`, `.env.example`, `docker-compose.yml`

### 2026-07-24 — Whitespace / LIKE wildcard search matched unintended rows
- **Symptom:** `search=   ` or search containing `%` / `_` returned nearly all tickets.
- **Repro:** `GET /api/v1/tickets?search=%20%20%20` or `search=%`.
- **Root Cause:** Service stripped whitespace to empty then built `LIKE '%%'`; user wildcards were not escaped.
- **Fix:** Only apply search when stripped term is non-empty; escape `\`, `%`, `_` and pass `escape='\\'` to `ilike`.
- **Verification:** Covered by filter tests + manual query; suite green after change.
- **Related files:** `src/backend/app/services/tickets.py`

### 2026-07-24 — Frontend Vite build: missing `@rollup/rollup-darwin-arm64`
- **Symptom:** `npm run build` failed with optional dependency missing; `node_modules` had macOS ACL `deny delete` from Compose volume.
- **Repro:** Host build after Docker frontend volume mount.
- **Root Cause:** npm optional-deps bug + ACL blocked clean reinstall.
- **Fix:** `chmod -N node_modules`, clean reinstall, ensure platform rollup package present.
- **Verification:** `npm run build` exit 0.
- **Related files:** `src/frontend/package-lock.json`

### 2026-07-24 — CSV blob errors opaque in UI
- **Symptom:** Failed CSV export showed generic “Request failed (4xx)” instead of API `detail`.
- **Repro:** Export with invalid `created_by_id` while `responseType: 'blob'`.
- **Root Cause:** Axios error `data` is a Blob; JSON `detail` never parsed.
- **Fix:** `getBlobApiErrorMessage` reads blob text, parses JSON, surfaces `detail`.
- **Verification:** Frontend build; error path inspected in ExportCsvButton.
- **Related files:** `src/frontend/src/services/api.js`, `ExportCsvButton.jsx`

### 2026-07-24 — passlib + bcrypt 5.x incompatibility
- **Symptom:** `get_password_hash` raised `AttributeError: module 'bcrypt' has no attribute '__about__'` then wrap-bug / 72-byte errors.
- **Repro:** `uv add passlib[bcrypt]` resolving bcrypt≥5; call `CryptContext(schemes=["bcrypt"]).hash(...)`.
- **Root Cause:** passlib 1.7.4 assumes bcrypt `__about__` and older wrap-bug detection; bcrypt 5 removed that API.
- **Fix:** Pin `bcrypt==4.0.1` in `pyproject.toml` (project dep) and re-export `requirements.txt`.
- **Verification:** Hash/verify `AdminPass123!`; full suite `27 passed`.
- **Related files:** `src/backend/pyproject.toml`, `src/backend/app/core/security.py`, `uv.lock`

### 2026-07-24 — HTTP 403 rolled back uncommitted seed users in pytest
- **Symptom:** After USER→403 on `GET /users`, AGENT token returned 401 on the next call in the same test.
- **Repro:** `test_list_users_requires_staff` with seed users only `flush`ed; dependency override committed/rolled back after each request.
- **Root Cause:** HTTPException during dependency teardown triggered session rollback of the uncommitted seed transaction, deleting users mid-test.
- **Fix:** `seed_users` commits + refreshes; `get_db` override uses try/except/else so rollback only happens when an exception escapes the yield.
- **Verification:** `uv run pytest -q` → **27 passed**.
- **Related files:** `src/backend/tests/conftest.py`

---

## Known Watchouts
| Area | Risk | Mitigation |
|------|------|------------|
| Route order `export/csv` vs `{id}` | Static path registered first | Router layout + CSV tests |
| Frontend still uses ActiveUserContext | UI not yet JWT-aware | Follow-up: interceptor + ProtectedRoute |
| Concurrent status transitions | Last write wins | Acceptable for assessment scope |
| SECRET_KEY default in settings | Dev-only default | Override via env in shared/deployed envs |
