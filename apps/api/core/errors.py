"""One error shape for every /api/v1/ response (docs/13-api.md §4-§5; contracts/api.md §1).

    {"type": "...", "code": "...", "detail": "Plain-English message", "fields": {"name": ["…"]}}

409 revision conflicts also carry `current` (the full serialized object).
allauth's own endpoints (/_allauth/…) keep allauth's shape.
"""

import logging
from typing import Any

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.db import IntegrityError, models
from django.http import Http404
from rest_framework import exceptions, serializers
from rest_framework.response import Response

logger = logging.getLogger(__name__)

VALIDATION_DETAIL = "Check the highlighted fields."
NOT_FOUND_DETAIL = "Not found."
SERVER_ERROR_DETAIL = "Something went wrong on the server. Please try again."


class DomainError(exceptions.APIException):
    """A valid request that breaks a domain rule. Codes: docs/13-api.md §5."""

    status_code = 422

    def __init__(
        self, code: str, detail: str, *, field: str | None = None, status: int = 422
    ) -> None:
        super().__init__(detail=detail, code=code)
        self.code = code
        self.field = field
        self.status_code = status


class MFASetupRequired(exceptions.PermissionDenied):
    """Signed in, but no authenticator yet (spec FR-003; research R5)."""

    default_detail = "Set up two-step sign-in to continue."
    default_code = "mfa_setup_required"


class RevisionRequired(exceptions.ValidationError):
    """PATCH/PUT of a revisioned model without `revision` (docs/domain/00-conventions.md §7)."""

    default_code = "revision_required"

    def __init__(self) -> None:
        super().__init__({"revision": ["This field is required."]}, code="required")


class RevisionConflict(exceptions.APIException):
    """Stale `revision` (docs/domain/00-conventions.md §7). `current` is the row as stored now.

    The handler serializes `current` with `serializer_class`, else with the view's serializer.
    """

    status_code = 409
    default_detail = "This was changed in another tab or device."
    default_code = "revision_conflict"

    def __init__(
        self,
        current: models.Model,
        serializer_class: type[serializers.BaseSerializer[Any]] | None = None,
        detail: str | None = None,
    ) -> None:
        super().__init__(detail=detail or self.default_detail, code=self.default_code)
        self.current = current
        self.serializer_class = serializer_class


def _body(
    type_: str, code: str, detail: str, fields: dict[str, list[str]] | None = None
) -> dict[str, Any]:
    return {"type": type_, "code": code, "detail": detail, "fields": fields or {}}


def _field_messages(detail: Any) -> dict[str, list[str]]:
    """DRF ValidationError detail → {"field": ["msg", …]}; nested errors are flattened with dots."""
    if isinstance(detail, list):
        return {"non_field_errors": [str(m) for m in _flat(detail)]}
    out: dict[str, list[str]] = {}
    for name, value in detail.items():
        if isinstance(value, dict):
            for sub, messages in _field_messages(value).items():
                out[f"{name}.{sub}"] = messages
        else:
            out[name] = [str(m) for m in _flat(value)]
    return out


def _flat(value: Any) -> list[Any]:
    if isinstance(value, list):
        return [item for part in value for item in _flat(part)]
    if isinstance(value, dict):
        return [item for part in value.values() for item in _flat(part)]
    return [value]


def _current_payload(exc: RevisionConflict, context: dict[str, Any]) -> Any:
    view = context.get("view")
    serializer_class = exc.serializer_class
    if serializer_class is None and view is not None and hasattr(view, "get_serializer_class"):
        serializer_class = view.get_serializer_class()
    if serializer_class is None:
        return {"id": str(exc.current.pk), "revision": getattr(exc.current, "revision", None)}
    serializer_context = {"request": context.get("request"), "view": view}
    return serializer_class(exc.current, context=serializer_context).data


def api_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, DjangoPermissionDenied):
        exc = exceptions.PermissionDenied()

    if not isinstance(exc, exceptions.APIException):
        # IntegrityError and anything else unexpected: a bug. Log it, never show internals.
        kind = "integrity error" if isinstance(exc, IntegrityError) else "unhandled error"
        logger.exception("api %s", kind, exc_info=exc)
        return Response(_body("server_error", "server_error", SERVER_ERROR_DETAIL), status=500)

    # imported here: rest_framework.views imports core.permissions, which imports this module
    from rest_framework.views import exception_handler as drf_exception_handler

    # DRF sets WWW-Authenticate (→ 401) and Retry-After headers for us
    response = drf_exception_handler(exc, context)
    if response is None:  # pragma: no cover - DRF handles every APIException
        return None
    status = response.status_code
    detail = str(exc.detail) if not isinstance(exc.detail, list | dict) else ""

    if isinstance(exc, RevisionConflict):
        body = _body("revision_conflict", "revision_conflict", detail)
        body["current"] = _current_payload(exc, context)
    elif isinstance(exc, DomainError):
        fields = {exc.field: [detail]} if exc.field else {}
        body = _body("domain_error", exc.code, detail, fields)
    elif isinstance(exc, RevisionRequired):
        fields = _field_messages(exc.detail)
        body = _body("validation_error", "revision_required", VALIDATION_DETAIL, fields)
    elif isinstance(exc, exceptions.ValidationError):
        body = _body("validation_error", "invalid", VALIDATION_DETAIL, _field_messages(exc.detail))
    elif status == 401:
        body = _body("not_authenticated", "not_authenticated", detail)
    elif status == 403:
        code = exc.get_codes() if isinstance(exc.get_codes(), str) else "permission_denied"
        body = _body("permission_denied", str(code), detail)
    elif status == 404:
        # identical body for "missing", "not a member" and "trashed" (spec FR-027a)
        body = _body("not_found", "not_found", NOT_FOUND_DETAIL)
    elif status == 429:
        body = _body("rate_limited", "rate_limited", detail)
    elif status >= 500:
        logger.error("api error %s: %s", status, detail)
        body = _body("server_error", "server_error", SERVER_ERROR_DETAIL)
    else:
        # other client errors (malformed JSON 400, 405, 406, 415): same shape, DRF's code
        body = _body("validation_error", str(exc.default_code), detail)
    response.data = body
    return response
