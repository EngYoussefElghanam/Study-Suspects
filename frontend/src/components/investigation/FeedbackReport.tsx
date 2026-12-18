"use client";

import { useEffect, useRef, useState, type CSSProperties } from "react";
import type { DisputeFeedbackRequest, SubmitRoundResponse } from "@/types/contracts";

const reasons = [
  "MY_EXPLANATION_WAS_ACCURATE",
  "MY_APPLICATION_ANSWER_WAS_CORRECT",
  "CITATION_OR_PAGE_MISMATCH",
  "AMBIGUOUS_SUSPECT_STATEMENT",
] as const;

export function FeedbackReport({
  result,
  onDispute,
  disputed,
  busy,
}: {
  disputed: boolean;
  result: SubmitRoundResponse;
  onDispute: (data: DisputeFeedbackRequest) => Promise<unknown>;
  busy: boolean;
}) {
  const [reason, setReason] = useState<DisputeFeedbackRequest["reason"]>(reasons[0]);

  const [sent, setSent] = useState(disputed);
  const report = useRef<HTMLElement>(null);
  useEffect(() => {
    report.current?.focus({ preventScroll: true });
    report.current?.scrollIntoView({ block: "start" });
  }, []);
  const [disputeError, setDisputeError] = useState("");

  const scoreKnown = result.total_score != null && result.suspect_points != null;
  const appPoints = result.application_points ?? (result.application_passed ? 2 : 0);
  const metrics = [
    {
      label: "Suspect selection",
      points: result.suspect_points,
      note: result.suspect_feedback ?? "Selection score is unavailable for this older report.",
    },
    {
      label: "Reasoning",
      points: result.explanation_score,
      note: result.explanation_feedback,
    },
    {
      label: "Application",
      points: appPoints,
      note: result.application_feedback,
    },
  ];

  return (
    <section
      ref={report}
      tabIndex={-1}
      aria-label="Case review"
      className="report ss-enter overflow-hidden rounded-panel border border-line bg-white shadow-soft"
      aria-live="polite"
    >
      <div className="ss-review-hero relative overflow-hidden p-5 sm:p-7">
        {result.total_score === 6 && (
          <div className="ss-celebration" aria-hidden="true">
            {Array.from({ length: 12 }, (_, i) => (
              <i key={i} style={{ "--i": i } as CSSProperties} />
            ))}
          </div>
        )}
        <div className="relative flex items-start gap-4">
          <div className="score-stamp">
            {scoreKnown ? `${result.total_score}/${result.max_score ?? 6}` : "★"}
          </div>
          <div className="min-w-0">
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-sky-200">Case review</p>
            <h2 className="mt-1 text-2xl font-bold text-white">
              {result.total_score === 6 ? "Case cracked!" : "Investigation feedback"}
            </h2>
            <p className="mt-1 text-sm leading-6 text-slate-200">
              {!scoreKnown
                ? "Review the feedback for each answer."
                : result.total_score === 6
                  ? "You spotted the flaw, explained it and applied the idea."
                  : "Revisit " +
                    metrics
                      .filter((m) => m.points != null && m.points < 2)
                      .map((m) => m.label.toLowerCase())
                      .join(", ") +
                    "."}
            </p>
          </div>
        </div>
      </div>

      <div className="space-y-6 p-5 sm:p-6">
        {scoreKnown && (
          <section className="rounded-2xl border border-slate-200 bg-slate-50 p-5" aria-label="Total grade">
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div>
                <p className="text-xs font-bold uppercase tracking-widest text-slate-600">Total grade</p>
                <p className="mt-1 text-4xl font-extrabold tabular-nums text-slate-900">
                  {result.total_score}
                  <span className="text-xl font-medium text-slate-500"> / {result.max_score ?? 6}</span>
                </p>
              </div>
              <p className="text-sm font-semibold text-slate-700">
                {result.total_score === 6
                  ? "All marks earned"
                  : `${(result.max_score ?? 6) - (result.total_score ?? 0)} marks lost`}
              </p>
            </div>
            <div
              className="mt-4 h-3 overflow-hidden rounded-full bg-slate-200"
              role="progressbar"
              aria-label="Total score"
              aria-valuemin={0}
              aria-valuemax={result.max_score ?? 6}
              aria-valuenow={result.total_score ?? 0}
            >
              <div
                className="ss-score-fill h-full rounded-full bg-gradient-to-r from-blue-600 to-teal-500"
                style={{ width: `${(100 * (result.total_score ?? 0)) / (result.max_score ?? 6)}%` }}
              />
            </div>
          </section>
        )}
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          {metrics.map((metric) => (
            <div key={metric.label} className="metric rounded-xl border border-slate-200 bg-white p-4">
              <p className="text-xs font-semibold text-slate-500">{metric.label}</p>
              <div className="mt-2 flex items-center gap-2">
                <span
                  className={`rounded-lg px-2.5 py-1 text-lg font-extrabold tabular-nums ${metric.points === 2 ? "bg-emerald-50 text-emerald-800" : "bg-amber-50 text-amber-900"}`}
                >
                  {metric.points == null ? "—" : `${metric.points}/2`}
                </span>
                <p className="text-xs font-semibold text-slate-600">
                  {metric.points == null
                    ? "Not recorded"
                    : metric.points === 2
                      ? "Full marks"
                      : `${2 - metric.points} lost`}
                </p>
              </div>
              <p className="mt-3 break-words text-sm leading-6 text-slate-700">{metric.note}</p>
            </div>
          ))}
        </div>

        <div className="space-y-5">
          <section>
            <p className="text-xs font-bold uppercase tracking-[0.13em] text-blue-700">Correct diagnosis</p>
            <div className="mt-2 rounded-xl border border-slate-200 bg-white p-4 shadow-2xs">
              <p className="text-sm font-bold text-slate-900">
                Misconception held by Suspect {result.correct_suspect}
              </p>
              <p className="mt-2 whitespace-pre-wrap break-words text-sm leading-7 text-slate-700">
                {result.answer_key}
              </p>
            </div>
          </section>

          <section className="rounded-xl border border-blue-200/80 bg-blue-50/40 p-4">
            <p className="text-xs font-bold uppercase tracking-wider text-blue-700">Source citations</p>
            <p className="mt-2 break-words text-sm font-semibold leading-6 text-slate-900">
              {result.source_citations.length > 0
                ? result.source_citations.join(", ")
                : "No source citations available."}
            </p>
          </section>
        </div>

        <div className="border-t border-slate-200 pt-5">
          <p className="text-xs font-bold uppercase tracking-[0.15em] text-amber-800">Feedback review</p>
          <h3 className="mt-1 text-lg font-bold text-slate-900">Dispute the feedback</h3>
          <p className="mt-1 text-sm leading-6 text-slate-600">
            If you believe something was evaluated incorrectly, choose the reason below.
          </p>

          <label htmlFor="dispute-reason" className="mt-4 block text-sm font-semibold text-slate-900">
            Reason for dispute
          </label>
          <select
            id="dispute-reason"
            className="input mt-2 border-slate-300 bg-white text-slate-900 focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-500/30"
            value={reason}
            disabled={busy || sent}
            onChange={(e) => setReason(e.target.value as DisputeFeedbackRequest["reason"])}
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
            {busy ? "Submitting..." : sent ? "Dispute submitted" : "Submit dispute"}
          </button>
        </div>
      </div>
    </section>
  );
}
