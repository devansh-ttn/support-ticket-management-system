# Git: sync with main

- Remote `origin`: `git@github.com:devansh-ttn/support-ticket-management-system.git`. Default branch: `main`.
- One branch per phase (e.g. `phase-03-ticket-crud`), branched from an up-to-date `main`. Never commit directly to `main`.
- Before starting work, before opening a PR and before pushing: `git fetch origin` then rebase onto `origin/main` (merge only if the user prefers).
- After resolving conflicts, re-run lint, types and tests. Never resolve a conflict by discarding the other side without reading it.
- Never force-push `main`. Use `--force-with-lease` only on your own feature branch, and only after a rebase.
- Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`, `chore:`, ...). Keep commits focused.
- Commit, push or open PRs only when the user asks.
