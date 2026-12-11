"use client";

import { useCallback, useEffect, useState, useRef, type FormEvent } from "react";
import Link from "next/link";
import { MathNotes } from "@/components/MathNotes";
import { LectureProgress } from "@/components/workspace/LectureProgress";
import { DetectiveArt } from "@/components/DetectiveArt";
import { useRouter } from "next/navigation";
import {
  FileText,
  UploadCloud,
  BookOpen,
  CheckCircle2,
  ArrowRight,
  LogOut,
  RotateCw,
  Sparkles,
  Trash2,
} from "lucide-react";
import { createClient } from "@/lib/supabase/client";
import { dataMode, workspaceApi, type DocumentSummary } from "@/lib/api";
import type { ConceptItem, SourcePassage, ExtractionReport } from "@/types/contracts";

function ConceptCard({
  concept,
  passages,
  onSave,
  onStart,
  onExplain,
  busy,
}: {
  concept: ConceptItem;
  passages: SourcePassage[];
  onSave: (
    id: string,
    title: string,
    summary: string,
    approved: boolean,
  ) => Promise<void>;
  onStart: (concept: ConceptItem) => Promise<void>;
  onExplain: (id: string) => Promise<void>;
  busy: boolean;
}) {
  const [title, setTitle] = useState(concept.title);
  const [summary, setSummary] = useState(concept.summary);
  const [editing, setEditing] = useState(false);
  const [explaining, setExplaining] = useState(false);
  const [approved, setApproved] = useState(concept.is_approved);

  useEffect(() => {
    setTitle(concept.title);
    setSummary(concept.summary);
    setApproved(concept.is_approved);
  }, [concept]);

  const dirty =
    title !== concept.title ||
    summary !== concept.summary ||
    approved !== concept.is_approved;

  return (
    <article className="panel ss-enter ss-lift flex min-w-0 flex-col gap-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-semibold uppercase tracking-wide text-blue-700">
          {concept.status.replace("_", " ")}
        </span>
        <span className="text-xs text-slate-600">
          {concept.page_numbers.map((p) => `Page ${p}`).join(", ")}
        </span>
      </div>

      <div className="flex flex-wrap items-start justify-between gap-2">
        <h3 className="min-w-0 flex-1 break-words text-xl font-extrabold text-ink">{title}</h3>
        <button type="button" className="secondary !px-3 !py-2" aria-expanded={editing} onClick={() => setEditing(v => !v)}>{editing ? "Read notes" : "Edit notes"}</button>
      </div>
      {editing ? <div className="space-y-3 ss-enter">
        <label className="block text-sm font-semibold text-ink">Concept title
          <input value={title} maxLength={250} onChange={e => setTitle(e.target.value)} className="input mt-1" />
        </label>
        <label className="block text-sm font-semibold text-ink">Source-grounded study notes
          <textarea value={summary} rows={Math.min(24, Math.max(8, Math.ceil(summary.length / 85)))} maxLength={100000} onChange={e => setSummary(e.target.value)} className="input mt-1 leading-7" />
        </label>
      </div> : <div className="ss-notebook">
        <div className="ss-note-top"><span>{concept.source_first ? "Source-first study material" : "Study notes"}</span><span>{summary.trim() ? summary.trim().split(/\s+/).length : 0} words</span></div>
        <div className="ss-note-text whitespace-pre-wrap break-words"><MathNotes text={summary || "No notes yet. Edit this concept to add notes from the source."}/></div>
      </div>}
      {concept.source_first && <section className="rounded-xl border border-blue-200 bg-slate-50 p-4 space-y-3" aria-label="Optional AI explanation">
        <div className="flex items-center gap-2 text-sm font-bold text-blue-800"><Sparkles size={18} aria-hidden="true"/> Explain this topic with AI</div>
        <p className="text-xs text-slate-600">The original material is already available. Generate a source-based explanation only when you need it. Each part is saved separately.</p>
        {concept.explanation?.parts.map((part,i) => <div key={i} className="ss-enter border-l-2 border-blue-300 pl-3 space-y-1"><p className="text-xs font-semibold text-blue-700">Part {i+1} · PDF pages {part.pages.join(", ")}</p><div className="whitespace-pre-wrap break-words text-sm"><MathNotes text={part.text}/></div></div>)}
        {concept.explanation && <p className="text-xs text-slate-600">{concept.explanation.parts.length}/{concept.explanation.total} explanation parts saved. Verify AI interpretations against the source.</p>}
        {(!concept.explanation || concept.explanation.parts.length < concept.explanation.total) && <button type="button" className="secondary" disabled={busy || dirty || explaining} onClick={() => {setExplaining(true); void onExplain(concept.concept_id).finally(() => setExplaining(false));}}>{explaining ? <span className="ss-spinner" aria-hidden="true"/> : <Sparkles size={16}/>} {explaining ? "Explaining…" : concept.explanation ? "Explain next section" : "Generate explanation"}</button>}
        <p className="text-xs text-slate-600">Long topics use a bounded selection of evidence for each investigation. Full source material remains here.</p>
      </section>}
      <label className="flex cursor-pointer items-center gap-2 text-sm text-ink">
        <input
          type="checkbox"
          checked={approved}
          onChange={(e) => setApproved(e.target.checked)}
          className="h-4 w-4 rounded border-slate-300 text-blue-600 focus-visible:ring-2 focus-visible:ring-blue-500"
        />
        <span>Approve this concept</span>
      </label>

      {concept.title.startsWith("Manual review") && (
        <p className="rounded-md bg-amber-50 p-2.5 text-xs text-amber-900">
          Manual source draft. AI may have failed or manual mode may have been selected. Retry AI from the lecture report, or edit and approve it yourself.
        </p>
      )}

      <details className="rounded-xl border border-slate-200 bg-slate-50 p-3">
        <summary className="cursor-pointer text-sm font-semibold text-blue-800">
          {concept.source_first ? "Full source material" : "Inspect evidence"} ({concept.source_passage_ids.length})
        </summary>
        <div className="mt-3 max-h-64 space-y-3 overflow-y-auto">
          {passages.filter(p => concept.source_passage_ids.includes(p.passage_id)).map(p => (
            <div key={p.passage_id} className="border-l-2 border-blue-300 pl-3">
              <p className="text-xs font-bold text-blue-700">Page {p.page}</p>
              <p className="whitespace-pre-wrap break-words text-sm text-slate-700"><MathNotes text={p.text}/></p>
            </div>
          ))}
        </div>
      </details>
      <div className="mt-auto flex flex-wrap gap-2 pt-1">
        <button
          type="button"
          className="secondary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
          disabled={busy || !dirty || !title.trim()}
          onClick={() =>
            void onSave(concept.concept_id, title, summary, approved)
          }
        >
          Save changes
        </button>

        {concept.active_round_id ? (
          <Link
            className="action focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
            href={`/investigate/${encodeURIComponent(concept.active_round_id)}`}
          >
            Resume round
          </Link>
        ) : (
          <button
            type="button"
            className="action focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
            disabled={busy || !approved || dirty}
            onClick={() => void onStart(concept)}
          >
            <span>Start investigation</span>
            <ArrowRight className="inline" size={16} aria-hidden="true" />
          </button>
        )}
      </div>
    </article>
  );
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
  const [deleteTarget, setDeleteTarget] = useState<DocumentSummary | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState("");
  const deleteDialog = useRef<HTMLDialogElement>(null);
  const lectureHeading = useRef<HTMLHeadingElement>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploadReport, setUploadReport] = useState<(ExtractionReport & {id: string}) | null>(null);
  const [retrying, setRetrying] = useState(false);
  const [advancing, setAdvancing] = useState(false);
  const [pausing, setPausing] = useState(false);
  const pauseRequested = useRef(false);
  const [query, setQuery] = useState("");
  const [conceptFilter, setConceptFilter] = useState("all");
  const [sourcePage, setSourcePage] = useState("all");
  const [sourceLoading, setSourceLoading] = useState(false);
  const [hasPdf, setHasPdf] = useState(false);
  const [fileKey, setFileKey] = useState(0);
  const visibleConcepts = concepts.filter(c => (conceptFilter === "all" || (conceptFilter === "draft" ? !c.is_approved : c.status === conceptFilter)) && `${c.title} ${c.summary}`.toLowerCase().includes(query.toLowerCase()));

  useEffect(() => {
    const dialog = deleteDialog.current;
    if (deleteTarget && dialog && !dialog.open) {
      dialog.showModal();
      dialog.querySelector<HTMLButtonElement>("[data-delete-cancel]")?.focus();
    }
    if (!deleteTarget && dialog?.open) dialog.close();
  }, [deleteTarget]);

  const loadDocs = useCallback(async () => {
    const rows = await workspaceApi.documents();
    setDocs(rows);
    setSelected((old) =>
      old && rows.some((d) => d.document_id === old)
        ? old
        : rows[0]?.document_id || "",
    );
  }, []);

  useEffect(() => {
    if (dataMode === "mock") {
      setAuthChecked(true);
      setLoading(false);
      return;
    }
    if (
      !process.env.NEXT_PUBLIC_SUPABASE_URL ||
      !(
        process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY ||
        process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY
      )
    ) {
      setError(
        "Supabase is not configured. Add NEXT_PUBLIC_SUPABASE_URL and the publishable key to frontend/.env.local.",
      );
      setAuthChecked(true);
      setLoading(false);
      return;
    }

    let active = true;
    const client = createClient();
    void client.auth
      .getSession()
      .then(async ({ data, error: authError }) => {
        if (!active) return;
        setEmail(authError ? null : (data.session?.user.email ?? null));
        setAuthChecked(true);
        if (data.session) {
          await loadDocs().catch((e) => {
            if (active) setError(e.message);
          });
        }
      })
      .catch(() => {
        if (active) {
          setError("Could not check your session.");
          setAuthChecked(true);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [loadDocs]);

  useEffect(() => {
    if (!selected || dataMode !== "live" || !email) {
      setConcepts([]);
      setPassages([]);
      setUploadReport(null);
      setHasPdf(false);
      setSourceLoading(false);
      return;
    }
    let active = true;
    setConcepts([]);
    setPassages([]);
    setSourceLoading(true);
    setHasPdf(false);
    setQuery("");
    setConceptFilter("all");
    setSourcePage("all");
    setError("");
    void Promise.all([
      workspaceApi.concepts(selected),
      workspaceApi.passages(selected),
    ])
      .then(([result, sourceRows]) => {
        if (active) {
          setConcepts(result.concepts);
          setPassages(sourceRows);
          setHasPdf(Boolean(result.has_pdf));
          const report = result.extraction_report;
          setUploadReport(report ? {...report, id: selected} : null);
        }
      })
      .catch((e) => {
        if (active) setError(e.message);
      }).finally(() => { if (active) setSourceLoading(false); });

    return () => {
      active = false;
    };
  }, [selected, email]);

  const mutate = async (work: () => Promise<void>) => {
    setBusy(true);
    setError("");
    setSuccess("");
    try {
      await work();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed.");
    } finally {
      setBusy(false);
    }
  };

  // Each server request completes one durable unit. Closing this tab stops
  // requesting further work; reopening can resume from the saved checkpoint.
  const processLecture = async (id: string, useLocalTopics = false) => {
    pauseRequested.current = false;
    setPausing(false);
    setAdvancing(true);
    try {
      let rateWaits = 0;
      while (!pauseRequested.current) {
        const result = await workspaceApi.advanceLecture(id, useLocalTopics);
        useLocalTopics = false;
        setConcepts(result.concepts);
        setUploadReport(result.extraction_report ? {...result.extraction_report, id} : null);
        const progress = result.extraction_report?.processing;
        if (!progress || progress.phase === "complete") break;
        if (progress.error) {
          const wait = progress.retry_at ? Math.max(0, Date.parse(progress.retry_at)-Date.now()) : Infinity;
          if (wait > 70000 || rateWaits >= 3) break;
          rateWaits++;
          const until = Date.now()+wait+250;
          while (!pauseRequested.current && Date.now()<until) {
            await new Promise(resolve => setTimeout(resolve, 500));
          }
          continue;
        }
        rateWaits = 0;
        // Let the UI paint between checkpoints; the provider's cooldown is
        // honored server-side, not by an unbounded request retry loop.
        const until = progress.poll_at ? Math.max(Date.now()+250, Date.parse(progress.poll_at)+200) : Date.now()+250;
        while (!pauseRequested.current && Date.now() < until) {
          await new Promise(resolve => setTimeout(resolve, Math.min(500, Math.max(0, until-Date.now()))));
        }
      }
    } finally {
      setAdvancing(false);
      setPausing(false);
      setPassages(await workspaceApi.passages(id));
      await loadDocs();
    }
  };

  const upload = (event: FormEvent) => {
    event.preventDefault();
    if (busy) return;
    setUploading(true);
    void mutate(async () => {
      const body = new FormData();
      if (source === "pdf") {
        if (!file) throw new Error("Choose a PDF first.");
        if (file.size > 15 * 1024 * 1024)
          throw new Error("PDF exceeds the 15 MB limit.");
        body.append("file", file);
      } else {
        if (rawText.trim().length < 80)
          throw new Error("Provide at least 80 characters of notes.");
        body.append("raw_text", rawText);
      }
      if (title.trim()) body.append("title", title.trim());
      const doc = await workspaceApi.upload(body);
      setUploadReport({...doc, id: doc.document_id});
      await loadDocs();
      setSelected(doc.document_id);
      setTitle("");
      setFile(null);
      setFileKey(k => k + 1);
      setRawText("");
      if (doc.status === "processing") {
        setUploading(false);
        setSuccess("Lecture saved. Follow its processing progress below.");
        await processLecture(doc.document_id);
      } else {
        setSuccess(`Saved ${doc.title}: ${doc.page_count} pages, ${doc.ai_concepts ?? doc.concepts_extracted} AI concepts, ${doc.manual_drafts ?? 0} manual drafts. Review the evidence and extraction report below.`);
      }
    }).finally(() => setUploading(false));
  };

  const confirmDelete = async () => {
    if (!deleteTarget || busy || deleting) return;
    const target = deleteTarget;
    setDeleting(true);
    setBusy(true);
    setDeleteError("");
    setError("");
    setSuccess("");
    try {
      await workspaceApi.deleteDocument(target.document_id);
      const remaining = docs.filter(d => d.document_id !== target.document_id);
      setDocs(remaining);
      if (selected === target.document_id) {
        setConcepts([]);
        setPassages([]);
        setUploadReport(null);
        setHasPdf(false);
        setSelected(remaining[0]?.document_id || "");
      }
      setDeleteTarget(null);
      setSuccess(`Deleted “${target.title}” and its study progress.`);
      requestAnimationFrame(() => lectureHeading.current?.focus());
    } catch (e) {
      setDeleteError(e instanceof Error ? e.message : "Could not delete this lecture.");
    } finally {
      setDeleting(false);
      setBusy(false);
    }
  };

  const retryConcepts = () => {
    if (!selected || busy) return;
    setRetrying(true);
    void mutate(async () => {
      const result = await workspaceApi.retryConcepts(selected);
      setConcepts(result.concepts);
      setUploadReport(result.extraction_report ? {...result.extraction_report, id: selected} : null);
      await loadDocs();
      setSuccess("AI retry finished. Check the updated concept list and extraction report.");
    }).finally(() => setRetrying(false));
  };

  const explainConcept = (id: string) => mutate(async () => {
    const result = await workspaceApi.explainConcept(id);
    setConcepts(old => old.map(c => c.concept_id === id ? result : c));
  });

  const saveConcept = (id: string, t: string, s: string, approved: boolean) =>
    mutate(async () => {
      await workspaceApi.updateConcept(id, {
        title: t.trim(),
        summary: s.trim(),
        is_approved: approved,
      });
      setConcepts((await workspaceApi.concepts(selected)).concepts);
      setSuccess("Concept saved.");
    });

  const startRound = (concept: ConceptItem) =>
    mutate(async () => {
      if (!concept.is_approved)
        throw new Error("Approve your concept before starting.");
      const { round_id } = await workspaceApi.startRound(concept.concept_id);
      router.push(`/investigate/${encodeURIComponent(round_id)}`);
    });

  const signOut = () =>
    mutate(async () => {
      await createClient().auth.signOut();
      router.push("/login");
    });

  if (dataMode === "mock") {
    return (
      <main className="mx-auto max-w-4xl space-y-7 px-4 py-12 sm:px-5">
        <header className="space-y-3">
          <p className="text-sm font-bold uppercase tracking-widest text-blue-700">
            Study Suspects
          </p>
          <h1 className="break-words text-3xl font-bold md:text-5xl">
            Find the flaw. Prove you understand.
          </h1>
          <p className="text-base text-slate-600 sm:text-lg">
            This is the intentionally synthetic offline demo. To enable real
            document management, set <code>NEXT_PUBLIC_DATA_MODE=live</code> and
            configure Supabase + the backend.
          </p>
        </header>
        <section className="panel space-y-4">
          <h2 className="text-xl font-bold">Fixed-content demonstration</h2>
          <p>
            TCP 3-Way Handshake · 2 suspects · 3 questions · Diagnosis &
            feedback
          </p>
          <Link
            className="action inline-flex focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
            href="/investigate/demo-tcp-handshake"
          >
            Open demo round
          </Link>
          <p className="text-xs text-slate-600">
            This content is illustrative, not generated by AI or sourced from an
            uploaded lecture.
          </p>
        </section>
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-6xl space-y-8 px-4 py-8 md:py-12">
      <header className="ss-hero ss-enter ss-desk-hero">
        <div className="min-w-0">
          <p className="text-sm font-bold uppercase tracking-widest text-sky-200">
            Study Suspects · Learning lab
          </p>
          <h1 className="mt-2 break-words text-3xl font-bold md:text-4xl">
            Every lecture is a <span className="ss-marked">case to crack.<svg viewBox="0 0 240 14" preserveAspectRatio="none" aria-hidden="true"><path pathLength="1" d="M3 9 Q100 -1 237 6 M45 12 Q150 5 210 10" /></svg></span>
          </h1>
          <p className="mt-2 max-w-xl text-slate-200">
            Turn your lectures into case files. Find the flaw, explain the evidence, and prove you can apply it.
          </p>
          <p className="ss-handwritten" aria-hidden="true">Psst... the clues are in your notes!</p>
        </div>
        <DetectiveArt />
        {email && (
          <button
            type="button"
            className="secondary ss-signout inline-flex items-center gap-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
            disabled={busy}
            onClick={() => void signOut()}
          >
            <LogOut size={17} aria-hidden="true" />
            <span>Sign out</span>
          </button>
        )}
      </header>

      {error && (
        <div
          role="alert"
          aria-live="assertive"
          className="rounded-lg border border-red-200 bg-red-50 p-4 text-red-800"
        >
          {error}
        </div>
      )}

      {success && (
        <div
          role="status"
          aria-live="polite"
          className="rounded-lg border border-green-200 bg-green-50 p-4 text-green-800"
        >
          {success}
        </div>
      )}

      {loading || !authChecked ? (
        <div className="panel" role="status" aria-live="polite">
          Checking your session and loading documents…
        </div>
      ) : !email ? (
        <section className="panel space-y-3">
          <h2 className="text-xl font-semibold">Sign in required</h2>
          <p>Documents and progress are private to your account.</p>
          <Link
            href="/login"
            className="action inline-flex focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
          >
            Open sign in
          </Link>
        </section>
      ) : (
        <>
          <section
            className="grid gap-4 sm:grid-cols-3"
            aria-label="Your progress"
          >
            {[
              { label: "Lectures", count: docs.length },
              {
                label: "Concepts completed",
                count: docs.reduce((n, d) => n + d.concepts_completed, 0),
              },
              {
                label: "Successfully applied",
                count: docs.reduce((n, d) => n + d.concepts_applied, 0),
              },
            ].map((item) => (
              <div key={item.label} className="panel ss-stat ss-enter ss-lift">
                <p className="text-sm text-slate-600">{item.label}</p>
                <p className="mt-2 text-4xl font-extrabold tabular-nums tracking-tight text-slate-900">{item.count}</p>
              </div>
            ))}
          </section>

          <section className="panel space-y-4">
            <div className="flex items-center gap-2">
              <UploadCloud size={22} aria-hidden="true" />
              <h2 className="text-xl font-bold">Open a new case</h2>
            </div>
            <p className="text-sm text-slate-600">
              PDFs up to 15 MB / 80 pages, or typed notes. Smart extraction may send the complete PDF to the configured hosted document parser (PaddleOCR), or use AI vision on selected pages. Only upload material you have permission to share with the configured providers. Review extracted evidence for accuracy.
            </p>
            <form className="space-y-3" onSubmit={upload} aria-busy={uploading}>
              <fieldset disabled={uploading} className="space-y-3">
              <div className="flex flex-wrap gap-4">
                <label className="flex cursor-pointer items-center gap-2 text-sm">
                  <input
                    type="radio"
                    name="source"
                    checked={source === "pdf"}
                    onChange={() => setSource("pdf")}
                  />
                  <span>PDF upload</span>
                </label>
                <label className="flex cursor-pointer items-center gap-2 text-sm">
                  <input
                    type="radio"
                    name="source"
                    checked={source === "notes"}
                    onChange={() => setSource("notes")}
                  />
                  <span>Typed notes</span>
                </label>
              </div>

              <label className="block text-sm font-medium">
                Document title (optional)
                <input
                  className="input mt-1"
                  maxLength={250}
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Lecture 5 — Networks"
                />
              </label>

              {source === "pdf" ? (
                <input
                  key={fileKey}
                  type="file"
                  accept=".pdf,application/pdf"
                  aria-label="Upload PDF"
                  onChange={(e) => setFile(e.target.files?.[0] || null)}
                  className="block max-w-full text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
                />
              ) : (
                <label className="block text-sm font-medium">
                  Your notes
                  <textarea
                    className="input mt-1"
                    rows={6}
                    value={rawText}
                    onChange={(e) => setRawText(e.target.value)}
                    placeholder="Paste at least 80 characters of lecture notes"
                  />
                </label>
              )}

              {source === "pdf" && file && <p className="rounded-lg bg-blue-50 p-3 text-sm text-blue-900 break-all">{file.name} · {(file.size / 1024 / 1024).toFixed(2)} MB</p>}
              </fieldset>
              <button
                type="submit"
                className="action inline-flex items-center gap-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
                disabled={busy}
              >
                {uploading ? <span className="ss-spinner" aria-hidden="true"/> : <UploadCloud size={18} aria-hidden="true" />}
                <span>{uploading ? "Saving lecture and extracting source text…" : "Extract and save"}</span>
              </button>
              {uploading && <div role="status" className="rounded-xl bg-blue-50 p-4 text-sm text-blue-900"><div className="ss-indeterminate mb-3 h-1.5 overflow-hidden rounded-full bg-blue-200"/> <span className="ss-loading-clue">Collecting clues<span aria-hidden="true">…</span></span> Reading your pages and saving source material. Smart processing continues in resumable steps.</div>}
            </form>
          </section>

          <section className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 ref={lectureHeading} tabIndex={-1} className="text-2xl font-bold">Your lectures</h2>
              <button
                type="button"
                className="secondary inline-flex items-center gap-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
                disabled={busy}
                onClick={() => void mutate(loadDocs)}
              >
                <RotateCw size={16} aria-hidden="true" />
                <span>Refresh</span>
              </button>
            </div>

            {docs.length === 0 ? (
              <div className="panel text-slate-600">
                No lectures yet. Upload a PDF or type your notes above.
              </div>
            ) : (
              <div className="grid gap-3 md:grid-cols-2">
                {docs.map((doc) => (
                  <article
                    key={doc.document_id}
                    className={`ss-enter ss-lift min-w-0 rounded-xl border ${
                      selected === doc.document_id
                        ? "border-blue-600 bg-blue-50"
                        : "border-slate-200 bg-white hover:border-blue-300"
                    }`}
                  >
                    <button type="button" disabled={busy} onClick={() => setSelected(doc.document_id)}
                      aria-pressed={selected === doc.document_id}
                      className="block w-full min-w-0 space-y-2 rounded-xl p-4 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500">
                    <div className="flex items-center gap-2 font-semibold">
                      <FileText
                        size={17}
                        className="shrink-0"
                        aria-hidden="true"
                      />
                      <span className="truncate">{doc.title}</span>
                    </div>
                    <p className="text-xs text-slate-600">
                      {doc.page_count} page(s) · {doc.concepts_total} concepts ·{" "}
                      {doc.concepts_completed} completed{doc.status === "processing" ? " · AI processing pending" : ""}
                    </p>
                    <div className="h-2 overflow-hidden rounded-full bg-slate-200" role="progressbar" aria-label={`Completion for ${doc.title}`} aria-valuemin={0} aria-valuemax={Math.max(1, doc.concepts_total)} aria-valuenow={doc.concepts_completed}>
                      <div className="ss-score-fill h-full rounded-full bg-blue-600" style={{width: `${doc.concepts_total ? 100*doc.concepts_completed/doc.concepts_total : 0}%`}} />
                    </div>
                    {doc.active_round_id && (
                      <span className="inline-block text-xs font-medium text-blue-700">
                        Investigation in progress
                      </span>
                    )}
                    </button>
                    <div className="flex justify-end border-t border-slate-200 px-3 py-2">
                      <button type="button" className="ss-delete-link" disabled={busy}
                        aria-label={`Delete lecture ${doc.title}`}
                        onClick={() => { setDeleteError(""); setDeleteTarget(doc); }}>
                        <Trash2 size={16} aria-hidden="true"/> Delete
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>
          <dialog ref={deleteDialog} className="ss-delete-dialog panel" aria-labelledby="delete-lecture-title"
            aria-describedby="delete-lecture-description" onCancel={e => {e.preventDefault(); if (!deleting) setDeleteTarget(null);}}>
            {deleteTarget && <div className="space-y-4">
              <div className="flex items-center gap-3">
                <span className="ss-delete-icon"><Trash2 size={24} aria-hidden="true"/></span>
                <h2 id="delete-lecture-title" className="text-xl font-bold">Delete this lecture?</h2>
              </div>
              <p className="break-words font-semibold">{deleteTarget.title}</p>
              <p id="delete-lecture-description" className="text-sm text-slate-600">This permanently removes the uploaded PDF (if any), all {deleteTarget.concepts_total} concepts, source notes, investigations and grades for this lecture. This cannot be undone.</p>
              {deleteError && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800">{deleteError}</p>}
              <div className="flex flex-wrap justify-end gap-2">
                <button type="button" data-delete-cancel className="secondary" disabled={deleting} onClick={() => setDeleteTarget(null)}>Keep lecture</button>
                <button type="button" className="ss-delete-confirm" disabled={deleting || busy} onClick={() => void confirmDelete()}>
                  {deleting ? <span className="ss-spinner" aria-hidden="true"/> : <Trash2 size={16} aria-hidden="true"/>}
                  {deleting ? "Deleting…" : "Delete permanently"}
                </button>
              </div>
            </div>}
          </dialog>

          {selected && (
            <section className="space-y-5">
              <h2 className="flex items-center gap-2 text-2xl font-bold">
                <BookOpen size={22} aria-hidden="true" />
                <span>Your case notebook</span>
              </h2>
              <p className="text-sm text-slate-600">
                Read the full study notes, check the evidence, then put your understanding to the test. You can edit notes or approve recovered drafts before investigating.
              </p>

              {uploadReport?.id === selected && uploadReport.processing && <LectureProgress progress={uploadReport.processing} running={advancing} pausing={pausing} disabled={busy || sourceLoading} onResume={() => void mutate(() => processLecture(selected))} onLocal={() => void mutate(() => processLecture(selected, true))} onPause={() => {pauseRequested.current = true; setPausing(true);}}/>}
              {uploadReport?.id === selected && <div className="panel ss-enter space-y-4 text-sm">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div><h3 className="text-lg font-bold text-slate-900">Extraction report</h3>
                    <p className="mt-1 text-slate-600">{uploadReport.passages_extracted} source passages · {uploadReport.ocr_pages.length} OCR pages · {uploadReport.vision_pages.length} vision pages{uploadReport.paddleocr_pages != null ? ` · ${uploadReport.paddleocr_pages.length} PaddleOCR pages` : ""}</p></div>
                  <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-semibold">{uploadReport.extraction_mode === "ai" ? "AI extraction requested" : uploadReport.extraction_mode === "manual" ? "Manual mode" : "Earlier lecture"}</span>
                </div>
                {uploadReport.ai_concepts != null && <div className="grid gap-2 sm:grid-cols-3">
                  <div className="rounded-xl bg-blue-50 p-3"><p className="text-xs font-semibold text-blue-800">{uploadReport.processing?.local_grouping ? "Mapped concepts" : "AI concepts"}</p><p className="text-2xl font-extrabold text-blue-900">{uploadReport.ai_concepts}</p></div>
                  <div className="rounded-xl bg-slate-100 p-3"><p className="text-xs font-semibold text-slate-700">Concepts created for review</p><p className="text-2xl font-extrabold">{uploadReport.ai_review_concepts ?? 0}</p></div>
                  <div className="rounded-xl bg-amber-50 p-3"><p className="text-xs font-semibold text-amber-900">Manual drafts</p><p className="text-2xl font-extrabold text-amber-900">{uploadReport.manual_drafts ?? 0}</p></div>
                </div>}
                {((uploadReport.pending_passage_ids?.length ?? 0) > 0 || concepts.some(c => !c.is_approved && c.title.startsWith("Manual review"))) && <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-amber-950">
                  <p className="font-bold">Some source material is awaiting AI generation.</p>
                  <p className="mt-1">Retry from saved passages without uploading again. Saved edits and investigation history are preserved; save any unsaved edits first.</p>
                  <button type="button" className="action mt-3" disabled={busy || sourceLoading} onClick={retryConcepts}>{retrying ? <span className="ss-spinner" aria-hidden="true"/> : <RotateCw size={16}/>} {retrying ? "Retrying AI…" : "Retry AI concepts"}</button>
                </div>}
                {uploadReport.warnings.length > 0 && <details className="rounded-lg bg-slate-50 p-3 text-slate-800"><summary className="cursor-pointer font-semibold">{uploadReport.warnings.length} extraction and retry notices</summary><ul className="mt-2 list-disc pl-5">{uploadReport.warnings.map((w, i) => <li key={i}>{w}</li>)}</ul></details>}
              </div>}
              {hasPdf && <button type="button" className="secondary" disabled={busy} onClick={() => void mutate(async () => {
                const blob = await workspaceApi.originalPdf(selected);
                const url = URL.createObjectURL(blob);
                const link = document.createElement("a");
                link.href = url; link.download = "lecture.pdf"; link.click();
                window.setTimeout(() => URL.revokeObjectURL(url), 1000);
              })}>Download original PDF to verify evidence</button>}
              <div className="flex flex-wrap gap-2"><input className="input flex-1 min-w-[180px]" aria-label="Search concepts" placeholder="Search concepts…" value={query} onChange={e => setQuery(e.target.value)}/><select className="rounded-xl border border-slate-200 bg-white px-3 py-2" aria-label="Filter concepts" value={conceptFilter} onChange={e => setConceptFilter(e.target.value)}><option value="all">All concepts</option><option value="draft">Needs approval</option><option value="not_started">Not started</option><option value="completed">Completed</option><option value="applied">Applied</option></select></div>
              <p className="text-sm text-slate-600">{visibleConcepts.length} of {concepts.length} concepts · Each topic brings its supporting pages together.</p>
              {sourceLoading ? <div className="panel" role="status">Loading lecture evidence…</div> : visibleConcepts.length === 0 ? (
                <div className="panel">{concepts.length ? "No concepts match your filters." : uploadReport?.processing && uploadReport.processing.phase !== "complete" ? "Your case notebook is being prepared. Resume processing above if it is paused." : "No concepts loaded yet."}</div>
              ) : (
                <div className="grid items-start gap-4">
                  {visibleConcepts.map((c) => (
                    <ConceptCard
                      key={c.concept_id}
                      concept={c}
                      passages={passages}
                      onSave={saveConcept}
                      onStart={startRound}
                      onExplain={explainConcept}
                      busy={busy}
                    />
                  ))}
                </div>
              )}

              <details className="panel">
                <summary className="flex cursor-pointer items-center gap-2 font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500">
                  <CheckCircle2 size={18} aria-hidden="true" />
                  <span>
                    Extracted source preview ({passages.length} passages)
                  </span>
                </summary>
                <label className="mt-3 block text-sm">Filter by page <select className="ml-2 rounded-lg border p-2" value={sourcePage} onChange={e => setSourcePage(e.target.value)}><option value="all">All pages</option>{Array.from(new Set(passages.map(p => p.page))).sort((a,b)=>a-b).map(p => <option key={p} value={p}>Page {p}</option>)}</select></label>
                <div className="mt-4 max-h-96 space-y-3 overflow-y-auto">
                  {passages.filter(p => sourcePage === "all" || String(p.page) === sourcePage).map((p) => (
                    <article
                      key={p.passage_id}
                      className="border-l-4 border-blue-300 pl-3"
                    >
                      <h3 className="mb-1 text-xs font-bold text-blue-700">
                        Page {p.page}
                      </h3>
                      <p className="whitespace-pre-wrap break-words text-sm text-slate-700">
                        <MathNotes text={p.text}/>
                      </p>
                    </article>
                  ))}
                </div>
              </details>
            </section>
          )}

          <footer className="text-sm text-slate-600">
            Signed in as {email}. Uploaded material and rounds are scoped to
            your account.
          </footer>
        </>
      )}
    </main>
  );
}
