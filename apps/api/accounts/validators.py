from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.core.exceptions import ValidationError


def validate_timezone(value: str) -> None:
    """IANA time zone name that `zoneinfo` can load (docs/domain/01-accounts-projects.md §1)."""
    try:
        if not isinstance(value, str) or not value or value != value.strip():
            raise ValueError(value)
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError, TypeError) as error:
        raise ValidationError("Unknown time zone.", code="invalid") from error
