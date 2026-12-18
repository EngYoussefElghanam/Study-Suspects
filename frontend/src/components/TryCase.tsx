"use client";
import { useState } from "react";
import { ArrowRight, Check, X } from "lucide-react";

const samples = [
  {
    title: "Data structures",
    claims: ["A stack removes the oldest item first.", "A stack removes the newest item first."],
    wrong: 0,
    why: "A stack is last in, first out. A queue takes the oldest item first.",
  },
  {
    title: "Machine learning",
    claims: [
      "A test set estimates performance on unseen data.",
      "Tune the model on the test set every epoch.",
    ],
    wrong: 1,
    why: "Tune on validation data. Reusing test scores to tune can bias your final estimate.",
  },
  {
    title: "Deep learning",
    claims: [
      "Dropout randomly switches off units during training.",
      "Dropout permanently deletes weak neurons.",
    ],
    wrong: 1,
    why: "Dropout masks activations temporarily. The neurons remain in the network.",
  },
];
export function TryCase() {
  const [i, setIndex] = useState(0);
  const [pick, choose] = useState<number>();
  const item = samples[i];
  return (
    <section className="mini-case" aria-label="Try a sample case">
      <div className="bar-row">
        <span className="kicker">Practice · 0{i + 1}</span>
        <span>{item.title}</span>
      </div>
      <h2>Which classmate is wrong?</h2>
      {item.claims.map((claim, j) => (
        <button
          key={claim}
          type="button"
          aria-pressed={pick === j}
          disabled={pick !== undefined}
          className={pick === undefined ? "" : j === item.wrong ? "mistake" : "accurate"}
          onClick={() => choose(j)}
        >
          <b>{j ? "B" : "A"}</b>
          <span>{claim}</span>
          {pick !== undefined && (j === item.wrong ? <X size={18} /> : <Check size={18} />)}
        </button>
      ))}
      <div aria-live="polite">
        {pick === undefined ? (
          <p className="hand">Try a case before you sign in!</p>
        ) : (
          <div className="ss-enter">
            <p>
              <strong>{pick === item.wrong ? "You caught it!" : `It was ${item.wrong ? "B" : "A"}.`}</strong>{" "}
              {item.why}
            </p>
            <button
              className="inline-flex gap-2 items-center"
              onClick={() => {
                setIndex((i + 1) % samples.length);
                choose(undefined);
              }}
            >
              Next case <ArrowRight size={16} />
            </button>
          </div>
        )}
      </div>
    </section>
  );
}
