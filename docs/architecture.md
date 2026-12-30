# Architecture

## Layers

```
routers  ->  services  ->  repositories  ->  models
(HTTP)       (rules, RBAC,  (SQLAlchemy      (ORM)
              state machine) queries only)
```

One direction only, enforced by `apps/api/tests/unit/test_layering.py`. Pydantic schemas (`schemas/`) are separate from ORM models. The status table lives in the pure `domain` module.

## Folder layout

- `apps/api/src/app/{routers,services,repositories,models,schemas,domain,core,db}`, `migrations/`, `entrypoint.sh`, `tests/{unit,integration}`
- `apps/web/src/{app,features,components/ui,lib}`
- `docker/` (API and web Dockerfiles, `nginx.conf`), `docker-compose.yml` (dev), `docker-compose.prod.yml` (production-like)

## Request pipeline

`TicketApp.__call__` wraps Litestar: security headers, request id and access log (so 404s and errors get them too), then rate-limit middleware (login and register, per client IP), auth middleware (access JWT to `Actor`), the handler, and exception handlers that return the error envelope. See [api.md](api.md).

## Auth and sessions

- Login returns a 15 minute access JWT, kept in SPA memory only.
- A 7 day opaque refresh token is set as an `httpOnly` `SameSite=Strict` cookie scoped to `/api/v1/auth` (`Secure` in production). Only its SHA-256 hash is stored in `sessions`.
- `refresh` rotates the token. Presenting an already rotated token revokes the whole session family. `logout` revokes server-side. `refresh` and `logout` need `X-Requested-With`.
- Authorization is enforced in services. Invisible tickets are 404.

## Ticket status

```
open -> in_progress -> resolved -> closed
  \________________\_______\-----> cancelled (terminal)
```

Forward moves only, `closed` and `cancelled` are terminal. Allowed targets come from one table in `domain`.

## Deployment shape

`web` (unprivileged nginx, static SPA, proxies `/api` to `api`) is the only published service. `api` (uvicorn, non-root, read-only filesystem) runs Alembic on start. `db` is PostgreSQL 18 with a named volume. TLS and HSTS terminate in front of nginx. The browser is always same-origin, so CORS is off unless `CORS_ALLOWED_ORIGINS` is set.
