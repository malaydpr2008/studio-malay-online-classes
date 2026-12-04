"""Write allauth's headless OpenAPI document to a file (research R2), e.g.

    python manage.py export_auth_schema --file ../../packages/api-client/auth.json

Sorted keys, so the file only changes when the contract does. Needs no database or cache.
"""

import json
from pathlib import Path
from typing import Any

from allauth.headless.spec.internal.schema import get_schema
from django.core.management.base import BaseCommand, CommandParser


class Command(BaseCommand):
    help = "Write allauth's headless OpenAPI document (sorted, deterministic) to a JSON file."
    requires_system_checks: list[str] = []

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--file", required=True)

    def handle(self, *args: Any, **options: Any) -> None:
        schema = get_schema()
        Path(options["file"]).write_text(
            json.dumps(schema, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        self.stdout.write(f"wrote {options['file']}")
