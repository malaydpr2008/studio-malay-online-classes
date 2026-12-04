"""Exactly-one-of target pattern (docs/domain/00-conventions.md §9)."""

from functools import reduce
from operator import or_

from django.db.models import Q


def exactly_one(*field_names: str) -> Q:
    """The condition for `CheckConstraint(condition=…)`: exactly one of the fields is set.

    Example: `exactly_one("entity", "scene", "work")`.
    """
    if len(field_names) < 2 or len(set(field_names)) != len(field_names):
        raise ValueError("exactly_one() needs at least two different field names")
    options = [
        Q(**{f"{name}__isnull": name != chosen for name in field_names}) for chosen in field_names
    ]
    return reduce(or_, options)
