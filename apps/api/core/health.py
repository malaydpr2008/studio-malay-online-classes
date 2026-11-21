"""Readiness checks behind GET /api/v1/health/ (specs/000-foundation/contracts/health.openapi.yaml).

Each check answers only "ok" or "error"; error details go to the server log, never to the client.
Timeouts: database connect_timeout=2, Redis socket timeouts 2 s (base settings).
"""

import logging
from typing import Literal

from django.db import connection
from django_redis import get_redis_connection

logger = logging.getLogger(__name__)

CheckStatus = Literal["ok", "error"]


def check_database() -> CheckStatus:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        logger.exception("health: database check failed")
        return "error"
    return "ok"


def check_redis() -> CheckStatus:
    try:
        get_redis_connection("default").ping()
    except Exception:
        logger.exception("health: redis check failed")
        return "error"
    return "ok"


def run_checks() -> dict[str, CheckStatus]:
    return {"database": check_database(), "redis": check_redis()}
