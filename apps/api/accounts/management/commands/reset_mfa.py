"""Lost authenticator and recovery codes: remove the account's two-step authenticators.

The user must set two-step up again at the next sign-in (research R5). Server only.
"""

from typing import Any

from allauth.mfa.models import Authenticator
from django.core.management.base import BaseCommand, CommandError, CommandParser

from accounts.managers import normalise_email
from accounts.models import User


class Command(BaseCommand):
    help = "Delete every two-step authenticator (TOTP, recovery codes) of one account."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--email", required=True)

    def handle(self, *args: Any, **options: Any) -> None:
        user = User.objects.filter(email=normalise_email(options["email"])).first()
        if user is None:
            raise CommandError("No account with that email.")
        deleted, _ = Authenticator.objects.filter(user=user).delete()
        self.stdout.write(
            f"Removed {deleted} authenticator(s) for {user.email}; "
            "two-step setup is required at the next sign-in."
        )
