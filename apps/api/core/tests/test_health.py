"""GET /api/v1/health/ (spec US1-2, US1-4; contracts/health.openapi.yaml)."""

from unittest import mock

import pytest

URL = "/api/v1/health/"


@pytest.mark.django_db
def test_healthy_returns_200_and_both_checks(api_client, settings):
    settings.APP_VERSION = "v-test"
    response = api_client.get(URL)
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "checks": {"database": "ok", "redis": "ok"},
        "version": "v-test",
    }


@pytest.mark.django_db
def test_database_down_returns_503_and_names_the_check(api_client):
    with mock.patch("core.health.connection.cursor", side_effect=RuntimeError("secret detail")):
        response = api_client.get(URL)
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "error"
    assert body["checks"] == {"database": "error", "redis": "ok"}
    assert "secret detail" not in response.content.decode()


@pytest.mark.django_db
def test_redis_down_returns_503_and_names_the_check(api_client):
    with mock.patch("core.health.get_redis_connection", side_effect=ConnectionError("redis:6379")):
        response = api_client.get(URL)
    assert response.status_code == 503
    assert response.json()["checks"] == {"database": "ok", "redis": "error"}
    assert "6379" not in response.content.decode()


@pytest.mark.django_db
def test_health_needs_no_login_and_ignores_credentials(api_client):
    api_client.credentials(HTTP_AUTHORIZATION="Bearer nonsense")
    assert api_client.get(URL).status_code == 200


@pytest.mark.django_db
def test_other_views_need_sign_in_by_default(api_client):
    """Default permission is SignedInWithMFA (Slice 001); health/ opts out with AllowAny."""
    from rest_framework.response import Response
    from rest_framework.test import APIRequestFactory
    from rest_framework.views import APIView

    class PlainView(APIView):
        def get(self, request):
            return Response({"open": True})

    response = PlainView.as_view()(APIRequestFactory().get("/x/"))
    assert response.status_code == 401
