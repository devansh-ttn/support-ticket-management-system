---
name: pr-description
description: Write a pull request title and description using this repo's template with the acceptance-criteria checklist. Use when opening or updating a PR.
---

# PR description

Inspect `git log origin/main..HEAD` and `git diff origin/main...HEAD` first. Use `.claude/rules/pull-request-template.md`:

- **Title:** Conventional Commit style, one phase per PR, aim for < ~600 diff lines.
- **Summary:** what and why in 1-3 bullets.
- **Phase / requirements:** phase number, FR/NFR ids, link to the phase doc.
- **Acceptance criteria:** copy the relevant lines from `acceptance-criteria.md`. Tick only those verified by a test or documented manual check, with a reference.
- **Test plan:** actual commands run and results (lint, pytest, Vitest, coverage, boot check).
- **Migrations / risk:** new revisions, reversibility, env changes, rollback. "None" if none.
- **Screenshots** for UI changes.

Be honest about anything not verified or skipped. Open the PR only when the user asks; end the body with the attribution line the session instructs.
