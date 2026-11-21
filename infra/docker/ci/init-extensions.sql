-- Same extensions as host PostgreSQL in production (home-cloud Contract; docs/domain/00-conventions.md §11).
-- The core 0001 migration also creates them; this makes a fresh dev/CI database match production.
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS unaccent;
