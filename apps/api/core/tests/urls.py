"""Test URLconf: the real routes plus test-only scoped viewsets (`@pytest.mark.urls`)."""

from django.urls import URLPattern, URLResolver, include, path
from rest_framework.routers import SimpleRouter

from config.urls import urlpatterns as real_urlpatterns
from core.tests.views import ScopedNoteViewSet, SecretNoteViewSet

router = SimpleRouter()
router.register("notes", ScopedNoteViewSet, basename="test-notes")
router.register("secret-notes", SecretNoteViewSet, basename="test-secret-notes")

urlpatterns: list[URLPattern | URLResolver] = [
    path("api/v1/projects/<uuid:project_id>/", include(router.urls)),
    *real_urlpatterns,
]
