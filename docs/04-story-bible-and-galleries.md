# 04 · Story Bible & Shared Visual Galleries

## Philosophy: Text-First Like a Novel, Visual-Rich When You Want It
Every worldbuilding element begins as clean, fast **text** — so you can invent a character or city in 10 seconds mid-scene without filling out 30 mandatory forms. Whenever you have reference sketches, mood art, maps, character sheets, or finalized illustrations, you attach them to that entity's **Visual Gallery** from the Shared Project Media Library.

## Story Bible Entity Types

### 1. Characters
- **Quick Create:** Name + optional Role (`Protagonist`, `Antagonist`, `Supporting`, `Minor`) + 1-line summary.
- **Full Profile:** Aliases/nicknames (indexed for search & `@mention` autocomplete), physical & personality traits, motivation/flaw, character arc summary, voice/speech notes (informs dialogue & comic lettering), custom attributes (age, occupation, skills, etc.).
- **Temporal Lifecycle:** Optional `birth_tick` (or "Story Entry" event) and `death_tick` (or "Permanent Exit" event) — feeds directly into the Continuity Engine so a character can't walk into a scene after they died!
- **Auto-Computed Tabs (Zero Manual Maintenance):**
  - **Appearances:** Every Scene where they are POV, Present, or Mentioned.
  - **Timeline Journey:** Chronological list of every Timeline Event they appear in, showing location-by-location movement and any flagged conflicts!
  - **Relationships:** Interactive list/graph of connections to other Characters, Factions, and Items.
  - **Visual Gallery:** Portraits, expressions, outfits by Act/Book, action poses (with primary avatar automatically shown across Binder, Corkboard, Timeline, and Comic speaker tags!).

### 2. Hierarchical Environments / Locations
Environments form a **nested tree** so spatial positioning works naturally at any zoom level:
```text
World: Aryavarta
├── Region: Northern Valley
│   ├── City: Devgarh
│   │   ├── Building: Old Observatory
│   │   │   ├── Room: Telescope Dome
│   │   │   └── Room: Underground Archive
│   │   └── District: Brass Market
│   └── Location: Cedar Ridge Pass
└── City: Port Samudra
```
- **Sensory & Atmosphere Profile:** Visual palette, lighting, typical weather, sounds, smells, architectural notes — serves both descriptive prose and comic background direction.
- **Travel Routes (`LocationRoute`):** Simple table right on any Location page: *"From Devgarh → Port Samudra: 2 days by train / 6 hours by car / 14 days on foot"*. The Continuity Engine uses the **shortest configured travel route** (with sensible defaults or explicit mode overrides) to flag impossible travel gaps!
- **Auto-Computed Tabs:** Sub-locations tree, Scenes set here, Chronological **Location History** (every event that occurred here and who was present), and **Visual Gallery** (maps, establishing shots, day/night mood art).

### 3. Items / Props / Artifacts
- Description, significance, lore, origin location, current holder, and custom fields.
- **`is_unique` toggle:** Turn ON for one-of-a-kind objects (e.g., *The Brass Compass*, *King's Signet Ring*, *Stolen Ledger*). When enabled, the Continuity Engine automatically flags if the same unique item is in two places or held by two different people at overlapping story times!
- **Visual Gallery:** Item sketches, runes/engravings, prop reference sheets.

### 4. Factions / Organizations / Groups
- Type (guild, family, kingdom, agency, school), motto, ideology, headquarters (`Location` link), member characters (via `EntityRelationship`), territory, and Visual Gallery (emblems, uniforms, flags).

### 5. Lore / World Rules / Research Notes
- Categorized encyclopedia (`Magic`, `Technology`, `History`, `Culture`, `Religion`, `Rules`, `Research`) with rich text, links to related entities/events, and Visual Gallery (diagrams, reference clippings, moodboards).

### 6. Plotlines / Story Arcs
- Color-coded narrative threads (`Main Plot`, `Character Arc`, `Subplot`, `Mystery`, `Theme`).
- Tag Scenes and Timeline Events with one or more Plotlines to view pacing in the **Outliner Plotline Matrix** and filter swimlanes in the **Timeline Editor**.

### 7. Typed Entity Relationships
- Connect any two Story Bible entities (`Maya` → `mentor_of` → `Aarav`; `Aarav` → `member_of` → `Skyward Guild`; `Brass Compass` → `owned_by` → `Maya`), with optional active time bounds (`start_tick`..`end_tick`) so relationships can evolve across the story!
- Displayed as a clean filterable list and an optional interactive **Relationship Graph** view.

---

## Shared Project Media Library & Visual Galleries

### Upload Once, Reuse Everywhere
Every project owns a unified **Media Library** backed by `/srv/hdd/media/studio-malay-online-classes/<project_id>/`:
- **Supported formats:** PNG, JPEG, WebP (and SVG for maps/emblems, sanitized on upload). Max file size 25 MB per image (fits well under Cloudflare's 100 MB body limit; chunked upload optional if ever needed).
- **Automatic processing (Celery + Pillow):**
  - Validates real image magic bytes & strips unsafe EXIF GPS metadata.
  - Preserves the **original high-resolution image** intact (essential for 300 DPI Comic PDF/PNG exports!).
  - Generates two optimized derivatives: `web` (max 1600 px WebP) for fast gallery lightboxes and `thumb` (400 px WebP) for crisp instant cards in the Outliner, Corkboard, and Story Bible!
- **Rich Visual Metadata:**
  - `title`, `caption`, freeform `tags` (with suggested presets: `portrait`, `expression`, `outfit`, `establishing`, `night`, `map`, `storyboard`, `panel-ready`).
  - **Focal Point (`focal_x`, `focal_y`):** Click once on a character's face or key subject so thumbnails, Corkboard cards, and **auto-cropped Comic Panels** never slice off faces!
  - **Art-Direction / Prompt Notes:** Dedicated text field to record visual briefs for an illustrator or prompts/seeds used in external art tools — 100% free today, and cleanly ready for a future pluggable local/BYOK image-generation provider.
- **Attachments Everywhere:**
  - Any asset can be attached to multiple targets (e.g., one illustration of *Maya in the Observatory at Night* links to Character `Maya`, Environment `Telescope Dome`, Scene `Chapter 3 · Scene 2`, and later Comic Panel `Issue 1 · Page 4 · Panel 2`) — zero duplicated files!
  - Each entity/scene gallery supports drag-drop reordering, setting the Primary/Cover image, and filtering by tag.
