# syntax=docker/dockerfile:1
# Story Studio web — targets: dev (hot reload, polling) and prod (standalone). Build context: repo root

FROM node:24-slim AS base
ENV PNPM_HOME=/pnpm PATH="/pnpm:$PATH" NEXT_TELEMETRY_DISABLED=1
RUN corepack enable
WORKDIR /repo

# ---- deps: workspace manifests only (cached until a lockfile/manifest changes) ----
FROM base AS deps
COPY package.json pnpm-workspace.yaml pnpm-lock.yaml .npmrc ./
COPY apps/web/package.json apps/web/
COPY packages/api-client/package.json packages/api-client/
RUN --mount=type=cache,id=pnpm,target=/pnpm/store pnpm install --frozen-lockfile

# ---- dev: source is bind-mounted; node_modules and .next stay in anonymous volumes ----
FROM deps AS dev
RUN mkdir -p /repo/apps/web/.next && chown -R node:node /repo
USER node
EXPOSE 3000
CMD ["pnpm", "--filter", "web", "dev"]

# ---- build ----
FROM deps AS build
COPY . .
RUN pnpm --filter web build

# ---- prod: minimal standalone server ----
FROM node:24-slim AS prod
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000
WORKDIR /app
COPY --from=build --chown=node:node /repo/apps/web/.next/standalone ./
COPY --from=build --chown=node:node /repo/apps/web/.next/static ./apps/web/.next/static
COPY --from=build --chown=node:node /repo/apps/web/public ./apps/web/public
USER node
EXPOSE 3000
CMD ["node", "apps/web/server.js"]
