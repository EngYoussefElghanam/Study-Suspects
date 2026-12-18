"use client";

import katex from "katex";
import type { ClipboardEvent } from "react";

/** Copy original TeX once, keeping KaTeX's accessible MathML available. */
export function copyNotes(event: ClipboardEvent<HTMLElement>) {
  if (event.defaultPrevented) return;
  const selection = window.getSelection();
  if (!selection || selection.isCollapsed || selection.rangeCount !== 1) return;
  const range = selection.getRangeAt(0).cloneRange();
  const root = event.currentTarget;
  if (!root.contains(range.startContainer) || !root.contains(range.endContainer)) return;

  function closestMath(node: Node) {
    return (node instanceof Element ? node : node.parentElement)?.closest<HTMLElement>("[data-math-source]");
  }

  const startMath = closestMath(range.startContainer);
  const endMath = closestMath(range.endContainer);
  if (startMath) range.setStartBefore(startMath);
  if (endMath) range.setEndAfter(endMath);
  const fragment = range.cloneContents();
  const equations = fragment.querySelectorAll<HTMLElement>("[data-math-source]");
  if (!equations.length) return;
  for (const equation of equations) {
    equation.replaceWith(document.createTextNode(equation.dataset.mathSource || ""));
  }
  event.clipboardData.setData("text/plain", fragment.textContent || "");
  event.preventDefault();
}

/** Render only delimited math, never arbitrary HTML from extracted text. */
export function MathNotes({ text }: { text: string }) {
  const displayText = text
    .replace(/^\[(?:PaddleOCR page transcription|OCR\.space page transcription|Local backup OCR transcription|OCR transcription|AI page transcription)[^\]\n]*\]$/gmi,
      "[Read from the page image — check against the original PDF]")
    .replace(/^\[AI visual description[^\]\n]*\]$/gmi, "[Image description — check against the original PDF]");
  const parts = displayText.split(/(\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\$[^$\n]+?\$)/g);
  return <span onCopy={copyNotes}>{parts.map((part, i) => {
    if (!part) return null;
    if (i % 2 === 0) return <span key={i}>{part}</span>;
    const display = part.startsWith("$$") || part.startsWith("\\[");
    const delimiterLength = part.startsWith("\\") || display ? 2 : 1;
    const expression = part.slice(delimiterLength, -delimiterLength);
    if (expression.length > 4000) return <span key={i}>{part}</span>;
    try {
      const markup = katex.renderToString(expression, {
        displayMode: display, throwOnError: false, trust: false,
        maxExpand: 100, maxSize: 20, output: "htmlAndMathml",
      });
      return <span key={i} data-math-source={part}
        className={display ? "ss-math-display" : undefined}
        dangerouslySetInnerHTML={{ __html: markup }} />;
    } catch {
      return <span key={i}>{part}</span>;
    }
  })}</span>;
}
