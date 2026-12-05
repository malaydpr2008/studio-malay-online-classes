from django.urls import URLPattern, URLResolver, path
from rest_framework.routers import SimpleRouter

from projects.views import ProjectMemberViewSet, ProjectViewSet

# path() syntax: `<uuid:project_id>` for detail routes, `<slug:slug>` for by-slug
router = SimpleRouter(use_regex_path=False)
router.register("projects", ProjectViewSet, basename="projects")

urlpatterns: list[URLPattern | URLResolver] = [
    *router.urls,
    path(
        "projects/<uuid:project_id>/members/",
        ProjectMemberViewSet.as_view({"get": "list"}),
        name="project-members-list",
    ),
]
