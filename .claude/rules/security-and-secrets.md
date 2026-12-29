# Security and secrets

- Never commit secrets or real credentials: `SECRET_KEY`, DB passwords, tokens, `.env`. Only `.env.example` with placeholders is committed, and it documents every variable (incl. `SEED_USERS`, `SEED_USER_PASSWORD`). Validate required secrets at startup. Never log them.
- Passwords: argon2id, policy 8-128 chars with a letter and a digit. Login failures don't reveal which field was wrong. Deactivated users can't log in.
- Tokens: access JWT (15 min) lives in SPA memory only. Refresh token (7 days) is an `httpOnly; Secure; SameSite=Strict` cookie scoped to `/api/v1/auth`, stored hashed, rotated on each use. Reusing a rotated token revokes the whole family. Logout invalidates the session server-side.
- Authorization is enforced server-side in services. Never trust client roles, and take the creator from the token. Registration always yields role `user`. Invisible resources return 404, not 403.
- No stack traces, SQL or internal details in error responses. Log them with the request id.
- Escape `%` and `_` in `ILIKE` search. Use parameterised queries only. CSV cells starting with `= + - @` are neutralised.
- CORS is an allow-list. Rate-limit auth endpoints. Production backend image is multi-stage and non-root, with security headers.
- Dependency and secret scanning (`pip-audit`, `pnpm audit --prod`, `detect-secrets` or `gitleaks`) must stay clean.
- Seed credentials are for dev and demo only.
