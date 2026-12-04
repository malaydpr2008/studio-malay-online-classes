import { describe, expect, it } from "vitest";
import { docToText, textToDoc } from "@/features/universes/lib/description";

// research R13: blank line = new paragraph, single newline = hardBreak (docs/domain/03-richtext.md §1)
describe("textToDoc", () => {
  it("makes one paragraph per block and hardBreaks for single newlines", () => {
    expect(textToDoc("The monsoon saga.\n\nLine one\nLine two")).toEqual({
      type: "doc",
      content: [
        { type: "paragraph", content: [{ type: "text", text: "The monsoon saga." }] },
        {
          type: "paragraph",
          content: [
            { type: "text", text: "Line one" },
            { type: "hardBreak" },
            { type: "text", text: "Line two" },
          ],
        },
      ],
    });
  });

  it("treats several blank lines (or spaces on them) as one break and drops empty text", () => {
    expect(textToDoc("a\n \n\n\nb").content).toHaveLength(2);
    expect(textToDoc("   \n\n  ")).toEqual({ type: "doc", content: [] });
    expect(textToDoc("")).toEqual({ type: "doc", content: [] });
  });

  it("normalises Windows line ends and to NFC (Devanagari)", () => {
    const decomposed = "क़िला"; // क + nukta (NFD) → क़ (NFC)
    const doc = textToDoc(`देवगढ़\r\n\r\n${decomposed}`);
    expect(doc.content).toHaveLength(2);
    expect(doc.content[1]?.content?.[0]?.text).toBe(decomposed.normalize("NFC"));
  });
});

describe("docToText", () => {
  it("round-trips the text box", () => {
    const text = "First paragraph.\n\nSecond\nwith a break.\n\nआर्यावर्त की कथा।";
    expect(docToText(textToDoc(text))).toBe(text);
  });

  it("handles empty and odd input", () => {
    expect(docToText(null)).toBe("");
    expect(docToText({ type: "doc", content: [] })).toBe("");
    expect(docToText({ type: "doc" })).toBe("");
  });

  it("keeps the text of other blocks and mentions", () => {
    expect(
      docToText({
        type: "doc",
        content: [
          {
            type: "heading",
            attrs: { level: 2 },
            content: [{ type: "text", text: "Part one", marks: [{ type: "bold" }] }],
          },
          {
            type: "paragraph",
            content: [
              { type: "entityMention", attrs: { entityId: "x", label: "Asha" } },
              { type: "text", text: " waits." },
            ],
          },
          {
            type: "blockquote",
            content: [
              { type: "paragraph", content: [{ type: "text", text: "q1" }] },
              { type: "paragraph", content: [{ type: "text", text: "q2" }] },
            ],
          },
        ],
      }),
    ).toBe("Part one\n\nAsha waits.\n\nq1\nq2");
  });
});
