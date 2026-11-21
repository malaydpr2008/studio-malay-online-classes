# ADR-0012 · Offline Project Folder with Two-Way Import/Export (Website Stays the Source of Truth)

- **Status:** Accepted (owner decision, 2026-11-22; folder layout is DRAFT v0 until Slice 011 kickoff)
- **Date:** 2026-11-22
- **Supersedes:** the one-way "Portable Project ZIP" of the original Slice 008

## Context
The owner wants every universe also kept as a normal folder (text + media) on another PC: to browse, sometimes edit offline, and to survive the loss of this server. Changes must flow both ways. The other PC may be the "first PC", which `home-cloud` D16 marks as untrusted (possible malware; never a backup target; never holds secrets). Cloudflare Tunnel limits requests to 100 MB.

## Decision
1. Export writes a **human-readable folder** (Markdown with YAML front matter for prose and Bible entries, YAML for timeline/relations, original media files) with ids + revisions in every file and a hidden `.studio/base.json` of hashes.
2. Import is a **reviewed, three-way-aware merge**: unchanged / clean change / conflict / new / unknown id / missing. Never silent overwrite; never auto-delete; conflicts keep the server version and save the offline one as a snapshot ("keep both").
3. The **browser** reads the chosen folder, hashes files locally, and uploads only changed files (≤ 50 MB per request). No ZIP upload, no tokens stored on the other PC.
4. The server treats every imported file as hostile input (path rules, `yaml.safe_load`, fixed rich-text schema, image re-validation).
5. The owner accepts storing creative files on the first PC despite D16; the server's own backups (pgBackRest + restic + USB) remain the real disaster recovery. A CLI sync tool with tokens is reserved for a trusted PC only.

## Consequences
- The same converter powers Markdown export and folder sync (`docs/domain/03-richtext.md` §4), so it needs strong round-trip tests.
- Large universes export as split volumes (≤ 1 GB each).
