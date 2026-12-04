"""Rich text schema and plain-text projection (docs/domain/03-richtext.md §1-§2)."""

import unicodedata
from typing import Any

import pytest

from core.errors import DomainError
from core.richtext import empty_doc, to_plain_text, validate_doc

UID = "6f1c7f5e-1b2a-4c3d-9e8f-0a1b2c3d4e5f"


def doc(*blocks):
    return {"type": "doc", "content": list(blocks)}


def para(*inline, **attrs):
    node: dict[str, Any] = {"type": "paragraph", "content": list(inline)}
    if attrs:
        node["attrs"] = attrs
    return node


def text(value, *marks):
    node = {"type": "text", "text": value}
    if marks:
        node["marks"] = list(marks)
    return node


def invalid(document) -> str:
    with pytest.raises(DomainError) as caught:
        validate_doc(document)
    assert caught.value.code == "richtext_invalid"
    assert caught.value.status_code == 422
    return str(caught.value.detail)


# ── accepted ──────────────────────────────────────────────────────────────────────────────

ACCEPTED_BLOCKS = {
    "empty doc": empty_doc(),
    "paragraph": para(text("Maya ran.")),
    "empty paragraph": {"type": "paragraph"},
    "paragraph textAlign": para(text("x"), textAlign="center"),
    "paragraph textAlign null": para(text("x"), textAlign=None),
    "heading 2": {"type": "heading", "attrs": {"level": 2}, "content": [text("Letter")]},
    "heading 3": {"type": "heading", "attrs": {"level": 3}, "content": [text("Note")]},
    "blockquote": {"type": "blockquote", "content": [para(text("Dear Maya"))]},
    "sceneBreak": {"type": "sceneBreak"},
    "bulletList": {
        "type": "bulletList",
        "content": [{"type": "listItem", "content": [para(text("one"))]}],
    },
    "orderedList nested": {
        "type": "orderedList",
        "attrs": {"start": 3},
        "content": [
            {
                "type": "listItem",
                "content": [
                    para(text("one")),
                    {
                        "type": "bulletList",
                        "content": [{"type": "listItem", "content": [para(text("a"))]}],
                    },
                ],
            }
        ],
    },
    "verse": {"type": "verse", "content": [para(text("line"), {"type": "hardBreak"}, text("two"))]},
    "entityMention": para({"type": "entityMention", "attrs": {"entityId": UID, "label": "Maya"}}),
    "footnote": para(text("x"), {"type": "footnote", "attrs": {"noteId": UID, "text": "fn"}}),
}

ACCEPTED_MARKS = {
    "bold": {"type": "bold"},
    "italic": {"type": "italic"},
    "underline": {"type": "underline"},
    "strike": {"type": "strike"},
    "smallCaps": {"type": "smallCaps"},
    "dialogue speaker": {"type": "dialogue", "attrs": {"speakerId": UID}},
    "dialogue no speaker": {"type": "dialogue", "attrs": {"speakerId": None}},
    "lang": {"type": "lang", "attrs": {"lang": "hi"}},
    "lang region": {"type": "lang", "attrs": {"lang": "en-IN"}},
    "link https": {"type": "link", "attrs": {"href": "https://example.com/x"}},
    "link studio": {"type": "link", "attrs": {"href": f"studio://entity/{UID}"}},
}


@pytest.mark.parametrize("block", ACCEPTED_BLOCKS.values(), ids=ACCEPTED_BLOCKS.keys())
def test_every_documented_node_is_accepted(block):
    validate_doc(block if block.get("type") == "doc" else doc(block))


@pytest.mark.parametrize("mark", ACCEPTED_MARKS.values(), ids=ACCEPTED_MARKS.keys())
def test_every_documented_mark_is_accepted(mark):
    validate_doc(doc(para(text("x", mark))))


# ── refused, with the JSON path in detail ─────────────────────────────────────────────────


def test_unknown_node_is_refused_with_path():
    detail = invalid(doc(para(text("a")), para(text("b"), {"type": "image"})))
    assert "content[1].content[1]" in detail and "image" in detail


def test_unknown_mark_is_refused_with_path():
    detail = invalid(doc(para(text("a", {"type": "highlight"}))))
    assert "content[0].content[0].marks[0]" in detail


def test_author_comment_is_reserved():
    detail = invalid(doc(para(text("a", {"type": "authorComment", "attrs": {"commentId": UID}}))))
    assert "authorComment" in detail


def test_heading_level_1_is_refused():
    detail = invalid(doc({"type": "heading", "attrs": {"level": 1}, "content": [text("T")]}))
    assert "content[0].attrs.level" in detail


@pytest.mark.parametrize(
    "href",
    [
        "javascript:alert(1)",
        "JAVASCRIPT:alert(1)",
        "data:text/html,x",
        "ftp://x",
        "studio://entity/nope",
    ],
)
def test_unsafe_link_href_is_refused(href):
    detail = invalid(doc(para(text("a", {"type": "link", "attrs": {"href": href}}))))
    assert "marks[0].attrs.href" in detail


@pytest.mark.parametrize(
    ("document", "where"),
    [
        ({"type": "paragraph"}, "doc"),
        ([], "doc"),
        (doc({"type": "text", "text": "loose"}), "content[0]"),
        (doc(para(text(""))), "content[0].content[0].text"),
        (
            doc(para({"type": "entityMention", "attrs": {"entityId": "x", "label": "M"}})),
            "entityId",
        ),
        (doc(para({"type": "footnote", "attrs": {"noteId": UID, "text": "x" * 2001}})), "text"),
        (doc({"type": "blockquote", "content": []}), "content[0].content"),
        (
            doc({"type": "blockquote", "content": [{"type": "heading", "attrs": {"level": 2}}]}),
            "content[0].content[0]",
        ),
        (doc({"type": "bulletList", "content": [para(text("x"))]}), "content[0].content[0]"),
        (doc(para(text("x")), {"type": "listItem", "content": [para(text("x"))]}), "content[1]"),
        (doc(para(text("x", {"type": "bold"}, {"type": "bold"}))), "marks[1]"),
        (doc(para(text("x", {"type": "lang", "attrs": {"lang": "not a code"}}))), "lang"),
        (doc(para(text("x"), textAlign="middle")), "textAlign"),
        (doc(para(text("x"), color="red")), "color"),
        (doc({"type": "paragraph", "content": [], "extra": 1}), "content[0]"),
        (doc({"type": "sceneBreak", "content": [para(text("x"))]}), "content[0].content"),
    ],
)
def test_bad_shapes_are_refused(document, where):
    assert where in invalid(document)


def test_deep_nesting_is_refused():
    node = para(text("x"))
    for _ in range(100):
        node = (
            {"type": "blockquote", "content": [node]}
            if node["type"] == "paragraph"
            else {
                "type": "bulletList",
                "content": [{"type": "listItem", "content": [para(text("x")), node]}],
            }
        )
    invalid(doc(node))


# ── plain text (§2) ───────────────────────────────────────────────────────────────────────


def test_blocks_are_joined_with_a_blank_line():
    assert to_plain_text(doc(para(text("One.")), para(text("Two.")))) == "One.\n\nTwo."


def test_hard_break_is_a_newline():
    assert to_plain_text(doc(para(text("a"), {"type": "hardBreak"}, text("b")))) == "a\nb"


def test_scene_break_is_three_stars_between_blank_lines():
    result = to_plain_text(doc(para(text("A")), {"type": "sceneBreak"}, para(text("B"))))
    assert result == "A\n\n* * *\n\nB"


def test_mention_becomes_its_label_and_marks_are_ignored():
    mention = {"type": "entityMention", "attrs": {"entityId": UID, "label": "Maya"}}
    result = to_plain_text(doc(para(text("Hi ", {"type": "bold"}), mention, text("!"))))
    assert result == "Hi Maya!"


def test_footnotes_are_excluded():
    note = {"type": "footnote", "attrs": {"noteId": UID, "text": "a note"}}
    assert to_plain_text(doc(para(text("Prose"), note, text(".")))) == "Prose."


def test_nested_blocks_are_flattened():
    quote = {"type": "blockquote", "content": [para(text("q1")), para(text("q2"))]}
    listing = {
        "type": "bulletList",
        "content": [{"type": "listItem", "content": [para(text("i1"))]}],
    }
    assert to_plain_text(doc(quote, listing)) == "q1\n\nq2\n\ni1"


def test_devanagari_is_nfc_normalised():
    decomposed = "ऩ"  # न + nukta → ऩ (U+0929) in NFC
    result = to_plain_text(doc(para(text(f"माया {decomposed}ी ने कहा"))))
    assert result == "माया ऩी ने कहा"
    assert unicodedata.is_normalized("NFC", result)


def test_empty_doc_is_empty_text():
    assert to_plain_text(empty_doc()) == ""
