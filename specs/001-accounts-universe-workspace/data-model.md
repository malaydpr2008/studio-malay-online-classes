# Data Model: Slice 001

Field list: [plan.md § Data Model](plan.md#data-model-story-studio-copy-exact-fields-from-docsdomain). This file adds the exact rules, JSON shapes, constraints, indexes and state changes. Sources: `docs/domain/00-conventions.md`, `docs/domain/01-accounts-projects.md`, `docs/domain/08-jobs-exports-imports.md §1`.

## 1. Abstract bases (`core/models.py`)
Copy `docs/domain/00-conventions.md §3` exactly (code block there). `ProjectScopedModel` is defined now but used first in Slice 002.

## 2. `accounts.User`
- Table `accounts_user`. `AUTH_USER_MODEL = "accounts.User"` set **before** the first migration that references users (this slice's `accounts/0001`).
- Manager `UserManager(BaseUserManager)`: `create_user(email, display_name, password=None, **extra)` lowercases and strips the email; `create_superuser` sets `is_staff`/`is_superuser` (dev admin only).
- `USERNAME_FIELD = "email"`, `EMAIL_FIELD = "email"`, `REQUIRED_FIELDS = ["display_name"]`.
- `preferred_theme`: `Theme(TextChoices)` in `accounts/choices.py`: `light`, `sepia`, `dark`; default `light`.
- `timezone`: validator `accounts/validators.py::validate_timezone` → `zoneinfo.ZoneInfo(value)`; error message "Unknown time zone."
- `editor_prefs` (`JSONField(default=default_editor_prefs)`), validated in `accounts/services.py::update_me()`:

  | Key | Type | Allowed | Default |
  |---|---|---|---|
  | `font` | string | `literata`, `source_serif`, `noto_serif_devanagari`, `jetbrains_mono` | `literata` |
  | `font_size` | int | 14–28 | 18 |
  | `line_height` | number | 1.5–2.2 | 1.8 |
  | `page_width` | string | `narrow`, `medium`, `wide` | `medium` |
  | `typewriter_scroll` | bool | | `false` |

  PATCH sends any subset; the service merges into the stored dict and validates the result. Unknown key → 400 `fields.editor_prefs`. (D8)

## 3. `projects.Project`
- Bases: `UUIDModel, TimestampedModel, SoftDeleteModel, RevisionedModel` (order matters for managers: `SoftDeleteModel` provides `objects`/`all_objects`).
- `owner = ForeignKey(User, on_delete=PROTECT, related_name="owned_projects")`.
- `description_json = JSONField(default=empty_doc)` (`core.richtext.empty_doc()` returns `{"type": "doc", "content": []}`), `description_text = TextField(blank=True, default="")`.
- `genres = JSONField(default=list)`; normalised by `core.tags.normalise_tags(values)`: strip, lowercase, drop empty, each 1–40 chars, dedupe keeping first order, max 30 → else 400 field error.
- `enabled_modules = JSONField(default=default_modules)` → `["novel"]`. Validation: list, non-empty, unique, each in `ProjectModule` choices (`novel`, `comic`, `film`); `film` → `DomainError("module_not_available", …, status=422)`.
- `default_language = CharField(max_length=16, default="en")`, regex `^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$`.
- `settings = JSONField(default=default_project_settings)` → `{"word_count_mode": "unicode_words", "trash_days": 30, "continuity": {"state_continuity_gap_minutes": 120}}`. Not writable through the API in this slice.
- `archived_at = DateTimeField(null=True, blank=True)`.
- **Constraints:** `UniqueConstraint(fields=["owner", "slug"], name="project_owner_slug_uniq")`; `CheckConstraint(condition=Q(slug__regex=r"^[a-z0-9]+(?:-[a-z0-9]+)*$"), name="project_slug_format")`.
- **Indexes:** `Index(fields=["owner", "deleted_at"])`; `GinIndex(OpClass(Upper("title"), name="gin_trgm_ops"), name="project_title_trgm")` — or `GinIndex(fields=["title"], opclasses=["gin_trgm_ops"])`; `q` filter uses `title__icontains`.

### State changes (services in `projects/services.py`; every one bumps `revision` via `update_with_revision` or `F("revision") + 1`)

| From | Action (service) | To | Who | Notes |
|---|---|---|---|---|
| — | `create_project(owner, title, id=None, subtitle="", genres=[], default_language="en", enabled_modules=["novel"])` | active | any signed-in user (becomes owner) | creates owner member in the same transaction; slug from title (R10) |
| active | `update_project(project, user, revision, **fields)` | active | owner | slug rename clash → 409 `slug_taken` |
| active | `archive_project` | archived (`archived_at=now`) | owner | |
| archived | `unarchive_project` | active | owner | |
| active / archived | `trash_project` (DELETE) | trashed (`deleted_at=now`) | owner | `archived_at` kept |
| trashed | `restore_project` | previous (active or archived) | owner | |
| trashed | `purge_project(project, user, confirm_title)` | gone | owner | exact title match (case-sensitive, after NFC) else 422 `purge_confirmation_mismatch`; on commit → `delete_project_media.delay(id)` |
| trashed > `settings.trash_days` | `purge_expired_trash()` (nightly) | gone | system | same purge path, no title check |
| archived | any other write | — | — | 409 `project_archived` |

`revision` is required in the body of `PATCH /projects/{p}/` only; action endpoints (archive, unarchive, restore, delete) do not take it (they are idempotent state changes) but still bump it.

## 4. `projects.ProjectMember`
- `id` UUID (`UUIDModel`), `created_at = DateTimeField(auto_now_add=True)`.
- `role` choices `ProjectRole`: `owner`, `editor`, `illustrator`, `reader` (default `reader`; the service always passes it).
- **Constraints:** `UniqueConstraint(fields=["project", "user"], name="member_project_user_uniq")`; `UniqueConstraint(fields=["project"], condition=Q(role="owner"), name="member_one_owner")`.
- **Indexes:** `Index(fields=["user", "project"])`.
- Invariant (service + test): `Project.owner_id == member(role=owner).user_id`. Removing/demoting the only owner → 409 `last_owner` (helper exists now; endpoint arrives in 013).

## 5. `core.BackgroundJob`
- Choices in `core/choices.py`: `JobKind` (11 values, list in plan), `JobStatus` (`queued`, `running`, `succeeded`, `failed`, `cancelled`).
- `progress = IntegerField(default=0)` + `CheckConstraint(progress between 0 and 100, name="job_progress_range")`.
- `params = JSONField(default=dict)`, `result = JSONField(default=dict)`, `error_code = CharField(max_length=64, blank=True, default="")`, `error_message = TextField(blank=True, default="")`, `output_filename = CharField(max_length=255, blank=True, default="")`, `output_size_bytes = BigIntegerField(null=True, blank=True)`, `created_at = DateTimeField(auto_now_add=True)`, `started_at`, `finished_at`, `expires_at` nullable.
- **Indexes:** `Index(fields=["project", "status"])`.
- `core/jobs.py`: `create_job(project, user, kind, params) -> BackgroundJob`, `start(job)`, `set_progress(job, pct)`, `succeed(job, result, output_filename=None, size=None, ttl_days=7)`, `fail(job, code, message)`, `cancel(job, user)` (queued/running → cancelled; finished → unchanged, returns job). `MAX_RUNNING_PER_PROJECT = 2` constant (used from Slice 003).
- Output path: `MEDIA_ROOT/<project_id>/jobs/<job_id>/<output_filename>`; download answers with `X-Accel-Redirect: /internal-media/<project_id>/jobs/<job_id>/<output_filename>` and `Content-Disposition: attachment` (RFC 6266 `filename*` UTF-8).

## 6. Trash registry (`core/trash.py`)
```python
@dataclass(frozen=True)
class TrashKind:
    key: str                     # e.g. "manuscript.work" (Slice 002)
    model: type[SoftDeleteModel] # must have a `project` FK
    title_field: str
    resource: str                # ROLE_RULES key; restore needs "d", purge needs "p"
    restore: Callable[[Model, User], None]
    purge: Callable[[Model, User], None]

REGISTRY: dict[str, TrashKind] = {}
def register(kind: TrashKind) -> None: ...
```
Empty in this slice (`GET …/trash/` → `[]`; unknown `kind` → 400 `fields.kind`). Universes are not in this registry (they are listed by `GET /projects/?trashed=true`).
