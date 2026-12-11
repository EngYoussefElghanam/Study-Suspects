"use client";
import { useEffect, useState } from "react";
import { CheckCircle2, Circle, Pause, Play, Search } from "lucide-react";
import type { LectureProcessing } from "@/types/contracts";

export function LectureProgress({progress, running, pausing, disabled, onResume, onPause, onLocal}: {
  progress: LectureProcessing; running: boolean; pausing: boolean; disabled: boolean;
  onResume: () => void; onPause: () => void; onLocal: () => void;
}) {
  const [now, setNow] = useState(0);
  useEffect(() => {
    setNow(Date.now());
    if (!progress.retry_at) return;
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, [progress.retry_at]);
  const remaining = progress.retry_at && now ? Math.max(0, Math.ceil((Date.parse(progress.retry_at)-now)/1000)) : 0;
  const phases = ["vision", "map", "organize", "write", "complete"];
  const fast = progress.single_call === true;
  const stage = fast ? (progress.phase === "vision" ? 0 : progress.phase === "complete" ? 2 : 1) : phases.indexOf(progress.phase);
  const completeStage = fast ? 2 : 4;
  const paddle = progress.extraction_provider === "paddleocr" || progress.extraction_provider === "auto";
  const localPublish = progress.phase === "write" && progress.source_first !== false;
  const remoteMessage = progress.cache_hit ? "Cached extraction reused" : progress.remote_state === "pending" ? "Waiting in provider queue" : progress.remote_state === "submitted" ? "PDF submitted" : progress.remote_state === "running" ? "Parsing on PaddleOCR servers" : (progress.remote_state === "done" || (stage>0 && progress.visual_total>0)) ? "Remote parsing completed" : progress.remote_state === "not_needed" ? "Local extraction sufficient" : progress.remote_state === "failed" ? "Remote job failed" : "Preparing extraction";
  const steps = fast ? [
    {title:progress.extraction_provider === "local" || progress.extraction_provider === "groq" ? "Reading the lecture locally" : "Reading the lecture (local + document parser)", detail:paddle ? remoteMessage : "Text and local OCR; inspect complex diagrams in the PDF"},
    {title:"Organizing your case notebook", detail:progress.phase === "complete" ? `${progress.topics_done} topics ready · ${progress.mapping_result === "ai" ? "AI topic mapping" : progress.mapping_result === "partial" ? "AI + local topic mapping" : progress.mapping_result === "local" ? "Local topic mapping" : "Saved topic plan"}` : "At most one AI request; full source notes are kept"},
  ] : [
    {title:progress.extraction_provider === "auto" ? "Smart local + PaddleOCR extraction" : paddle ? "Parsing the whole PDF with PaddleOCR" : "Reading visual clues", detail:`${progress.visual_done} / ${progress.visual_total} visual pages checked${paddle ? ` · ${remoteMessage} · No Groq vision requests` : ""}`},
    {title:"Discovering topics", detail:`${progress.mapped_passages} / ${progress.source_total ?? "…"} source passages mapped`},
    {title:"Connecting related ideas", detail:"Organizing the entire lecture into a topic plan"},
    {title:progress.source_first ? "Publishing the source notebook" : "Writing the case notebook", detail:`${progress.topics_done} / ${progress.topics_total} topics available${progress.source_first ? " · AI explanations optional" : ""}`},
  ];
  return <section className="panel ss-enter ss-lecture-progress space-y-4" aria-label="Lecture processing">
    <div className="flex items-center gap-3">
      <div className={`ss-progress-detective ${running ? "ss-progress-detective-running" : ""}`}><Search size={28} aria-hidden="true"/></div>
      <div className="min-w-0 flex-1"><p className="text-xs font-bold uppercase tracking-wider text-blue-700">The case is unfolding</p><h3 className="text-xl font-extrabold">{stage === completeStage ? "Case notebook ready!" : running ? (progress.error ? "Waiting to retry…" : "Investigating your lecture…") : "Investigation paused"}</h3></div>
    </div>
    <ol className="space-y-3" aria-live="polite">
      {steps.map((step,i) => <li key={step.title} className="flex items-start gap-3"><div className="pt-1">{i<stage ? <CheckCircle2 size={20} className="text-emerald-600"/> : i===stage && running ? <span className="ss-spinner" aria-hidden="true"/> : <Circle size={20} className="text-slate-400"/>}</div><div><p className="font-semibold">{step.title}</p><p className="text-xs text-slate-600">{step.detail}</p></div></li>)}
    </ol>
    {progress.local_grouping && <p role="status" className="text-sm text-amber-800">Some topics were organized locally. All readable source passages are preserved; review the groupings.</p>}
    {progress.error && <p role="status" className="rounded-lg bg-amber-50 p-3 text-sm text-amber-900">{progress.error}{remaining>0 ? ` · Retry available in ${remaining}s.` : ""} Completed work is saved.</p>}
    {stage!==completeStage && <div className="flex flex-wrap items-center gap-3">{running ? <button type="button" className="secondary" onClick={onPause} disabled={pausing}><Pause size={16}/>{pausing ? "Pausing after current step…" : "Pause after this step"}</button> : <button type="button" className="action" disabled={disabled || (remaining>0 && !localPublish && progress.phase !== "write")} onClick={onResume}><Play size={16}/>{progress.phase === "write" ? "Resume / publish remaining topics" : "Resume AI processing"}</button>}<span className="text-xs text-slate-600">You can close this tab and resume later.</span></div>}
    {!running && (progress.phase === "map" || progress.phase === "organize") && <div className="rounded-lg border border-slate-200 p-3 space-y-2"><p className="text-sm text-slate-600">AI mapping unavailable or taking too long? Keep mapped topics and organize the remaining source passages by local headings. Review the resulting groupings.</p><button type="button" className="secondary" disabled={disabled} onClick={onLocal}>Use saved sources now</button></div>}
    {stage===completeStage && <p className="text-sm text-slate-600">Review the notes and compare visual transcriptions with the original PDF before approving concepts. Source-first topics can be explained with AI on demand.</p>}
  </section>;
}
