# syntax=docker/dockerfile:1
# Story Studio API — targets: dev (hot reload, source bind-mounted) and prod (gunicorn). Build context: apps/api

FROM python:3.13-slim AS base
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /uvx /usr/local/bin/
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    MEDIA_ROOT=/data/media \
    MYPY_CACHE_DIR=/tmp/mypy-cache \
    RUFF_CACHE_DIR=/tmp/ruff-cache
RUN groupadd --system --gid 999 app && useradd --system --uid 999 --gid app --create-home app \
    && mkdir -p /data/media && chown app:app /data/media
WORKDIR /app

# ---- dev: deps only in the image; source is bind-mounted at /app ----
FROM base AS dev
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --group dev --no-install-project
ENV DJANGO_SETTINGS_MODULE=config.settings.dev
USER app
EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

# ---- prod: deps + source baked in ----
FROM base AS prod
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --group prod --no-install-project
COPY --chown=app:app . .
ENV DJANGO_SETTINGS_MODULE=config.settings.prod
USER app
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--config", "python:config.gunicorn", "--bind", "0.0.0.0:8000", "--access-logfile", "-"]
