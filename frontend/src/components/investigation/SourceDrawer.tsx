"use client";
import { useEffect, useRef } from "react";
import type { SourcePassage } from "@/types/contracts";

export function SourceDrawer({ passages, activePage, onClose }: {
  passages: SourcePassage[];
  activePage: number | null;
  onClose: () => void;
}) {
  const details = useRef<HTMLDetailsElement>(null);
  const active = useRef<HTMLElement>(null);
  useEffect(() => {
    if (activePage !== null) {
      if (details.current) details.current.open = true;
      active.current?.scrollIntoView({behavior: "smooth", block: "nearest"});
    }
  }, [activePage]);
  return <details className="panel" ref={details}>
    <summary className="cursor-pointer font-bold">View source passages and page numbers</summary>
    {activePage !== null && <div className="mt-3 flex items-center justify-between text-sm"><span>Showing page {activePage}</span><button className="underline" type="button" onClick={onClose}>Clear selection</button></div>}
    <div className="mt-3 space-y-3 max-h-96 overflow-y-auto">{passages.map(p => <section key={p.passage_id} ref={p.page === activePage ? active : undefined} className={`rounded-lg p-3 ${p.page === activePage ? "bg-amber-50 border-2 border-amber-300" : "bg-slate-50"}`}>
      <p className="font-semibold text-xs text-royal">Page {p.page}</p><p className="text-sm mt-1 whitespace-pre-wrap">{p.text}</p>
    </section>)}</div>
  </details>;
}
