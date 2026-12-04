from rest_framework.routers import SimpleRouter

from projects.views import ProjectViewSet

# path() syntax: `<uuid:project_id>` for detail routes, `<slug:slug>` for by-slug
router = SimpleRouter(use_regex_path=False)
router.register("projects", ProjectViewSet, basename="projects")

urlpatterns = router.urls
