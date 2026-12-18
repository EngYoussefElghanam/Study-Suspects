"use client";

import type { ReactNode } from "react";
import { MathNotes, copyNotes } from "./MathNotes";

// Math and code take priority: markdown characters inside a formula or code
// span must not be interpreted as formatting. All ordinary text is escaped by React.
const INLINE = /(\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\$[^$\n]+?\$|`[^`\n]+`|\*\*[^\n]+?\*\*|__[^\n]+?__|\*[^*\n]+?\*|(?<!\w)_[^_\n]+?_(?!\w))/g;

function inline(text: string): ReactNode[] {
  return text.split(INLINE).map((part, i) => {
    if (i % 2 === 0) return <MathNotes key={i} text={part} />;
    if (part.startsWith("`")) return <code key={i}>{part.slice(1, -1)}</code>;
    if (part.startsWith("**") || part.startsWith("__")) {
      return <strong key={i}>{inline(part.slice(2, -2))}</strong>;
    }
    if (part.startsWith("*") || part.startsWith("_")) {
      return <em key={i}>{inline(part.slice(1, -1))}</em>;
    }
    return <MathNotes key={i} text={part} />;
  });
}

const listItem = /^(\s*)([-+*•]|\d+[.)])\s+(.+)$/;
const heading = /^\s*#{1,6}\s+(.+)$/;
const rule = /^\s*(?:-{3,}|\*{3,}|_{3,})\s*$/;
const fence = /^\s*```/;
const mathStart = /^\s*(?:\$\$|\\\[)/;
const tableDivider = /^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$/;
const cells = (line: string) => line.trim().replace(/^\||\|$/g, "").split("|").map(s => s.trim());

/** Readable study prose, with headings, lists, tables, code and KaTeX. Never
 * interpret HTML, links, images or scripts supplied by a PDF or the AI. */
export function StudyNotes({ text }: { text: string }) {
  const lines = text.replace(/\r\n?/g, "\n").split("\n");
  const nodes: ReactNode[] = [];
  let i = 0;
  function readList(indent: number, ordered: boolean): ReactNode {
    const items: ReactNode[] = [];
    const start = i;
    while (i < lines.length) {
      const m = lines[i].match(listItem);
      if (!m || m[1].length !== indent || /^\d/.test(m[2]) !== ordered) break;
      const key = i++;
      const content: ReactNode[] = [...inline(m[3])];
      while (i < lines.length) {
        const next = lines[i].match(listItem);
        if (next && next[1].length > indent) {
          content.push(readList(next[1].length, /^\d/.test(next[2])));
        } else if (!next && lines[i].trim() && lines[i].match(/^\s*/)![0].length > indent
                   && !mathStart.test(lines[i]) && !fence.test(lines[i])) {
          content.push(<span key={i}>{" "}{inline(lines[i++].trim())}</span>);
        } else break;
      }
      items.push(<li key={key}>{content}</li>);
      // A blank line between consecutive list entries does not split the list.
      if (!lines[i]?.trim() && lines[i+1]?.match(listItem)?.[1].length === indent) i++;
    }
    return ordered ? <ol key={start} start={parseInt(lines[start].trim(), 10)}>{items}</ol> : <ul key={start}>{items}</ul>;
  }

  while (i < lines.length) {
    const line = lines[i];
    const key = i++;
    if (!line.trim()) continue;
    if (fence.test(line)) {
      const code: string[] = [];
      while (i < lines.length && !fence.test(lines[i])) code.push(lines[i++]);
      if (i < lines.length) i++;
      nodes.push(<pre key={key}><code>{code.join("\n")}</code></pre>);
    } else if (mathStart.test(line)) {
      const equation = [line];
      const close = line.trim().startsWith("$$") ? "$$" : "\\]";
      const openingLength = 2;
      while (!equation.join("\n").trim().slice(openingLength).includes(close) && i < lines.length) {
        // Don't swallow a whole document if an OCR math delimiter is missing.
        if (heading.test(lines[i]) || fence.test(lines[i])) break;
        equation.push(lines[i++]);
      }
      nodes.push(<div key={key} className="ss-study-equation"><MathNotes text={equation.join("\n")} /></div>);
    } else if (rule.test(line)) {
      nodes.push(<hr key={key} />);
    } else if (heading.test(line)) {
      const title = line.match(heading)![1].replace(/\s+#+$/, "");
      nodes.push(<h3 key={key}>{inline(title)}</h3>);
    } else if (/^\s*\*\*[^*]+\*\*\s*$/.test(line)) {
      nodes.push(<h3 key={key}>{inline(line.trim().slice(2, -2))}</h3>);
    } else if (line.includes("|") && i < lines.length && tableDivider.test(lines[i])) {
      const headers = cells(line);
      i++;
      const rows: string[][] = [];
      while (i < lines.length && lines[i].includes("|") && lines[i].trim()) {
        const row = cells(lines[i]);
        if (row.length !== headers.length) break;
        rows.push(row);
        i++;
      }
      nodes.push(<div className="ss-study-table" key={key}><table>
        <thead><tr>{headers.map((cell, n) => <th scope="col" key={n}>{inline(cell)}</th>)}</tr></thead>
        <tbody>{rows.map((row, n) => <tr key={n}>{row.map((cell, c) => <td key={c}>{inline(cell)}</td>)}</tr>)}</tbody>
      </table></div>);
    } else if (listItem.test(line)) {
      i--;
      const m = line.match(listItem)!;
      nodes.push(readList(m[1].length, /^\d/.test(m[2])));
    } else {
      const paragraph = [line];
      while (i < lines.length && lines[i].trim() && !heading.test(lines[i]) && !rule.test(lines[i])
             && !fence.test(lines[i]) && !listItem.test(lines[i]) && !mathStart.test(lines[i])
             && !tableDivider.test(lines[i+1] || "")) {
        paragraph.push(lines[i++]);
      }
      nodes.push(<p key={key}>{inline(paragraph.join("\n"))}</p>);
    }
  }
  return <div className="ss-study-notes" onCopy={copyNotes}>{nodes}</div>;
}
