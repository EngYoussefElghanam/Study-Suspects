"use client";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FileText, UploadCloud, BookOpen, CheckCircle2, ArrowRight, LogOut, RotateCw } from "lucide-react";
import { createClient } from "@/lib/supabase/client";
import { dataMode, workspaceApi, type DocumentSummary } from "@/lib/api";
import type { ConceptItem, SourcePassage } from "@/types/contracts";

function ConceptCard({ concept, onSave, onStart, busy }: {
  concept: ConceptItem;
  onSave: (id: string, title: string, summary: string, approved: boolean) => Promise<void>;
  onStart: (concept: ConceptItem) => Promise<void>;
  busy: boolean;
}) {
  const [title, setTitle] = useState(concept.title);
  const [summary, setSummary] = useState(concept.summary);
  const [approved, setApproved] = useState(concept.is_approved);
  useEffect(() => { setTitle(concept.title); setSummary(concept.summary); setApproved(concept.is_approved); }, [concept]);
  const dirty = title !== concept.title || summary !== concept.summary || approved !== concept.is_approved;
  return <article className="panel space-y-3">
    <div className="flex items-center justify-between gap-3">
      <span className="text-xs font-semibold tracking-wide uppercase text-indigo-700">{concept.status.replace("_", " ")}</span>
      <span className="text-xs text-slate-500">{concept.page_numbers.map(p => `Page ${p}`).join(", ")}</span>
    </div>
    <label className="block text-sm font-medium">Concept title
      <input aria-label="Concept title" value={title} maxLength={250} onChange={e => setTitle(e.target.value)} className="input mt-1" />
    </label>
    <label className="block text-sm font-medium">Source-grounded summary
      <textarea aria-label="Concept summary" value={summary} rows={3} maxLength={10000} onChange={e => setSummary(e.target.value)} className="input mt-1" />
    </label>
    <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={approved} onChange={e => setApproved(e.target.checked)} /> Approve this concept</label>
    {concept.title.startsWith("Manual review") && <p className="text-xs text-amber-800 bg-amber-50 rounded-md p-2">Manual source draft; AI extraction is not enabled. Edit and approve it yourself.</p>}
    <div className="flex gap-2 flex-wrap">
      <button className="secondary" disabled={busy || !dirty || !title.trim()} onClick={() => void onSave(concept.concept_id, title, summary, approved)}>Save changes</button>
      {concept.active_round_id ? <Link className="action" href={`/investigate/${concept.active_round_id}`}>Resume round</Link> :
        <button className="action" disabled={busy || !approved || dirty} onClick={() => void onStart(concept)}>Start investigation <ArrowRight className="inline" size={16}/></button>}
    </div>
  </article>;
}

export default function Workspace() {
  const router = useRouter();
  const [authChecked, setAuthChecked] = useState(false);
  const [email, setEmail] = useState<string | null>(null);
  const [docs, setDocs] = useState<DocumentSummary[]>([]);
  const [selected, setSelected] = useState<string>("");
  const [concepts, setConcepts] = useState<ConceptItem[]>([]);
  const [passages, setPassages] = useState<SourcePassage[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [rawText, setRawText] = useState("");
  const [source, setSource] = useState<"pdf" | "notes">("pdf");
  const [title, setTitle] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const loadDocs = useCallback(async () => {
    const rows = await workspaceApi.documents();
    setDocs(rows);
    setSelected(old => old && rows.some(d => d.document_id === old) ? old : rows[0]?.document_id || "");
  }, []);

  useEffect(() => {
    if (dataMode === "mock") { setAuthChecked(true); setLoading(false); return; }
    if (!process.env.NEXT_PUBLIC_SUPABASE_URL ||
        !(process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY || process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY)) {
      setError("Supabase is not configured. Add NEXT_PUBLIC_SUPABASE_URL and the publishable key to frontend/.env.local.");
      setAuthChecked(true); setLoading(false); return;
    }
    let active = true;
    const client = createClient();
    void client.auth.getSession().then(async ({data, error: authError}) => {
      if (!active) return;
      setEmail(authError ? null : (data.session?.user.email ?? null));
      setAuthChecked(true);
      if (data.session) await loadDocs().catch(e => { if (active) setError(e.message); });
    }).catch(() => { if (active) { setError("Could not check your session."); setAuthChecked(true); } })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [loadDocs]);

  useEffect(() => {
    if (!selected || dataMode !== "live" || !email) { setConcepts([]); setPassages([]); return; }
    let active = true;
    setError("");
    void Promise.all([workspaceApi.concepts(selected), workspaceApi.passages(selected)])
      .then(([result, sourceRows]) => { if (active) { setConcepts(result.concepts); setPassages(sourceRows); } })
      .catch(e => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [selected, email]);

  const mutate = async (work: () => Promise<void>) => {
    setBusy(true); setError(""); setSuccess("");
    try { await work(); } catch (e) { setError(e instanceof Error ? e.message : "Request failed."); }
    finally { setBusy(false); }
  };
  const upload = (event: FormEvent) => {
    event.preventDefault();
    void mutate(async () => {
      const body = new FormData();
      if (source === "pdf") {
        if (!file) throw new Error("Choose a PDF first.");
        if (file.size > 15 * 1024 * 1024) throw new Error("PDF exceeds the 15 MB limit.");
        body.append("file", file);
      } else {
        if (rawText.trim().length < 80) throw new Error("Provide at least 80 characters of notes.");
        body.append("raw_text", rawText);
      }
      if (title.trim()) body.append("title", title.trim());
      const doc = await workspaceApi.upload(body);
      await loadDocs();
      setSelected(doc.document_id);
      setTitle(""); setFile(null); setRawText("");
      setSuccess(`Saved ${doc.title}. Review the source passages and concepts below.`);
    });
  };
  const saveConcept = (id: string, t: string, s: string, approved: boolean) => mutate(async () => {
    await workspaceApi.updateConcept(id, {title: t.trim(), summary: s.trim(), is_approved: approved});
    setConcepts((await workspaceApi.concepts(selected)).concepts);
    setSuccess("Concept saved.");
  });
  const startRound = (concept: ConceptItem) => mutate(async () => {
    if (!concept.is_approved) throw new Error("Approve your concept before starting.");
    const { round_id } = await workspaceApi.startRound(concept.concept_id);
    router.push(`/investigate/${encodeURIComponent(round_id)}`);
  });
  const signOut = () => mutate(async () => { await createClient().auth.signOut(); router.push("/login"); });

  if (dataMode === "mock") return <main className="mx-auto max-w-4xl px-5 py-12 space-y-7">
    <header className="space-y-3"><p className="uppercase tracking-widest text-royal font-bold text-sm">Study Suspects</p>
      <h1 className="text-4xl md:text-5xl font-bold">Find the flaw. Prove you understand.</h1>
      <p className="text-slate-600 text-lg">This is the intentionally synthetic offline demo. To enable real document management, set <code>NEXT_PUBLIC_DATA_MODE=live</code> and configure Supabase + the backend.</p></header>
    <section className="panel space-y-4"><h2 className="text-xl font-bold">Fixed-content demonstration</h2><p>TCP 3-Way Handshake · 2 suspects · 3 questions · Diagnosis & feedback</p>
      <Link className="action inline-block" href="/investigate/demo-tcp-handshake">Open demo round</Link>
      <p className="text-xs text-slate-600">This content is illustrative, not generated by AI or sourced from an uploaded lecture.</p></section>
  </main>;

  return <main className="mx-auto max-w-6xl px-4 py-8 md:py-12 space-y-8">
    <header className="flex flex-wrap justify-between items-center gap-4">
      <div><p className="text-sm tracking-widest uppercase text-indigo-700 font-bold">Study Suspects</p><h1 className="text-3xl md:text-4xl font-bold mt-2">Your study workspace</h1><p className="text-slate-600 mt-2">Upload a lecture, review the concepts, and investigate reasoning.</p></div>
      {email && <button className="secondary inline-flex items-center gap-2" disabled={busy} onClick={() => void signOut()}><LogOut size={17}/> Sign out</button>}
    </header>
    {error && <div role="alert" className="p-4 border border-red-200 bg-red-50 text-red-800 rounded-lg">{error}</div>}
    {success && <div role="status" className="p-4 border border-green-200 bg-green-50 text-green-800 rounded-lg">{success}</div>}
    {loading || !authChecked ? <div className="panel" role="status">Checking your session and loading documents…</div> : !email ?
      <section className="panel space-y-3"><h2 className="font-semibold text-xl">Sign in required</h2><p>Documents and progress are private to your account.</p><Link href="/login" className="action inline-block">Open sign in</Link></section>
    : <>
      <section className="grid sm:grid-cols-3 gap-4" aria-label="Your progress">
        {[{label:"Lectures", count: docs.length}, {label:"Concepts completed", count: docs.reduce((n,d)=>n+d.concepts_completed,0)}, {label:"Successfully applied", count: docs.reduce((n,d)=>n+d.concepts_applied,0)}].map(item =>
          <div key={item.label} className="panel"><p className="text-sm text-slate-600">{item.label}</p><p className="text-3xl font-bold mt-2">{item.count}</p></div>)}
      </section>
      <section className="panel space-y-4">
        <div className="flex items-center gap-2"><UploadCloud size={22}/><h2 className="font-bold text-xl">Add lecture material</h2></div>
        <p className="text-sm text-slate-600">Selectable-text PDFs up to 15 MB or typed notes. Scanned/image-only PDFs are outside this release.</p>
        <form className="space-y-3" onSubmit={upload}>
          <div className="flex gap-4"><label className="flex items-center gap-2"><input type="radio" name="source" checked={source === "pdf"} onChange={() => setSource("pdf")}/> PDF upload</label><label className="flex items-center gap-2"><input type="radio" name="source" checked={source === "notes"} onChange={() => setSource("notes")}/> Typed notes</label></div>
          <label className="block font-medium text-sm">Document title (optional)
            <input className="input mt-1" maxLength={250} value={title} onChange={e=>setTitle(e.target.value)} placeholder="Lecture 5 — Networks" /></label>
          {source === "pdf" ? <input type="file" accept=".pdf,application/pdf" aria-label="Upload PDF" onChange={e=>setFile(e.target.files?.[0] || null)} className="block text-sm max-w-full" /> :
            <label className="block font-medium text-sm">Your notes
              <textarea className="input mt-1" rows={6} value={rawText} onChange={e=>setRawText(e.target.value)} placeholder="Paste at least 80 characters of lecture notes"/></label>}
          <button type="submit" className="action inline-flex items-center gap-2" disabled={busy}><UploadCloud size={18}/>{busy ? "Working…" : "Extract and save"}</button>
        </form>
      </section>
      <section className="space-y-4">
        <div className="flex flex-wrap justify-between gap-3 items-center"><h2 className="text-2xl font-bold">Your lectures</h2><button className="secondary inline-flex gap-2 items-center" disabled={busy} onClick={()=>void mutate(loadDocs)}><RotateCw size={16}/> Refresh</button></div>
        {docs.length === 0 ? <div className="panel text-slate-600">No lectures yet. Upload a PDF or type your notes above.</div> : <div className="grid gap-3 md:grid-cols-2">{docs.map(doc => <button key={doc.document_id} type="button" onClick={() => setSelected(doc.document_id)}
          className={`text-left rounded-xl border p-4 space-y-2 ${selected===doc.document_id ? "border-indigo-600 bg-indigo-50" : "border-slate-200 bg-white hover:border-indigo-300"}`}>
          <div className="flex items-center gap-2 font-semibold"><FileText size={17}/>{doc.title}</div><p className="text-xs text-slate-600">{doc.page_count} page(s) · {doc.concepts_total} concepts · {doc.concepts_completed} completed</p>
          {doc.active_round_id && <span className="text-xs text-indigo-700">Investigation in progress</span>}
        </button>)}</div>}
      </section>
      {selected && <section className="space-y-5">
        <h2 className="text-2xl font-bold flex items-center gap-2"><BookOpen size={22}/> Concept review</h2>
        <p className="text-sm text-slate-600">Select your lecture above; edit draft concepts to match your source, approve, then begin a round. Completion and application are tracked separately.</p>
        {concepts.length===0 ? <div className="panel">No concepts loaded yet.</div> : <div className="grid md:grid-cols-2 gap-4">{concepts.map(c =>
          <ConceptCard key={c.concept_id} concept={c} onSave={saveConcept} onStart={startRound} busy={busy}/>)}</div>}
        <details className="panel"><summary className="font-semibold cursor-pointer flex gap-2 items-center"><CheckCircle2 size={18}/> Extracted source preview ({passages.length} passages)</summary>
          <div className="mt-4 space-y-3 max-h-96 overflow-y-auto">{passages.map(p => <article key={p.passage_id} className="border-l-4 border-indigo-300 pl-3"><h3 className="text-xs text-indigo-700 font-bold mb-1">Page {p.page}</h3><p className="text-sm whitespace-pre-wrap text-slate-700">{p.text}</p></article>)}</div></details>
      </section>}
      <footer className="text-sm text-slate-600">Signed in as {email}. Uploaded material and rounds are scoped to your account.</footer>
    </>}
  </main>;
}
