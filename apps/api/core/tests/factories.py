"""Factories for core's test-only models. Real-model factories live in each app's
tests/factories.py (accounts, projects)."""

import factory

from core.tests.models import ScopedNote


class ScopedNoteFactory(factory.django.DjangoModelFactory[ScopedNote]):
    class Meta:
        model = ScopedNote

    title = factory.Sequence(lambda n: f"Note {n}")
