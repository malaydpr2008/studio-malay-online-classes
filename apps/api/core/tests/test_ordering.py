"""place() gap ordering (docs/domain/00-conventions.md §6; spec US6-1)."""

import uuid

import pytest
from rest_framework.exceptions import ValidationError

from core.ordering import ORDER_GAP, place
from core.tests.models import OrderedItem

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("test_model_tables")]


def items(*orders: int, group: str = "g") -> list[OrderedItem]:
    return [OrderedItem.objects.create(group=group, sort_order=o) for o in orders]


def siblings(group: str = "g"):
    return OrderedItem.objects.filter(group=group)


def test_first_item_gets_the_gap():
    item = OrderedItem(group="g")
    place(OrderedItem, siblings(), item)
    assert item.sort_order == ORDER_GAP == 1024


def test_end_is_max_plus_gap():
    items(1024, 5000, 2048)
    item = OrderedItem(group="g")
    place(OrderedItem, siblings(), item)
    assert item.sort_order == 5000 + ORDER_GAP


def test_other_containers_are_ignored():
    items(9000, group="other")
    item = OrderedItem(group="g")
    place(OrderedItem, siblings(), item)
    assert item.sort_order == ORDER_GAP


def test_between_is_the_midpoint():
    first, second = items(1024, 2048)
    item = OrderedItem(group="g")
    place(OrderedItem, siblings(), item, after_id=first.id)
    assert item.sort_order == 1536
    other = OrderedItem(group="g")
    place(OrderedItem, siblings(), other, before_id=second.id)
    assert other.sort_order == 1536


def test_before_the_first_moves_to_start():
    first, _ = items(1024, 2048)
    item = OrderedItem(group="g")
    place(OrderedItem, siblings(), item, before_id=first.id)
    assert item.sort_order == 1024 - ORDER_GAP == 0


def test_start_may_go_negative():
    (first,) = items(0)
    item = OrderedItem(group="g")
    place(OrderedItem, siblings(), item, before_id=first.id)
    assert item.sort_order == -1024


def test_after_the_last_is_last_plus_gap():
    _, last = items(1024, 2048)
    item = OrderedItem(group="g")
    place(OrderedItem, siblings(), item, after_id=last.id)
    assert item.sort_order == 2048 + ORDER_GAP


def test_renumbers_when_gap_below_two_then_retries():
    first, second = items(1024, 1025)
    item = OrderedItem(group="g")
    place(OrderedItem, siblings(), item, after_id=first.id)
    first.refresh_from_db()
    second.refresh_from_db()
    assert (first.sort_order, second.sort_order) == (1024, 2048)
    assert item.sort_order == 1536


def test_moving_an_existing_item_ignores_its_own_slot():
    first, middle, last = items(1024, 2048, 3072)
    place(OrderedItem, siblings(), middle, after_id=last.id)
    assert middle.sort_order == 3072 + ORDER_GAP
    place(OrderedItem, siblings(), first)  # to the end, past itself
    assert first.sort_order == 3072 + ORDER_GAP


def test_before_and_after_together_are_refused():
    first, second = items(1024, 2048)
    with pytest.raises(ValueError):
        place(
            OrderedItem, siblings(), OrderedItem(group="g"), before_id=second.id, after_id=first.id
        )


@pytest.mark.parametrize("field", ["before_id", "after_id"])
def test_unknown_neighbour_is_a_field_error(field):
    items(1024)
    with pytest.raises(ValidationError) as caught:
        place(OrderedItem, siblings(), OrderedItem(group="g"), **{field: uuid.uuid4()})
    assert field in caught.value.detail
