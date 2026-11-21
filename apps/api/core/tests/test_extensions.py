import pytest
from django.db import connection


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["pg_trgm", "unaccent"])
def test_extension_installed(name: str) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1 FROM pg_extension WHERE extname = %s", [name])
        assert cursor.fetchone() is not None
