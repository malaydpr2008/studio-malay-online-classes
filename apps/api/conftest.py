"""Shared fixtures (docs/guides/02-backend-playbook.md §3, §5)."""

from typing import Any, cast

import pyotp
import pytest
from django.core.cache import cache
from rest_framework.test import APIClient


@pytest.fixture(autouse=True)
def _clean_cache():
    """allauth rate limits live in the cache; test keys have their own prefix (test settings)."""
    redis_cache = cast(Any, cache)  # django-redis
    redis_cache.delete_pattern("*")
    yield
    redis_cache.delete_pattern("*")


@pytest.fixture(scope="session", autouse=True)
def test_model_tables(django_db_setup, django_db_blocker):
    """Create the test-only tables of `core/tests/models.py` once per session (they have no
    migrations). Always on: the test models have FKs to `Project`, so deleting a universe
    (purge) cascades into their tables in every test."""
    from django.db import connection

    from core.tests.models import TEST_MODELS

    def drop(editor):
        for model in reversed(TEST_MODELS):
            editor.execute(f'DROP TABLE IF EXISTS "{model._meta.db_table}" CASCADE')

    with django_db_blocker.unblock(), connection.schema_editor() as editor:
        drop(editor)
        for model in TEST_MODELS:
            editor.create_model(model)
    yield
    with django_db_blocker.unblock(), connection.schema_editor() as editor:
        drop(editor)


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()


@pytest.fixture
def user_factory(db):
    """`user_factory(**fields)`; `totp=True` registers an authenticator."""
    from accounts.tests.factories import UserFactory

    return UserFactory


@pytest.fixture
def mfa_user(user_factory):
    """A user with TOTP (+ recovery codes); secret in `user.totp_secret`."""
    return user_factory(totp=True)


@pytest.fixture
def api_client_for(db):
    """`api_client_for(user)`: a signed-in API client. Users without TOTP get one first (every
    account needs two-step); `api_client_for(user, mfa=False)` keeps them without it."""
    from allauth.mfa.models import Authenticator

    from accounts.services import activate_totp

    def make(user, *, mfa: bool = True) -> APIClient:
        has_totp = Authenticator.objects.filter(user=user, type=Authenticator.Type.TOTP).exists()
        if mfa and not has_totp:
            user.totp_secret = pyotp.random_base32()
            activate_totp(user, user.totp_secret)
        client = APIClient()
        client.force_login(user)
        return client

    return make


@pytest.fixture
def project_factory(db):
    """`project_factory(owner=None, **fields)` → a universe made by `create_project`."""
    from projects.tests.factories import ProjectFactory

    def make(owner=None, **fields):
        if owner is not None:
            fields["owner"] = owner
        return ProjectFactory(**fields)

    return make


@pytest.fixture
def member(db):
    """`member(project, role)` → a new user (with TOTP) holding that role; `owner` → the owner."""
    from accounts.tests.factories import UserFactory
    from projects.services import add_member

    def make(project, role: str, user=None):
        if role == "owner":
            return project.owner
        user = user or UserFactory(totp=True)
        add_member(project=project, user=user, role=role)
        return user

    return make
