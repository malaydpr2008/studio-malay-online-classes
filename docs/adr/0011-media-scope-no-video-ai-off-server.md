# ADR-0011 · Media Scope (No Video/Audio for Now) and AI Never on This Server

- **Status:** Accepted (owner decision, 2026-11-22)
- **Date:** 2026-11-22
- **Amends:** ADR-0005 (adds documents, versions, regions, generation records)

## Context
The owner wants to store media "and videos about our stuff" and later do AI filmmaking. The site is served through Cloudflare Tunnel, whose terms (`home-cloud` C13) forbid serving video through it. The server is short of RAM. The owner said: no video until there is a static IP and Cloudflare is removed; local AI only if it runs on a second PC, otherwise no local AI.

## Decision
1. v1 media kinds: **images (PNG/JPEG/WebP) and documents (PDF/TXT/MD)**. `audio` and `video` exist in the enum but uploads are rejected (`media_kind_not_enabled`). SVG is not accepted.
2. **No AI model runs on this server.** AI generation happens only on a separate PC (AI node, Slice 020), via manual job packages (safe even on the untrusted first PC) or, only on a trusted PC, an automatic pull worker. Paid AI services need the owner's yes per service.
3. Keep the data AI will need later, at no cost now: `EntityLook`, `AssetRegion`, structured `Character.appearance`, `GenerationRecord`, `source_kind` (incl. `reference_only`, never exported), versions via `supersedes`.

## Consequences
- Cloudflare-compliant; zero added RAM.
- Video/audio features (Slice 021) wait for the hosting change; the data model is already ready for them.
