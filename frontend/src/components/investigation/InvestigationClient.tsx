"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { roundApi } from "@/lib/api";
import { SourceDrawer } from "./SourceDrawer";
import { SuspectArena } from "./SuspectArena";
import { DiagnosisModal } from "./DiagnosisModal";
import { FeedbackReport } from "./FeedbackReport";

export function InvestigationClient({ roundId }: { roundId: string }) {
  const queryClient = useQueryClient();

  const [question, setQuestion] = useState("");
  const [ready, setReady] = useState(false);
  const [error, setError] = useState("");

  const diagnoseBtnRef = useRef<HTMLButtonElement | null>(null);

  const query = useQuery({
    queryKey: ["round", roundId],
    queryFn: () => roundApi.get(roundId),
  });

  const refresh = () =>
    queryClient.invalidateQueries({
      queryKey: ["round", roundId],
    });

  const ask = useMutation({
    mutationFn: () => roundApi.ask(roundId, { question }, ""),
    onSuccess: () => {
      setQuestion("");
      setError("");
      void refresh();
    },
    onError: (e: Error) => setError(e.message),
  });

  const submit = useMutation({
    mutationFn: (data: Parameters<typeof roundApi.submit>[1]) =>
      roundApi.submit(roundId, data),
    onSuccess: () => {
      setReady(false);
      setError("");
      void refresh();
    },
    onError: (e: Error) => setError(e.message),
  });

  const dispute = useMutation({
    mutationFn: (data: Parameters<typeof roundApi.dispute>[1]) =>
      roundApi.dispute(roundId, data),
    onError: (e: Error) => setError(e.message),
  });

  const closeDiagnosis = () => {
    setReady(false);
    requestAnimationFrame(() => {
      diagnoseBtnRef.current?.focus();
    });
  };

  useEffect(() => {
    if (!ready) return;

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setReady(false);
        requestAnimationFrame(() => {
          diagnoseBtnRef.current?.focus();
        });
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [ready]);

  if (query.isPending) {
    return (
      <main className="mx-auto max-w-5xl px-4 py-16">
        <div
          role="status"
          aria-live="polite"
          className="panel flex items-center gap-3"
        >
          <span className="h-3 w-3 animate-pulse rounded-full bg-royal" />
          <p className="font-medium text-muted">Loading investigation...</p>
        </div>
      </main>
    );
  }

  if (query.isError || !query.data) {
    return (
      <main className="mx-auto max-w-5xl px-4 py-16">
        <section className="panel space-y-4">
          <h1 className="text-xl font-bold text-ink">
            Investigation unavailable
          </h1>

          <p className="text-sm text-muted" role="alert" aria-live="assertive">
            {query.error?.message ?? "Round not found"}
          </p>

          <button
            type="button"
            className="secondary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
            onClick={() => void query.refetch()}
          >
            Try again
          </button>
        </section>
      </main>
    );
  }

  const data = query.data;
  const ended = data.state === "submitted";

  const title = data.concept_title.replace(/\s*[—–-]\s*Synthetic Demo$/i, "");

  return (
    <main className="mx-auto min-h-screen max-w-6xl space-y-8 px-4 py-8 sm:px-8 sm:py-12">
      <header className="ss-enter space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <Link
            href="/"
            className="inline-flex items-center gap-2 rounded-lg text-sm font-semibold text-royal transition hover:text-copper focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
          >
            <span aria-hidden="true">←</span>
            Workspace
          </Link>

          <span
            className={`inline-flex items-center gap-2 rounded-full border px-3.5 py-2 text-xs font-bold ${
              ended
                ? "border-line bg-white text-muted"
                : "border-[#D8E8DE] bg-[#EDF5EF] text-[#376B4A]"
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                ended ? "bg-muted" : "bg-[#57966A]"
              }`}
            />
            {ended ? "Investigation completed" : "Investigation active"}
          </span>
        </div>

        <div className="flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
          <div className="min-w-0">
            <h1 className="max-w-3xl break-words text-3xl font-bold leading-tight tracking-tight text-ink sm:text-4xl">
              {title}
            </h1>

            <p className="mt-3 max-w-2xl text-sm leading-7 text-muted">
              Examine both explanations, ask questions, and use the source
              evidence to reach your conclusion.
            </p>
          </div>

          <div className="flex shrink-0 flex-wrap items-center gap-3">
            <div className="rounded-xl border border-line bg-white px-4 py-2.5 shadow-sm">
              <p className="text-[10px] font-bold tracking-[0.13em] text-muted">
                Remaining Questions
              </p>

              <p className="mt-0.5 text-lg font-bold leading-tight text-ink">
                {data.questions_remaining}
                <span className="ml-1 text-sm font-medium text-muted">/ 3</span>
              </p>
              <div className="mt-2 flex gap-1.5" aria-hidden="true">{[0,1,2].map(i => <span key={i} className={`h-1.5 w-8 rounded-full transition-colors ${i < data.questions_remaining ? "bg-blue-500" : "bg-slate-200"}`}/>)}</div>
            </div>

            {!ended && (
              <div className="flex items-center gap-3">
                <button
                  ref={diagnoseBtnRef}
                  type="button"
                  onClick={() => setReady(true)}
                  className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition-all hover:bg-blue-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-offset-2"
                >
                  <span>Diagnose now</span>
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      <ol className="ss-case-trail" aria-label="Investigation stages">
        {["Read the clues", "Interview suspects", "Submit diagnosis", "Review feedback"].map((label, i) => {
          const stage = ended ? 3 : ready ? 2 : 1;
          return <li key={label} className={i === stage ? "ss-trail-current" : i < stage && (i !== 0 || ended) ? "ss-trail-past" : ""} aria-current={i === stage ? "step" : undefined}><span aria-hidden="true">{i + 1}</span><span>{label}</span></li>;
        })}
      </ol>
      <section className="space-y-4">
        <div className="flex items-center justify-between gap-3">
          <div>
            <h2 className="mt-1 text-xl font-bold text-ink">
              Two stories. One misconception.
            </h2>
          </div>
        </div>

        <SuspectArena
          a={data.suspect_a}
          b={data.suspect_b}
          history={data.dialogue_history}
        />
      </section>

      <SourceDrawer passages={data.source_passages} />

      {!ready && !ended && (
        <form
          className="panel space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            if (
              !question.trim() ||
              data.questions_remaining === 0 ||
              ask.isPending
            ) {
              return;
            }
            ask.mutate();
          }}
        >
          <div className="flex items-center justify-between gap-2">
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-blue-600">
              Your investigation
            </p>
            <span className="rounded-full border border-blue-200 bg-blue-50 px-2.5 py-0.5 text-xs font-semibold text-blue-700">
              {data.questions_remaining} questions left
            </span>
          </div>
          <label
            className="mt-2 block text-lg font-bold text-ink"
            htmlFor="student-question"
          >
            Ask both suspects
          </label>
          <p
            id="student-question-help"
            className="mt-1 text-sm leading-6 text-muted"
          >
            One question per turn. Use it to test their reasoning.
          </p>

          <div className="flex flex-col gap-3 sm:flex-row">
            <input
              id="student-question"
              type="text"
              maxLength={500}
              aria-describedby="student-question-help"
              value={question}
              disabled={data.questions_remaining === 0 || ask.isPending}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="What would happen if...?"
              className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm text-slate-800 placeholder-slate-400 shadow-sm transition-all focus-visible:border-blue-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500/30 disabled:bg-slate-100 disabled:text-slate-400"
            />

            <button
              className="action focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-offset-2 sm:min-w-28"
              disabled={
                !question.trim() ||
                data.questions_remaining === 0 ||
                ask.isPending
              }
              type="submit"
            >
              {ask.isPending && <span className="ss-spinner" aria-hidden="true"/>}{ask.isPending ? "Thinking..." : "Ask"}
            </button>
          </div>

          {ask.isPending && <p role="status" className="ss-thinking"><span className="ss-thinking-dots" aria-hidden="true"><i/><i/><i/></span> Both suspects are considering your question…</p>}
          {data.questions_remaining === 0 && (
            <p
              role="status"
              className="rounded-xl bg-skywash px-4 py-3 text-sm font-medium text-royal"
            >
              All three questions have been used. You can now continue to the
              diagnosis.
            </p>
          )}
        </form>
      )}

      {error && (
        <div
          role="alert"
          aria-live="assertive"
          className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
        >
          <p className="font-bold">Something went wrong</p>
          <p className="mt-1">{error}</p>
        </div>
      )}

      {!ended && (ready || data.questions_remaining === 0) && (
        <section className="space-y-3" aria-label="Final diagnosis">
          {ready && data.questions_remaining > 0 && (
            <div className="flex justify-end">
              <button
                type="button"
                onClick={closeDiagnosis}
                className="secondary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
              >
                Back to questions
              </button>
            </div>
          )}

          <DiagnosisModal
            applicationQuestion={data.application_question}
            onSubmit={(d) => submit.mutate(d)}
            busy={submit.isPending}
          />
        </section>
      )}

      {ended && data.submission_result && (
        <FeedbackReport
          result={data.submission_result}
          busy={dispute.isPending}
          onDispute={(d) => dispute.mutateAsync(d)}
        />
      )}

      <footer className="border-t border-line pt-5 text-center">
        <p className="text-xs text-muted">
          Investigation Workspace
          <span className="mx-2 text-copper">·</span>
          Evidence first, conclusions second.
        </p>
      </footer>
    </main>
  );
}
