import React from "react";

// Small, safe renderer for the light Markdown the assistant uses:
// **bold**, *italic*, `code`, bullet lists, numbered lists and paragraphs.
// It builds React elements only (no raw HTML), so model output cannot inject markup.

function inline(text: string): React.ReactNode[] {
  return text.split(/(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`)/g).map((part, i) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return <strong key={i}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
      return <em key={i}>{part.slice(1, -1)}</em>;
    }
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      return <code key={i}>{part.slice(1, -1)}</code>;
    }
    return <React.Fragment key={i}>{part}</React.Fragment>;
  });
}

const BULLET = /^\s*[-*•]\s+/;
const NUMBERED = /^\s*\d+[.)]\s+/;

const RichText = ({ text }: { text: string }) => {
  const blocks: React.ReactNode[] = [];
  const lines = text.replace(/\r/g, "").split("\n");
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) {
      i++;
      continue;
    }
    const pattern = BULLET.test(line) ? BULLET : NUMBERED.test(line) ? NUMBERED : null;
    if (pattern) {
      const items: string[] = [];
      while (i < lines.length && pattern.test(lines[i])) {
        items.push(lines[i].replace(pattern, ""));
        i++;
      }
      const children = items.map((item, n) => <li key={n}>{inline(item)}</li>);
      blocks.push(
        pattern === BULLET ? <ul key={blocks.length}>{children}</ul> : <ol key={blocks.length}>{children}</ol>
      );
    } else {
      blocks.push(<p key={blocks.length}>{inline(line.replace(/^#{1,6}\s+/, ""))}</p>);
      i++;
    }
  }
  return <div className="rich-text">{blocks}</div>;
};

export default RichText;
