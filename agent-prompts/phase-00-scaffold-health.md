# Prompt log: phase-00-scaffold-health

## P1 — Implement Phase 0 scaffold

**Prompt (summary):**
> Read the phase doc and the rules. Implement only Phase 0: monorepo (Litestar API, Vite React TS Tailwind shadcn web), `GET /api/v1/health`, multi-stage Dockerfiles and Compose, tooling files, a backend health test and a frontend smoke test, CI, README quick start. Explore first and keep the diff minimal.

**AI response:**
- Litestar app factory with layered packages, pydantic-settings, structlog and the health envelope. 2 backend tests pass at 100% coverage with a 70% gate.
- Vite, React, strict TypeScript, Tailwind, shadcn, React Router and TanStack Query. 2 Vitest tests use MSW.
- Multi-stage Dockerfiles, Compose with postgres:18, Makefile, CI with a Postgres service, README.
- Compose boot verified: the API and the proxied web origin both returned 200.

**Accepted:** the whole scaffold, which moved on to the PR without edits.
**Changed:** none recorded in this session. Fixes during the build were the AI's own: the msw 3 option name, relative-URL `fetch` in Node, a per-app query client, and an ESLint override for the shadcn file.
**Rejected:** `.pre-commit-config.yaml` was not added, because the repo already had `.githooks/` and `scripts/lint.sh`. Claude Code's safety check also blocked two large shell commands, so the files were written with the Write tool.
**Why:** an existing convention (`.githooks`) won over the phase doc's literal task, and the deviation was flagged rather than hidden.

## P2 — CI green, PR, hook install

**Prompt (summary):**
> CI green and the PR review. Run the hook-install step from the phase doc.

**AI response:**
- Ran `setup-githooks.sh`, because `pre-commit install` had no config to use.
- Committed (the lint hook passed), pushed, and opened PR #1. All three CI jobs (backend, frontend, docker) passed.
- Kept `scripts/`, `.githooks/` and the phase doc in the PR. Left the planning docs and `.claude/` out.

**Accepted:** the commit, push and PR.
**Changed:** none.
**Rejected:** none.
**Why:** "CI green" meant authorising commit, push and PR. The pre-push hook running lint only (not tests and types) was treated as an open gap, not as done.

## P3 — Untracked planning docs

**Prompt (summary):**
> Asked why many files were still uncommitted, then chose a separate branch and PR for them.

**AI response:**
- Explained that the omission was deliberate: one PR per phase, and the files were the user's own.
- Opened `docs/planning-docs` as PR #2 with 34 files, including `.claude/` after checking it for secrets.
- Noted that `.claude/settings.json` depends on a script that only arrives with PR #1.

**Accepted:** option 1, a separate PR.
**Changed:** none.
**Rejected:** option 2, adding everything to the Phase 0 PR. It would have mixed docs with code and bloated the review.
**Why:** keep each PR reviewable and don't publish someone's files without asking.

## P4 — Prompt-logging hook and phase logs

**Prompt (summary):**
> Review and add `agent-prompts/`, then add only the working prompts for Phase 0 in the same style.

**AI response:**
- Reviewed `log-prompt.sh` and committed the hook, the `settings.json` change and the Phase 1 log.
- Backfilled this file with three prompts, leaving out questions and meta prompts.
- Flagged that every prompt dirties the tracked log, and that multi-line IDE tags leak through the hook's `sed`.

**Accepted:** both commits.
**Changed:** none.
**Rejected:** none.
**Why:** logs are committed text, so only prompts that drove work belong in them.
