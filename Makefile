.PHONY: up down lint test fmt

up:
	docker compose up --build

down:
	docker compose down

lint:
	./scripts/lint.sh
	cd apps/api && uv run mypy
	cd apps/web && pnpm typecheck

test:
	cd apps/api && uv run pytest --cov=app --cov-report=term-missing --cov-fail-under=70
	cd apps/web && pnpm test

fmt:
	cd apps/api && uv run ruff check --fix . && uv run ruff format .
