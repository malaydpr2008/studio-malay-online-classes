# syntax=docker/dockerfile:1
# Gate toolbox (specs/000-foundation research R4): every gate check runs in this one pinned image, so a gate
# machine needs only Docker, git and `just`. Built by scripts/gate/gate.sh with versions taken from the repo:
#   PLAYWRIGHT_VERSION = @playwright/test in pnpm-lock.yaml (browsers match the tests)
#   PNPM_VERSION       = root package.json "packageManager"
# Docker Compose runs on the gate machine (bind mounts need its paths); only the e2e step gets the socket.
ARG PLAYWRIGHT_VERSION=1.64.1
FROM mcr.microsoft.com/playwright:v${PLAYWRIGHT_VERSION}-noble

ARG PNPM_VERSION=12.16.1
# Same pins as the dev VM (home-cloud S22, measured 2026-11-21)
ARG NODE_VERSION=24.18.0
ARG PYTHON_VERSION=3.13

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /uvx /usr/local/bin/

ENV UV_PYTHON_INSTALL_DIR=/opt/uv-python \
    UV_LINK_MODE=copy \
    UV_CACHE_DIR=/cache/uv \
    PATH="/opt/node/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    CI=true

# libraqm0 + Noto: Devanagari shaping for PDF/lettering tests from Slices 011/015 (Constitution V)
RUN apt-get update \
    && apt-get install -y --no-install-recommends libraqm0 fonts-noto-core git curl ca-certificates xz-utils \
    && rm -rf /var/lib/apt/lists/*

RUN set -eu; \
    cd /tmp; \
    file="node-v${NODE_VERSION}-linux-x64.tar.xz"; \
    curl -fsSLO "https://nodejs.org/dist/v${NODE_VERSION}/${file}"; \
    curl -fsSL "https://nodejs.org/dist/v${NODE_VERSION}/SHASUMS256.txt" | grep " ${file}\$" | sha256sum -c -; \
    mkdir -p /opt/node; \
    tar -xJf "$file" -C /opt/node --strip-components=1; \
    rm "$file"; \
    node --version; \
    npm install -g --prefix /opt/node "pnpm@${PNPM_VERSION}"; \
    pnpm --version; \
    uv python install "${PYTHON_VERSION}"; \
    git config --system --add safe.directory '*'

WORKDIR /work

# Router check (scripts/check-router.sh): the same Caddy image compose runs
COPY --from=caddy:2-alpine /usr/bin/caddy /usr/local/bin/caddy
# Docker CLI + compose plugin for the e2e step
COPY --from=docker:28-cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker:28-cli /usr/local/libexec/docker/cli-plugins/docker-compose /usr/local/libexec/docker/cli-plugins/docker-compose
