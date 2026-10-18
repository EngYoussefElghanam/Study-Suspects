"use client";
import { useState } from "react";
import type { SubmitRoundRequest } from "@/types/contracts";
export function DiagnosisModal({ applicationQuestion, onSubmit, busy }: { applicationQuestion: string; onSubmit: (request: SubmitRoundRequest)=>void; busy:boolean }) {
  const [accused, setAccused] = useState<"A"|"B">("A");
  const [explanation, setExplanation] = useState("");
  const [applicationAnswer, setApplicationAnswer] = useState("");
  return <form className="panel space-y-4" onSubmit={e => {e.preventDefault(); onSubmit({ accused_suspect:accused, explanation, application_answer:applicationAnswer });}}>
    <h2 className="text-xl font-bold">Ready to diagnose?</h2>
    <fieldset className="space-y-2"><legend className="font-semibold">Which classmate is mistaken?</legend>
      <label className="flex items-center gap-2"><input name="suspect" type="radio" checked={accused==="A"} onChange={()=>setAccused("A")}/> Suspect A</label>
      <label className="flex items-center gap-2"><input name="suspect" type="radio" checked={accused==="B"} onChange={()=>setAccused("B")}/> Suspect B</label>
    </fieldset>
    <label className="block font-semibold">Explain the misconception using the source
      <textarea className="input mt-2 min-h-24" maxLength={2000} value={explanation} onChange={e=>setExplanation(e.target.value)} required placeholder="Explain the flaw in their reasoning..."/>
    </label>
    <label className="block font-semibold">Application question
      <span className="block text-sm font-normal text-slate-600 mt-1">{applicationQuestion}</span>
      <textarea className="input mt-2 min-h-24" maxLength={2000} value={applicationAnswer} onChange={e=>setApplicationAnswer(e.target.value)} required placeholder="Apply the concept to the new example..."/>
    </label>
    <button className="action" disabled={busy || !explanation.trim() || !applicationAnswer.trim()} type="submit">{busy ? "Checking..." : "Submit diagnosis"}</button>
  </form>;
}
