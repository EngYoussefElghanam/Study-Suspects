"use client";

import { useEffect, useRef, useState } from "react";
import { BookOpen, FileText } from "lucide-react";
import { MathNotes } from "@/components/MathNotes";
import type { SourcePassage } from "@/types/contracts";

export function SourceDrawer({ passages }: { passages: SourcePassage[] }) {
  const [isOpen, setIsOpen] = useState(false);
  const detailsRef = useRef<HTMLDetailsElement | null>(null);
  const summaryRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (!isOpen) return;

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !document.querySelector("dialog[open]")) {
        event.preventDefault();
        setIsOpen(false);
        summaryRef.current?.focus();
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen]);

  return (
    <details
      ref={detailsRef}
      open={isOpen}
      onToggle={(e) => setIsOpen(e.currentTarget.open)}
      className="group overflow-hidden rounded-panel border border-line bg-white shadow-soft"
    >
      <summary
        ref={summaryRef}
        aria-expanded={isOpen}
        className="flex cursor-pointer list-none items-center justify-between gap-4 p-5 transition hover:bg-blue-50/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-blue-500 sm:px-6 [&::-webkit-details-marker]:hidden"
      >
        <div className="flex min-w-0 items-center gap-3">
          <span
            aria-hidden="true"
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-blue-200 bg-blue-50 text-lg text-blue-600 shadow-sm"
          >
            <BookOpen size={19} />
          </span>

          <div className="min-w-0">
            <h2 className="font-bold text-ink">Source evidence</h2>
            <p className="mt-0.5 text-xs leading-5 text-muted">View source passages and page numbers</p>
          </div>
        </div>

        <span
          aria-hidden="true"
          className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-line text-muted transition group-open:rotate-180"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="h-4 w-4">
            <path d="m6 9 6 6 6-6" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </span>
      </summary>

      <div className="space-y-3 border-t border-line bg-[#FCFBF8] p-4 leading-relaxed text-slate-700 sm:p-5">
        {passages.length === 0 ? (
          <p className="rounded-xl border border-line bg-white p-4 text-sm text-muted">
            No source passages are available.
          </p>
        ) : (
          passages.map((passage) => (
            <section
              key={passage.passage_id}
              id={`passage-${passage.passage_id}`}
              className="rounded-xl border border-line bg-white p-4 sm:p-5"
            >
              <div className="mb-3 flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-1.5 rounded-md border border-blue-200 bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700">
                  <FileText size={14} /> Page {passage.page}
                </span>
              </div>

              {passage.math_uncertain && (
                <p className="mb-3 rounded-lg border border-amber-300 px-3 py-2 text-sm text-ink">
                  Mathematical transcription may be incomplete. Check this page in the original PDF before relying on its equations.
                </p>
              )}
              <p className="whitespace-pre-wrap break-words text-sm leading-7 text-[#485B60]">
                <MathNotes text={passage.text} />
              </p>
            </section>
          ))
        )}
      </div>
    </details>
  );
}
