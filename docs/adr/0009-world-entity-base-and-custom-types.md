# ADR-0009 · One `WorldEntity` Base Table, Typed Children, and Custom Entity Types

- **Status:** Accepted
- **Date:** 2026-11-22

## Context
The first plan had separate Character/Location/Item/Faction/Lore tables and linked them from scenes, galleries and relationships with `entity_type` + `entity_id` strings. That gives no foreign-key integrity (broken links after deletes), makes every feature (search, mentions, trash, merge, galleries) be written once per type, and cannot support user-defined kinds like "Spell" or "Wand" that big fantasy worlds need.

## Decision
1. A concrete **`WorldEntity`** table holds common fields (name, aliases, summary, rich description, custom fields, tags, primary image, canon status, importance).
2. Typed details use **Django multi-table inheritance** (`Character(WorldEntity)`, `Location(WorldEntity)`, …), adding Species, Culture, Language, Religion, MagicSystem and Title.
3. **`EntityType`** rows (seeded built-ins + author-defined custom types with a validated `field_schema`) classify every entity.
4. Every link to "any entity" is a real FK to `WorldEntity`. Links that can target several model kinds use one nullable FK per kind + an exactly-one-of check constraint. **No generic string links anywhere.**
5. `canon_status` (canon/draft/alternate/retired) on entities and events.

## Consequences
- Search, mentions, backlinks, merge, trash and galleries are written once.
- Custom kinds need no migrations.
- Typed queries cost one join (acceptable; indexed by primary key).
