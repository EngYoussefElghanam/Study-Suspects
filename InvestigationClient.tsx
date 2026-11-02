"use client";

import Link from "next/link";
import { useState } from "react";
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

  const query = useQuery({
    queryKey: ["round", roundId],
    queryFn: () => roundApi.get(roundId),
  });

  const refresh = () =>
    queryClient.invalidateQueries({
      queryKey: ["round", roundId],
    });

  const ask = useMutation({
    mutationFn: () => roundApi.ask(roundId, { question }),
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

  if (query.isPending) {
    return (
      <main className="mx-auto max-w-5xl px-4 py-16">
        <div className="panel flex items-center gap-3">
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

          <p className="text-sm text-muted" role="alert">
            {query.error?.message ?? "Round not found"}
          </p>

          <button className="secondary" onClick={() => void query.refetch()}>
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
    <main className=" min-h-screen mx-auto max-w-6xl space-y-8 px-4 py-8 sm:px-8 sm:py-12">
      <header className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <Link
            href="/"
            className="inline-flex items-center gap-2 text-sm font-semibold text-royal transition hover:text-copper"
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
            {/* <p className="mb-2 text-xs font-bold uppercase tracking-[0.18em] text-copper">
              Case investigation
            </p> */}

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
              <p className="text-[10px] font-bold  tracking-[0.13em] text-muted">
                Remaining Questions
              </p>

              <p className="mt-0.5 text-lg font-bold leading-tight text-ink">
                {data.questions_remaining}
                <span className="ml-1 text-sm font-medium text-muted">/ 3</span>
              </p>
            </div>

            {!ended && (
              <div className="flex items-center gap-3">
                <button
                  type="button"
                  onClick={() => setReady(true)}
                  className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition-all hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                >
                  <span>Diagnose now</span>
                  {/* <span aria-hidden="true">→</span> */}
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* <aside className="flex items-start gap-3 rounded-2xl border border-[#E8DCCB] bg-[#F5EEE4] px-4 py-4 sm:px-5">
        <span
          className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-white text-copper"
          aria-hidden="true"
        >
          i
        </span>

        <div>
          <p className="text-sm font-bold text-ink">
            Demonstration environment
          </p>
          <p className="mt-1 text-sm leading-6 text-[#6F6255]">
            This is a local scaffold demo. Dialogue and feedback
            are predefined, and the source text is synthetic.
          </p>
        </div>
      </aside> */}

      <section className="space-y-4">
        <div className="flex items-center justify-between gap-3">
          <div>
            {/* <p className="text-xs font-bold uppercase tracking-[0.16em] text-copper">
              Evidence review
            </p> */}
            <h2 className="mt-1 text-xl font-bold text-ink">
              Compare the suspects
            </h2>
          </div>

          {/* <span className="hidden rounded-lg bg-skywash px-3 py-1.5 text-xs font-semibold text-royal sm:inline-flex">
            02 profiles
          </span> */}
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
          <div className="flex items-center justify-between">
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-blue-600">
              Your investigation
            </p>
            <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-semibold text-blue-700 border border-blue-200">
              {data.questions_remaining} questions left
            </span>
          </div>
          <label
            className="mt-2 block text-lg font-bold text-ink"
            htmlFor="student-question"
          >
            Ask both suspects
          </label>
          <p className="mt-1 text-sm leading-6 text-muted">
            One question per turn. Use it to test their reasoning.
          </p>

          <div className="flex flex-col gap-3 sm:flex-row">
            <input
              id="student-question"
              type="text"
              maxLength={500}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="What would happen if...?"
              className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm text-slate-800 placeholder-slate-400 shadow-sm transition-all focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
            />

            <button
              className="action sm:min-w-28"
              disabled={
                !question.trim() ||
                data.questions_remaining === 0 ||
                ask.isPending
              }
              type="submit"
            >
              {ask.isPending ? "Thinking..." : "Ask"}
            </button>
          </div>

          {data.questions_remaining === 0 && (
            <p className="rounded-xl bg-skywash px-4 py-3 text-sm font-medium text-royal">
              All three questions have been used. You can now continue to the
              diagnosis.
            </p>
          )}
        </form>
      )}

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
        >
          <p className="font-bold">Something went wrong</p>
          <p className="mt-1">{error}</p>
        </div>
      )}

      {!ended && (ready || data.questions_remaining === 0) && (
        <section className="space-y-3">
          {/* <div>
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-copper">
              Final assessment
            </p>
            <h2 className="mt-1 text-xl font-bold text-ink">
              Present your diagnosis
            </h2>
            <p className="mt-1 text-sm text-muted">
              Choose the incorrect explanation and support your conclusion with
              evidence.
            </p>
          </div> */}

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

/*"use client";
import Link from "next/link";
import { useState } from "react";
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
  const query = useQuery({ queryKey:["round",roundId], queryFn:()=>roundApi.get(roundId) });
  const refresh = () => queryClient.invalidateQueries({queryKey:["round",roundId]});
  const ask = useMutation({ mutationFn:()=>roundApi.ask(roundId,{question}), onSuccess:()=>{setQuestion("");setError("");void refresh();},onError:(e:Error)=>setError(e.message) });
  const submit = useMutation({ mutationFn:(data:Parameters<typeof roundApi.submit>[1])=>roundApi.submit(roundId,data),onSuccess:()=>{setError("");void refresh();},onError:(e:Error)=>setError(e.message) });
  const dispute = useMutation({ mutationFn:(data:Parameters<typeof roundApi.dispute>[1])=>roundApi.dispute(roundId,data), onError:(e:Error)=>setError(e.message) });
  if(query.isPending) return <main className="max-w-5xl mx-auto p-6" role="status">Loading investigation...</main>;
  if(query.isError || !query.data) return <main className="max-w-5xl mx-auto p-6"><p role="alert">{query.error?.message || "Round not found"}</p><button className="secondary mt-4" onClick={()=>void query.refetch()}>Retry</button></main>;
  const data = query.data;
  const ended = data.state==="submitted";
  return <main className="max-w-5xl mx-auto px-4 py-8 space-y-6">
    <header className="flex flex-wrap gap-4 justify-between items-center">
      <div><Link href="/" className="text-sm text-royal underline">← Workspace</Link><h1 className="text-3xl font-bold mt-2">{data.concept_title}</h1><p className="text-slate-600">Questions remaining: <strong>{data.questions_remaining}/3</strong></p></div>
      {!ended && <button className="secondary" onClick={()=>setReady(true)}>Ready to Diagnose</button>}
    </header>
    <p className="rounded-lg bg-amber-50 text-amber-900 border border-amber-200 p-3 text-sm">Local scaffold demonstration only. The dialogue and feedback are canned, not AI-generated. Source text is synthetic.</p>
    <SuspectArena a={data.suspect_a} b={data.suspect_b} history={data.dialogue_history}/>
    <SourceDrawer passages={data.source_passages}/>
    {!ready && !ended && <form className="panel space-y-3" onSubmit={e=>{e.preventDefault();ask.mutate();}}>
      <label className="font-semibold block" htmlFor="student-question">Question both suspects (one question per turn)</label>
      <div className="flex gap-2 flex-wrap"><input id="student-question" className="input flex-1 min-w-48" maxLength={500} value={question} disabled={data.questions_remaining===0 || ask.isPending} onChange={e=>setQuestion(e.target.value)} placeholder="What would happen if...?" />
        <button className="action" disabled={!question.trim() || data.questions_remaining===0 || ask.isPending} type="submit">{ask.isPending?"Thinking...":"Ask"}</button></div>
      {data.questions_remaining===0 && <p>All three questions used. Continue to diagnosis.</p>}
    </form>}
    {error && <p role="alert" className="border border-red-300 bg-red-50 text-red-700 rounded-lg p-3">{error}</p>}
    {!ended && (ready || data.questions_remaining===0) && <DiagnosisModal applicationQuestion={data.application_question} onSubmit={d=>submit.mutate(d)} busy={submit.isPending}/>}
    {ended && data.submission_result && <FeedbackReport result={data.submission_result} busy={dispute.isPending} onDispute={d=>dispute.mutateAsync(d)}/>}
  </main>;
}
*/
