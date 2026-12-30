.PHONY: up down lint test fmt migrate revision seed hooks prod-up prod-down audit

up:
	docker compose up --build -d

down:
	docker compose down

lint:
	./scripts/lint.sh
	cd apps/api && uv run mypy
	cd apps/web && pnpm typecheck

test:
	./scripts/test-backend.sh
	cd apps/web && pnpm test

fmt:
	cd apps/api && uv run ruff check --fix . && uv run ruff format .

migrate:
	docker compose run --rm api alembic upgrade head

revision:
	@test -n "$(m)" || { echo 'usage: make revision m="describe the change"'; exit 1; }
	docker compose run --rm api alembic revision --autogenerate -m "$(m)"

seed:
	docker compose run --rm -e SEED_ON_START=false api python -m app.cli seed

hooks:
	./scripts/setup-githooks.sh

prod-up:
	docker compose -f docker-compose.prod.yml up --build -d

prod-down:
	docker compose -f docker-compose.prod.yml down

audit:
	cd apps/api && uv export --frozen --no-dev --no-emit-project -o /tmp/tickets-requirements.txt && uvx pip-audit -r /tmp/tickets-requirements.txt --disable-pip
	cd apps/web && pnpm audit --prod
