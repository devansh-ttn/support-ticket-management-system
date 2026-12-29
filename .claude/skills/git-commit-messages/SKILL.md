---
name: git-commit-messages
description: Write Conventional Commit messages for this repo. Use when committing or asked for a commit message.
---

# Git commit messages

Format: `type(scope): imperative summary` (<= 72 chars, no trailing period).

- Types: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `build`, `ci`, `perf`.
- Scope: area or phase, e.g. `auth`, `tickets`, `kanban`, `api`, `web`, `phase-3`.
- Body (optional): why, not what. Wrap at ~72. Mention migrations and breaking changes (`BREAKING CHANGE:` footer).
- One logical change per commit. Read `git diff --staged` first so the message matches what's staged.
- Never include secrets. Only commit when the user asks, after the `phase-completion` checks pass.
- End with the attribution line the session instructs (Co-Authored-By), if any.

Example: `feat(tickets): enforce status transitions in service layer`
