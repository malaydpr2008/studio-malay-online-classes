from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.health import run_checks
from core.serializers import HealthSerializer


class HealthView(APIView):
    """Liveness and readiness for hc-watch and the gate (home-cloud Contract "Health checks")."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        operation_id="health_retrieve",
        tags=["core"],
        auth=[],
        responses={200: HealthSerializer, 503: HealthSerializer},
    )
    def get(self, request: Request) -> Response:
        checks = run_checks()
        healthy = all(value == "ok" for value in checks.values())
        body = {
            "status": "ok" if healthy else "error",
            "checks": checks,
            "version": settings.APP_VERSION,
        }
        return Response(body, status=200 if healthy else 503)
