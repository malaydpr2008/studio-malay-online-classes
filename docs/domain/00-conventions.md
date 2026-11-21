# Domain 00 · Conventions Every Model Follows

> **Who reads this:** every implementer, before touching any file in `apps/api/**`.
> **Authority:** this file defines the shared building blocks. The per-module files (`docs/domain/01`–`10`) only list what is *different* for each table. If a module file and this file disagree, this file wins for the base behaviour and the module file wins for its own fields. Report the disagreement in the slice spec's "Doc issues" section.

## 1. Django apps and what they own

| Django app (`apps/api/<app>/`) | Owns these models | Domain doc |
|---|---|---|
| `core` | Abstract base models, `BackgroundJob`, rich-text helpers, word counter, error handler, pagination, permissions base | this file, `08-jobs-exports-imports.md` |
| `accounts` | `User` | `01-accounts-projects.md` |
| `projects` | `Project` (Universe), `ProjectMember` | `01-accounts-projects.md` |
| `manuscript` | `Series`, `Work`, `AnthologyEntry`, `Part`, `Chapter`, `Scene`, `MatterPage`, `SceneBeat`, `SceneSnapshot`, `ManuscriptDraft`, `Plotline`, `ScenePlotline`, `StructureBeat`, `SceneEntityLink`, `MentionIndex`, `WritingSessionLog` | `02-manuscript.md`, `03-richtext.md` |
| `world` | `EntityType`, `WorldEntity` + typed children, `EntityLook`, `RelationType`, `EntityRelationship`, `LocationRoute`, `GlossaryTerm`, `CharacterArc`, `ArcBeat`, `WorldMap`, `MapPin`, `MapArea` | `04-world.md` |
| `media_lib` | `MediaAsset`, `AssetAttachment`, `AssetRegion`, `GenerationRecord`, `MediaCollection`, `MediaCollectionItem` | `05-media.md` |
| `timeline` | `TimelineConfig`, `Calendar`, `TimelineEvent`, `EventParticipant`, `EventItem`, `EventEntity`, `EventPlotline`, `EntityFact`, `ContinuityConflict` + services `time_math.py`, `world_state.py`, `continuity.py` | `06-timeline.md` |
| `knowledge` | `Secret`, `SecretSubject`, `KnowledgeEvent`, `ReaderReveal`, `StoryThread`, `ThreadAnchor`, `Note` | `07-knowledge.md` |
| `portability` | `ImportSession`; services for exports (DOCX/EPUB/PDF/MD), manuscript import, Project Folder export/import | `08-jobs-exports-imports.md`, `docs/14-offline-project-folder.md` |
| `comics` | `AdaptationScript`, `AdaptationSource`, `ScriptBeat`, `ScriptBeatCharacter`, `ScriptLine`, `ComicIssue`, `ComicPage`, `ComicPanel`, `PanelOverlay` | `09-comics.md` |
| `screenplay` | **Reserved. Do not create** until the Film slices start. | `10-film-reserved.md` |

**Dependency direction (imports allowed only downward):**
`core` ← `accounts` ← `projects` ← `world` ← `manuscript` ← `media_lib` ← `timeline` ← `knowledge` ← `portability`, `comics`.
`manuscript` imports `world` (Scene points to Character/Location). `world` must **never** import `manuscript` at module level. If `world` needs scene data (e.g. "appearances" of an entity), put that query in `manuscript/selectors.py` and call it from the view layer. Break any circular need with `apps.get_model()` inside the function body, never at module level.

## 2. Files inside every app (same names everywhere)

```text
apps/api/<app>/
├── models.py          # Django models only. No business logic beyond simple properties.
├── choices.py         # All TextChoices enums for this app.
├── services.py        # All writes and business rules. Views call these. Raise domain errors.
├── selectors.py       # Read-only query helpers (lists, trees, computed views).
├── serializers.py     # DRF serializers: shape and basic field validation only.
├── views.py           # DRF viewsets/APIViews: thin; call selectors/services; @extend_schema on every action.
├── urls.py            # Router registrations for this app.
├── permissions.py     # Only if the app needs rules beyond core.permissions.
├── tasks.py           # Celery tasks (thin wrappers that call services).
├── admin.py           # Django admin registration (read-mostly, for the owner's debugging).
├── migrations/
└── tests/
    ├── test_models.py
    ├── test_services.py
    ├── test_api_<resource>.py
    └── test_permissions.py
```

Rule: **a view never writes to the database directly**. It validates input with a serializer, then calls one service function. This keeps rules in one place (Constitution I).

## 3. Abstract base models (`apps/api/core/models.py`)

Build these exactly once, in Slice 000/001, and use them everywhere.

```python
import uuid
from django.db import models

class UUIDModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    class Meta:
        abstract = True

class TimestampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        abstract = True

class ActiveManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(deleted_at__isnull=True)

class SoftDeleteModel(models.Model):
    deleted_at = models.DateTimeField(null=True, blank=True, db_index=True)
    objects = ActiveManager()          # default: hides trashed rows
    all_objects = models.Manager()     # includes trashed rows (trash screens, restore, purge)
    class Meta:
        abstract = True
        base_manager_name = "all_objects"  # FK traversal still reaches trashed parents

class RevisionedModel(models.Model):
    revision = models.PositiveIntegerField(default=1)
    class Meta:
        abstract = True

class ProjectScopedModel(UUIDModel, TimestampedModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="+")
    class Meta:
        abstract = True
```

Notes:
- `ProjectScopedModel` subclasses MUST add `models.Index(fields=["project", ...])` for their common list filter.
- Child rows that always live under a scoped parent (e.g. `SceneBeat` under `Scene`) do **not** need their own `project` FK unless the domain file lists one. When the domain file lists `project`, it is there for fast permission filtering; keep it equal to the parent's project (enforced in the service, tested).

## 4. Field vocabulary used in all domain tables

The domain files describe fields with these short types. Map them exactly:

| Short type | Django field | Notes |
|---|---|---|
| `uuid` | `UUIDField` | Primary keys come from `UUIDModel`. |
| `fk(X)` | `ForeignKey(X, on_delete=PROTECT)` | **Default on_delete is PROTECT** unless the table says `CASCADE` or `SET_NULL`. |
| `fk?(X)` | `ForeignKey(X, null=True, blank=True, on_delete=SET_NULL)` | Optional link. |
| `o2o(X)` | `OneToOneField(X, on_delete=CASCADE)` | |
| `str(n)` | `CharField(max_length=n)` | Default `blank=False`. `str?(n)` means `blank=True, default=""` (never NULL for strings). |
| `text` | `TextField(blank=True, default="")` | |
| `rich` | two fields: `<name>_json = JSONField(default=empty_doc)` and `<name>_text = TextField(blank=True, default="")` | `<name>_text` is **always computed by the server** from `<name>_json` with `core.richtext.to_plain_text()`. Clients never send `_text`. See `03-richtext.md`. |
| `int`, `int?` | `IntegerField` / `IntegerField(null=True, blank=True)` | |
| `bigint`, `bigint?` | `BigIntegerField` (nullable variant) | Used for story ticks and sort orders. |
| `float` | `FloatField` | |
| `bool` | `BooleanField(default=False)` unless a default is listed | |
| `date?` | `DateField(null=True, blank=True)` | Real-world dates only (deadlines). Never for story time. |
| `ts`, `ts?` | `DateTimeField` (timezone-aware, UTC) | Real-world time only. |
| `json` | `JSONField(default=dict)` or `default=list` (table says which) | Must have a documented shape in the domain file. Validate shape in the service. |
| `enum(a\|b\|c)` | `CharField(max_length=32, choices=<App>Choices)` | Define the `TextChoices` in `choices.py`. First listed value is the default unless the table says otherwise. |
| `color` | `CharField(max_length=7)` | `#RRGGBB`, validated by regex `^#[0-9A-Fa-f]{6}$`. |
| `tags` | `JSONField(default=list)` | List of lowercase strings, each 1–40 chars, max 30 items, deduplicated by the service. |
| `ord` | `BigIntegerField(default=0, db_index=True)` | Sort order. See §6. |

Standard lengths: names `str(200)`, titles `str(300)`, short labels `str(100)`, keys/slugs `str(64)`, summaries `str?(500)`.

## 5. Soft delete, trash, restore, purge

- Author content (anything a writer made: works, chapters, scenes, entities, events, assets, notes, comic issues) inherits `SoftDeleteModel`. Join rows (links, participants, attachments, beats) are **hard-deleted** with their parent's purge and are not shown in trash.
- `DELETE` on an API resource = soft delete: set `deleted_at = now()`. Children are **not** individually marked; selectors hide children whose parent is trashed (e.g. scenes of a trashed chapter). This keeps restore exact.
- Restore = set `deleted_at = NULL` on that one row.
- Purge (owner only, from Trash) = hard delete the row and cascade. A nightly Celery beat task purges rows trashed more than 30 days ago.
- Every module's domain file has a **"Delete rules"** table saying what happens to things that point at a trashed or purged row. Implement those rules in `services.py` and test each one.

## 6. Ordering (`ord` fields)

Siblings are ordered by a `sort_order` big integer with gaps, so moving one item never rewrites the whole list.

- Constant `ORDER_GAP = 1024` in `core/ordering.py`.
- New item at the end: `max(sort_order of siblings) + ORDER_GAP` (or `ORDER_GAP` if none).
- Move between `before` and `after`: `new = (before.sort_order + after.sort_order) // 2`. If `after.sort_order - before.sort_order < 2`, **renumber all siblings** in one transaction as `ORDER_GAP * (index + 1)`, then retry once.
- Move to start: `first.sort_order - ORDER_GAP` (negative numbers are fine).
- Helper API (write once in `core/ordering.py`, unit-test it):
  ```python
  def place(model, siblings_qs, item, *, before_id=None, after_id=None) -> None: ...
  ```
  `siblings_qs` is the queryset of items in the same container. Exactly one of `before_id` / `after_id` may be set; neither means "move to end".

## 7. Optimistic concurrency (`revision`)

Every model that inherits `RevisionedModel` follows this rule for **every** update:

1. Client sends `revision` (the value it last saw) in the PATCH/PUT body.
2. Service runs a single conditional update:
   ```python
   updated = Model.all_objects.filter(pk=obj.pk, revision=expected).update(**changes, revision=F("revision") + 1, updated_at=now())
   if updated == 0:
       raise RevisionConflict(current=Model.all_objects.get(pk=obj.pk))
   ```
3. `RevisionConflict` maps to HTTP `409` with body `{"type": "revision_conflict", "detail": "...", "current": <full serialized object>}` (see `docs/13-api.md` §4).
4. Writes made by the server itself (e.g. recomputing a cached label) use `F("revision") + 1` as well, so clients notice.

## 8. Story time fields

- Story time is always an integer **tick**: `1 tick = 1 story minute`. Ticks are `BigIntegerField`, may be negative (events before the epoch), and are only meaningful together with a `precision` (see `06-timeline.md`).
- Real-world times (`created_at`, deadlines) are never mixed with ticks.

## 9. Exactly-one-of target pattern (no generic string links)

Never store `target_type` + `target_id` strings. When a row can point at one of several kinds of target, give it one nullable FK per kind and a check constraint:

```python
class Meta:
    constraints = [
        models.CheckConstraint(
            name="%(class)s_exactly_one_target",
            condition=(
                models.Q(entity__isnull=False, scene__isnull=True, work__isnull=True)
                | models.Q(entity__isnull=True, scene__isnull=False, work__isnull=True)
                | models.Q(entity__isnull=True, scene__isnull=True, work__isnull=False)
            ),
        ),
    ]
```

Generate the `Q` list with a small helper `core.constraints.exactly_one(*field_names)` and unit-test it. (Django 5.2 uses `condition=`; older docs say `check=`.)

## 10. Validation layers

| Layer | Validates |
|---|---|
| Serializer | Types, required fields, lengths, enum values, simple ranges (e.g. `tension` 1–5). |
| Service | Cross-row rules: same project, no tree cycles, look belongs to character, custom-field schema, exactly-one-of semantics, revision. Raises `core.errors.DomainError(code, detail, field=None)`. |
| Database | Unique constraints, check constraints, FKs. A DB error reaching the client is a bug: catch `IntegrityError` in the service and raise a `DomainError` with a stable code. |

Stable error codes are listed in `docs/13-api.md` §5. Add new codes there in the same PR that introduces them.

## 11. Indexes and search

- Every list endpoint's filter has a matching index. Write the index in the model's `Meta.indexes`.
- Enable PostgreSQL extensions `pg_trgm` and `unaccent` in the first migration of `core` (Slice 000).
- Name search: GIN trigram index on `name` (entities), `title` (scenes, works, events, notes).
- Prose search: GIN trigram index on `Scene.content_text` plus a `SearchVector('content_text', config='simple')` expression index. Use the `simple` config, because PostgreSQL has no Hindi stemmer and `simple` treats Devanagari correctly as plain tokens.

## 12. Things that are NOT allowed

- No `GenericForeignKey` / `ContentType` links in domain models.
- No business logic in `save()` overrides or Django signals. Even recomputing `*_text` from `*_json` happens in the service, not in `save()`. Signals are allowed only for cache invalidation.
- No raw SQL unless a selector needs a recursive CTE (location tree, event tree). Put such SQL in `selectors.py` with a comment and a test.
- No new third-party Python package without listing it in the slice's `plan.md` "New dependencies" table with a reason.
- No model, endpoint, or UI from a "Reserved" section of any doc. Reserved means "documented so we don't paint ourselves into a corner; do not build yet".
