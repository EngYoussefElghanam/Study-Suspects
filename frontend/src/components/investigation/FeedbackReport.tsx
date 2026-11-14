"use client";

import { useState } from "react";
import type {
  DisputeFeedbackRequest,
  SubmitRoundResponse,
} from "@/types/contracts";

const reasons = [
  "MY_EXPLANATION_WAS_ACCURATE",
  "MY_APPLICATION_ANSWER_WAS_CORRECT",
  "CITATION_OR_PAGE_MISMATCH",
  "AMBIGUOUS_SUSPECT_STATEMENT",
] as const;

export function FeedbackReport({
  result,
  onDispute,
  busy,
}: {
  result: SubmitRoundResponse;
  onDispute: (data: DisputeFeedbackRequest) => Promise<unknown>;
  busy: boolean;
}) {
  const [reason, setReason] = useState<DisputeFeedbackRequest["reason"]>(
    reasons[0],
  );

  const [sent, setSent] = useState(false);
  const [disputeError, setDisputeError] = useState("");

  const metrics = [
    {
      label: "Concept mastery",
      passed: result.concept_completed,
    },
    {
      label: "Application",
      passed: result.application_passed,
    },
  ];

  return (
    <section
      className="overflow-hidden rounded-panel border border-line bg-white shadow-soft"
      aria-live="polite"
    >
      <div className="border-b border-line bg-[#FCFBF8] p-5 sm:p-6">
        <div className="flex items-start gap-4">
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-skywash text-2xl text-royal">
            ✓
          </div>

          <div className="min-w-0">
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-amber-600">
              Case review
            </p>

            <h2 className="mt-1 text-2xl font-bold text-ink">
              Investigation feedback
            </h2>

            <p className="mt-1 text-sm leading-6 text-muted">
              Review your reasoning and application results.
            </p>
          </div>
        </div>
      </div>

      <div className="space-y-6 p-5 sm:p-6">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {metrics.map((metric) => (
            <div
              key={metric.label}
              className="rounded-xl border border-line p-4"
            >
              <p className="text-xs font-semibold text-muted">{metric.label}</p>

              <div className="mt-2 flex items-center gap-2">
                <span
                  className={`flex h-6 w-6 items-center justify-center rounded-full text-xs font-bold ${
                    metric.passed
                      ? "bg-[#E7F2E8] text-[#376B4A]"
                      : "bg-[#F7EDE5] text-[#96603D]"
                  }`}
                >
                  {metric.passed ? "✓" : "–"}
                </span>

                <p className="text-sm font-bold text-ink">
                  {metric.passed ? "Completed" : "Not yet"}
                </p>
              </div>
            </div>
          ))}
        </div>

        <div className="space-y-5">
          <section>
            <p className="text-xs font-bold uppercase tracking-[0.13em] text-copper">
              Correct diagnosis
            </p>

            <div className="mt-2 rounded-xl border border-line p-4">
              <p className="text-sm font-bold text-ink">
                Misconception held by Suspect {result.correct_suspect}
              </p>

              <p className="mt-2 whitespace-pre-wrap break-words text-sm leading-7 text-[#485B60]">
                {result.answer_key}
              </p>
            </div>
          </section>

          <section>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-ink">
                Reasoning assessment
              </h3>

              <span className="rounded-lg bg-skywash px-3 py-1.5 text-xs font-bold text-royal">
                Score: {result.explanation_score}/2
              </span>
            </div>

            <p className="mt-2 whitespace-pre-wrap break-words text-sm leading-7 text-[#485B60]">
              {result.explanation_feedback}
            </p>
          </section>

          <section>
            <h3 className="text-sm font-bold text-ink">Application feedback</h3>

            <p className="mt-2 whitespace-pre-wrap break-words text-sm leading-7 text-[#485B60]">
              {result.application_feedback}
            </p>
          </section>

          <section className="rounded-xl border border-line bg-[#FCFBF8] p-4">
            <p className="text-xs font-bold uppercase tracking-wider text-muted">
              Source citations
            </p>

            <p className="mt-2 break-words text-sm leading-6 text-ink">
              {result.source_citations.length > 0
                ? result.source_citations.join(", ")
                : "No source citations available."}
            </p>
          </section>
        </div>

        <div className="border-t border-line pt-5">
          <p className="text-xs font-bold uppercase tracking-[0.15em] text-copper">
            Feedback review
          </p>

          <h3 className="mt-1 text-lg font-bold text-ink">
            Dispute the feedback
          </h3>

          <p className="mt-1 text-sm leading-6 text-muted">
            If you believe something was evaluated incorrectly, choose the
            reason below.
          </p>

          <label
            htmlFor="dispute-reason"
            className="mt-4 block text-sm font-semibold text-ink"
          >
            Reason for dispute
            <select
              id="dispute-reason"
              className="input mt-2"
              value={reason}
              disabled={busy || sent}
              onChange={(e) =>
                setReason(e.target.value as DisputeFeedbackRequest["reason"])
              }
            >
              {reasons.map((item) => (
                <option key={item} value={item}>
                  {item.replaceAll("_", " ")}
                </option>
              ))}
            </select>
          </label>

          {disputeError && (
            <p role="alert" className="mt-3 text-sm text-red-700">
              {disputeError}
            </p>
          )}

          {sent && (
            <p className="mt-3 rounded-xl border border-[#D8E8DE] bg-[#EDF5EF] p-3 text-sm font-medium text-[#376B4A]">
              Your dispute was submitted successfully.
            </p>
          )}

          <button
            className="secondary mt-4 w-full sm:w-auto"
            type="button"
            disabled={busy || sent}
            onClick={() => {
              setDisputeError("");

              void onDispute({ reason })
                .then(() => setSent(true))
                .catch((error: unknown) => {
                  setDisputeError(
                    error instanceof Error
                      ? error.message
                      : "Could not submit the dispute. Please try again.",
                  );
                });
            }}
          >
            {busy
              ? "Submitting..."
              : sent
                ? "Dispute submitted"
                : "Submit dispute"}
          </button>
        </div>
      </div>
    </section>
  );
}
