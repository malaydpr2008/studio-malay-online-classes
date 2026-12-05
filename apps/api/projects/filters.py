"""List parameters of `GET /projects/` (contracts/api.md §4; docs/13-api.md §2).

The filters are declared here (form parsing + OpenAPI parameters); the filtering itself is
`projects.selectors.filter_projects`, because the defaults apply even when a parameter is
missing (`archived` defaults to false, trashed universes are hidden unless `trashed=true`).
"""

from typing import Any

import django_filters
from django.db.models import QuerySet

from projects.models import Project
from projects.selectors import filter_projects


class ProjectFilter(django_filters.FilterSet):
    archived = django_filters.BooleanFilter(
        help_text="true: archived universes only; false (default): active ones only."
    )
    trashed = django_filters.BooleanFilter(
        help_text="true: the universes you own that are in Trash (ignores `archived`)."
    )
    q = django_filters.CharFilter(help_text="Title contains this text (any case).")

    class Meta:
        model = Project
        fields: list[str] = []

    def filter_queryset(self, queryset: QuerySet[Any]) -> QuerySet[Any]:
        data = self.form.cleaned_data
        return filter_projects(
            queryset,
            user=self.request.user,
            archived=bool(data.get("archived")),
            trashed=bool(data.get("trashed")),
            q=data.get("q") or "",
        )
