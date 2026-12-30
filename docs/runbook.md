# Runbook

Production-like stack: `docker-compose.prod.yml`. Commands below assume `-f docker-compose.prod.yml` (alias it, or use `make prod-up` / `make prod-down`).

## Deploy

1. `cp .env.example .env`. Set `POSTGRES_PASSWORD` (URL-safe), `SECRET_KEY` (`openssl rand -hex 32`). The compose file forces `ENVIRONMENT=production`, `COOKIE_SECURE=true` and JSON logs.
2. `docker compose -f docker-compose.prod.yml up -d --build`. Migrations run on API start. The API refuses to boot with a placeholder `SECRET_KEY`, `COOKIE_SECURE=false`, a default `SEED_USER_PASSWORD` or wildcard CORS.
3. Put a TLS proxy in front of the web port (`WEB_PORT`, default 8080) and add HSTS there.
4. Optional first admin: set `SEED_USERS`, a strong `SEED_USER_PASSWORD` and `SEED_ON_START_PROD=true`, start once, then set `SEED_ON_START_PROD=false` and remove the password.

Health: `GET /api/v1/health` (liveness), `GET /api/v1/health/ready` (DB check, 503 when down). Containers have Docker healthchecks.

## Migrate and roll back

- Applied automatically by `entrypoint.sh`. Manually: `docker compose -f docker-compose.prod.yml run --rm api alembic upgrade head`.
- Roll back one revision: `... run --rm api alembic downgrade -1`, then deploy the previous image. Every migration is reversible and tested up, down, up. Take a backup first.

## Backup and restore

```bash
docker compose -f docker-compose.prod.yml exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' > backup.dump
docker compose -f docker-compose.prod.yml exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists' < backup.dump
```

Test restores on a scratch project before relying on them.

## Rotate secrets

- `SECRET_KEY`: change it and restart `api`. All access tokens become invalid and users log in again.
- `POSTGRES_PASSWORD`: `ALTER USER ... PASSWORD` inside the running DB first, then update `.env` and restart `api`. Changing it in `.env` alone does not change an existing volume.

## Operations

- Logs are JSON on stdout with `request_id`. Quote the id from an error body to find the trace.
- Shutdown: SIGTERM drains requests for up to 20 s, then disposes the DB pool (`stop_grace_period: 30s`).
- Tuning: `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `AUTH_RATE_LIMIT_PER_MINUTE`, compose resource limits.
