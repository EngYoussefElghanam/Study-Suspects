"use client";

import type { DialogueTurn, SuspectCardData } from "@/types/contracts";
import { useState } from "react";

export function SuspectArena({
  a,
  b,
  history,
}: {
  a: SuspectCardData;
  b: SuspectCardData;
  history: DialogueTurn[];
}) {
  const [activeTab, setActiveTab] = useState<"A" | "B">("A");
  const suspects = [a, b] as const;

  const handleTabKeyDown = (event: React.KeyboardEvent<HTMLButtonElement>) => {
    if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
      event.preventDefault();
      setActiveTab((prev) => (prev === "A" ? "B" : "A"));
    }
  };

  return (
    <div className="w-full">
      <div
        role="tablist"
        aria-label="Suspect profiles"
        className="mb-4 flex gap-2 md:hidden"
      >
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "A"}
          onClick={() => setActiveTab("A")}
          onKeyDown={handleTabKeyDown}
          className={`flex-1 rounded-xl px-4 py-2.5 text-sm font-bold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 ${
            activeTab === "A"
              ? "bg-blue-600 text-white shadow-sm"
              : "bg-slate-200 text-slate-700 hover:bg-slate-300"
          }`}
        >
          Suspect A
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "B"}
          onClick={() => setActiveTab("B")}
          onKeyDown={handleTabKeyDown}
          className={`flex-1 rounded-xl px-4 py-2.5 text-sm font-bold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-500 ${
            activeTab === "B"
              ? "bg-amber-600 text-white shadow-sm"
              : "bg-slate-200 text-slate-700 hover:bg-slate-300"
          }`}
        >
          Suspect B
        </button>
      </div>

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
        {suspects.map((suspect) => {
          const isA = suspect.id === "A";
          const isVisible =
            activeTab === suspect.id ? "block" : "hidden md:block";

          return (
            <article
              key={suspect.id}
              className={`ss-enter ss-lift group overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm transition-all duration-200 hover:shadow-md ${isVisible}`}
            >
              <div
                className={`h-1.5 ${isA ? "bg-blue-600" : "bg-amber-600"}`}
              />

              <div className="space-y-5 p-5 sm:p-6">
                <div className="flex items-center justify-between gap-3">
                  <span
                    className={`inline-flex items-center gap-2 rounded-lg px-3 py-1.5 text-[11px] font-bold uppercase tracking-[0.12em] ${
                      isA
                        ? "bg-blue-100 text-blue-800"
                        : "bg-amber-100 text-amber-800"
                    }`}
                  >
                    <span
                      className={`h-2 w-2 rounded-full ${
                        isA ? "bg-blue-600" : "bg-amber-600"
                      }`}
                    />
                    Suspect {suspect.id}
                  </span>

                  <span className="text-xs font-medium text-muted">
                    Active Profile
                  </span>
                </div>

                <div>
                  <div className={`mb-3 flex h-14 w-14 items-center justify-center rounded-2xl text-2xl font-black ${isA ? "bg-blue-100 text-blue-800" : "bg-amber-100 text-amber-800"}`} aria-hidden="true">{suspect.name.charAt(0).toUpperCase() || suspect.id}</div>
                  <h3 className="break-words text-2xl font-bold tracking-tight text-ink">
                    {suspect.name}
                  </h3>

                  <p className="mt-3 text-sm leading-7 text-[#485B60]">
                    {suspect.initial_claim}
                  </p>
                </div>

                <div className="flex items-start gap-3 rounded-xl border border-line bg-[#FAF8F3] p-3.5">
                  <span className="mt-0.5 text-blue-600" aria-hidden="true">
                    📄
                  </span>

                  <div className="min-w-0">
                    <p className="text-xs font-bold uppercase tracking-wider text-ink">
                      Source references
                    </p>
                    <p className="mt-1 break-words text-xs leading-6 text-muted">
                      {suspect.cited_pages.length > 0
                        ? suspect.cited_pages
                            .map((page) => `Page ${page}`)
                            .join(" · ")
                        : "No cited pages"}
                    </p>
                  </div>
                </div>

                {history.length > 0 && (
                  <div className="space-y-3 border-t border-line pt-4">
                    <div>
                      <p
                        className={`text-xs font-bold uppercase tracking-[0.14em] ${
                          isA ? "text-blue-700" : "text-amber-800"
                        }`}
                      >
                        Interview record
                      </p>
                      <p className="mt-1 text-sm font-semibold text-ink">
                        Questions & responses
                      </p>
                    </div>

                    {history.map((turn) => (
                      <section
                        key={turn.turn_number}
                        className="ss-enter rounded-xl border border-line bg-white p-4"
                      >
                        <div className="mb-3 flex items-start gap-2">
                          <span
                            className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-md text-xs font-bold ${
                              isA
                                ? "bg-blue-50 text-blue-700"
                                : "bg-amber-50 text-amber-800"
                            }`}
                          >
                            {turn.turn_number}
                          </span>

                          <p className="min-w-0 text-sm font-bold leading-6 text-ink">
                            {turn.question}
                          </p>
                        </div>

                        <div
                          className={`border-l-2 pl-3 ${
                            isA ? "border-blue-200" : "border-amber-200"
                          }`}
                        >
                          <p className="whitespace-pre-wrap break-words text-sm leading-7 text-[#485B60]">
                            {isA ? turn.suspect_a_reply : turn.suspect_b_reply}
                          </p>
                        </div>
                      </section>
                    ))}
                  </div>
                )}
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}
