# API Contract: Slice 001

Base `/api/v1/`. Conventions: `docs/13-api.md §1–§5`. The OpenAPI file `packages/api-client/schema.yml` is the machine contract; this file fixes the shapes it must have.

## 1. Error shape (`core/errors.py::api_exception_handler`)
```json
{"type": "validation_error", "code": "invalid", "detail": "Check the highlighted fields.", "fields": {"title": ["This field is required."]}}
```
| Situation | HTTP | `type` | `code` |
|---|---|---|---|
| Serializer errors | 400 | `validation_error` | `invalid` (`fields` filled; non-field errors under `fields.non_field_errors`) |
| PATCH without `revision` | 400 | `validation_error` | `revision_required` |
| No session | 401 | `not_authenticated` | `not_authenticated` |
| Signed in, no TOTP yet | 403 | `permission_denied` | `mfa_setup_required` |
| Role not allowed | 403 | `permission_denied` | `permission_denied` |
| Missing / not a member / trashed | 404 | `not_found` | `not_found` |
| Stale revision | 409 | `revision_conflict` | `revision_conflict` + `current` |
| Write in archived universe | 409 | `domain_error` | `project_archived` |
| Slug taken on rename | 409 | `domain_error` | `slug_taken` (`fields.slug`) |
| Same client id, other content | 409 | `domain_error` | `id_conflict` |
| `film` module | 422 | `domain_error` | `module_not_available` |
| Bad rich text | 422 | `domain_error` | `richtext_invalid` (`detail` has JSON path) |
| Wrong typed title on purge | 422 | `domain_error` | `purge_confirmation_mismatch` |
| DRF throttle | 429 | `rate_limited` | `rate_limited` |
| Unhandled | 500 | `server_error` | `server_error` (no internals in `detail`) |

`DomainError(code, detail, *, field=None, status=422)`; `RevisionConflict(current_obj, serializer_class)`.

## 2. Role table (`core/permissions.py::ROLE_RULES`)
Letters: `r` read, `c` create, `u` update, `d` soft delete, `p` purge, `x` special. `None` = act as non-member (404). Missing letter = 403. All rows of `docs/13-api.md §6` are encoded now:

| Key | owner | editor | illustrator | reader |
|---|---|---|---|---|
| `projects.project` | `rudp` | `r` | `r` | `r` |
| `projects.member` | `rcud` | `r` | `r` | `r` |
| `manuscript.structure` | `rcudp` | `rcud` | `r` | `r` |
| `manuscript.content` | `rcux` | `rcux` | `r` | `r` |
| `world.entity` | `rcudp` | `rcud` | `r` | `r` |
| `world.look_reference` | `ru` | `ru` | `ru` | `r` |
| `media.asset` | `rcudp` | `rcud` | `rcud` | `r` |
| `world.map` | `rcudp` | `rcud` | `rcud` | `r` |
| `timeline.event` | `rcudp` | `rcud` | `r` | `r` |
| `timeline.continuity` | `rx` | `rx` | `r` | `r` |
| `knowledge.item` | `rcudp` | `rcud` | `r` | `r` |
| `knowledge.secret` | `rcudp` | `rcud` | `r` | `None` |
| `portability.export` | `x` | `x` | `x` | `""` |
| `portability.folder_export` | `x` | `x` | `""` | `""` |
| `portability.import` | `x` | `x` | `""` | `""` |
| `comics.comic` | `rcudp` | `rcud` | `rcud` | `r` |
| `core.trash` | `r` | `r` | `r` | `""` |
| `core.job` | `rx` | `rx` | `r` (+x own jobs) | `r` (+x own jobs) |

Action → letter: `list/retrieve` r, `create` c, `partial_update/update` u, `destroy` d, named actions declare their letter (`@action(..., permission_letter="u")`).

## 3. Shapes

### `Me` (`GET/PATCH /me/`)
```json
{"id": "uuid", "email": "owner@example.com", "display_name": "Owner", "timezone": "Asia/Kolkata",
 "preferred_theme": "light", "editor_prefs": {"font": "literata", "font_size": 18, "line_height": 1.8, "page_width": "medium", "typewriter_scroll": false},
 "mfa_enabled": true}
```
PATCH accepts `display_name`, `timezone`, `preferred_theme`, `editor_prefs` (partial, merged). `email` and `mfa_enabled` are read-only (`mfa_enabled` is computed from allauth; it is how the web app knows to start setup).

### `ProjectListItem` (list rows; no long text)
```json
{"id": "uuid", "slug": "aryavarta", "title": "Aryavarta", "subtitle": "", "genres": ["fantasy"],
 "enabled_modules": ["novel"], "default_language": "en", "archived_at": null, "deleted_at": null,
 "purge_after": null, "my_role": "owner", "created_at": "…", "updated_at": "…", "revision": 1}
```
`purge_after` = `deleted_at + settings.trash_days` (only set in the `trashed=true` list). `my_role` is the caller's member role.

### `Project` (detail) = `ProjectListItem` + `description_json`, `description_text`, `settings`, `owner: {"id", "display_name"}`.

### `ProjectCreate` (POST): `id?` (uuid), `title` (1–300, required), `subtitle?`, `genres?`, `default_language?`, `enabled_modules?`. Response 201 `Project` (200 on idempotent repeat).

### `ProjectUpdate` (PATCH): `revision` (required) + any of `title`, `subtitle`, `slug`, `description_json`, `genres`, `default_language`, `enabled_modules`.

### `ProjectPurge` (POST `/projects/{p}/purge/`): `{"confirm_title": "Aryavarta"}` → 204.

### `Member` (array): `{"id", "user": {"id", "display_name", "email"}, "role", "created_at"}`.

### `TrashItem`: `{"kind", "id", "title", "deleted_at"}`; `TrashAction` body `{"kind", "id"}` → restore 200 `TrashItem`, purge 204.

### `Job`: all fields of `BackgroundJob` except `params` internals are returned as stored; `download_url` (string or null) is computed when `status = succeeded` and `output_filename` set and not expired.

## 4. List parameters
- `GET /projects/`: `archived=true|false` (default `false`), `trashed=true` (owned universes in Trash; ignores `archived`), `q`, `ordering` ∈ `title`, `-title`, `updated_at`, `-updated_at` (default `-updated_at`), `cursor`, `limit` (1–200, default 50).
- Response: `{"results": [...], "next": "<cursor>|null", "previous": "<cursor>|null"}`.

## 5. allauth (browser client) endpoints used by the web app
`GET /_allauth/browser/v1/config` · `GET/DELETE …/auth/session` · `POST …/auth/login` · `POST …/auth/2fa/authenticate` · `GET/POST …/account/authenticators/totp` · `GET/POST …/account/authenticators/recovery-codes` · `POST …/auth/reauthenticate` · `POST …/auth/2fa/reauthenticate` · `POST …/auth/password/request` · `GET/POST …/auth/password/reset` · `POST …/auth/provider/redirect` (form post) · `GET/DELETE …/account/providers`. Shapes: allauth's spec in `packages/api-client/auth.json`.
