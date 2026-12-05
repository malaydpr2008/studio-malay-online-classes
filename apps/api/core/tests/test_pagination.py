"""Cursor pagination (docs/13-api.md §2)."""

import pytest
from rest_framework.request import Request
from rest_framework.test import APIRequestFactory

from core.pagination import StudioCursorPagination
from core.tests.models import RevisionedThing

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("test_model_tables")]
factory = APIRequestFactory()


def page(query: str = ""):
    paginator = StudioCursorPagination()
    request = Request(factory.get(f"/things/{query}"))
    rows = paginator.paginate_queryset(RevisionedThing.objects.all(), request) or []
    return paginator, paginator.get_paginated_response([r.title for r in rows]).data


def test_default_page_size_is_50_and_max_200():
    paginator = StudioCursorPagination()
    assert paginator.get_page_size(Request(factory.get("/x/"))) == 50
    assert paginator.get_page_size(Request(factory.get("/x/?limit=500"))) == 200
    assert paginator.get_page_size(Request(factory.get("/x/?limit=7"))) == 7


def test_shape_and_bare_cursor_tokens():
    for i in range(3):
        RevisionedThing.objects.create(title=f"t{i}")
    _, first = page("?limit=2")
    assert set(first) == {"results", "next", "previous"}
    assert first["results"] == ["t2", "t1"]  # newest first
    assert first["previous"] is None
    assert first["next"] and "/" not in first["next"] and "cursor=" not in first["next"]
    _, second = page(f"?limit=2&cursor={first['next']}")
    assert second["results"] == ["t0"]
    assert second["next"] is None and second["previous"]


def test_empty_list():
    _, body = page()
    assert body == {"results": [], "next": None, "previous": None}
