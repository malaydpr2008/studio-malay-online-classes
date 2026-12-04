import factory
import pyotp

from accounts.models import User
from accounts.services import create_user_account

DEFAULT_PASSWORD = "Kite-amber-river-7419"


class UserFactory(factory.django.DjangoModelFactory[User]):
    """Users go through `create_user_account` (verified email, usable password).

    `UserFactory(totp=True)` also registers TOTP + recovery codes; the secret is kept on
    `user.totp_secret` and the password on `user.raw_password`.
    """

    class Meta:
        model = User

    email = factory.Sequence(lambda n: f"user{n}@studio.test")
    display_name = factory.Sequence(lambda n: f"User {n}")
    password = DEFAULT_PASSWORD
    totp = False

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        totp = kwargs.pop("totp", False)
        secret = kwargs.pop("totp_secret", None) or (pyotp.random_base32() if totp else None)
        password = kwargs.pop("password")
        user = create_user_account(
            email=kwargs.pop("email"),
            display_name=kwargs.pop("display_name"),
            password=password,
            totp_secret=secret,
        )
        if kwargs:
            for name, value in kwargs.items():
                setattr(user, name, value)
            user.save(update_fields=list(kwargs))
        user.totp_secret = secret  # type: ignore[attr-defined]
        user.raw_password = password  # type: ignore[attr-defined]
        return user
