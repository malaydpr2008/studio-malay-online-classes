"""Create an account (sign-up is closed; research R6). Usage:

python manage.py create_user --email owner@example.com --display-name "Owner"
echo "$PASSWORD" | python manage.py create_user … --password-from-stdin
python manage.py create_user … --totp-secret BASE32   # not with prod settings (tests, E2E)
"""

import getpass
import sys
from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError, CommandParser

from accounts.services import create_user_account

PROD_SETTINGS_MODULE = "config.settings.prod"


def running_prod_settings() -> bool:
    return str(getattr(settings, "SETTINGS_MODULE", "")) == PROD_SETTINGS_MODULE


class Command(BaseCommand):
    help = "Create a Story Studio account (email + display name + password)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--email", required=True)
        parser.add_argument("--display-name", required=True)
        parser.add_argument(
            "--password-from-stdin",
            action="store_true",
            help="Read the password from the first line of stdin instead of prompting.",
        )
        parser.add_argument(
            "--totp-secret",
            default="",
            help="Base32 TOTP secret to register (refused with production settings).",
        )

    def _password(self, from_stdin: bool) -> str:
        if from_stdin:
            return sys.stdin.readline().rstrip("\r\n")
        first = getpass.getpass("Password: ")
        if first != getpass.getpass("Password (again): "):
            raise CommandError("The passwords do not match.")
        return first

    def handle(self, *args: Any, **options: Any) -> None:
        secret = options["totp_secret"].strip()
        if secret and running_prod_settings():
            raise CommandError("--totp-secret is refused with production settings.")
        password = self._password(options["password_from_stdin"])
        if not password:
            raise CommandError("A password is required.")
        try:
            user = create_user_account(
                email=options["email"],
                display_name=options["display_name"],
                password=password,
                totp_secret=secret or None,
            )
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error
        note = " with two-step codes" if secret else " (two-step setup at first sign-in)"
        self.stdout.write(f"Created user {user.email}{note}.")
