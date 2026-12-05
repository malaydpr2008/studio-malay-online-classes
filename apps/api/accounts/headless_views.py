"""allauth headless views where our rules are stricter than allauth's defaults.

Mounted before `allauth.headless.urls` (config/urls.py), so these win.
- `auth/login`: once the wrong-password limit (`login_failed`, research R7) is used up, allauth
  65.23 answers 400 `too_many_login_attempts`; we answer 429 like every other throttle
  (spec FR-005, US1 scenario 6).
- `auth/2fa/authenticate`, `auth/2fa/reauthenticate`: wrong-code throttle per account → 429
  (spec FR-005a; `MFAAdapter.reserve_code_attempt`: every attempt is counted before the code
  is checked; a correct code gives its slot back). A stored secret that cannot be decrypted
  answers 503 `mfa_unavailable` (logged with the user id only) instead of a 500.
- `account/authenticators/totp` DELETE: headless does not ask
  `MFAAdapter.can_delete_authenticator`, so it is enforced here (two-step is required for all).
"""

import logging
from http import HTTPStatus
from typing import Any

from allauth.headless.account.views import LoginView
from allauth.headless.base.response import RateLimitResponse
from allauth.headless.constants import Client
from allauth.headless.internal.restkit.response import APIResponse, ErrorResponse
from allauth.headless.mfa.views import AuthenticateView, ManageTOTPView, ReauthenticateView
from allauth.mfa.adapter import get_adapter
from django.http import HttpRequest, HttpResponse, HttpResponseBase, JsonResponse
from django.urls import URLPattern, path

from accounts.adapters import MFA_UNAVAILABLE_CODE, MFA_UNAVAILABLE_MESSAGE, MFASecretUnreadable

logger = logging.getLogger(__name__)

BROWSER = Client.BROWSER


TOO_MANY_LOGIN_ATTEMPTS = "too_many_login_attempts"


class ThrottledLoginView(LoginView):
    def handle_invalid_input(self, input: Any) -> ErrorResponse | HttpResponseBase:
        codes = {error.code for errors in input.errors.as_data().values() for error in errors}
        if TOO_MANY_LOGIN_ATTEMPTS in codes:
            return RateLimitResponse(self.request)
        return super().handle_invalid_input(input)


def mfa_unavailable_response(request: HttpRequest, user_id: Any) -> HttpResponse:
    logger.error("two-step secret of user %s cannot be decrypted (MFA_ENCRYPTION_KEY?)", user_id)
    # allauth's error shape, built by hand: the middleware runs outside allauth's view context
    status = HTTPStatus.SERVICE_UNAVAILABLE
    error = {"code": MFA_UNAVAILABLE_CODE, "message": MFA_UNAVAILABLE_MESSAGE}
    return JsonResponse({"status": int(status), "errors": [error]}, status=status)


class _WrongCodeThrottle:
    """At most 5 wrong codes per account in the window; the next try answers 429.

    The attempt is counted first (atomically) and given back only when the code was right, so
    parallel guesses cannot all pass a check-then-record gap."""

    request: HttpRequest

    def throttled_user(self) -> Any:
        raise NotImplementedError

    def handle_input(self, data: Any) -> ErrorResponse | HttpResponseBase | None:
        user = self.throttled_user()
        adapter = get_adapter()
        usage = adapter.reserve_code_attempt(self.request, user)
        if usage is None:
            return RateLimitResponse(self.request)
        try:
            error = super().handle_input(data)  # type: ignore[misc]
        except MFASecretUnreadable:
            adapter.release_code_attempt(usage)
            return mfa_unavailable_response(self.request, getattr(user, "pk", None))
        if error is None:
            adapter.release_code_attempt(usage)
        return error


class MFASecretUnreadableMiddleware:
    """Any other allauth view that hits an undecryptable secret (e.g. recovery codes):
    503 `mfa_unavailable` instead of a 500, logged with the user id only."""

    def __init__(self, get_response: Any) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response: HttpResponse = self.get_response(request)
        return response

    def process_exception(self, request: HttpRequest, exception: Exception) -> Any:
        if not isinstance(exception, MFASecretUnreadable):
            return None
        user = getattr(request, "user", None)
        user_id = user.pk if user is not None and user.is_authenticated else None
        return mfa_unavailable_response(request, user_id)


class ThrottledAuthenticateView(_WrongCodeThrottle, AuthenticateView):
    def throttled_user(self) -> Any:
        return self.stage.login.user


class ThrottledReauthenticateView(_WrongCodeThrottle, ReauthenticateView):
    def throttled_user(self) -> Any:
        return self.request.user


class RequiredTOTPView(ManageTOTPView):
    def delete(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        authenticator = self._get_authenticator()
        if authenticator and not get_adapter().can_delete_authenticator(authenticator):
            error = {
                "code": "cannot_delete_authenticator",
                "message": "Two-step sign-in is required and cannot be turned off.",
            }
            return APIResponse(request, errors=[error], status=HTTPStatus.FORBIDDEN)
        return super().delete(request, *args, **kwargs)


prefix = f"{BROWSER.value}/v1"
urlpatterns: list[URLPattern] = [
    path(f"{prefix}/auth/login", ThrottledLoginView.as_api_view(client=BROWSER)),
    path(
        f"{prefix}/auth/2fa/authenticate",
        ThrottledAuthenticateView.as_api_view(client=BROWSER),
    ),
    path(
        f"{prefix}/auth/2fa/reauthenticate",
        ThrottledReauthenticateView.as_api_view(client=BROWSER),
    ),
    path(
        f"{prefix}/account/authenticators/totp",
        RequiredTOTPView.as_api_view(client=BROWSER),
    ),
]
