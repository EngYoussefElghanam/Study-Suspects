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
      <div className="border-b border-slate-200 bg-slate-50/80 p-5 sm:p-6">
        <div className="flex items-start gap-4">
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-blue-100 text-xl font-bold text-blue-700">
            ✓
          </div>
          <div className="min-w-0">
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-blue-700">
              Case review
            </p>
            <h2 className="mt-1 text-2xl font-bold text-slate-900">
              Investigation feedback
            </h2>
            <p className="mt-1 text-sm leading-6 text-slate-600">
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
              className="rounded-xl border border-slate-200 bg-white p-4"
            >
              <p className="text-xs font-semibold text-slate-500">
                {metric.label}
              </p>
              <div className="mt-2 flex items-center gap-2">
                <span
                  className={`flex h-6 w-6 items-center justify-center rounded-full text-xs font-bold ${
                    metric.passed
                      ? "bg-blue-100 text-blue-700"
                      : "bg-amber-100 text-amber-800"
                  }`}
                >
                  {metric.passed ? "✓" : "!"}
                </span>
                <p className="text-sm font-bold text-slate-900">
                  {metric.passed ? "Completed" : "Not yet"}
                </p>
              </div>
            </div>
          ))}
        </div>

        <div className="space-y-5">
          <section>
            <p className="text-xs font-bold uppercase tracking-[0.13em] text-blue-700">
              Correct diagnosis
            </p>
            <div className="mt-2 rounded-xl border border-slate-200 bg-white p-4 shadow-2xs">
              <p className="text-sm font-bold text-slate-900">
                Misconception held by Suspect {result.correct_suspect}
              </p>
              <p className="mt-2 whitespace-pre-wrap break-words text-sm leading-7 text-slate-700">
                {result.answer_key}
              </p>
            </div>
          </section>

          <section className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-slate-900">
                Reasoning assessment
              </h3>
              <span className="rounded-lg border border-blue-200 bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700">
                Score: {result.explanation_score}/2
              </span>
            </div>
            <p className="mt-2 whitespace-pre-wrap break-words text-sm leading-7 text-slate-700">
              {result.explanation_feedback}
            </p>
          </section>

          <section className="rounded-xl border border-amber-200/80 bg-amber-50/35 p-4">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-slate-900">
                Application feedback
              </h3>
              <span className="rounded-md bg-amber-100/80 px-2.5 py-0.5 text-xs font-semibold text-amber-900">
                Application
              </span>
            </div>
            <p className="mt-2 whitespace-pre-wrap break-words text-sm leading-7 text-slate-700">
              {result.application_feedback}
            </p>
          </section>

          <section className="rounded-xl border border-blue-200/80 bg-blue-50/40 p-4">
            <p className="text-xs font-bold uppercase tracking-wider text-blue-700">
              Source citations
            </p>
            <p className="mt-2 break-words text-sm font-semibold leading-6 text-slate-900">
              {result.source_citations.length > 0
                ? result.source_citations.join(", ")
                : "No source citations available."}
            </p>
          </section>
        </div>

        <div className="border-t border-slate-200 pt-5">
          <p className="text-xs font-bold uppercase tracking-[0.15em] text-amber-800">
            Feedback review
          </p>
          <h3 className="mt-1 text-lg font-bold text-slate-900">
            Dispute the feedback
          </h3>
          <p className="mt-1 text-sm leading-6 text-slate-600">
            If you believe something was evaluated incorrectly, choose the
            reason below.
          </p>

          <label
            htmlFor="dispute-reason"
            className="mt-4 block text-sm font-semibold text-slate-900"
          >
            Reason for dispute
          </label>
          <select
            id="dispute-reason"
            className="input mt-2 border-slate-300 bg-white text-slate-900 focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-500/30"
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

          {disputeError && (
            <p
              role="alert"
              aria-live="assertive"
              className="mt-3 rounded-xl border border-red-200 bg-red-50 p-3 text-sm font-medium text-red-700"
            >
              {disputeError}
            </p>
          )}

          {sent && (
            <p
              role="status"
              aria-live="polite"
              className="mt-3 rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm font-medium text-amber-900"
            >
              Your dispute was submitted successfully.
            </p>
          )}

          <button
            className="secondary mt-4 w-full focus:outline-none focus:ring-2 focus:ring-blue-500 sm:w-auto"
            type="button"
            disabled={busy || sent}
            onClick={() => {
              setDisputeError("");
              void onDispute({ reason }).catch((error: unknown) => {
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
