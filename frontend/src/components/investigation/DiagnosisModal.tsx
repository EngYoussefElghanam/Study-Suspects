"use client";

import { useEffect, useRef, useState } from "react";
import type { SubmitRoundRequest } from "@/types/contracts";

export function DiagnosisModal({
  applicationQuestion,
  onSubmit,
  busy,
}: {
  applicationQuestion: string;
  onSubmit: (request: SubmitRoundRequest) => void;
  busy: boolean;
}) {
  const [accused, setAccused] = useState<"A" | "B" | null>(null);
  const [explanation, setExplanation] = useState("");
  const [applicationAnswer, setApplicationAnswer] = useState("");

  const firstRadioRef = useRef<HTMLInputElement | null>(null);
  const formRef = useRef<HTMLFormElement | null>(null);

  useEffect(() => {
    firstRadioRef.current?.focus();
  }, []);

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        const active = document.activeElement;
        if (
          active instanceof HTMLElement &&
          formRef.current?.contains(active)
        ) {
          active.blur();
        }
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  return (
    <form
      ref={formRef}
      className="ss-enter overflow-hidden rounded-panel border border-line bg-white shadow-soft"
      onSubmit={(e) => {
        e.preventDefault();
        if (!accused || busy || !explanation.trim() || !applicationAnswer.trim()) return;

        onSubmit({
          accused_suspect: accused,
          explanation,
          application_answer: applicationAnswer,
        });
      }}
    >
      <div className="border-b border-line bg-[#FCFBF8] px-5 py-5 sm:px-6">
        <h2 className="mt-1 text-xl font-bold text-ink">Ready to diagnose?</h2>

        <p className="mt-1 text-sm leading-6 text-muted">
          Earn 6 marks: 2 for the suspect, 2 for your explanation, and 2 for the application answer.
        </p>
      </div>

      <div className="space-y-6 p-5 sm:p-6">
        <fieldset className="space-y-3">
          <legend className="mb-3 text-sm font-bold text-ink">
            01. Which classmate is mistaken? · 2 marks
          </legend>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {(["A", "B"] as const).map((id, index) => {
              const selected = accused === id;

              return (
                <label
                  key={id}
                  className={`flex cursor-pointer items-center gap-3 rounded-xl border p-4 transition focus-within:ring-2 ${
                    selected
                      ? id === "A"
                        ? "border-blue-600 bg-blue-50 ring-1 ring-blue-500/20 focus-within:ring-blue-500"
                        : "border-amber-600 bg-amber-50 ring-1 ring-amber-500/20 focus-within:ring-amber-500"
                      : "border-line bg-white hover:bg-[#FCFBF8] focus-within:ring-blue-500"
                  }`}
                >
                  <input
                    ref={index === 0 ? firstRadioRef : undefined}
                    name="suspect"
                    type="radio"
                    value={id}
                    checked={selected}
                    onChange={() => setAccused(id)}
                    className={`h-4 w-4 focus:outline-none ${
                      id === "A" ? "accent-blue-600" : "accent-amber-600"
                    }`}
                  />

                  <span
                    className={`flex h-9 w-9 items-center justify-center rounded-lg text-sm font-bold ${
                      selected
                        ? id === "A"
                          ? "bg-blue-600 text-white"
                          : "bg-amber-600 text-white"
                        : "bg-[#F1EFE8] text-ink"
                    }`}
                  >
                    {id}
                  </span>

                  <span>
                    <span className="block text-sm font-bold text-ink">
                      Suspect {id}
                    </span>
                    <span className="mt-0.5 block text-xs text-muted">
                      {selected ? "Selected" : "Choose this suspect"}
                    </span>
                  </span>
                </label>
              );
            })}
          </div>
        </fieldset>

        <div className="space-y-2">
          <label
            htmlFor="diagnosis-explanation"
            className="block text-sm font-bold text-ink"
          >
            02. Explain the misconception · 2 marks
          </label>

          <p
            id="diagnosis-explanation-help"
            className="text-sm leading-6 text-muted"
          >
            Identify the flaw in the reasoning and support your explanation
            using the source material.
          </p>

          <textarea
            id="diagnosis-explanation"
            aria-describedby="diagnosis-explanation-help diagnosis-explanation-count"
            className="input mt-1 min-h-32 resize-y leading-7 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
            maxLength={2000}
            value={explanation}
            onChange={(e) => setExplanation(e.target.value)}
            required
            placeholder="Explain what is incorrect and why..."
          />

          <p
            id="diagnosis-explanation-count"
            className="text-right text-xs text-muted"
          >
            {explanation.length}/2000
          </p>
        </div>

        <div className="space-y-2">
          <label
            htmlFor="diagnosis-application"
            className="block text-sm font-bold text-ink"
          >
            03. Apply your understanding · 2 marks
          </label>

          <div className="rounded-xl border border-amber-200/80 border-l-4 border-l-amber-500 bg-amber-50/60 p-4 shadow-sm">
            <p className="mb-1 text-xs font-bold uppercase tracking-wider text-amber-800">
              Application question
            </p>
            <p className="whitespace-pre-wrap break-words text-sm font-medium leading-7 text-slate-900">
              {applicationQuestion}
            </p>
          </div>

          <textarea
            id="diagnosis-application"
            aria-describedby="diagnosis-application-count"
            className="input mt-1 min-h-32 resize-y leading-7 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
            maxLength={2000}
            value={applicationAnswer}
            onChange={(e) => setApplicationAnswer(e.target.value)}
            required
            placeholder="Apply the concept to this new example..."
          />

          <p
            id="diagnosis-application-count"
            className="text-right text-xs text-muted"
          >
            {applicationAnswer.length}/2000
          </p>
        </div>

        <div className="border-t border-line pt-5">
          <button
            className="action w-full focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-offset-2 sm:w-auto"
            aria-busy={busy}
            disabled={busy || !accused || !explanation.trim() || !applicationAnswer.trim()}
            type="submit"
          >
            {busy ? "Checking your diagnosis..." : "Submit diagnosis"}
            {!busy && <span aria-hidden="true"></span>}
          </button>

          <p className="mt-3 text-xs leading-5 text-muted">
            Review both answers before submitting your assessment.
          </p>
        </div>
      </div>
    </form>
  );
}
