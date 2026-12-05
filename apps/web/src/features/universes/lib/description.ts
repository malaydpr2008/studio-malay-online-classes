/**
 * Settings → General "Description" text box ↔ rich-text document (research R13): a blank line starts
 * a new paragraph, a single newline is a `hardBreak`. Shape conversion only; the server validates
 * the document and computes `description_text` (docs/domain/03-richtext.md §1–§2).
 */
export type RichNode = {
  type: string;
  text?: string;
  content?: RichNode[];
  attrs?: Record<string, unknown>;
  marks?: unknown[];
};
export type RichDoc = { type: "doc"; content: RichNode[] };

/** Text box → doc of `paragraph` nodes (NFC, Windows line ends normalised). */
export function textToDoc(text: string): RichDoc {
  const normalised = text.normalize("NFC").replace(/\r\n?/g, "\n");
  const paragraphs = normalised
    .split(/\n[ \t]*\n+/)
    .map((p) => p.replace(/^\n+|\n+$/g, ""))
    .filter((p) => p.trim().length > 0);
  return {
    type: "doc",
    content: paragraphs.map((p) => {
      const lines = p.split("\n");
      const content: RichNode[] = [];
      lines.forEach((line, i) => {
        if (i > 0) content.push({ type: "hardBreak" });
        if (line) content.push({ type: "text", text: line });
      });
      return content.length ? { type: "paragraph", content } : { type: "paragraph" };
    }),
  };
}

function inlineText(nodes: RichNode[] | undefined): string {
  return (nodes ?? [])
    .map((node) => {
      if (node.type === "text") return node.text ?? "";
      if (node.type === "hardBreak") return "\n";
      if (node.type === "entityMention") return String(node.attrs?.label ?? "");
      if (node.content) return inlineText(node.content);
      return "";
    })
    .join("");
}

/** Doc → text box: one block per paragraph, blank line between blocks. Other blocks keep their text. */
export function docToText(doc: unknown): string {
  const content = (doc as { content?: RichNode[] } | null)?.content;
  if (!Array.isArray(content)) return "";
  return content
    .map((block) => {
      if (block.type === "sceneBreak") return "* * *";
      const children = block.content ?? [];
      // container blocks (blockquote, verse, lists): their paragraphs one per line
      if (children.some((c) => c.type === "paragraph" || c.type === "listItem"))
        return children.map((c) => inlineText(c.content)).join("\n");
      return inlineText(children);
    })
    .filter((t) => t.length > 0)
    .join("\n\n");
}
