import type { DialogueTurn, SuspectCardData } from "@/types/contracts";
export function SuspectArena({ a, b, history }: { a: SuspectCardData; b: SuspectCardData; history: DialogueTurn[] }) {
  return <div className="grid md:grid-cols-2 gap-4">
    {([a,b] as const).map((suspect) => <article key={suspect.id} className="panel space-y-3">
      <p className="text-xs uppercase tracking-wider text-royal font-bold">Suspect {suspect.id}</p>
      <h2 className="text-2xl font-bold">{suspect.name}</h2>
      <p className="text-slate-700">{suspect.initial_claim}</p>
      <div className="text-xs text-slate-500">Cites {suspect.cited_pages.map(p=>`Page ${p}`).join(", ")}</div>
      {history.map(turn => <section key={turn.turn_number} className="bg-skywash rounded-lg p-3 space-y-2 text-sm">
        <p className="font-bold">Question {turn.turn_number}: {turn.question}</p>
        <p>{suspect.id === "A" ? turn.suspect_a_reply : turn.suspect_b_reply}</p>
      </section>)}
    </article>)}
  </div>;
}
