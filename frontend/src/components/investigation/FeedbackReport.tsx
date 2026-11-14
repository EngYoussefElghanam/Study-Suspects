"use client";
import { useState } from "react";
import type { DisputeFeedbackRequest, SubmitRoundResponse } from "@/types/contracts";
const reasons = ["MY_EXPLANATION_WAS_ACCURATE", "MY_APPLICATION_ANSWER_WAS_CORRECT", "CITATION_OR_PAGE_MISMATCH", "AMBIGUOUS_SUSPECT_STATEMENT"] as const;
export function FeedbackReport({ result, onDispute, busy, disputed }: { result: SubmitRoundResponse; onDispute: (data: DisputeFeedbackRequest) => Promise<unknown>; busy: boolean; disputed: boolean }) {
  const [reason, setReason] = useState<DisputeFeedbackRequest["reason"]>(reasons[0]);
  const [sent, setSent] = useState(false);
  return <section className="panel space-y-4" aria-live="polite">
    <h2 className="text-2xl font-bold">Investigation feedback</h2>
    <div className="flex gap-2 flex-wrap"><span className="rounded-full bg-slate-100 px-3 py-1 text-sm">Concept completed: {result.concept_completed ? "Yes" : "Not yet"}</span>
      <span className="rounded-full bg-slate-100 px-3 py-1 text-sm">Successfully applied: {result.application_passed ? "Yes" : "Not yet"}</span></div>
    <p><strong>Misconception held by Suspect {result.correct_suspect}.</strong> {result.answer_key}</p>
    <p><strong>Reasoning (score {result.explanation_score}/2):</strong> {result.explanation_feedback}</p>
    <p><strong>Application:</strong> {result.application_feedback}</p>
    <p className="text-sm text-slate-500">Source pages: {result.source_citations.join(", ")}</p>
    <div className="border-t pt-4 space-y-3"><label className="block font-medium">Dispute the feedback
      <select className="input mt-2" value={reason} onChange={e=>setReason(e.target.value as DisputeFeedbackRequest["reason"])}>
        {reasons.map(r=><option key={r} value={r}>{r.replaceAll("_"," ")}</option>)}
      </select></label>
      <button className="secondary" disabled={busy || sent || disputed} onClick={()=>{void onDispute({reason}).then(()=>setSent(true)).catch(()=>{});}}>{sent || disputed ? "Dispute recorded" : "Submit dispute"}</button>
    </div>
  </section>;
}
