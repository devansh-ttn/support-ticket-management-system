# Prompt log: phase-01-database-migrations

_Entries 1-3 were backfilled from the session, since the logging hook was added afterwards. Later entries are written by the hook._

## 2026-12-29 (`phase-1-database`) — backfilled

> Implement ONLY docs/phases/phase-01-database-migrations.md : SQLAlchemy base/session, top-level migrations/ with Alembic, User and Session models, /health/ready that checks DB connectivity, migrations apply on backend startup (entrypoint.sh), seeded admin/agent/user accounts via a script. Add integration tests incl. migration test and scripts/test-backend.sh. Run phase-completion.

## 2026-12-29 (`phase-1-database`) — backfilled

> Yes

_(reply to: "Want me to push the branch and open the PR?")_

## 2026-12-29 22:25 (`phase-1-database`)

> Review changes for agent-prompts and log accoding to phases

## 2026-12-29 22:26 (`phase-1-database`)

> instead of ai prompt update to add in @agent-prompts folder with the detailed name instead of just phase

## 2026-12-29 22:27 (`phase-1-database`)

> review and add @"agent-prompts/" for this phase

## 2026-12-29 22:28 (`phase-1-database`)

> I want you to add only working prmopts to @"agent-prompts/" for this phase as well similar to @"agent-prompts/phase-01-database-migrations.md"


## P1 — Implement Phase 1 (database and migrations)

**Prompt (summary):**
> Implement only the Phase 1 doc: SQLAlchemy base/session, top-level `migrations/` with Alembic, User and Session models, `/health/ready` with a DB check, migrations on startup via `entrypoint.sh`, seeded admin/agent/user accounts via a script. Add integration tests including a migration test, and `scripts/test-backend.sh`. Run phase-completion.

**AI response:**
- Async SQLAlchemy 2 with one per-request commit/rollback policy, `User` and `UserSession` models, base and user repositories, and one reversible initial migration.
- `entrypoint.sh` runs `alembic upgrade head` and then the idempotent `python -m app.cli seed` (argon2id hashes, no default seed password).
- `/health/ready` runs `SELECT 1` and returns 503 when the DB is unreachable.
- 22 backend tests on real Postgres (rollback per test, migration up/down/up, drift check, seed idempotency) at 99% coverage. Lint, mypy and Vitest were green.
- Compose boot verified on a fresh project: three accounts seeded, a restart seeded nothing new, 200 on `/health/ready`, and 503 with the DB stopped.

**Accepted:** the whole phase, which moved to a PR without requested changes.
**Changed:** none recorded in this session. Fixes during the build were the AI's own:
- Autogenerate showed the email index rendering as the literal `lower('email')`, so I redefined it against the column.
- DB-backed HTTP tests failed with an asyncpg cross-event-loop error, because `AsyncTestClient` runs the app on its own portal thread. I switched those tests to `httpx.ASGITransport`.
- The first compose boot crashed on a wrong `NamedDependency` usage that the tests had not exercised yet.

**Rejected:**
- I did not delete the existing `pgdata` volume, whose password was stale from Phase 0. I verified on a separate compose project and documented `down -v` instead.
- I did not write `docs/api.md` or `docs/architecture.md`, because neither exists yet.

**Why:** boot the real stack before ticking acceptance boxes. Unit tests missed the startup crash and the stale-volume problem.

## P2 — Deviations flagged before the PR

**Prompt (summary):**
> "Top-level migrations/" and "Session models" were ambiguous in the request, and the repo rules name `AsyncTestClient`.

**AI response:**
- Put `migrations/` and `alembic.ini` under `apps/api`, because the Docker build only copies that app, and updated `project-overview.md` to match.
- Named the model `UserSession` (table `sessions`) to avoid clashing with SQLAlchemy's `Session`.
- Added `argon2-cffi` and a small hashing helper now, since seeding needs hashes.
- Documented the `ASGITransport` deviation in `test-strategy.md` and the PR body.

**Accepted:** the PR went ahead with these listed under "Migrations / risk".
**Changed:** none recorded.
**Rejected:** none.
**Why:** where the prompt and the rules disagree, choose the smallest reading, say so in the PR, and document the reason.

## P3 — "Yes": push and open the PR

**Prompt (summary):**
> Yes (to "push the branch and open the PR?")

**AI response:**
- Fetched `origin` (branch already up to date with `main`), pushed `phase-1-database`, and opened PR #3 from the repo template with the acceptance criteria and the real test results.
- Left "CI green, PR merged" unticked in the phase doc, because CI had not run yet.

**Accepted:** push and PR.
**Changed:** none.
**Rejected:** none.
**Why:** the earlier turn stopped at a local commit because pushing is outward-facing. A one-word approval authorised exactly that step.

## P4 — Review the prompt-logging hook and log by phase

**Prompt (summary):**
> Review the agent-prompts changes and log them according to phases. Then: use the `agent-prompts/` folder with detailed names instead of just the phase number.

**AI response:**
- Found five hook problems: no phase awareness, `echo` mangling backslashes and a leading `-n`, IDE tags leaking into the log, a relative hook path, and a silent failure without `jq`.
- Rewrote `log-prompt.sh` to route by branch to `agent-prompts/<phase doc name>.md`, falling back to `unphased.md`.
- Tested it with generated JSON (backslashes, tag-only prompt, branch without a phase), then removed the test entries.
- Backfilled the earlier session prompts and marked them as backfilled.

**Accepted:** per-phase files named after `docs/phases/phase-NN-*.md`.
**Changed:** my first version used `ai-prompts/phase-NN.md`. You redirected it to `agent-prompts/` with the full phase-doc name.
**Rejected:** I did not invent Phase 0 history I had not seen, and I did not commit the tooling without being asked.
**Why:** a log you can't trust is worse than none, so the hook was tested against awkward inputs before use.
