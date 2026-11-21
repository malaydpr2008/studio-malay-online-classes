from typing import TYPE_CHECKING

from rest_framework.permissions import BasePermission

# DRF imports this module while it loads rest_framework.views, so these imports are type-only.
if TYPE_CHECKING:
    from rest_framework.request import Request
    from rest_framework.views import APIView


class DenyAll(BasePermission):
    """Default for every view until Slice 001 adds accounts: a view must opt in to be reachable."""

    def has_permission(self, request: "Request", view: "APIView") -> bool:
        return False
