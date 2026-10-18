import Link from "next/link";
export default function Workspace() {
  return <main className="mx-auto max-w-4xl px-5 py-12 space-y-8">
    <header className="space-y-3"><p className="uppercase tracking-widest text-royal font-bold text-sm">Study Suspects</p>
      <h1 className="text-4xl md:text-5xl font-bold">Find the flaw. Prove you understand.</h1>
      <p className="text-slate-600 text-lg max-w-2xl">The revised starter includes one <strong>synthetic</strong> local investigation to unblock frontend work. Authentication, PDF uploads, AI generation and real user persistence are assigned work—not implemented features.</p>
    </header>
    <section className="panel space-y-4"><h2 className="font-bold text-xl">Developer smoke-test round</h2>
      <p>TCP 3-Way Handshake · Two suspects · Three questions · Diagnosis + feedback</p>
      <Link className="action inline-block" href="/investigate/demo-tcp-handshake">Open local demo round</Link>
      <p className="text-xs text-slate-500">Fixture is illustrative, not verified against a university PDF. Do not include the mock route in a production deployment.</p>
    </section>
    <section className="panel"><h2 className="font-bold text-xl mb-2">For the team</h2><p>Read <code>docs/team/00_START_HERE.md</code> and your assigned student file. Backend API stubs intentionally return HTTP 501 until the platform tasks are completed.</p></section>
  </main>;
}
