"""Write allauth's headless OpenAPI document to a file (research R2), e.g.

    python manage.py export_auth_schema --file ../../packages/api-client/auth.json

Sorted keys, so the file only changes when the contract does. Needs no database or cache.
allauth fills the User ``id`` example with a fresh uuid4 on every call (our User has a UUID
key), so every UUID-looking string (it also appears inside example objects) is pinned to one
fixed value; otherwise the gate's client-fresh
step would see a diff on every run.
"""

import json
import re
from pathlib import Path
from typing import Any

from allauth.headless.spec.internal.schema import get_schema
from django.core.management.base import BaseCommand, CommandParser

FIXED_UUID = "00000000-0000-4000-8000-000000000000"
_UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)


def pin_uuid_examples(node: Any) -> Any:
    """Return ``node`` with every UUID-looking string replaced by FIXED_UUID."""
    if isinstance(node, dict):
        return {key: pin_uuid_examples(value) for key, value in node.items()}
    if isinstance(node, list):
        return [pin_uuid_examples(item) for item in node]
    if isinstance(node, str) and _UUID_RE.match(node):
        return FIXED_UUID
    return node


class Command(BaseCommand):
    help = "Write allauth's headless OpenAPI document (sorted, deterministic) to a JSON file."
    requires_system_checks: list[str] = []

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--file", required=True)

    def handle(self, *args: Any, **options: Any) -> None:
        schema = pin_uuid_examples(get_schema())
        Path(options["file"]).write_text(
            json.dumps(schema, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        self.stdout.write(f"wrote {options['file']}")
