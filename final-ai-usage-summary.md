# Final AI Usage Summary

## Overview
AI (Cursor Agent) assisted across the full assessment lifecycle: planning artifacts, design docs, backend/frontend implementation, JWT authentication & RBAC, testing, debugging, self-review, and submission documentation. Human oversight set stack constraints (UV, Compose, snake_case API), locked auth design decisions (Admin-only create, JWT-only actor, UUID PKs, form+JSON login), and signed off requirement completeness.

## Assistance by phase
| Phase | AI contribution | Human judgment |
|-------|-----------------|----------------|
| Planning | Scaffolded root markdown + AC/plan | Scoped role/stack; rejected fake “done” status |
| Design | ERD, API draft, UI flow, design notes | Initially seed-only; later approved JWT/RBAC design (Approach A) |
| Implementation (backend) | Models, Alembic, services, routers, state machine, CSV | Enforced UV; preferred `PATCH …/status` + snake_case per prompt |
| Implementation (auth) | bcrypt hashing, JWT, `RequireRole`, auth/user routers, secured tickets | Locked Admin-only registration; JWT-only authorship (no `X-User-Id`) |
| Implementation (frontend) | Components, React Query pages, badges, modals | Aligned UI to live API; JWT interceptor deferred as follow-up |
| Testing | Async fixtures, transition matrix, auth/RBAC suites | SQLite compat; named role token fixtures; **35 passed** |
| Debugging | CORS, search escape, passlib/bcrypt pin, pytest rollback | Confirmed repros; kept notes honest |
| Code review / docs | Audit fixes, README, PR, reflection, artifact sync | Auth promoted from Stretch/OOS to Core in requirements/AC |

## Quantitative snapshot (approximate)
| Activity | Relative AI share |
|----------|-------------------|
| Boilerplate & scaffolding | High |
| Domain logic (state machine, filters, RBAC) | Medium–High (reviewed closely) |
| Auth security utilities & deps | High (human-approved design first) |
| Test authoring | High |
| Architecture decisions | Low–Medium (human-led) |
| Final audit / artifact sync | Medium |
| Narrative reflection / PR prose | High (edited for accuracy) |

## Quality controls applied to AI output
- Cursor rules constrained layout, stack, and auth standards (`.cursor/rules/05-auth-security.mdc`).
- Prompt logs recorded accepted vs rejected suggestions (`ai-prompts/*`).
- Fresh verification: **35 pytest passed** (auth + RBAC + tickets + state machine); frontend build previously verified.
- Self-review findings mapped to concrete `review-fixes.md` items; docs re-synced after auth cutover.

## Net assessment
AI accelerated delivery without replacing architectural accountability. The highest-value pattern was **rules + phase prompts + verify-then-document**. Auth was deliberately designed (Approach A) before implementation, then artifacts were synchronized so requirements, contract, model, AC, and README match the running API.

## Remaining follow-up
- Frontend: store JWT, Axios Bearer interceptor, redirect on 401, `<ProtectedRoute allowedRoles={…}>`.

## Reuse recommendation
Keep this repository’s Cursor rules (including auth/RBAC), Compose/UV layout, and `ai-prompts/` logging convention as a template for future timed fullstack assessments.
