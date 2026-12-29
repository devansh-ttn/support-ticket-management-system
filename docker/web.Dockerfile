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
