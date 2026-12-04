"""The E2E test accounts: the one place these values live in Python.

Test-only, public values (the repository is public). They work only where `seed_e2e` ran, and
`seed_e2e` refuses production settings. The web E2E suite mirrors them in
`apps/web/e2e/support/users.ts`; change both together.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class E2EUser:
    email: str
    display_name: str
    password: str
    # base32 TOTP secret (RFC 6238, SHA-1, 6 digits, 30 s); None = two-step not set up yet
    totp_secret: str | None


# Owner of the golden universe "Aryavarta" (US2) and of "Reader Check" (US4)
E2E_OWNER = E2EUser(
    email="e2e-owner@studio.test",
    display_name="E2E Owner",
    password="Saffron-lantern-river-2741",  # noqa: S106
    totp_secret="QSENM6HNV6QZKJPIUIYZHZPRG2TQKKJZ",  # noqa: S106
)
# A second account: `reader` of "Reader Check" (US4), never a member of "Aryavarta"
E2E_SECOND = E2EUser(
    email="e2e-second@studio.test",
    display_name="E2E Second",
    password="Monsoon-cedar-harbor-5836",  # noqa: S106
    totp_secret="FIV4RIE5K6YWRNQ356AAOOMUQHR4DXXG",  # noqa: S106
)
# No authenticator: signs in with the password and must set two-step up (US1 scenario 2).
# Every `seed_e2e` run removes its authenticators again, so the setup can be tested each run.
E2E_FRESH = E2EUser(
    email="e2e-fresh@studio.test",
    display_name="E2E Fresh",
    password="Indigo-quarry-meadow-9127",  # noqa: S106
    totp_secret=None,
)

E2E_USERS: tuple[E2EUser, ...] = (E2E_OWNER, E2E_SECOND, E2E_FRESH)
