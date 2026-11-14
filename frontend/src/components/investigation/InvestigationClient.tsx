"use client";
import Link from "next/link";
import { useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { roundApi, dataMode } from "@/lib/api";
import { SourceDrawer } from "./SourceDrawer";
import { SuspectArena } from "./SuspectArena";
import { DiagnosisModal } from "./DiagnosisModal";
import { FeedbackReport } from "./FeedbackReport";

export function InvestigationClient({ roundId }: { roundId: string }) {
  const queryClient = useQueryClient();
  const [question, setQuestion] = useState("");
  const [ready, setReady] = useState(false);
  const [error, setError] = useState("");
  const [activePage, setActivePage] = useState<number | null>(null);
  const pendingAsk = useRef<{ question: string; key: string } | null>(null);
  const query = useQuery({ queryKey:["round",roundId], queryFn:()=>roundApi.get(roundId) });
  const refresh = () => queryClient.invalidateQueries({queryKey:["round",roundId]});
  const ask = useMutation({
    mutationFn: (args: { question: string; key: string }) => roundApi.ask(roundId, {question: args.question}, args.key),
    onSuccess: () => { pendingAsk.current = null; setQuestion(""); setError(""); void refresh(); },
    onError: (e:Error) => { setError(`${e.message} You can retry the same question safely.`); void refresh(); },
  });
  const sendQuestion = () => {
    const text = question.trim();
    if (!text || ask.isPending) return;
    if (!pendingAsk.current || pendingAsk.current.question !== text) {
      pendingAsk.current = { question: text, key: crypto.randomUUID() };
    }
    ask.mutate(pendingAsk.current);
  };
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
    {dataMode === "mock" && <p className="rounded-lg bg-amber-50 text-amber-900 border border-amber-200 p-3 text-sm">Local synthetic demo only. Dialogue and grading are canned, not AI-generated. In live mode use your own uploaded lecture.</p>}
    <SuspectArena a={data.suspect_a} b={data.suspect_b} history={data.dialogue_history} onCitation={setActivePage}/>
    <SourceDrawer passages={data.source_passages} activePage={activePage} onClose={() => setActivePage(null)}/>
    {!ready && !ended && <form className="panel space-y-3" onSubmit={e=>{e.preventDefault();sendQuestion();}}>
      <label className="font-semibold block" htmlFor="student-question">Question both suspects (one question per turn)</label>
      <div className="flex gap-2 flex-wrap"><input id="student-question" className="input flex-1 min-w-48" maxLength={500} value={question} disabled={data.questions_remaining===0 || ask.isPending} onChange={e=>setQuestion(e.target.value)} placeholder="What would happen if...?" />
        <button className="action" disabled={!question.trim() || data.questions_remaining===0 || ask.isPending} type="submit">{ask.isPending?"Thinking...":"Ask"}</button></div>
      {data.questions_remaining===0 && <p>All three questions used. Continue to diagnosis.</p>}
    </form>}
    {error && <p role="alert" className="border border-red-300 bg-red-50 text-red-700 rounded-lg p-3">{error}</p>}
    {!ended && (ready || data.questions_remaining===0) && <DiagnosisModal applicationQuestion={data.application_question} onSubmit={d=>submit.mutate(d)} busy={submit.isPending}/>}
    {ended && data.submission_result && <FeedbackReport result={data.submission_result} disputed={data.disputed_flag} busy={dispute.isPending} onDispute={d=>dispute.mutateAsync(d).then(async result=>{await refresh();return result;})}/>}
  </main>;
}
