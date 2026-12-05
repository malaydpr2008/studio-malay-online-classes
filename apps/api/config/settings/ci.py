"""Production-like settings for compose.ci.yml and the gate.

No debug; local services without SSL.
"""

from .base import *  # noqa: F403

DEBUG = False
SERVE_API_SCHEMA = True
HEADLESS_SERVE_SPECIFICATION = True
