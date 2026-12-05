# Domain 03 · Rich Text Format (TipTap JSON), Plain Text, Word Count & Markdown

> This one format is shared by: the Scene editor, every `rich` field (descriptions, notes, blurbs), search, word count, exports (DOCX/EPUB/PDF/MD), the offline Project Folder, the comic extractor, and the future screenplay adapter. **Any new node or mark must be added here first**, with its plain-text rule, Markdown rule, and export rule, in the same PR.

## 1. Allowed document schema (version 1)

The JSON is standard ProseMirror/TipTap: `{"type": "doc", "content": [ ...blocks ]}`. The server **validates** every incoming document against this list (`core/richtext.py::validate_doc`) and rejects unknown nodes/marks with error `richtext_invalid` (path to the bad node in `detail`).

### Block nodes
| Node `type` | Attrs | Allowed content | Meaning |
|---|---|---|---|
| `paragraph` | `textAlign?: "left"\|"center"\|"right"\|"justify"` | inline | Normal prose paragraph. |
| `heading` | `level: 2\|3` | inline | In-scene headings (letters, documents within the story). Level 1 is reserved for chapter titles generated at export. |
| `blockquote` | — | `paragraph`+ | Letters, poems, epigraphs inside a scene. |
| `sceneBreak` | — | none | The `* * *` divider inside a scene. |
| `bulletList` / `orderedList` / `listItem` | standard | standard | Allowed in notes and descriptions; allowed but rare in prose. |
| `verse` | — | `paragraph`+ | Poem/song block: line breaks are preserved, no paragraph indent in exports. |

### Inline nodes
| Node | Attrs | Meaning |
|---|---|---|
| `text` | `text` + marks | |
| `hardBreak` | — | Line break inside a paragraph (verse, letters). |
| `entityMention` | `entityId: uuid`, `label: string` | `@Maya`, `#Devgarh`, `!Brass Compass`. `label` is the text shown when the doc was saved; renderers prefer the entity's **current** name when it can be loaded (§5). |
| `footnote` | `noteId: uuid` (client-generated), `text: string` (plain, ≤ 2000 chars) | Exported as real footnotes (DOCX/PDF) or endnotes (EPUB). |

### Marks
| Mark | Attrs | Meaning |
|---|---|---|
| `bold`, `italic`, `underline`, `strike` | — | |
| `smallCaps` | — | Exported as small caps. |
| `dialogue` | `speakerId: uuid \| null` | Optional speaker tag over a quoted line. Never changes how the prose looks in the editor except a subtle underline when "Show speaker tags" is on. Feeds the comic extractor. |
| `lang` | `lang: string` (BCP-47) | Text in another language (e.g. a Hindi phrase inside English prose). Drives font choice and hyphenation in exports. |
| `link` | `href: string` | Only in notes/descriptions. `href` must be `http(s)://` or `studio://entity/<uuid>`. Never in scene prose exports. TipTap's `link` extension must be configured **not** to send `target` or `rel` (the server schema allows only `href`; extra attrs fail `richtext_invalid`). Set this up in Slice 003. |
| `authorComment` | `commentId: uuid` | **Reserved** for Slice 013 (Collaboration). Reject until then. |

## 2. Plain-text projection (`to_plain_text(doc) -> str`)
Used for `*_text` columns, search, and word counts.
- Blocks are joined with `"\n\n"`; `hardBreak` → `"\n"`; `sceneBreak` → `"\n\n* * *\n\n"` (the asterisks are **excluded** from word count, see §3).
- `entityMention` → its `label`.
- `footnote` → **excluded** from the projection (footnotes are not prose; they get their own search later if needed).
- Marks are ignored.
- Output is NFC-normalized (`unicodedata.normalize("NFC", ...)`).

## 3. Word count (`core/wordcount.py::count_words(text) -> int`)
Must give the same number for the same text everywhere (scene, chapter, work, export reports, Devanagari and English).

```python
import regex  # the "regex" package (supports \p{...}); add it to pyproject

WORD_RE = regex.compile(r"[\p{L}\p{M}\p{N}]+(?:['’\-][\p{L}\p{M}\p{N}]+)*")

def count_words(text: str) -> int:
    text = text.replace("* * *", " ")
    return sum(1 for _ in WORD_RE.finditer(text))
```

- `\p{M}` keeps Devanagari matras and viramas inside the word (e.g. "क्षत्रिय" = 1 word).
- "don't", "well-known", "दो-तीन" = 1 word each.
- Numbers count as words ("1947" = 1).
- Golden tests (must pass): `"Maya ran."` → 2; `"माया दौड़ी।"` → 2; `"well-known don't"` → 2; `"* * *"` → 0; `"राम ने कहा, \"चलो!\""` → 4.
- The frontend shows the server number. A frontend estimate while typing is allowed only for the live counter and must use the same regex (`/[\p{L}\p{M}\p{N}]+(?:['’\-][\p{L}\p{M}\p{N}]+)*/gu`).

## 4. Markdown mapping (offline Project Folder + Markdown export)
One converter pair in `core/richtext_markdown.py`: `doc_to_markdown(doc) -> str` and `markdown_to_doc(md) -> doc`. Round-trip rule: `markdown_to_doc(doc_to_markdown(d)) == d` for every document made only of the nodes/marks below (golden test with a fixture covering all of them).

| Schema element | Markdown written | Notes |
|---|---|---|
| paragraph | text + blank line | |
| heading 2/3 | `## ` / `### ` | |
| blockquote | `> ` lines | |
| sceneBreak | a line with exactly `* * *` | |
| verse | fenced block ` ```verse ` … ` ``` ` | Lines kept as is. |
| lists | `- ` / `1. ` | |
| hardBreak | backslash at end of line (`\`) | |
| bold / italic / strike | `**x**` / `*x*` / `~~x~~` | |
| underline | `<u>x</u>` | Only HTML allowed in the format. |
| smallCaps | `[x]{.smallcaps}` | Pandoc-style span. |
| dialogue | `[“Run!”]{.dialogue speaker=<uuid>}` (or `speaker=` empty) | |
| lang | `[नमस्ते]{lang=hi}` | |
| entityMention | `[Maya](studio://entity/<uuid>)` | Label = link text. |
| footnote | `[^<noteId>]` in text + `[^<noteId>]: text` at the end of the file | |
| link | `[text](https://…)` | |

The Markdown parser uses `markdown-it-py` with the `footnote` and `attrs` plugins (both from the `mdit-py-plugins` package). Anything the parser cannot map becomes plain text in a paragraph. It is **never** dropped silently: the import report lists it as a warning.

## 5. Mentions: rename, merge, delete
- **Rename an entity:** nothing is rewritten in stored documents. Renderers (editor, exports, folder export) look up the current name by `entityId`; `label` is only a fallback.
- **Merge entity B into A** (`POST /entities/{B}/merge/ {into: A}`): a Celery job rewrites every `entityMention.entityId == B` → `A` in every scene, rich field and note (each rewrite is a normal content save with a `before_bulk_replace` snapshot for scenes), moves links/attachments/relationships/participants from B to A (dropping duplicates), then soft-deletes B and records `merged_into = A` in B's `custom_fields["_merged_into"]`.
- **Trash an entity:** mentions render greyed with a "(trashed)" tooltip. **Purge:** a job replaces each mention node with a plain `text` node of its current label.

## 6. Exports from rich text (summary; details in `docs/domain/08-jobs-exports-imports.md`)
- DOCX: `python-docx`; `dialogue`, `entityMention`, `lang` become plain styled runs (lang sets the run's language + East-Asian/complex-script font to Noto Serif Devanagari when `lang` starts with `hi`/`mr`/`sa`/`ne`).
- EPUB/PDF: rich text → semantic HTML (`<p>`, `<blockquote>`, `<hr class="scene-break">`, `<span lang="hi">`, `<aside epub:type="footnote">`) → `ebooklib` / `WeasyPrint`.

## 7. Versioning
`Scene.content_schema_version = 1` for this document. A future change that is not backward compatible bumps the number, adds an upgrade function `upgrade_v1_to_v2(doc)` in `core/richtext_migrations.py`, and a data migration that upgrades stored docs.
