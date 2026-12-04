"""Factories for core's test-only models. Real-model factories live in each app's
tests/factories.py (accounts, projects)."""

import factory

from core.models import BackgroundJob
from core.tests.models import ScopedNote


class ScopedNoteFactory(factory.django.DjangoModelFactory[ScopedNote]):
    class Meta:
        model = ScopedNote

    title = factory.Sequence(lambda n: f"Note {n}")


class BackgroundJobFactory(factory.django.DjangoModelFactory[BackgroundJob]):
    """`BackgroundJobFactory(project=…, requested_by=…)`; queued `export` by default."""

    class Meta:
        model = BackgroundJob

    job_kind = "export"
