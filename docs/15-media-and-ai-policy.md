# 15 · Media Scope & AI Policy

> Decision: ADR-0011. Tables: `docs/domain/05-media.md`. Seams: `docs/domain/10-film-reserved.md` §2–§3.

## 1. What media we store now
| Kind | Status | Why |
|---|---|---|
| Images (PNG, JPEG, WebP) | **Yes** (Slice 006) | Character art, places, maps, emblems, storyboards, comic art. |
| Documents (PDF, TXT, MD) | **Yes** (Slice 006) | Research clippings, reference books, notes from other tools. |
| Video | **No** | Cloudflare Tunnel's rules (`home-cloud` C13) forbid serving video through it. Video waits until the owner has a **static IP** and serves the site **without Cloudflare** (Slice 021). |
| Audio | **No (deferred with video)** | Same Tunnel rules worry, plus storage and transcoding load. Revisit together with video. |
| SVG | **No** | Security risk (scripts inside SVG). Use PNG/WebP. |

Uploads of `audio`/`video` return `media_kind_not_enabled`. The `media_kind` field already has these values so nothing needs migrating later.

## 2. AI policy
1. **No AI model runs on this server. Ever.** (Not image, not text, not video.) This server's RAM is for the websites and the deploy gate.
2. **Local AI only on a second PC** (an "AI node"), and only when the owner sets one up (Slice 020). If no second PC can do the work, there is **no local AI**.
3. **Paid AI services** (API keys, subscriptions) are used only after the owner says yes for that specific service. Story Studio never stores a paid API key on this server without that approval.
4. Until Slice 020, AI enters the studio only as **finished files the owner uploads** (with an optional `generation.json` sidecar describing how they were made).

## 3. What we keep so AI is easy later (built now, costs nothing)
- `EntityLook` (outfits/appearances with reference images), `AssetRegion` (face boxes), `Character.appearance` (structured), `Location.atmosphere_notes`, `GenerationRecord` (tool, model, prompt, negative prompt, seed, params, reference images).
- The comic `ScriptBeat.description` and shot fields: ready-made prompts.
- **Prompt package export** (Slice 015+): JSON + Markdown per beat combining location atmosphere, characters' looks at that story time, mood, and reference image file names.

## 4. `generation.json` sidecar (optional, when uploading AI images)
If an uploaded image `foo.png` is accompanied by `foo.generation.json` (folder import or multi-file upload), the server fills `GenerationRecord` from it:
```json
{"tool_name": "ComfyUI", "model_name": "sdxl-base-1.0", "prompt": "…", "negative_prompt": "…",
 "seed": "123456789", "params": {"steps": 30, "cfg": 6.5, "sampler": "dpmpp_2m", "width": 1024, "height": 1536},
 "reference_files": ["maya-face.png"], "made_on": "second_pc", "notes": ""}
```
Unknown keys are ignored. `reference_files` are matched to existing assets by file name or sha256 in the same upload/folder.

## 5. Storage planning
- HDD path `/srv/hdd/media/studio-malay-online-classes/` (2 TB HDD shared with other uses). Slice 006 adds a **per-project storage meter** on the Media page and a soft warning at 20 GB per project (setting).
- Media is included in nightly `restic` backups (`docs/09-ops.md` §2).
