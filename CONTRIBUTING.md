# Contributing

## Setup

See the README quick start. Then install the git hooks once: `make hooks` (pre-commit runs lint, pre-push runs lint and type checks; run `make test` before pushing).

## Workflow

- One branch and one PR per phase (`phase-NN-name`), branched from an up-to-date `main`. `git fetch origin` and rebase before pushing.
- Conventional Commits: `feat:`, `fix:`, `test:`, `docs:`, `chore:`. Keep commits focused. Never bypass hooks.
- PRs follow `.claude/rules/pull-request-template.md` (summary, acceptance criteria, test plan, migrations and risk).
- Every change ships tests. Backend coverage gate is 70%.

## Checks

```bash
make lint && make test
make audit          # pip-audit and pnpm audit --prod
```

## Migrations

Alembic only. Never edit a merged migration. Every migration is reversible (`test_migrations.py` runs up, down, up) and models must match migrations (`alembic check`). Create one with `make revision m="describe the change"`.

## Secrets

Never commit `.env` or real credentials. `.env.example` has placeholders and documents every variable. CI runs gitleaks and dependency audits.
