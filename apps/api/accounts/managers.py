from typing import TYPE_CHECKING, Any

from django.contrib.auth.base_user import BaseUserManager

if TYPE_CHECKING:
    from accounts.models import User


def normalise_email(email: str) -> str:
    """Emails are stored stripped and lowercase (docs/domain/01-accounts-projects.md §1)."""
    return email.strip().lower()


class UserManager(BaseUserManager["User"]):
    use_in_migrations = True

    def create_user(
        self, email: str, display_name: str, password: str | None = None, **extra: Any
    ) -> "User":
        if not email:
            raise ValueError("An email is required.")
        user = self.model(email=normalise_email(email), display_name=display_name, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(
        self, email: str, display_name: str, password: str | None = None, **extra: Any
    ) -> "User":
        """Dev admin only (ENABLE_ADMIN, research R12)."""
        extra.update(is_staff=True, is_superuser=True)
        return self.create_user(email, display_name, password, **extra)
