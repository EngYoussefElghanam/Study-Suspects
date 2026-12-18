"use client";

import type { DialogueTurn, SuspectCardData } from "@/types/contracts";
import { useState } from "react";
import { BookOpen } from "lucide-react";
import { Witness } from "../CaseArt";
import { MathNotes } from "../MathNotes";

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
  const suspects = [a, b];
  return (
    <div>
      <div role="tablist" aria-label="Suspect profiles" className="mb-3 flex gap-2 md:hidden">
        {suspects.map(({ id }) => (
          <button
            type="button"
            key={id}
            role="tab"
            id={`tab-${id}`}
            aria-controls={`seat-${id}`}
            aria-selected={activeTab === id}
            tabIndex={activeTab === id ? 0 : -1}
            onClick={() => setActiveTab(id)}
            onKeyDown={(e) => {
              if (["ArrowRight", "ArrowLeft", "Home", "End"].includes(e.key)) {
                e.preventDefault();
                const next = e.key === "Home" ? "A" : e.key === "End" ? "B" : id === "A" ? "B" : "A";
                setActiveTab(next);
                document.getElementById(`tab-${next}`)?.focus();
              }
            }}
            className="seat-tab"
            data-seat={id}
          >
            Suspect {id}
          </button>
        ))}
      </div>
      <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
        {suspects.map((s) => (
          <article
            id={`seat-${s.id}`}
            key={s.id}
            data-seat={s.id}
            aria-label={`Suspect ${s.id}, ${s.name}`}
            className={`witness-card ss-enter ${activeTab === s.id ? "block" : "hidden md:block"}`}
          >
            <div className="profile">
              <Witness seat={s.id} />
              <div className="min-w-0">
                <span className="kicker">Suspect {s.id}</span>
                <h3>{s.name}</h3>
              </div>
              <span className="quote-mark" aria-hidden="true">
                “
              </span>
            </div>
            <div className="statement">
              <p>
                <MathNotes text={s.initial_claim} />
              </p>
              <div className="flex gap-2 items-center">
                <BookOpen size={15} />
                {s.cited_pages.length ? s.cited_pages.map((p) => "Page " + p).join(" · ") : "No cited pages"}
              </div>
            </div>
            {history.length > 0 && (
              <div className="transcript" aria-live="polite">
                {history.map((t) => (
                  <section key={t.turn_number} className="ss-enter turn">
                    <div className="kicker">Question {t.turn_number}</div>
                    <h4>{t.question}</h4>
                    <p>
                      <MathNotes text={s.id === "A" ? t.suspect_a_reply : t.suspect_b_reply} />
                    </p>
                  </section>
                ))}
              </div>
            )}
          </article>
        ))}
      </div>
    </div>
  );
}
