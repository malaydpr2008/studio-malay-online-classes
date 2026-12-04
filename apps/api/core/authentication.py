from django.http import HttpRequest
from rest_framework.authentication import SessionAuthentication


class BrowserSessionAuthentication(SessionAuthentication):
    """allauth browser session (cookie + CSRF header) — the only API authentication (research R3).

    Advertises an auth scheme so anonymous calls get 401 instead of DRF's 403.
    """

    def authenticate_header(self, request: HttpRequest) -> str:
        return 'Session realm="api"'
