"""TipTap/ProseMirror JSON: schema check and plain-text projection.

Schema: docs/domain/03-richtext.md §1 (version 1). Projection: §2. Word count (§3) and Markdown
(§4) arrive in Slice 003. Any new node or mark must be added to that doc first.
"""

import re
import unicodedata
import uuid
from collections.abc import Callable
from typing import Any

from core.errors import DomainError

MAX_DEPTH = 64  # safety guard against deeply nested input; real documents stay far below
FOOTNOTE_MAX_CHARS = 2000
LANG_RE = re.compile(r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$")
STUDIO_ENTITY_RE = re.compile(
    r"^studio://entity/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)

BLOCK_NODES = {
    "paragraph",
    "heading",
    "blockquote",
    "sceneBreak",
    "bulletList",
    "orderedList",
    "verse",
}
INLINE_NODES = {"text", "hardBreak", "entityMention", "footnote"}
MARKS = {"bold", "italic", "underline", "strike", "smallCaps", "dialogue", "lang", "link"}
RESERVED_MARKS = {"authorComment"}  # Slice 013 (Collaboration)
NODE_KEYS = {"type", "attrs", "content", "marks", "text"}


class RichTextInvalid(DomainError):
    def __init__(self, path: str, problem: str) -> None:
        super().__init__("richtext_invalid", f"Unsupported rich text at {path}: {problem}")
        self.path = path


def empty_doc() -> dict[str, Any]:
    """Default for every `<name>_json` field (docs/domain/00-conventions.md §4 `rich`)."""
    return {"type": "doc", "content": []}


# ── validation ──────────────────────────────────────────────────────────────────────────────


def _is_uuid(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        uuid.UUID(value)
    except ValueError:
        return False
    return True


def _check_attrs(
    node: dict[str, Any], path: str, allowed: dict[str, Callable[[Any], bool]], required: set[str]
) -> None:
    attrs = node.get("attrs", {})
    if attrs is None:
        attrs = {}
    if not isinstance(attrs, dict):
        raise RichTextInvalid(f"{path}.attrs", "attrs must be an object")
    for name, value in attrs.items():
        check = allowed.get(name)
        if check is None:
            raise RichTextInvalid(f"{path}.attrs.{name}", f"unknown attribute '{name}'")
        if not check(value):
            raise RichTextInvalid(f"{path}.attrs.{name}", f"invalid value for '{name}'")
    for name in required:
        if name not in attrs:
            raise RichTextInvalid(f"{path}.attrs", f"missing attribute '{name}'")


def _optional(choices: set[Any]) -> Callable[[Any], bool]:
    return lambda v: v is None or v in choices


def _valid_href(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    lowered = value.lower()
    if lowered.startswith(("http://", "https://")):
        return len(value) > len("https://") and not any(c.isspace() for c in value)
    return bool(STUDIO_ENTITY_RE.match(value))


BLOCK_ATTRS: dict[str, tuple[dict[str, Callable[[Any], bool]], set[str]]] = {
    "paragraph": ({"textAlign": _optional({"left", "center", "right", "justify"})}, set()),
    "heading": ({"level": lambda v: v in (2, 3) and not isinstance(v, bool)}, {"level"}),
    "blockquote": ({}, set()),
    "sceneBreak": ({}, set()),
    "bulletList": ({}, set()),
    "orderedList": (
        {
            "start": lambda v: isinstance(v, int) and not isinstance(v, bool),
            "type": _optional({"1", "a", "A", "i", "I"}),
        },
        set(),
    ),
    "listItem": ({}, set()),
    "verse": ({}, set()),
}

MARK_ATTRS: dict[str, tuple[dict[str, Callable[[Any], bool]], set[str]]] = {
    "bold": ({}, set()),
    "italic": ({}, set()),
    "underline": ({}, set()),
    "strike": ({}, set()),
    "smallCaps": ({}, set()),
    "dialogue": ({"speakerId": lambda v: v is None or _is_uuid(v)}, {"speakerId"}),
    "lang": ({"lang": lambda v: isinstance(v, str) and bool(LANG_RE.match(v))}, {"lang"}),
    "link": ({"href": _valid_href}, {"href"}),
}


def _node(value: Any, path: str, depth: int) -> dict[str, Any]:
    if depth > MAX_DEPTH:
        raise RichTextInvalid(path, "the document is nested too deeply")
    if not isinstance(value, dict):
        raise RichTextInvalid(path, "a node must be an object")
    unknown = set(value) - NODE_KEYS
    if unknown:
        raise RichTextInvalid(path, f"unknown key '{sorted(unknown)[0]}'")
    if not isinstance(value.get("type"), str):
        raise RichTextInvalid(path, "a node needs a 'type'")
    return value


def _children(node: dict[str, Any], path: str) -> list[Any]:
    content = node.get("content", [])
    if content is None:
        return []
    if not isinstance(content, list):
        raise RichTextInvalid(f"{path}.content", "content must be a list")
    return content


def _no_content(node: dict[str, Any], path: str) -> None:
    if node.get("content"):
        raise RichTextInvalid(f"{path}.content", f"'{node['type']}' cannot have content")
    if "text" in node:
        raise RichTextInvalid(path, f"'{node['type']}' cannot have text")
    if node.get("marks"):
        raise RichTextInvalid(f"{path}.marks", f"'{node['type']}' cannot have marks")


def _validate_marks(node: dict[str, Any], path: str) -> None:
    marks = node.get("marks", [])
    if marks is None:
        return
    if not isinstance(marks, list):
        raise RichTextInvalid(f"{path}.marks", "marks must be a list")
    seen: set[str] = set()
    for index, mark in enumerate(marks):
        mark_path = f"{path}.marks[{index}]"
        if not isinstance(mark, dict) or not isinstance(mark.get("type"), str):
            raise RichTextInvalid(mark_path, "a mark needs a 'type'")
        if set(mark) - {"type", "attrs"}:
            raise RichTextInvalid(mark_path, "a mark has only 'type' and 'attrs'")
        kind = mark["type"]
        if kind in RESERVED_MARKS:
            raise RichTextInvalid(mark_path, f"mark '{kind}' is not available yet")
        if kind not in MARKS:
            raise RichTextInvalid(mark_path, f"unknown mark '{kind}'")
        if kind in seen:
            raise RichTextInvalid(mark_path, f"mark '{kind}' appears twice")
        seen.add(kind)
        allowed, required = MARK_ATTRS[kind]
        _check_attrs(mark, mark_path, allowed, required)


def _validate_inline(value: Any, path: str, depth: int) -> None:
    node = _node(value, path, depth)
    kind = node["type"]
    if kind not in INLINE_NODES:
        where = "a block node inside text" if kind in BLOCK_NODES else f"unknown node '{kind}'"
        raise RichTextInvalid(path, where)
    if kind == "text":
        if node.get("content") or "attrs" in node:
            raise RichTextInvalid(path, "a text node has only 'text' and 'marks'")
        text = node.get("text")
        if not isinstance(text, str) or text == "":
            raise RichTextInvalid(f"{path}.text", "a text node needs non-empty text")
        _validate_marks(node, path)
        return
    _no_content(node, path)
    if kind == "hardBreak":
        _check_attrs(node, path, {}, set())
    elif kind == "entityMention":
        _check_attrs(
            node,
            path,
            {"entityId": _is_uuid, "label": lambda v: isinstance(v, str)},
            {"entityId", "label"},
        )
    elif kind == "footnote":
        _check_attrs(
            node,
            path,
            {
                "noteId": _is_uuid,
                "text": lambda v: isinstance(v, str) and len(v) <= FOOTNOTE_MAX_CHARS,
            },
            {"noteId", "text"},
        )


def _validate_block(value: Any, path: str, depth: int, *, allowed: set[str] | None = None) -> None:
    node = _node(value, path, depth)
    kind = node["type"]
    permitted = allowed if allowed is not None else BLOCK_NODES
    if kind not in permitted:
        if kind in RESERVED_MARKS or (kind not in BLOCK_NODES | INLINE_NODES | {"listItem"}):
            raise RichTextInvalid(path, f"unknown node '{kind}'")
        raise RichTextInvalid(path, f"'{kind}' is not allowed here")
    allowed_attrs, required = BLOCK_ATTRS[kind]
    _check_attrs(node, path, allowed_attrs, required)
    if "text" in node or node.get("marks"):
        raise RichTextInvalid(path, f"'{kind}' cannot have text or marks")
    children = _children(node, path)
    if kind in ("paragraph", "heading"):
        for index, child in enumerate(children):
            _validate_inline(child, f"{path}.content[{index}]", depth + 1)
    elif kind in ("blockquote", "verse"):
        if not children:
            raise RichTextInvalid(f"{path}.content", f"'{kind}' needs at least one paragraph")
        for index, child in enumerate(children):
            _validate_block(child, f"{path}.content[{index}]", depth + 1, allowed={"paragraph"})
    elif kind == "sceneBreak":
        _no_content(node, path)
    elif kind in ("bulletList", "orderedList"):
        if not children:
            raise RichTextInvalid(f"{path}.content", f"'{kind}' needs at least one list item")
        for index, child in enumerate(children):
            _validate_block(child, f"{path}.content[{index}]", depth + 1, allowed={"listItem"})
    elif kind == "listItem":
        if not children:
            raise RichTextInvalid(f"{path}.content", "a list item needs a paragraph")
        for index, child in enumerate(children):
            first = {"paragraph"} if index == 0 else BLOCK_NODES
            _validate_block(child, f"{path}.content[{index}]", depth + 1, allowed=first)


def validate_doc(doc: Any) -> None:
    """Raise `RichTextInvalid` (422 `richtext_invalid`, JSON path in `detail`) unless `doc`
    follows docs/domain/03-richtext.md §1."""
    if not isinstance(doc, dict) or doc.get("type") != "doc":
        raise RichTextInvalid("doc", "the top node must be {'type': 'doc'}")
    if set(doc) - {"type", "content"}:
        raise RichTextInvalid("doc", "the doc node has only 'type' and 'content'")
    for index, block in enumerate(_children(doc, "doc")):
        _validate_block(block, f"content[{index}]", 1)


# ── plain-text projection (§2) ──────────────────────────────────────────────────────────────

SCENE_BREAK_TEXT = "* * *"


def _inline_text(node: dict[str, Any]) -> str:
    kind = node.get("type")
    if kind == "text":
        return str(node.get("text", ""))
    if kind == "hardBreak":
        return "\n"
    if kind == "entityMention":
        return str((node.get("attrs") or {}).get("label", ""))
    return ""  # footnote: excluded


def _blocks_text(nodes: list[Any]) -> list[str]:
    out: list[str] = []
    for node in nodes:
        kind = node.get("type")
        if kind in ("paragraph", "heading"):
            out.append("".join(_inline_text(child) for child in node.get("content") or []))
        elif kind == "sceneBreak":
            out.append(SCENE_BREAK_TEXT)
        else:  # containers: blockquote, verse, lists, list items
            out.extend(_blocks_text(node.get("content") or []))
    return out


def to_plain_text(doc: dict[str, Any]) -> str:
    """Blocks joined by a blank line, `hardBreak` → newline, `sceneBreak` → `* * *` on its own
    paragraph, mentions → label, footnotes excluded, marks ignored, NFC-normalised."""
    text = "\n\n".join(_blocks_text(doc.get("content") or []))
    return unicodedata.normalize("NFC", text)
