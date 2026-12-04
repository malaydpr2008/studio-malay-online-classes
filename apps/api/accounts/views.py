"""`/api/v1/me/` (docs/13-api.md §7.1; contracts/api.md §3 `Me`)."""

from typing import cast

from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.serializers import MeSerializer


class MeView(APIView):
    """Who is signed in. Open to users who have not set up two-step yet (only `IsAuthenticated`),
    so the web app can see `mfa_enabled: false` and start the setup (spec FR-003; research R5).
    Anonymous → 401."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="me_retrieve",
        tags=["accounts"],
        summary="The signed-in user",
        responses={200: MeSerializer},
    )
    def get(self, request: Request) -> Response:
        return Response(MeSerializer(cast(User, request.user)).data)
