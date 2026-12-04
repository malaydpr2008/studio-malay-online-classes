from .base import *  # noqa: F403

DEBUG = True
# The dev VM's address changes; dev only (prod refuses "*", see guards.py)
ALLOWED_HOSTS = ["*"]
SERVE_API_SCHEMA = True
HEADLESS_SERVE_SPECIFICATION = True
