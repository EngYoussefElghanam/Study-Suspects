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
  const [activeTab, setActiveTab] = useState<string>("A");
  const suspects = [a, b] as const;

  return (
    <div className="w-full">
      <div className="flex gap-2 mb-4 md:hidden">
        <button
          onClick={() => setActiveTab("A")}
          className={`px-4 py-2 rounded-xl font-bold text-sm transition-all ${
            activeTab === "A"
              ? "bg-blue-600 text-white shadow-sm"
              : "bg-slate-200 text-slate-700 hover:bg-slate-300"
          }`}
        >
          Suspect A
        </button>
        <button
          onClick={() => setActiveTab("B")}
          className={`px-4 py-2 rounded-xl font-bold text-sm transition-all ${
            activeTab === "B"
              ? "bg-blue-600 text-white shadow-sm"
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
              className={`group overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm hover:shadow-md transition-all duration-200 ${isVisible}`}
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
                    <p className="mt-1 break-words text-xs leading-6 text-muted ">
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
                      <p className="text-xs font-bold uppercase tracking-[0.14em] text-copper">
                        Interview record
                      </p>
                      <p className="mt-1 text-sm font-semibold text-ink">
                        Questions & responses
                      </p>
                    </div>

                    {history.map((turn) => (
                      <section
                        key={turn.turn_number}
                        className="rounded-xl border border-line bg-white p-4"
                      >
                        <div className="mb-3 flex items-start gap-2">
                          <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-skywash text-xs font-bold text-royal">
                            {turn.turn_number}
                          </span>

                          <p className="min-w-0 text-sm font-bold leading-6 text-ink">
                            {turn.question}
                          </p>
                        </div>

                        <div className="border-l-2 border-[#D6E6E0] pl-3">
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

/*import type { DialogueTurn, SuspectCardData } from "@/types/contracts";
export function SuspectArena({ a, b, history }: { a: SuspectCardData; b: SuspectCardData; history: DialogueTurn[] }) {
  return <div className="grid md:grid-cols-2 gap-6 ">
    {([a,b] as const).map((suspect) => <article key={suspect.id} className="panel space-y-3">
      <div className="flex items-center justify-between pb-2 border-b border-slate-100">
        <span className="inline-flex items-center rounded-md bg-indigo-50 px-2.5 py-1 text-xs font-bold text-indigo-700 uppercase tracking-wide">
          Suspect {suspect.id}
        </span>
        <span className="text-xs text-slate-400 font-medium">Active Profile</span>
      </div>
      <h2 className="text-2xl font-bold">{suspect.name}</h2>
      <p className="text-slate-700">{suspect.initial_claim}</p>
      <div className="text-xs text-slate-500">Cites {suspect.cited_pages.map(p=>`Page ${p}`).join(", ")}</div>
      {history.map(turn => <section key={turn.turn_number} className="bg-skywash rounded-lg p-3 space-y-2 text-sm">
        <p className="font-bold">Question {turn.turn_number}: {turn.question}</p>
        <p>{suspect.id === "A" ? turn.suspect_a_reply : turn.suspect_b_reply}</p>
      </section>)}
    </article>)}
  </div>;
}*/
