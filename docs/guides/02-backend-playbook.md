# Guide 02 · Backend Playbook (Django 5.2 + DRF)

> Read with: `docs/domain/00-conventions.md` (the rules), `docs/13-api.md` (contract). This guide shows **how** to apply them, step by step, with code shapes to copy.

## 1. Tooling (same as `malay-online-classes`)
- Python 3.13, dependencies with **uv** (`apps/api/pyproject.toml`, `uv.lock`). Lint/format: `ruff`. Types: `mypy` + `django-stubs` + `djangorestframework-stubs`. Tests: `pytest` + `pytest-django` + `factory-boy`.
- Settings: `config/settings/{base,dev,ci,prod}.py`, `django-environ`.
- Allowed base packages (Slice 000/001): `django`, `djangorestframework`, `drf-spectacular`, `django-filter`, `django-allauth[headless,mfa,socialaccount]`, `django-environ`, `django-redis`, `celery`, `redis`, `psycopg[binary]`, `gunicorn`, `regex`. Later slices add (listed in their plan): `Pillow`, `filetype`, `pypdf`, `python-docx`, `ebooklib`, `weasyprint`, `markdown-it-py`, `mdit-py-plugins`, `PyYAML`, `img2pdf`, `piexif`.

## 2. Recipe: add a new model + API (example: `SceneBeat`)
**Step 1 — choices** (`manuscript/choices.py`):
```python
from django.db import models
class BeatType(models.TextChoices):
    PLOT = "plot", "Plot"
    ACTION = "action", "Action"
    DIALOGUE = "dialogue", "Dialogue"
    REVEAL = "reveal", "Reveal"
    EMOTION = "emotion", "Emotion"
```
**Step 2 — model** (`manuscript/models.py`), fields exactly as in `docs/domain/02-manuscript.md §9`:
```python
class SceneBeat(UUIDModel, TimestampedModel):
    scene = models.ForeignKey("manuscript.Scene", on_delete=models.CASCADE, related_name="beats")
    text = models.CharField(max_length=500)
    beat_type = models.CharField(max_length=32, choices=BeatType.choices, default=BeatType.PLOT)
    is_done = models.BooleanField(default=False)
    sort_order = models.BigIntegerField(default=0, db_index=True)
    class Meta:
        ordering = ["sort_order"]
        indexes = [models.Index(fields=["scene", "sort_order"])]
```
**Step 3 — migration:** `uv run python manage.py makemigrations manuscript` → read the file, make sure it only contains what you meant.
**Step 4 — service** (`manuscript/services.py`): all writes.
```python
@transaction.atomic
def create_beat(*, scene: Scene, user: User, text: str, beat_type: str, after_id: UUID | None = None) -> SceneBeat:
    beat = SceneBeat(scene=scene, text=text.strip(), beat_type=beat_type)
    place(SceneBeat, scene.beats.all(), beat, after_id=after_id)  # core.ordering
    beat.save()
    return beat
```
**Step 5 — selector** (`manuscript/selectors.py`): reads.
```python
def beats_for_scene(scene: Scene) -> QuerySet[SceneBeat]:
    return scene.beats.order_by("sort_order")
```
**Step 6 — serializers** (`manuscript/serializers.py`): one for output, one for input.
```python
class SceneBeatSerializer(serializers.ModelSerializer):
    class Meta:
        model = SceneBeat
        fields = ["id", "text", "beat_type", "is_done", "sort_order", "created_at", "updated_at"]
        read_only_fields = fields

class SceneBeatCreateSerializer(serializers.Serializer):
    id = serializers.UUIDField(required=False)
    text = serializers.CharField(max_length=500)
    beat_type = serializers.ChoiceField(choices=BeatType.choices, default=BeatType.PLOT)
    after_id = serializers.UUIDField(required=False, allow_null=True)
```
**Step 7 — view** (`manuscript/views.py`): thin, documented.
```python
class SceneBeatViewSet(ProjectScopedViewSet):
    permission_resource = "manuscript.scene"           # docs/13-api.md §6
    @extend_schema(operation_id="scene_beats_list", tags=["manuscript"], responses=SceneBeatSerializer(many=True))
    def list(self, request, project_id, scene_id): ...
    @extend_schema(operation_id="scene_beats_create", tags=["manuscript"], request=SceneBeatCreateSerializer, responses={201: SceneBeatSerializer})
    def create(self, request, project_id, scene_id):
        scene = get_scene_or_404(self.project, scene_id)
        data = validated(SceneBeatCreateSerializer, request.data)
        beat = services.create_beat(scene=scene, user=request.user, **data)
        return Response(SceneBeatSerializer(beat).data, status=201)
```
**Step 8 — URLs** (`manuscript/urls.py`) nested under `projects/<uuid:project_id>/`.
**Step 9 — tests** (§5).
**Step 10 — OpenAPI + client:** `just schema` then `just gen-client`; commit `packages/api-client/schema.yml` and the regenerated client.

## 3. Shared pieces to build once (Slice 000/001) and reuse
| Piece | File | What it does |
|---|---|---|
| Base models | `core/models.py` | conventions §3 |
| `exactly_one()` | `core/constraints.py` | conventions §9 |
| `place()` ordering | `core/ordering.py` | conventions §6 |
| `update_with_revision()` | `core/revision.py` | conventions §7; raises `RevisionConflict` |
| `DomainError`, handler | `core/errors.py` | `docs/13-api.md` §5 |
| `ProjectScopedViewSet` | `core/views.py` | loads `self.project` from `project_id`, 404 for non-members, filters querysets, idempotent create by client `id` |
| `ProjectRolePermission`, `ROLE_RULES` | `core/permissions.py` | `docs/13-api.md` §6 |
| Cursor pagination | `core/pagination.py` | default 50, max 200 |
| Rich text | `core/richtext.py`, `core/richtext_markdown.py`, `core/wordcount.py` | `docs/domain/03-richtext.md` |
| Background jobs | `core/jobs.py` + `BackgroundJob` | `docs/domain/08-jobs-exports-imports.md` §1 |
| Factories | `core/tests/factories.py` (+ per app) | `factory-boy` factories for every model |
| Golden universe builder | `core/tests/golden.py` | `docs/guides/04-testing-and-golden-universe.md` §3 |

## 4. Rules of thumb
- **Transactions:** every service that writes more than one row is `@transaction.atomic`. Work that must happen after commit (continuity runs, Celery tasks) uses `transaction.on_commit`.
- **N+1:** list selectors use `select_related`/`prefetch_related`; a test asserts the query count for each list endpoint (`django_assert_max_num_queries`).
- **Same project:** whenever a request references another object by id (e.g. `pov_character_id`), load it through `Model.objects.filter(project=self.project)` — never `Model.objects.get(id=…)`.
- **Time:** `django.utils.timezone.now()`; never naive datetimes.
- **Celery tasks** take ids only, are idempotent, and catch exceptions to mark the job failed.
- **Logging:** `logging.getLogger(__name__)`; never log prose content or secrets.
- **Admin:** register models read-only by default (list display + search); it's for debugging.

## 5. Test recipe (pytest)
```python
@pytest.mark.django_db
class TestSceneBeatsAPI:
    def test_owner_creates_beat(self, api_client_for, project_factory):
        project = project_factory()
        client = api_client_for(project.owner)
        scene = SceneFactory(project=project)
        r = client.post(f"/api/v1/projects/{project.id}/scenes/{scene.id}/beats/", {"text": "Maya arrives"}, format="json")
        assert r.status_code == 201
        assert r.json()["text"] == "Maya arrives"

    def test_non_member_gets_404(self, api_client_for, user_factory, project_factory): ...
    def test_reader_gets_403_on_create(self, ...): ...
    def test_order_after_id(self, ...): ...
```
Fixtures `api_client_for(user)`, `project_factory`, `member(project, role)` live in `apps/api/conftest.py`.

## 6. Commands (inside the dev VM)
`just api-test` (pytest), `just api-lint` (ruff + mypy), `just migrations-check`, `just schema`, `just gen-client`, `just gate` (everything). Recipe names are fixed in Slice 000 (`justfile`); if one is missing, ask `ops-gate-engineer` rather than inventing another.
