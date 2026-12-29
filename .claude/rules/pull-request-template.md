# Pull request template

Title: Conventional Commit style, e.g. `feat(tickets): add ticket CRUD (phase 3)`. Aim for < ~600 lines of diff. One phase per PR.

Body:

```
## Summary
What and why, in 1-3 bullets.

## Phase / requirements
Phase NN, FR/NFR ids, link to docs/phases/phase-NN-*.md.

## Acceptance criteria
- [ ] <criterion copied from acceptance-criteria.md> (test: path::name or manual check)

## Test plan
Commands run and results (lint, types, tests, coverage). Manual checks (360/768/1280px, both themes) for UI.

## Migrations / risk
New migrations, reversibility and locking, config/env changes, rollback notes. "None" if none.

## Screenshots
For UI changes.
```

- Tick a criterion only when an automated test or documented manual check verifies it.
- Lint, types and tests must pass before the PR is opened.
- Note any deviation from `requirements.md` or any open question touched.
