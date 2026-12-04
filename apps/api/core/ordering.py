"""Gap ordering for `sort_order` fields (docs/domain/00-conventions.md §6)."""

from typing import Any
from uuid import UUID

from django.db import models, transaction
from rest_framework.exceptions import ValidationError

ORDER_GAP = 1024


def _neighbours(
    siblings: list[Any], *, before_id: UUID | None, after_id: UUID | None
) -> tuple[Any | None, Any | None]:
    """(previous, next) around the target slot; ids that are not siblings are a field error."""
    ids = [str(s.pk) for s in siblings]
    if after_id is not None:
        if str(after_id) not in ids:
            raise ValidationError({"after_id": ["Not found in this list."]})
        index = ids.index(str(after_id))
        return siblings[index], siblings[index + 1] if index + 1 < len(siblings) else None
    assert before_id is not None  # noqa: S101 - guarded by the caller
    if str(before_id) not in ids:
        raise ValidationError({"before_id": ["Not found in this list."]})
    index = ids.index(str(before_id))
    return (siblings[index - 1] if index > 0 else None), siblings[index]


def _renumber(model: type[models.Model], siblings: list[Any]) -> None:
    for index, sibling in enumerate(siblings):
        sibling.sort_order = ORDER_GAP * (index + 1)
    model._default_manager.bulk_update(siblings, ["sort_order"])


@transaction.atomic
def place(
    model: type[models.Model],
    siblings_qs: models.QuerySet[Any],
    item: Any,
    *,
    before_id: UUID | None = None,
    after_id: UUID | None = None,
) -> None:
    """Set `item.sort_order` for its new slot (the caller saves `item`).

    Neither id = end; `after_id` = right after that sibling; `before_id` = right before it.
    When two neighbours are less than 2 apart, all siblings are renumbered
    `ORDER_GAP * (index + 1)` in this transaction and the placement is retried once.
    """
    if before_id is not None and after_id is not None:
        raise ValueError("place(): set before_id or after_id, not both")
    siblings = list(siblings_qs.exclude(pk=item.pk).order_by("sort_order", "pk"))
    if before_id is None and after_id is None:
        item.sort_order = (siblings[-1].sort_order + ORDER_GAP) if siblings else ORDER_GAP
        return
    for attempt in range(2):
        previous, following = _neighbours(siblings, before_id=before_id, after_id=after_id)
        if previous is None:  # move to start
            assert following is not None  # noqa: S101 - before_id always has a sibling
            item.sort_order = following.sort_order - ORDER_GAP
            return
        if following is None:  # after the last one
            item.sort_order = previous.sort_order + ORDER_GAP
            return
        if following.sort_order - previous.sort_order >= 2:
            item.sort_order = (previous.sort_order + following.sort_order) // 2
            return
        if attempt == 0:
            _renumber(model, siblings)
    raise RuntimeError("place(): no gap after renumbering")  # unreachable: gaps are 1024
