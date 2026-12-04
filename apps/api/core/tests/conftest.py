import pytest
from django.db import connection

from core.tests.models import TEST_MODELS


@pytest.fixture(scope="session")
def test_model_tables(django_db_setup, django_db_blocker):
    """Create the test-only tables once per session (they have no migrations)."""
    with django_db_blocker.unblock(), connection.schema_editor() as editor:
        for model in reversed(TEST_MODELS):
            editor.execute(f'DROP TABLE IF EXISTS "{model._meta.db_table}" CASCADE')
        for model in TEST_MODELS:
            editor.create_model(model)
    yield
    with django_db_blocker.unblock(), connection.schema_editor() as editor:
        for model in reversed(TEST_MODELS):
            editor.execute(f'DROP TABLE IF EXISTS "{model._meta.db_table}" CASCADE')
