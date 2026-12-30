.PHONY: up down lint test fmt migrate revision seed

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
