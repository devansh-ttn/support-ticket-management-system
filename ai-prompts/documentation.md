# AI Prompts — Documentation

## Logging Convention
For each documentation interaction capture: Prompt Text, AI Summary, Changes Accepted/Rejected, Rationale, and files updated.

---

## Entries

### Entry 1 — 2026-07-24
#### Prompt Text
Planning scaffold request requiring complete lifecycle assessment markdown (see `ai-prompts/planning.md`).

#### AI Summary
Produced root documentation set: requirements, acceptance criteria, implementation plan, design notes, API contract, data model, UI flow, test strategy/results shells, debugging/review/PR/reflection/AI-usage docs, tool workflow, and database setup notes.

#### Changes Accepted
| Change | Rationale |
|--------|-----------|
| Complete well-formed docs instead of TBD stubs | Explicit user requirement |
| Honest pending status in test/review/debug logs | Avoid fabricated results |

#### Changes Rejected
| Change | Rationale |
|--------|-----------|
| Inflating README with unimplemented run steps as if finished | Will update when code exists |

#### Follow-up Documentation Tasks
- Expand root `README.md` with install/migrate/seed/run/test once Phase 2+ lands
- Finalize `pr-description.md` and `final-ai-usage-summary.md` at submission

---

### Entry 2 — 2026-07-24 (UV-only local tooling)
#### Prompt Text
```text
Update backend/python application to use UV instead of pip or direct python
explicitly for local Development and running app, update to use uv instead of
pip and update same in every document for future reference.
```

#### AI Summary
Standardized backend local workflows on UV: added `pyproject.toml` + `uv.lock`, regenerated `requirements.txt` via `uv export`, and rewrote install/run/test/migrate/seed docs and Cursor rules to use `uv sync` / `uv run` only (no pip / bare venv instructions).

#### Changes Accepted
| Change | Rationale |
|--------|-----------|
| `pyproject.toml` + `uv.lock` as source of truth | Matches project UV standard |
| Docs/rules/cheatsheets → `uv run …` | Single consistent developer path |
| Keep exported `requirements.txt` | Assessment layout still lists the file |

#### Changes Rejected
| Change | Rationale |
|--------|-----------|
| Dual pip + UV instructions | User asked for UV instead of pip |
| Invoking `.venv/bin/python` in docs | Prefer `uv run` for all local commands |

---

### Entry 3 — 2026-07-24 (Docker Compose local stack)
#### Prompt Text
```text
Update application to use docker docker compose to run application locally
for python, react and postgres. Update configuration and implementation
accordingly and update documents and required files.
```

#### AI Summary
Added root `docker-compose.yml` with `postgres`, `backend`, and `frontend` services; UV-based backend Dockerfile/entrypoint (wait → migrate → seed → uvicorn); Vite React shell + Dockerfile; root `.env.example`; and docs/rules updated so Compose is the preferred local runtime while host UV remains supported.

#### Changes Accepted
| Change | Rationale |
|--------|-----------|
| Compose for PG + API + React | User request for local full-stack Docker |
| Backend entrypoint migrate/seed | Zero-touch first boot |
| Minimal React status shell | Frontend was empty; needed a runnable container |
| Separate localhost vs `postgres` DB hosts | Correct networking for host vs containers |

#### Changes Rejected
| Change | Rationale |
|--------|-----------|
| Committing real DB passwords from prior local `.env` | Secrets policy; placeholders only |
| Replacing UV with pip inside backend image | Project standard remains UV |

---

### Entry 4 — 2026-07-24 (Final submission documentation + audit)

#### Prompt Text
```text
@agent Mode: Lead Architect & Competency Evaluator

Task: Perform full codebase audit, fix any issues, finalize submission documentation,
and generate PR and reflection artifacts.

Execute the following steps:
1. Audit backend & frontend code for bugs, missing type hints, or unused imports.
2. Verify that all requirements from the specification are completely fulfilled:
   - [x] User seeded
   - [x] Ticket & Comment CRUD + status state machine
   - [x] Database persistence across restarts
   - [x] Integration tests for state machine passing
   - [x] Ticket search and filter working
   - [x] CSV export working
   - [x] Setup instructions complete in README.md
3. Write detailed submission artifacts: debugging-notes, code-review-notes,
   review-fixes, pr-description, reflection, tool-workflow, final-ai-usage-summary, README.
4. Log final documentation prompt in ai-prompts/documentation.md and ai-prompts/code-review.md.
```

#### AI Summary
Completed full-stack audit; applied Important fixes (AppError transitions, list/detail load split, search escape, CSV sanitization/charset, frontend error/empty/debounce/blob errors, comment API test). Finalized all submission markdown artifacts and README host/Compose/pytest instructions. Verification: **21 pytest passed**, frontend build OK.

#### Changes Accepted
| Change | Rationale |
|--------|-----------|
| Audit fixes listed in `review-fixes.md` | Improves correctness/security/UX before submission |
| Full README + PR/reflection/AI-summary/tool-workflow | Explicit deliverables |
| AC-1 checked; Phases 6–7 marked met | Matches delivered state |

#### Changes Rejected / Deferred
| Change | Rationale |
|--------|-----------|
| Full JWT auth | Out of assessment scope |
| Complete camelCase rewrite of every api-contract example | Strengthened truth note instead |
| Full list pagination UI | Honest “Showing N of total” sufficient for scope |

#### Files Updated
- `README.md`, `debugging-notes.md`, `code-review-notes.md`, `review-fixes.md`
- `pr-description.md`, `reflection.md`, `tool-workflow.md`, `final-ai-usage-summary.md`
- `test-results.md`, `acceptance-criteria.md`, `implementation-plan.md`, `api-contract.md`
- `ai-prompts/documentation.md`, `ai-prompts/code-review.md`
- Backend/frontend source fixes (see `review-fixes.md`)

### Entry 5 — 2026-07-24 (Auth & RBAC artifact sync)

#### Prompt Text
```text
@agent Mode: Lead Architect & Technical Writer

Task: Synchronize all lifecycle artifacts with the newly implemented User Auth & RBAC features.

Execute the following steps:
1. Update requirements-analysis.md — move Auth/Roles/API authorization from Stretch to Core.
2. Update api-contract.md — document POST /auth/login, GET /auth/me, Bearer headers.
3. Update data-model.md — hashed_password, is_active, role on User.
4. Update acceptance-criteria.md — JWT, password hashing, RBAC checkboxes.
5. Update README.md — seed credentials for Admin/Agent/Regular User.
6. Log in ai-prompts/documentation.md and update final-ai-usage-summary.md.
```

#### AI Summary
Synchronized planning and delivery docs with the implemented JWT/bcrypt/RBAC stack:
- Requirements: auth moved from out-of-scope into Core Capabilities + FR-1/FR-2; actors are ADMIN/AGENT/USER
- API contract: reinforced Bearer header convention + login/`/me` (already present; clarified headers on tickets)
- Data model: User entity documents `hashed_password`, `is_active`, `role` + migration `002`
- Acceptance criteria: new AC-2 (auth) and AC-3 (RBAC); prior ACs renumbered and updated for JWT authorship
- README: seed credential table + Authorize/docs notes; frontend JWT follow-up called out
- Final AI usage summary: auth no longer described as deferred

#### Changes Accepted
| Change | Rationale |
|--------|-----------|
| Auth as Core (not Stretch/OOS) | Matches shipped backend |
| Seed credential table in README | Explicit setup deliverable |
| AC checkboxes for JWT/hashing/RBAC | Traceability to tests |

#### Changes Rejected / Deferred
| Change | Rationale |
|--------|-----------|
| Claiming frontend JWT UX complete | AC-12 leaves interceptor/ProtectedRoute unchecked |
| Public self-registration | Locked Admin-only create |

#### Files Updated
- `requirements-analysis.md`, `api-contract.md`, `data-model.md`
- `acceptance-criteria.md`, `README.md`
- `final-ai-usage-summary.md`, `ai-prompts/documentation.md`
- `implementation-plan.md` (auth phase note)
