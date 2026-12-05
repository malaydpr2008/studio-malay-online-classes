"""Drive allauth's headless browser endpoints like the web app does (contracts/api.md §5)."""

from django.test import Client

from accounts.tests.totp import fresh_code

BROWSER = "/_allauth/browser/v1"
ME = "/api/v1/me/"


def post(client, path, data):
    return client.post(f"{BROWSER}{path}", data, content_type="application/json")


def pending_flows(response) -> list[str]:
    return [f["id"] for f in response.json()["data"]["flows"] if f.get("is_pending")]


def login(client, email: str, password: str):
    return post(client, "/auth/login", {"email": email, "password": password})


def start_login(user) -> Client:
    """Password step done; the account now waits for a two-step code."""
    client = Client()
    response = login(client, user.email, user.raw_password)
    assert response.status_code == 401
    assert pending_flows(response) == ["mfa_authenticate"]
    return client


def signed_in(user) -> Client:
    """Password + current TOTP code: a full browser session."""
    client = start_login(user)
    assert (
        post(client, "/auth/2fa/authenticate", {"code": fresh_code(user.totp_secret)}).status_code
        == 200
    )
    return client
