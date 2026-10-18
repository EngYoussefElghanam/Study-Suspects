import type { SourcePassage } from "@/types/contracts";
export function SourceDrawer({ passages }: { passages: SourcePassage[] }) {
  return <details className="panel"><summary className="cursor-pointer font-bold">View source passages and page numbers</summary>
    <div className="mt-3 space-y-3">{passages.map(p => <section key={p.passage_id} id={`passage-${p.passage_id}`} className="bg-slate-50 rounded-lg p-3">
      <p className="font-semibold text-xs text-royal">Page {p.page} · {p.passage_id}</p><p className="text-sm mt-1">{p.text}</p>
    </section>)}</div></details>;
}
