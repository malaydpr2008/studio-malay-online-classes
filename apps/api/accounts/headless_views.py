"""allauth headless views where our rules are stricter than allauth's defaults.

Mounted before `allauth.headless.urls` (config/urls.py), so these win.
- `auth/login`: once the wrong-password limit (`login_failed`, research R7) is used up, allauth
  65.23 answers 400 `too_many_login_attempts`; we answer 429 like every other throttle
  (spec FR-005, US1 scenario 6).
- `auth/2fa/authenticate`, `auth/2fa/reauthenticate`: wrong-code throttle per account → 429
  (spec FR-005a; `MFAAdapter.wrong_code_allowed`).
- `account/authenticators/totp` DELETE: headless does not ask
  `MFAAdapter.can_delete_authenticator`, so it is enforced here (two-step is required for all).
"""

from http import HTTPStatus
from typing import Any

from allauth.headless.account.views import LoginView
from allauth.headless.base.response import RateLimitResponse
from allauth.headless.constants import Client
from allauth.headless.internal.restkit.response import APIResponse, ErrorResponse
from allauth.headless.mfa.views import AuthenticateView, ManageTOTPView, ReauthenticateView
from allauth.mfa.adapter import get_adapter
from django.http import HttpRequest, HttpResponse, HttpResponseBase
from django.urls import URLPattern, path

BROWSER = Client.BROWSER


TOO_MANY_LOGIN_ATTEMPTS = "too_many_login_attempts"


class ThrottledLoginView(LoginView):
    def handle_invalid_input(self, input: Any) -> ErrorResponse | HttpResponseBase:
        codes = {error.code for errors in input.errors.as_data().values() for error in errors}
        if TOO_MANY_LOGIN_ATTEMPTS in codes:
            return RateLimitResponse(self.request)
        return super().handle_invalid_input(input)


class _WrongCodeThrottle:
    """Counts every refused code for the account; the 6th try in the window answers 429."""

    request: HttpRequest

    def throttled_user(self) -> Any:
        raise NotImplementedError

    def handle_input(self, data: Any) -> ErrorResponse | HttpResponseBase | None:
        user = self.throttled_user()
        adapter = get_adapter()
        if not adapter.wrong_code_allowed(self.request, user):
            return RateLimitResponse(self.request)
        error = super().handle_input(data)  # type: ignore[misc]
        if error is not None:
            adapter.record_wrong_code(self.request, user)
        return error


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
