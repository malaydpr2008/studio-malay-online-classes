"""One error shape (docs/13-api.md §4-§5; contracts/api.md §1)."""

import json
from typing import Any

import pytest
from django.db import IntegrityError
from rest_framework import exceptions, serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.throttling import BaseThrottle
from rest_framework.views import APIView

from core.errors import DomainError, RevisionConflict, RevisionRequired
from core.tests.models import RevisionedThing

KEYS = {"type", "code", "detail", "fields"}
factory = APIRequestFactory()


class Input(serializers.Serializer):
    title = serializers.CharField(max_length=5)

    def validate(self, attrs):
        if attrs["title"] == "bad":
            raise serializers.ValidationError("Whole-form problem.")
        return attrs


class ThingSerializer(serializers.ModelSerializer):
    class Meta:
        model = RevisionedThing
        fields = ["id", "title", "revision"]


def call(raise_exc=None, *, user=None, method="get", data=None, view_kwargs=None):
    class View(APIView):
        permission_classes = (
            view_kwargs.get("permission_classes", [AllowAny]) if view_kwargs else [AllowAny]
        )
        throttle_classes = view_kwargs.get("throttle_classes", []) if view_kwargs else []

        def get(self, request):
            if raise_exc is not None:
                raise raise_exc() if callable(raise_exc) else raise_exc
            return Response({"ok": True})

        def post(self, request):
            Input(data=request.data).is_valid(raise_exception=True)
            return Response({"ok": True})

    request = getattr(factory, method)("/x/", data, format="json")
    if user is not None:
        force_authenticate(request, user=user)
    response = View.as_view()(request)
    response.render()
    result: Any = response
    result.json = lambda: json.loads(response.content)
    return result


def test_validation_error_lists_fields():
    response = call(method="post", data={"title": "much too long"})
    assert response.status_code == 400
    body = response.json()
    assert set(body) == KEYS
    assert body["type"] == "validation_error" and body["code"] == "invalid"
    assert body["detail"] == "Check the highlighted fields."
    assert list(body["fields"]) == ["title"]


def test_non_field_errors_go_under_non_field_errors():
    response = call(method="post", data={"title": "bad"})
    assert response.json()["fields"] == {"non_field_errors": ["Whole-form problem."]}


def test_missing_revision_is_revision_required():
    body = call(RevisionRequired).json()
    assert (body["type"], body["code"]) == ("validation_error", "revision_required")
    assert "revision" in body["fields"]


@pytest.mark.django_db
def test_anonymous_gets_401_not_authenticated():
    from core.permissions import SignedInWithMFA

    response = call(view_kwargs={"permission_classes": [SignedInWithMFA]})
    assert response.status_code == 401
    assert response["WWW-Authenticate"] == 'Session realm="api"'
    body = response.json()
    assert set(body) == KEYS and body["type"] == body["code"] == "not_authenticated"


def test_permission_denied_403():
    body = call(exceptions.PermissionDenied).json()
    assert (body["type"], body["code"]) == ("permission_denied", "permission_denied")


def test_not_found_404_has_one_fixed_body():
    first = call(exceptions.NotFound("Project 123 does not exist")).json()
    from django.http import Http404

    second = call(Http404("secret")).json()
    assert (
        first
        == second
        == {
            "type": "not_found",
            "code": "not_found",
            "detail": "Not found.",
            "fields": {},
        }
    )


@pytest.mark.django_db
@pytest.mark.usefixtures("test_model_tables")
def test_revision_conflict_carries_current_object():
    thing = RevisionedThing.objects.create(title="theirs", revision=4)
    response = call(RevisionConflict(thing, ThingSerializer))
    assert response.status_code == 409
    body = response.json()
    assert (body["type"], body["code"]) == ("revision_conflict", "revision_conflict")
    assert body["current"] == {"id": str(thing.id), "title": "theirs", "revision": 4}


@pytest.mark.parametrize("status", [409, 422])
def test_domain_error_uses_its_code_and_status(status):
    response = call(DomainError("project_archived", "Archived.", status=status))
    assert response.status_code == status
    assert response.json() == {
        "type": "domain_error",
        "code": "project_archived",
        "detail": "Archived.",
        "fields": {},
    }


def test_domain_error_with_field_fills_fields():
    body = call(
        DomainError("slug_taken", "That address is taken.", field="slug", status=409)
    ).json()
    assert body["fields"] == {"slug": ["That address is taken."]}


def test_throttle_is_429_rate_limited():
    class Always(BaseThrottle):
        def allow_request(self, request, view):
            return False

        def wait(self):
            return 30

    response = call(view_kwargs={"throttle_classes": [Always]})
    assert response.status_code == 429
    assert response["Retry-After"] == "30"
    body = response.json()
    assert (body["type"], body["code"]) == ("rate_limited", "rate_limited")


def test_unhandled_error_is_500_without_internals(caplog):
    response = call(RuntimeError("password=hunter2 at /app/core/secret.py"))
    assert response.status_code == 500
    body = response.json()
    assert (body["type"], body["code"]) == ("server_error", "server_error")
    assert (
        "hunter2" not in response.content.decode() and "secret.py" not in response.content.decode()
    )


def test_integrity_error_never_reaches_the_client():
    response = call(IntegrityError('duplicate key value violates unique constraint "x_uniq"'))
    assert response.status_code == 500
    assert "x_uniq" not in response.content.decode()
    assert response.json()["code"] == "server_error"


def test_method_not_allowed_keeps_the_shape():
    response = call(method="delete")
    assert response.status_code == 405
    body = response.json()
    assert set(body) == KEYS and body["code"] == "method_not_allowed"
