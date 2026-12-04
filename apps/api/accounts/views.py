"""`/api/v1/me/` (docs/13-api.md §7.1; contracts/api.md §3 `Me`)."""

from typing import Any, cast

from drf_spectacular.utils import extend_schema
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.serializers import MeSerializer, MeUpdateSerializer
from accounts.services import update_me
from core.permissions import SignedInWithMFA

ME_FIELDS = ("display_name", "timezone", "preferred_theme", "editor_prefs")


class MeView(APIView):
    """Who is signed in. Open to users who have not set up two-step yet (only `IsAuthenticated`),
    so the web app can see `mfa_enabled: false` and start the setup (spec FR-003; research R5).
    Anonymous → 401."""

    permission_classes = [IsAuthenticated]

    def get_permissions(self) -> list[BasePermission]:
        if self.request.method == "PATCH":  # changes need two-step set up (spec FR-003)
            return [SignedInWithMFA()]
        return [IsAuthenticated()]

    @extend_schema(
        operation_id="me_retrieve",
        tags=["accounts"],
        summary="The signed-in user",
        responses={200: MeSerializer},
    )
    def get(self, request: Request) -> Response:
        return Response(MeSerializer(cast(User, request.user)).data)

    @extend_schema(
        operation_id="me_partial_update",
        tags=["accounts"],
        summary="Change my profile and preferences",
        description=(
            "Any of `display_name`, `timezone`, `preferred_theme`, `editor_prefs` (merged key by "
            "key). `email` and `mfa_enabled` cannot be changed here; other keys are ignored."
        ),
        request=MeUpdateSerializer,
        responses={200: MeSerializer},
    )
    def patch(self, request: Request) -> Response:
        data: Any = request.data
        if not isinstance(data, dict):
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"non_field_errors": ["Send a JSON object."]})
        fields = {key: data[key] for key in ME_FIELDS if key in data}
        user = update_me(cast(User, request.user), **fields)
        return Response(MeSerializer(user).data)
