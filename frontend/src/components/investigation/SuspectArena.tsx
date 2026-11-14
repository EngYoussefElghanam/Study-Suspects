import type { DialogueTurn, SuspectCardData } from "@/types/contracts";
export function SuspectArena({ a, b, history, onCitation }: { a: SuspectCardData; b: SuspectCardData; history: DialogueTurn[]; onCitation: (page: number) => void }) {
  return <div className="grid md:grid-cols-2 gap-4">
    {([a,b] as const).map((suspect) => <article key={suspect.id} className="panel space-y-3">
      <p className="text-xs uppercase tracking-wider text-royal font-bold">Suspect {suspect.id}</p>
      <h2 className="text-2xl font-bold">{suspect.name}</h2>
      <p className="text-slate-700">{suspect.initial_claim}</p>
      <div className="flex gap-2 flex-wrap">{suspect.cited_pages.map(p => <button key={p} type="button" onClick={() => onCitation(p)} className="text-xs underline text-royal focus-visible:outline-2 focus-visible:outline-offset-2">Source: page {p}</button>)}</div>
      {history.map(turn => <section key={turn.turn_number} className="bg-skywash rounded-lg p-3 space-y-2 text-sm">
        <p className="font-bold">Question {turn.turn_number}: {turn.question}</p>
        <p>{suspect.id === "A" ? turn.suspect_a_reply : turn.suspect_b_reply}</p>
        <div className="flex gap-2 flex-wrap">{turn.cited_pages.map(p => <button type="button" key={p} onClick={() => onCitation(p)} className="text-xs underline text-royal">Page {p}</button>)}</div>
      </section>)}
    </article>)}
  </div>;
}
