# syntax=docker/dockerfile:1
FROM node:24-slim AS base
RUN npm install -g pnpm@10
WORKDIR /app
COPY apps/web/package.json apps/web/pnpm-lock.yaml ./

FROM base AS deps
RUN --mount=type=cache,target=/root/.local/share/pnpm/store \
    pnpm install --frozen-lockfile

# Development image: source bind-mounted by compose, Vite hot reload.
FROM deps AS dev
EXPOSE 5173
CMD ["pnpm", "dev"]

FROM deps AS build
COPY apps/web ./
RUN pnpm build

# Production image: static assets behind unprivileged nginx (non-root, port 8080).
FROM nginxinc/nginx-unprivileged:stable-alpine AS runtime
COPY apps/web/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
    CMD wget -q -O /dev/null http://127.0.0.1:8080/ || exit 1
