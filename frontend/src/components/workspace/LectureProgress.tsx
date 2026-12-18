"use client";
import { useEffect, useState } from "react";
import { CheckCircle2, Circle, Pause, Play, Search } from "lucide-react";
import type { LectureProcessing } from "@/types/contracts";
import { lectureSteps } from "@/lib/lecture-copy";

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
  const remaining = progress.retry_at && now ? Math.max(0, Math.ceil((Date.parse(progress.retry_at) - now) / 1000)) : 0;
  const {steps, stage, review, complete, needsReview} = lectureSteps(progress);
  const localPublish = progress.phase === "write" && progress.source_first !== false;
  const headline = complete
    ? progress.topics_done ? "Your case notebook is ready!" : "Your lecture is saved"
    : running ? progress.error ? "Taking a short breather…" : "Investigating your lecture…"
    : "Ready when you are";
  return <section className="panel ss-enter ss-lecture-progress space-y-4" aria-label="Lecture preparation">
    <div className="flex items-center gap-3">
      <div className={`ss-progress-detective ${running ? "ss-progress-detective-running" : ""}`}><Search size={28} aria-hidden="true"/></div>
      <div className="min-w-0 flex-1">
        <p className="text-xs font-bold uppercase tracking-wider text-blue-700">{complete ? "Your notebook" : `Step ${stage + 1} of ${steps.length}`}</p>
        <h3 className="text-xl font-extrabold" aria-live="polite">{headline}</h3>
      </div>
    </div>
    <ol className="space-y-3" aria-live="polite">
      {steps.map((step,i) => {
        const checked = i < stage && !(review && i === 2 && progress.review_result !== "reviewed");
        return <li key={step.title} className="flex items-start gap-3" aria-current={!complete && i === stage ? "step" : undefined}>
          <div className="pt-1">{checked ? <CheckCircle2 size={20} className="text-emerald-600" aria-label="Finished"/> : i === stage && running ? <span className="ss-spinner" aria-hidden="true"/> : <Circle size={20} className="text-slate-400" aria-hidden="true"/>}</div>
          <div><p className="font-semibold">{step.title}</p><p className="text-xs text-slate-600">{step.detail}</p></div>
        </li>;
      })}
    </ol>
    {progress.ocr_fallback && <p role="status" className="text-sm text-amber-800">Some pages needed another look. Check equations and diagrams in the original PDF.</p>}
    {complete && needsReview && <p role="status" className="text-sm text-amber-800">Some topics still need your review. All readable notes are saved; check them before investigating.</p>}
    {complete && Boolean(progress.unmapped_count) && <p role="status" className="text-sm text-amber-800">Some passages did not fit a clear topic. You can still read them in the saved lecture.</p>}
    {progress.error && !complete && <p role="status" className="rounded-lg bg-amber-50 p-3 text-sm text-amber-900">{remaining > 0
      ? `We’ll be ready to continue in about ${remaining}s.`
      : "We need a moment before continuing. Your lecture and finished work are safe."}</p>}
    {!complete && <div className="flex flex-wrap items-center gap-3">
      {running ? <button type="button" className="secondary" onClick={onPause} disabled={pausing}><Pause size={16}/>{pausing ? "Pausing after this step…" : "Pause"}</button>
        : <button type="button" className="action" disabled={disabled || (remaining > 0 && !localPublish && progress.phase !== "write")} onClick={onResume}><Play size={16}/>Continue preparing</button>}
      <span className="text-xs text-slate-600">You can come back any time. Your progress is saved.</span>
    </div>}
    {!running && ["map","organize","review"].includes(progress.phase) && <div className="rounded-lg border border-slate-200 p-3 space-y-2">
      <p className="text-sm text-slate-600">Want to start studying sooner? Open the topics we have so far and review them yourself.</p>
      <button type="button" className="secondary" disabled={disabled} onClick={onLocal}>Study saved material now</button>
    </div>}
    {complete && <p className="text-sm text-slate-600">{progress.topics_done ? "Review your topics, then pick a case to investigate. You can ask for an explanation whenever you need one." : "No clear topics were found. You can still open your saved lecture and check the material."}</p>}
  </section>;
}
