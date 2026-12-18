"use client";
import { useRef, useState } from "react";
import { Layers, RotateCcw, Check, X, Trophy, Eye } from "lucide-react";
import type { ConceptItem } from "@/types/contracts";
import { StudyNotes } from "../StudyNotes";

export function Recall({ concepts }: { concepts: ConceptItem[] }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const body = useRef<HTMLDivElement>(null);
  const [deck, setDeck] = useState<ConceptItem[]>([]);
  const [index, setIndex] = useState(0);
  const [shown, setShown] = useState(false);
  const [missed, setMissed] = useState<ConceptItem[]>([]);
  const cards = concepts.filter((c) => c.is_approved && c.summary.trim());
  const card = deck[index];
  const focusTop = () =>
    requestAnimationFrame(() => {
      body.current?.focus();
      body.current?.scrollTo(0, 0);
    });
  const deal = (entries: ConceptItem[]) => {
    const next = entries.slice();
    for (let i = next.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [next[i], next[j]] = [next[j], next[i]];
    }
    setDeck(next);
    setIndex(0);
    setShown(false);
    setMissed([]);
    focusTop();
  };
  function rate(review: boolean) {
    if (review) setMissed((prev) => [...prev, card]);
    setIndex(index + 1);
    setShown(false);
    focusTop();
  }
  return (
    <>
      <button
        className="secondary recall-open"
        disabled={!cards.length}
        title="Practice approved concepts in the current filter"
        onClick={() => {
          deal(cards);
          dialog.current?.showModal();
        }}
      >
        <Layers size={17} />
        Quick recall ({cards.length})
      </button>
      <dialog
        ref={dialog}
        className="case-modal recall"
        aria-labelledby="recall-label"
        onClose={() => {
          setDeck([]);
          setMissed([]);
        }}
      >
        <div className="bar-row">
          <h2 id="recall-label">Quick recall</h2>
          <button className="icon-btn" aria-label="Close recall" onClick={() => dialog.current?.close()}>
            <X />
          </button>
        </div>
        <div className="track">
          <i style={{ width: `${(100 * index) / (deck.length || 1)}%` }} />
        </div>
        <div
          ref={body}
          className="recall-body"
          tabIndex={-1}
          role="group"
          aria-label={card ? `Card ${index + 1} of ${deck.length}. ${card.title}` : "Practice results"}
        >
          {card ? (
            <div key={card.concept_id} className="flip-in">
              <div className="kicker">
                Card {index + 1} / {deck.length} · Self-check
              </div>
              <h3>{card.title}</h3>
              {shown ? (
                <div className="recall-answer ss-enter">
                  <div className="kicker">
                    Saved notes {card.page_numbers.length > 0 && "· Pages " + card.page_numbers.join(", ")}
                  </div>
                  <StudyNotes text={card.summary} />
                </div>
              ) : (
                <p>Explain the idea from memory and give one example. Then check your notes.</p>
              )}
            </div>
          ) : (
            <div className="ss-enter">
              <Trophy className="mx-auto mb-4" size={46} />
              <h3>{missed.length ? "Round complete" : "Deck mastered!"}</h3>
              <p>
                You recalled {deck.length - missed.length} of {deck.length} cards. This practice doesn’t
                affect your grade.
              </p>
            </div>
          )}
        </div>
        <div className="flex flex-wrap gap-2 justify-center">
          {!card ? (
            <>
              <button className="secondary" onClick={() => dialog.current?.close()}>
                Finish
              </button>
              <button className="action" onClick={() => deal(missed.length ? missed : cards)}>
                <RotateCcw size={16} />
                {missed.length ? `Retry missed (${missed.length})` : "Shuffle again"}
              </button>
            </>
          ) : !shown ? (
            <button
              className="action"
              onClick={() => {
                setShown(true);
                focusTop();
              }}
            >
              <Eye size={18} />
              Reveal notes
            </button>
          ) : (
            <>
              <button className="secondary" onClick={() => rate(true)}>
                <RotateCcw size={16} />
                Review again
              </button>
              <button className="action" onClick={() => rate(false)}>
                <Check size={17} />
                Got it
              </button>
            </>
          )}
        </div>
      </dialog>
    </>
  );
}
