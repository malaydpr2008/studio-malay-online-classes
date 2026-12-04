"""Every `/api/v1/` route and method (spec SC-002, US3-1/2, FR-027a).

The routes are found by walking the URL resolver, so routes added by later slices are swept
automatically:
- anonymous → 401 `not_authenticated` everywhere except `health/`;
- signed-in non-member → the same 404 body on every `/projects/{project_id}/…` route, for a
  real universe, a random UUID and a trashed universe;
- the owner of a trashed universe → 404 too, except `restore/` and `purge/` (they exist to
  reach it).
"""

import re
import uuid
from dataclasses import dataclass

import pytest
from django.urls import URLPattern, URLResolver, get_resolver
from django.utils import timezone

from projects.models import Project

pytestmark = pytest.mark.django_db

NOT_FOUND = {"type": "not_found", "code": "not_found", "detail": "Not found.", "fields": {}}
OPEN_ROUTES = {"api/v1/health/"}
TRASHED_OWNER_ROUTES = {
    "api/v1/projects/<uuid:project_id>/restore/",
    "api/v1/projects/<uuid:project_id>/purge/",
}
SKIPPED_METHODS = {"head", "options", "trace"}
CONVERTER = re.compile(r"<(?:(?P<conv>[^>:]+):)?(?P<name>[^>]+)>")


@dataclass(frozen=True)
class Route:
    template: str
    methods: tuple[str, ...]

    @property
    def project_scoped(self) -> bool:
        return "<uuid:project_id>" in self.template

    def url(self, project_id: object | None = None) -> str:
        def fill(match: re.Match[str]) -> str:
            name, conv = match["name"], match["conv"] or "str"
            if name == "project_id" and project_id is not None:
                return str(project_id)
            if conv == "uuid":
                return str(uuid.uuid4())
            if conv == "int":
                return "1"
            return "aryavarta"

        return "/" + CONVERTER.sub(fill, self.template)


def _methods(pattern: URLPattern) -> tuple[str, ...]:
    callback = pattern.callback
    actions = getattr(callback, "actions", None)
    if actions:  # DRF viewset
        names = set(actions)
    else:
        cls = getattr(callback, "view_class", None) or getattr(callback, "cls", None)
        names = {m for m in cls.http_method_names if hasattr(cls, m)} if cls else {"get"}
    return tuple(sorted(names - SKIPPED_METHODS))


def _walk(patterns: list[URLPattern | URLResolver], prefix: str = "") -> list[Route]:
    routes: list[Route] = []
    for pattern in patterns:
        template = prefix + str(pattern.pattern)
        if isinstance(pattern, URLResolver):
            routes += _walk(pattern.url_patterns, template)
        elif template.startswith("api/v1/"):
            routes.append(Route(template, _methods(pattern)))
    return routes


ROUTES = sorted(_walk(get_resolver().url_patterns), key=lambda r: r.template)
API_ROUTES = [r for r in ROUTES if r.template not in OPEN_ROUTES]
SCOPED = [r for r in ROUTES if r.project_scoped]
CASES = [(r, m) for r in API_ROUTES for m in r.methods]
SCOPED_CASES = [(r, m) for r in SCOPED for m in r.methods]


def ids(case: tuple[Route, str]) -> str:
    return f"{case[1].upper()} {case[0].template}"


def call(client, method: str, url: str):
    if method in {"post", "put", "patch"}:
        return getattr(client, method)(url, {}, format="json")
    return getattr(client, method)(url)


def test_the_sweep_sees_the_known_routes():
    templates = {r.template for r in ROUTES}
    for expected in (
        "api/v1/me/",
        "api/v1/projects/",
        "api/v1/projects/by-slug/<slug:slug>/",
        "api/v1/projects/<uuid:project_id>/",
        "api/v1/projects/<uuid:project_id>/archive/",
        "api/v1/projects/<uuid:project_id>/unarchive/",
        "api/v1/projects/<uuid:project_id>/restore/",
        "api/v1/projects/<uuid:project_id>/purge/",
        "api/v1/projects/<uuid:project_id>/members/",
        "api/v1/projects/<uuid:project_id>/trash/",
        "api/v1/projects/<uuid:project_id>/trash/restore/",
        "api/v1/projects/<uuid:project_id>/trash/purge/",
        "api/v1/projects/<uuid:project_id>/jobs/<uuid:job_id>/",
        "api/v1/projects/<uuid:project_id>/jobs/<uuid:job_id>/download/",
        "api/v1/projects/<uuid:project_id>/jobs/<uuid:job_id>/cancel/",
    ):
        assert expected in templates
    detail = next(r for r in ROUTES if r.template == "api/v1/projects/<uuid:project_id>/")
    assert set(detail.methods) == {"get", "patch", "delete"}


@pytest.mark.parametrize("case", CASES, ids=ids)
def test_anonymous_gets_401_everywhere(api_client, project_factory, case):
    route, method = case
    project = project_factory()
    response = call(api_client, method, route.url(project.id))
    assert response.status_code == 401, response.content
    assert response.json()["code"] == "not_authenticated"


@pytest.fixture
def stranger(api_client_for, mfa_user):
    return api_client_for(mfa_user)


@pytest.mark.parametrize("case", SCOPED_CASES, ids=ids)
def test_non_member_gets_the_same_404_for_real_random_and_trashed(stranger, project_factory, case):
    route, method = case
    real = project_factory(title="Aryavarta")
    trashed = project_factory(title="Gone")
    Project.all_objects.filter(pk=trashed.pk).update(deleted_at=timezone.now())
    for project_id in (real.id, uuid.uuid4(), trashed.id):
        response = call(stranger, method, route.url(project_id))
        assert response.status_code == 404, (project_id, response.content)
        assert response.json() == NOT_FOUND
    assert Project.all_objects.filter(pk__in=[real.pk, trashed.pk]).count() == 2


@pytest.mark.parametrize(
    "case",
    [c for c in SCOPED_CASES if c[0].template not in TRASHED_OWNER_ROUTES],
    ids=ids,
)
def test_owner_of_a_trashed_universe_gets_404(api_client_for, project_factory, case):
    route, method = case
    trashed = project_factory(title="Gone")
    Project.all_objects.filter(pk=trashed.pk).update(deleted_at=timezone.now())
    response = call(api_client_for(trashed.owner), method, route.url(trashed.id))
    assert response.status_code == 404, response.content
    assert response.json() == NOT_FOUND
