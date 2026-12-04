# Domain 01 · Accounts & Projects (Universes)

> Read first: `docs/domain/00-conventions.md`. Built in Slice 001.

## 1. `User` (`accounts`)
Custom user model from day one (`AUTH_USER_MODEL = "accounts.User"`). Inherits `AbstractBaseUser`, `PermissionsMixin`, `UUIDModel`.

| Field | Type | Rules |
|---|---|---|
| `email` | `EmailField(unique=True)` | Login identifier. Stored lowercase. |
| `display_name` | `str(100)` | Shown in UI and snapshot "created by". |
| `timezone` | `str(64)` default `"Asia/Kolkata"` | IANA name, validated with `zoneinfo`. |
| `preferred_theme` | `enum(light\|sepia\|dark)` | |
| `editor_prefs` | `json` (dict) | Shape: `{"font": "literata\|source_serif\|noto_serif_devanagari\|jetbrains_mono", "font_size": 14..28, "line_height": 1.5..2.2, "page_width": "narrow\|medium\|wide", "typewriter_scroll": bool}`. Defaults: `{"font": "literata", "font_size": 18, "line_height": 1.8, "page_width": "medium", "typewriter_scroll": false}`. Unknown keys rejected. `PATCH /me/` merges the sent keys into the stored dict key by key, then checks the whole dict (so a partial `editor_prefs` is fine). Errors come back under `editor_prefs.<key>`. |
| `is_active`, `is_staff`, `is_superuser` | bool | Standard. |
| `date_joined` | `ts` | |

Auth, Google OAuth and TOTP live in `django-allauth` headless tables; do not duplicate them.

**Two-step sign-in is required for all accounts.** A signed-in user without a TOTP authenticator can only reach `GET /me/` (it returns `mfa_enabled: false`) and the allauth setup endpoints; every other `/api/v1/` route (except `health/`) answers 403 `mfa_setup_required`. TOTP secrets are encrypted at rest with `MFA_ENCRYPTION_KEY`.

## 2. `Project` (`projects`) — shown in the UI as **"Universe"**

A Project is one creative universe (e.g. the whole Harry Potter world). Everything else belongs to exactly one Project. The database and API keep the name `Project`; the UI says "Universe" (see glossary).

| Field | Type | Rules |
|---|---|---|
| `id` | uuid | |
| `owner` | `fk(User)` PROTECT | Also has an `owner` `ProjectMember` row (kept in sync by the service). |
| `slug` | `str(64)` | Unique per owner (`UniqueConstraint(owner, slug)`). Lowercase `[a-z0-9-]`, generated from title, editable. |
| `title` | `str(300)` | e.g. "Aryavarta". |
| `subtitle` | `str?(300)` | |
| `description` | `rich` | Universe overview ("series bible" cover page). |
| `genres` | `tags` | e.g. `["fantasy", "mystery"]`. |
| `enabled_modules` | `json` (list) default `["novel"]` | Allowed values: `novel`, `comic`, `film`. `film` is rejected with `module_not_available` until the Film slices ship. |
| `cover_asset` | `fk?(media_lib.MediaAsset)` | Added in Slice 006 (migration adds the nullable FK). |
| `default_language` | `str(16)` default `"en"` | BCP-47 code, e.g. `en`, `hi`, `en-IN`. Used for new works and exports. |
| `settings` | `json` (dict) | Shape: `{"word_count_mode": "unicode_words", "trash_days": 30, "continuity": {"state_continuity_gap_minutes": 120}}`. |
| `archived_at` | `ts?` | Archived universes are read-only (UI and API) and hidden from the main dashboard list. **Archived lock:** while set, every write under the universe answers 409 `project_archived`. Still allowed: archive, unarchive, move to Trash, restore, purge and job cancel. Reads are never blocked. |
| `deleted_at` | `ts?` | Soft delete (owner only). |
| `created_at`, `updated_at`, `revision` | | `RevisionedModel`. |

**On create (service `create_project`)**, in one transaction:
1. Create the Project and the owner `ProjectMember`.
2. Seed built-in `EntityType` rows and built-in `RelationType` rows (Slice 004 adds this step; see `04-world.md` §2, §12).
3. Create `TimelineConfig` + a primary `Calendar` of kind `story_days` (Slice 007 adds this step).
4. If `novel` is enabled: create Work "Book 1" (`work_kind=novel`) → Chapter 1 → Scene 1 (Slice 002 adds this step).

Each later slice **adds its step** to `create_project` and adds a test that a new project has its seeds. A data migration seeds existing projects.

## 3. `ProjectMember` (`projects`)

| Field | Type | Rules |
|---|---|---|
| `project` | `fk(Project)` CASCADE | |
| `user` | `fk(User)` CASCADE | |
| `role` | `enum(owner\|editor\|illustrator\|reader)` | Exactly one `owner` per project (partial unique constraint `role='owner'`). |
| `invited_by` | `fk?(User)` | |
| `created_at` | ts | |

`UniqueConstraint(project, user)`.

## 4. Access rules (summary — full matrix in `docs/13-api.md` §6)
- A user sees a project only if a `ProjectMember` row exists. Non-members get **404**, never 403 (do not reveal that a project exists).
- Base queryset for every project-scoped viewset: `Model.objects.filter(project__members__user=request.user)` via `core.permissions.ProjectScopedViewMixin`. Write this once and reuse.

## 5. Delete rules

| Action | Effect |
|---|---|
| Soft delete Project | Hidden everywhere; all children stay untouched. Restore brings everything back. |
| Purge Project (owner, typed confirmation of the project title) | Hard delete cascades all rows; a Celery task deletes `/srv/hdd/media/studio-malay-online-classes/<project_id>/`. |
| Remove member | Deletes the `ProjectMember` row. Content they created stays; `created_by` FKs use `SET_NULL`. |

## 6. Reserved (do not build yet)
- Personal API tokens for a desktop sync tool (see `docs/14-offline-project-folder.md` §8). Build only after the owner approves a trusted second PC.
