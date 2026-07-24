# AI Prompts — Planning

## Entry 1 — 2026-07-24

### Prompt Text
```text
Initialize the entire directory structure and write all structural lifecycle
assessment artifacts for the Support Ticket Management System according to the
strict requirements.

Execute the following steps:
1. Scaffold the exact directory hierarchy:
   - root markdown artifacts (candidate-info.md, tool-workflow.md,
     requirements-analysis.md, acceptance-criteria.md, implementation-plan.md,
     design-notes.md, api-contract.md, data-model.md, ui-flow.md,
     test-strategy.md, test-results.md, debugging-notes.md,
     code-review-notes.md, review-fixes.md, pr-description.md, reflection.md,
     final-ai-usage-summary.md)
   - ai-prompts/ with planning.md, design.md, implementation.md, testing.md,
     debugging.md, code-review.md, documentation.md
   - tool-specific/cursor-workflow/
   - database/schema-or-migrations/, database/seed-data/, database/setup-notes.md
   - src/backend/ and src/frontend/

2. Populate candidate-info.md: Role Senior Full-Stack Engineer; stack Python,
   FastAPI, PostgreSQL, ReactJS.

3. Populate requirements-analysis.md with functional & non-functional
   requirements and entity definitions for User, Ticket, Comment.

4. Populate data-model.md with ERD, relational schema, indexes, state
   transition constraints.

5. Populate api-contract.md for users list, ticket CRUD/filter/detail/status/
   comments, and CSV export endpoints.

6. Log this prompt and execution plan in ai-prompts/planning.md.

Do not write dummy placeholders; provide complete, well-formed markdown files.
```

### AI Summary
Scaffolded the full assessment directory tree (artifacts, `ai-prompts/`, `tool-specific/cursor-workflow/`, `database/`, layered `src/backend` and `src/frontend` folders). Authored complete lifecycle markdown—not stubs—including candidate info, requirements with entity definitions, data model (ERD/DDL/indexes/state machine), API contract for all eight endpoint groups, plus supporting workflow, acceptance, implementation, design, UI, test, review, PR, reflection, and AI-usage documents. Logged this planning interaction here.

### Execution Plan Followed
1. Read project rules (structure, FastAPI, React, state machine, artifact sync).
2. Create directories and `.gitkeep` markers for empty trees.
3. Write primary planning deliverables: `candidate-info.md`, `requirements-analysis.md`, `data-model.md`, `api-contract.md`.
4. Write remaining structural lifecycle artifacts for later phases (pre-populated with real content and honest “pending implementation” status where no runs exist yet).
5. Write `database/setup-notes.md` and Cursor workflow notes.
6. Initialize other `ai-prompts/*.md` phase logs for ongoing capture.
7. Record this prompt entry with accept/reject rationale.

### Changes Accepted
| Artifact / path | Accepted? | Rationale |
|-----------------|-----------|-----------|
| Full directory scaffold | Yes | Matches `.cursor/rules/00-project-core.mdc` layout |
| `candidate-info.md` | Yes | Role and stack match assessment brief |
| `requirements-analysis.md` | Yes | Entities and FR/NFR complete and explicit |
| `data-model.md` | Yes | ERD, DDL, indexes, five valid transitions + 422 rule |
| `api-contract.md` | Yes | Documents all required endpoints with payloads/errors |
| Remaining root artifacts | Yes | Well-formed phase documents enable sync rule compliance |
| `database/setup-notes.md` | Yes | Concrete local setup without committing secrets |
| `ai-prompts/planning.md` (this file) | Yes | Required prompt logging |

### Changes Rejected
| Suggestion / alternative | Rejected? | Rationale |
|--------------------------|-----------|-----------|
| Nest everything under `ai-practical-assessment/` subfolder inside repo | Yes | Workspace root already is the assessment project; nesting would break expected paths |
| Implement full FastAPI/React application in the same step | Yes | Prompt scoped to structure + structural lifecycle artifacts |
| Invent runtime auth/JWT | Yes | Out of scope; seeded users + `X-User-Id` documented instead |
| Soft-delete / attachments / notifications in requirements | Yes | YAGNI relative to stated assessment scope |

### Outcomes
- Planning phase artifacts ready for design confirmation and implementation.
- State machine locked to: OPEN→IN_PROGRESS, IN_PROGRESS→RESOLVED, RESOLVED→CLOSED, OPEN→CANCELLED, IN_PROGRESS→CANCELLED.
- Next recommended phase: finalize design log in `ai-prompts/design.md`, then database models/migrations.
