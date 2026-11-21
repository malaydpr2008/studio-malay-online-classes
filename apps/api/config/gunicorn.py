"""Gunicorn settings. RAM budget (docs/01-architecture.md §5): 2 workers for the API container."""

import os

worker_class = "gthread"
threads = 4
workers = int(os.environ.get("GUNICORN_WORKERS", "2"))
timeout = 60
graceful_timeout = 30
# Recycle a worker now and then to bound slow memory growth; jitter spreads the restarts out.
max_requests = 2000
max_requests_jitter = 200
