import factory

from accounts.tests.factories import UserFactory
from projects.models import Project, ProjectMember
from projects.services import add_member, create_project


class ProjectFactory(factory.django.DjangoModelFactory[Project]):
    """Universes go through `create_project` (spec FR-011): owner member included."""

    class Meta:
        model = Project

    owner = factory.SubFactory(UserFactory, totp=True)
    title = factory.Sequence(lambda n: f"Universe {n}")

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        return create_project(**kwargs)


class ProjectMemberFactory(factory.django.DjangoModelFactory[ProjectMember]):
    class Meta:
        model = ProjectMember

    project = factory.SubFactory(ProjectFactory)
    user = factory.SubFactory(UserFactory, totp=True)
    role = "reader"

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        return add_member(**kwargs)
