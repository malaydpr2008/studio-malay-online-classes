from django.urls import URLPattern, URLResolver, path
from rest_framework.routers import SimpleRouter

from core.views import HealthView, JobViewSet, TrashViewSet

router = SimpleRouter(use_regex_path=False)
router.register("projects/<uuid:project_id>/jobs", JobViewSet, basename="jobs")
router.register("projects/<uuid:project_id>/trash", TrashViewSet, basename="trash")

urlpatterns: list[URLPattern | URLResolver] = [
    path("health/", HealthView.as_view(), name="health"),
    *router.urls,
]
