"use client";

import { useCallback, useEffect, useState, useRef, type FormEvent } from "react";
import Link from "next/link";
import { MathNotes } from "@/components/MathNotes";
import { LectureProgress } from "@/components/workspace/LectureProgress";
import { friendlyLectureNotice } from "@/lib/lecture-copy";
import { Skyline } from "@/components/CaseArt";
import { Recall } from "@/components/workspace/Recall";
import { Folder, ChevronDown, Target, Trophy, Plus, X, Search, ArrowDown } from "lucide-react";
import { useRouter } from "next/navigation";
import {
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
  index,
  passages,
  onSave,
  onStart,
  onExplain,
  busy,
}: {
  index: number;
  concept: ConceptItem;
  passages: SourcePassage[];
  onSave: (id: string, title: string, summary: string, approved: boolean) => Promise<void>;
  onStart: (concept: ConceptItem) => Promise<void>;
  onExplain: (id: string) => Promise<void>;
  busy: boolean;
}) {
  const [title, setTitle] = useState(concept.title);
  const [summary, setSummary] = useState(concept.summary);
  const [expanded, setExpanded] = useState(false);
  const [editing, setEditing] = useState(false);
  const [explaining, setExplaining] = useState(false);
  const [starting, setStarting] = useState(false);
  const [caseNotice, setCaseNotice] = useState("");
  const [explanationNotice, setExplanationNotice] = useState("");
  const [approved, setApproved] = useState(concept.is_approved);

  useEffect(() => {
    setTitle(concept.title);
    setSummary(concept.summary);
    setApproved(concept.is_approved);
    setCaseNotice("");
    setExplanationNotice("");
  }, [concept.title, concept.summary, concept.is_approved]);

  const dirty = title !== concept.title || summary !== concept.summary || approved !== concept.is_approved;

  return (
    <article className="panel topic ss-enter">
      <h3>
        <button
          className="topic-toggle"
          aria-expanded={expanded}
          type="button"
          onClick={() => setExpanded(!expanded)}
        >
          <span className="topic-index">{String(index + 1).padStart(2, "0")}</span>
          <span className="min-w-0">
            <span className="topic-status">
              {concept.active_round_id
                ? "In progress"
                : !approved
                  ? "Needs approval"
                  : concept.status.replace("_", " ")}
              {dirty && " · Unsaved changes"}
            </span>
            <span className="topic-name">{title || "Untitled concept"}</span>
          </span>
          <span className="topic-pages">
            {concept.page_numbers.length
              ? concept.page_numbers.length === 1
                ? "Page " + concept.page_numbers[0]
                : concept.page_numbers.length + " pages"
              : "Notes"}
          </span>
          <ChevronDown size={19} />
        </button>
      </h3>
      {expanded && (
        <div className="topic-inside ss-enter flex flex-col gap-4">
          <div className="bar-row">
            <span className="text-sm text-slate-600 break-words">
              {concept.page_numbers.length > 0 && "Source · " + concept.page_numbers.join(", ")}
            </span>
            <button
              type="button"
              className="secondary !px-3 !py-2"
              aria-expanded={editing}
              onClick={() => setEditing((v) => !v)}
            >
              {editing ? "Read notes" : "Edit notes"}
            </button>
          </div>
          {editing ? (
            <div className="space-y-3 ss-enter">
              <label className="block text-sm font-semibold text-ink">
                Concept title
                <input
                  value={title}
                  maxLength={250}
                  onChange={(e) => setTitle(e.target.value)}
                  className="input mt-1"
                />
              </label>
              <label className="block text-sm font-semibold text-ink">
                Source-grounded study notes
                <textarea
                  value={summary}
                  rows={Math.min(24, Math.max(8, Math.ceil(summary.length / 85)))}
                  maxLength={100000}
                  onChange={(e) => setSummary(e.target.value)}
                  className="input mt-1 leading-7"
                />
              </label>
            </div>
          ) : (
            <div className="ss-notebook">
              <div className="ss-note-top">
                <span>{concept.source_first ? "Source-first study material" : "Study notes"}</span>
                <span>{summary.trim() ? summary.trim().split(/\s+/).length : 0} words</span>
              </div>
              {passages.some((p) => p.math_uncertain && concept.source_passage_ids.includes(p.passage_id)) && (
                <p className="m-3 rounded-lg border border-amber-300 px-3 py-2 text-sm text-ink">
                  Some equations may have lost their formatting during extraction. Check the original PDF for the exact mathematical notation.
                </p>
              )}
              <div className="ss-note-text whitespace-pre-wrap break-words">
                <MathNotes
                  text={summary || "No notes yet. Edit this concept to add notes from the source."}
                />
              </div>
            </div>
          )}
          {concept.source_first && (
            <section
              className="rounded-xl border border-blue-200 bg-slate-50 p-4 space-y-3"
              aria-label="Optional AI explanation"
            >
              <div className="flex items-center gap-2 text-sm font-bold text-blue-800">
                <Sparkles size={18} aria-hidden="true" /> Explain this topic with AI
              </div>
              <p className="text-xs text-slate-600">
                The original material is already available. Generate a source-based explanation only when you
                need it. Each part is saved separately.
              </p>
              {concept.explanation?.parts.map((part, i) => (
                <div key={i} className="ss-enter border-l-2 border-blue-300 pl-3 space-y-1">
                  <p className="text-xs font-semibold text-blue-700">
                    Part {i + 1} · PDF pages {part.pages.join(", ")}
                  </p>
                  <div className="whitespace-pre-wrap break-words text-sm">
                    <MathNotes text={part.text} />
                  </div>
                </div>
              ))}
              {concept.explanation && (
                <p className="text-xs text-slate-600">
                  {concept.explanation.parts.length}/{concept.explanation.total} explanation parts saved.
                  Verify AI interpretations against the source.
                </p>
              )}
              {(!concept.explanation || concept.explanation.parts.length < concept.explanation.total) && (
                <button
                  type="button"
                  className="secondary"
                  disabled={busy || dirty || explaining}
                  onClick={() => {
                    setExplanationNotice("");
                    setExplaining(true);
                    void onExplain(concept.concept_id)
                      .catch((e: unknown) => setExplanationNotice(
                        e instanceof Error ? e.message : "The explanation is not available yet. Your study notes are still available."))
                      .finally(() => setExplaining(false));
                  }}
                >
                  {explaining ? <span className="ss-spinner" aria-hidden="true" /> : <Sparkles size={16} />}{" "}
                  {explaining
                    ? "Explaining…"
                    : concept.explanation
                      ? "Explain next section"
                      : explanationNotice ? "Retry explanation" : "Generate explanation"}
                </button>
              )}
              {explanationNotice && (
                <p role="status" className="text-sm text-slate-600">{explanationNotice} You can continue reading the source below.</p>
              )}
              <p className="text-xs text-slate-600">
                Long topics use a bounded selection of evidence for each investigation. Full source material
                remains here.
              </p>
            </section>
          )}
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
              This topic is a draft based on your saved lecture. Prepare more topics from the
              lecture report, or edit and approve it yourself.
            </p>
          )}

          <details className="rounded-xl border border-slate-200 bg-slate-50 p-3">
            <summary className="cursor-pointer text-sm font-semibold text-blue-800">
              {concept.source_first ? "Full source material" : "Inspect evidence"} (
              {concept.source_passage_ids.length})
            </summary>
            <div className="mt-3 max-h-64 space-y-3 overflow-y-auto">
              {passages
                .filter((p) => concept.source_passage_ids.includes(p.passage_id))
                .map((p) => (
                  <div key={p.passage_id} className="border-l-2 border-blue-300 pl-3">
                    <p className="text-xs font-bold text-blue-700">Page {p.page}</p>
                    <p className="whitespace-pre-wrap break-words text-sm text-slate-700">
                      <MathNotes text={p.text} />
                    </p>
                  </div>
                ))}
            </div>
          </details>
          <div className="mt-auto flex flex-wrap gap-2 pt-1">
            <button
              type="button"
              className="secondary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
              disabled={busy || !dirty || !title.trim()}
              onClick={() => void onSave(concept.concept_id, title, summary, approved)}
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
                disabled={busy || starting || !approved || dirty}
                aria-busy={starting}
                onClick={() => {
                  setCaseNotice("");
                  setStarting(true);
                  void onStart(concept)
                    .catch((e: unknown) => setCaseNotice(
                      e instanceof Error ? e.message : "The investigation is not available yet. Your notes are saved."))
                    .finally(() => setStarting(false));
                }}
              >
                <span>{starting ? "Preparing and checking your investigation…" : caseNotice ? "Retry investigation" : "Start investigation"}</span>
                {starting ? <span className="ss-spinner" aria-hidden="true" /> : <ArrowRight className="inline" size={16} aria-hidden="true" />}
              </button>
            )}
          </div>
          {caseNotice && (
            <p role="status" className="text-sm text-slate-600">{caseNotice} You can keep studying this topic or open another one.</p>
          )}
        </div>
      )}
    </article>
  );
}

function remember(id: string) {
  try {
    sessionStorage.setItem("ss-last-lecture", id);
  } catch {
    /* Private browsing */
  }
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
  const [uploadReport, setUploadReport] = useState<(ExtractionReport & { id: string }) | null>(null);
  const [retrying, setRetrying] = useState(false);
  const [advancing, setAdvancing] = useState(false);
  const [pausing, setPausing] = useState(false);
  const pauseRequested = useRef(false);
  const [query, setQuery] = useState("");
  const [conceptFilter, setConceptFilter] = useState("all");
  const [sourcePage, setSourcePage] = useState("all");
  const [sourceLoading, setSourceLoading] = useState(false);
  const [hasPdf, setHasPdf] = useState(false);
  const [uploadOpen, setUploadOpen] = useState(false);
  useEffect(() => {
    if (!success) return;
    const timeout = window.setTimeout(() => setSuccess(""), 6000);
    return () => window.clearTimeout(timeout);
  }, [success]);
  const [lectureQuery, setLectureQuery] = useState("");
  const notebook = useRef<HTMLHeadingElement>(null);
  const jump = (id: string) => {
    setSelected(id);
    remember(id);
    requestAnimationFrame(() => {
      notebook.current?.focus({ preventScroll: true });
      notebook.current?.scrollIntoView({ block: "start" });
    });
  };
  const current = docs.find((d) => d.document_id === selected);
  const inProgress = current?.active_round_id || docs.find((d) => d.active_round_id)?.active_round_id;
  const shownDocs = docs.filter((doc) => doc.title.toLowerCase().includes(lectureQuery.toLowerCase().trim()));
  const [fileKey, setFileKey] = useState(0);
  const visibleConcepts = concepts.filter(
    (c) =>
      (conceptFilter === "all" ||
        (conceptFilter === "draft" ? !c.is_approved : c.status === conceptFilter)) &&
      `${c.title} ${c.summary}`.toLowerCase().includes(query.toLowerCase()),
  );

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
    let recent = "";
    try {
      recent = sessionStorage.getItem("ss-last-lecture") || "";
    } catch {
      /* Private browsing */
    }
    setSelected((old) =>
      old && rows.some((d) => d.document_id === old)
        ? old
        : rows.find((d) => d.document_id === recent)?.document_id || rows[0]?.document_id || "",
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
      !(process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY || process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY)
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
    void Promise.all([workspaceApi.concepts(selected), workspaceApi.passages(selected)])
      .then(([result, sourceRows]) => {
        if (active) {
          setConcepts(result.concepts);
          setPassages(sourceRows);
          setHasPdf(Boolean(result.has_pdf));
          const report = result.extraction_report;
          setUploadReport(report ? { ...report, id: selected } : null);
        }
      })
      .catch((e) => {
        if (active) setError(e.message);
      })
      .finally(() => {
        if (active) setSourceLoading(false);
      });

    return () => {
      active = false;
    };
  }, [selected, email]);

  const mutate = async (work: () => Promise<void>, localError = false) => {
    setBusy(true);
    setError("");
    setSuccess("");
    try {
      await work();
    } catch (e) {
      if (localError) throw e;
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
        setUploadReport(result.extraction_report ? { ...result.extraction_report, id } : null);
        const progress = result.extraction_report?.processing;
        if (!progress || progress.phase === "complete") break;
        if (progress.error) {
          const wait = progress.retry_at ? Math.max(0, Date.parse(progress.retry_at) - Date.now()) : Infinity;
          if (wait > 70000 || rateWaits >= 3) break;
          rateWaits++;
          const until = Date.now() + wait + 250;
          while (!pauseRequested.current && Date.now() < until) {
            await new Promise((resolve) => setTimeout(resolve, 500));
          }
          continue;
        }
        rateWaits = 0;
        // Let the UI paint between checkpoints; the provider's cooldown is
        // honored server-side, not by an unbounded request retry loop.
        const until = progress.poll_at
          ? Math.max(Date.now() + 250, Date.parse(progress.poll_at) + 200)
          : Date.now() + 250;
        while (!pauseRequested.current && Date.now() < until) {
          await new Promise((resolve) => setTimeout(resolve, Math.min(500, Math.max(0, until - Date.now()))));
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
        if (file.size > 15 * 1024 * 1024) throw new Error("PDF exceeds the 15 MB limit.");
        body.append("file", file);
      } else {
        if (rawText.trim().length < 80) throw new Error("Provide at least 80 characters of notes.");
        body.append("raw_text", rawText);
      }
      if (title.trim()) body.append("title", title.trim());
      const doc = await workspaceApi.upload(body);
      setUploadReport({ ...doc, id: doc.document_id });
      await loadDocs();
      setUploadOpen(false);
      setLectureQuery("");
      jump(doc.document_id);
      setTitle("");
      setFile(null);
      setFileKey((k) => k + 1);
      setRawText("");
      if (doc.status === "processing") {
        setUploading(false);
        setSuccess("Lecture saved! Let’s find the key ideas.");
        await processLecture(doc.document_id);
      } else {
        setSuccess(
          `Saved ${doc.title}: ${doc.page_count} pages, ${doc.ai_concepts ?? doc.concepts_extracted} study topics, ${doc.manual_drafts ?? 0} drafts. Open your notebook to get started.`,
        );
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
      const remaining = docs.filter((d) => d.document_id !== target.document_id);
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
      setUploadReport(result.extraction_report ? { ...result.extraction_report, id: selected } : null);
      await loadDocs();
      setSuccess("AI retry finished. Check the updated concept list and extraction report.");
    }).finally(() => setRetrying(false));
  };

  const explainConcept = (id: string) =>
    mutate(async () => {
      const result = await workspaceApi.explainConcept(id);
      setConcepts((old) => old.map((c) => (c.concept_id === id ? result : c)));
    }, true);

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
      if (!concept.is_approved) throw new Error("Approve your concept before starting.");
      const { round_id } = await workspaceApi.startRound(concept.concept_id);
      remember(selected);
      router.push(`/investigate/${encodeURIComponent(round_id)}`);
    }, true);

  const signOut = () =>
    mutate(async () => {
      remember("");
      await createClient().auth.signOut();
      router.push("/login");
    });

  if (dataMode === "mock") {
    return (
      <main className="desk space-y-7">
        <header className="case-hero ss-enter">
          <div className="hero-copy">
            <div className="kicker">Practice desk</div>
            <h1>
              Ready, <em>Detective?</em>
            </h1>
            <p>Compare two stories, question the suspects and prove who got it wrong.</p>
            <Link className="gold-btn" href="/investigate/demo-tcp-handshake">
              Open demo round <ArrowRight size={18} />
            </Link>
          </div>
          <Skyline />
        </header>
        <div className="bar-row">
          <h2>Practice cases</h2>
          <Link href="/login" className="secondary">
            Try the warm-up
          </Link>
        </div>
        <div className="folder-grid">
          {[
            ["demo-tcp-handshake", "TCP 3-Way Handshake"],
            ["lecture1-overloading-overriding", "Overloading vs. Overriding"],
          ].map(([id, label], i) => (
            <Link className="folder-card ss-enter" href={`/investigate/${id}`} key={id}>
              <span className="folder-meta">
                <Folder size={22} fill="currentColor" /> Case 0{i + 1}
              </span>
              <strong>{label}</strong>
              <span>3 questions · 6 marks</span>
              <ArrowRight size={18} />
            </Link>
          ))}
        </div>
        <p className="text-sm text-slate-600">
          Offline demo with sample responses and illustrative scoring. Lecture uploads require live mode.
        </p>
      </main>
    );
  }

  return (
    <main className="desk space-y-7">
      <header className="case-hero ss-enter">
        <div className="hero-copy">
          <div className="kicker">
            <span className="signal" /> {email ? "Investigation HQ" : "Study Suspects"}
          </div>
          <h1>
            Ready,{" "}
            <em>
              Detective?
              <svg aria-hidden="true" viewBox="0 0 230 14" preserveAspectRatio="none">
                <path pathLength="1" d="M3 11Q73 0 226 6M83 11L196 10" />
              </svg>
            </em>
          </h1>
          <p>
            {email && docs.length
              ? "Pick up a case or turn a new lecture into your next investigation."
              : "Two suspects. One misconception. Turn your lectures into cases you can solve."}
          </p>
          {email && (
            <div className="hero-actions">
              <button
                className="gold-btn"
                disabled={busy}
                aria-expanded={uploadOpen || !docs.length}
                onClick={() => {
                  if (docs.length) setUploadOpen(!uploadOpen);
                  if (!uploadOpen || !docs.length)
                    requestAnimationFrame(() => {
                      const heading = document.getElementById("new-lecture");
                      heading?.focus({ preventScroll: true });
                      heading?.scrollIntoView({ block: "start" });
                    });
                }}
              >
                {uploadOpen ? <X size={18} /> : <Plus size={18} strokeWidth={3} />}
                {uploadOpen ? "Close upload" : "New lecture"}
              </button>
              {inProgress ? (
                <Link href={`/investigate/${encodeURIComponent(inProgress)}`}>
                  Resume case <ArrowRight size={17} />
                </Link>
              ) : (
                selected && (
                  <button disabled={busy} onClick={() => jump(selected)}>
                    Open notebook <ArrowDown size={16} />
                  </button>
                )
              )}
            </div>
          )}
          {!loading && !email && (
            <Link href="/login" className="gold-btn">
              Sign in <ArrowRight size={18} />
            </Link>
          )}
        </div>
        <Skyline />
      </header>

      {error && (
        <div
          role="alert"
          aria-live="assertive"
          className="desk-toast rounded-lg border border-red-200 bg-red-50 p-4 text-red-800"
        >
          <span>{error}</span>
          <button onClick={() => setError("")} aria-label="Dismiss alert">
            <X size={18} />
          </button>
        </div>
      )}

      {success && !error && (
        <div
          role="status"
          aria-live="polite"
          className="desk-toast rounded-lg border border-green-200 bg-green-50 p-4 text-green-800"
        >
          <span>{success}</span>
          <button onClick={() => setSuccess("")} aria-label="Dismiss message">
            <X size={18} />
          </button>
        </div>
      )}

      {loading || !authChecked ? (
        <div className="panel" role="status" aria-live="polite">
          Checking your session and loading documents…
        </div>
      ) : !email ? (
        <p className="text-center">Sign in to open your private lectures and saved cases.</p>
      ) : (
        <>
          <section className="desk-stats" aria-label="Your progress">
            {[
              { label: "Lectures", count: docs.length, Icon: Folder },
              {
                label: "Concepts solved",
                count: docs.reduce((n, d) => n + d.concepts_completed, 0),
                Icon: Target,
              },
              { label: "Applied", count: docs.reduce((n, d) => n + d.concepts_applied, 0), Icon: Trophy },
            ].map(({ label, count, Icon }) => (
              <div key={label}>
                <i>
                  <Icon size={20} />
                </i>
                <strong key={count} className="ss-enter">
                  {count}
                </strong>
                <span>{label}</span>
              </div>
            ))}
          </section>
          <section hidden={!uploadOpen && docs.length > 0} className="panel space-y-4 ss-enter">
            <div className="flex items-center gap-2">
              <UploadCloud size={22} aria-hidden="true" />
              <h2 id="new-lecture" tabIndex={-1} className="text-xl font-bold">
                Open a new case
              </h2>
              {!!docs.length && (
                <button
                  type="button"
                  className="icon-btn ml-auto"
                  aria-label="Hide upload form"
                  onClick={() => setUploadOpen(false)}
                >
                  <X size={17} />
                </button>
              )}
            </div>
            <p className="text-sm text-slate-600">
              Upload a PDF (up to 15 MB and 80 pages) or paste your notes. Our document-reading and AI services may
              process your PDF, text or page images to prepare your notebook. Only share material you have
              permission to use.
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
                  <label
                    className="drop-zone"
                    onDragOver={(e) => e.preventDefault()}
                    onDrop={(e) => {
                      e.preventDefault();
                      if (uploading || busy) return;
                      const pdf = e.dataTransfer.files[0];
                      if (!pdf || !/\.pdf$/i.test(pdf.name)) {
                        setError("Choose a PDF file.");
                        return;
                      }
                      setError("");
                      setFile(pdf);
                      setFileKey((k) => k + 1);
                    }}
                  >
                    <UploadCloud size={32} />
                    <span>
                      Drop a PDF here or <u>browse files</u>
                    </span>
                    <input
                      key={fileKey}
                      type="file"
                      accept=".pdf,application/pdf"
                      aria-label="Upload PDF"
                      onChange={(e) => setFile(e.target.files?.[0] || null)}
                      className="sr-only"
                    />
                  </label>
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

                {source === "pdf" && file && (
                  <p className="rounded-lg bg-blue-50 p-3 text-sm text-blue-900 break-all">
                    {file.name} · {(file.size / 1024 / 1024).toFixed(2)} MB
                  </p>
                )}
              </fieldset>
              <button
                type="submit"
                className="action inline-flex items-center gap-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
                disabled={busy}
              >
                {uploading ? (
                  <span className="ss-spinner" aria-hidden="true" />
                ) : (
                  <UploadCloud size={18} aria-hidden="true" />
                )}
                <span>{uploading ? "Saving lecture and extracting source text…" : "Extract and save"}</span>
              </button>
              {uploading && (
                <div role="status" className="rounded-xl bg-blue-50 p-4 text-sm text-blue-900">
                  <div className="ss-indeterminate mb-3 h-1.5 overflow-hidden rounded-full bg-blue-200" />{" "}
                  <span className="ss-loading-clue">
                    Collecting clues<span aria-hidden="true">…</span>
                  </span>{" "}
                  Reading your pages and saving source material. Smart processing continues in resumable
                  steps.
                </div>
              )}
            </form>
          </section>

          <section className="space-y-4">
            <div className="bar-row">
              <h2 ref={lectureHeading} tabIndex={-1}>
                Your lectures
              </h2>
              <div className="flex items-center gap-2">
                {!!docs.length && (
                  <label className="finder">
                    <Search size={17} />
                    <input
                      aria-label="Search lectures"
                      placeholder="Search lectures"
                      type="search"
                      value={lectureQuery}
                      onChange={(e) => setLectureQuery(e.target.value)}
                    />
                  </label>
                )}
                <button
                  className="icon-btn"
                  aria-label="Refresh lectures"
                  title="Refresh lectures"
                  disabled={busy}
                  onClick={() => void mutate(loadDocs)}
                >
                  <RotateCw size={17} />
                </button>
              </div>
            </div>
            {!shownDocs.length && (
              <p className="text-sm text-slate-600">
                {docs.length
                  ? "No lectures match your search."
                  : "Add your first lecture above to start a case."}
              </p>
            )}
            <div className="folder-grid">
              {shownDocs.map((doc, i) => {
                const total = doc.concepts_total;
                const done = doc.concepts_completed;
                return (
                  <article
                    key={doc.document_id}
                    data-tone={docs.indexOf(doc) % 3}
                    data-current={selected === doc.document_id}
                    className="folder-card ss-enter"
                    style={{ animationDelay: `${Math.min(i, 5) * 55}ms` }}
                  >
                    <button
                      className="folder-select"
                      disabled={busy}
                      aria-pressed={selected === doc.document_id}
                      onClick={() => jump(doc.document_id)}
                    >
                      <span className="folder-meta">
                        <Folder size={21} fill="currentColor" />{" "}
                        {doc.active_round_id
                          ? "In progress"
                          : doc.status === "processing"
                            ? "Processing"
                            : total > 0 && done >= total
                              ? "Solved"
                              : doc.page_count + " " + (doc.page_count === 1 ? "page" : "pages")}
                      </span>
                      <strong>{doc.title}</strong>
                      <span className="bar-row">
                        <span>
                          {done} / {total} concepts solved
                        </span>
                        <ArrowRight size={17} />
                      </span>
                      <span
                        className="track"
                        role="progressbar"
                        aria-label={`Completion for ${doc.title}`}
                        aria-valuemin={0}
                        aria-valuemax={Math.max(1, total)}
                        aria-valuenow={done}
                      >
                        <i
                          className="ss-score-fill"
                          style={{ width: `${total ? (100 * done) / total : 0}%` }}
                        />
                      </span>
                    </button>
                    <button
                      type="button"
                      className="ss-delete-link"
                      disabled={busy}
                      title="Delete lecture"
                      aria-label={`Delete lecture ${doc.title}`}
                      onClick={() => {
                        setDeleteError("");
                        setDeleteTarget(doc);
                      }}
                    >
                      <Trash2 size={16} aria-hidden="true" />
                    </button>
                  </article>
                );
              })}
            </div>
          </section>
          <dialog
            ref={deleteDialog}
            className="ss-delete-dialog panel"
            aria-labelledby="delete-lecture-title"
            aria-describedby="delete-lecture-description"
            onCancel={(e) => {
              e.preventDefault();
              if (!deleting) setDeleteTarget(null);
            }}
          >
            {deleteTarget && (
              <div className="space-y-4">
                <div className="flex items-center gap-3">
                  <span className="ss-delete-icon">
                    <Trash2 size={24} aria-hidden="true" />
                  </span>
                  <h2 id="delete-lecture-title" className="text-xl font-bold">
                    Delete this lecture?
                  </h2>
                </div>
                <p className="break-words font-semibold">{deleteTarget.title}</p>
                <p id="delete-lecture-description" className="text-sm text-slate-600">
                  This permanently removes the uploaded PDF (if any), all {deleteTarget.concepts_total}{" "}
                  concepts, source notes, investigations and grades for this lecture. This cannot be undone.
                </p>
                {deleteError && (
                  <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800">
                    {deleteError}
                  </p>
                )}
                <div className="flex flex-wrap justify-end gap-2">
                  <button
                    type="button"
                    data-delete-cancel
                    className="secondary"
                    disabled={deleting}
                    onClick={() => setDeleteTarget(null)}
                  >
                    Keep lecture
                  </button>
                  <button
                    type="button"
                    className="ss-delete-confirm"
                    disabled={deleting || busy}
                    onClick={() => void confirmDelete()}
                  >
                    {deleting ? (
                      <span className="ss-spinner" aria-hidden="true" />
                    ) : (
                      <Trash2 size={16} aria-hidden="true" />
                    )}
                    {deleting ? "Deleting…" : "Delete permanently"}
                  </button>
                </div>
              </div>
            )}
          </dialog>

          {selected && (
            <section className="book-area space-y-4">
              <div className="bar-row">
                <div className="min-w-0">
                  <div className="kicker flex items-center gap-2">
                    <BookOpen size={16} /> Case notebook
                  </div>
                  <h2 className="mt-1 break-words" tabIndex={-1} ref={notebook}>
                    {current?.title}
                  </h2>
                </div>
                {!sourceLoading && !!concepts.length && <Recall concepts={visibleConcepts} />}
              </div>
              {uploadReport?.id === selected &&
                uploadReport.processing &&
                uploadReport.processing.phase !== "complete" && (
                  <LectureProgress
                    progress={uploadReport.processing}
                    running={advancing}
                    pausing={pausing}
                    disabled={busy || sourceLoading}
                    onResume={() => void mutate(() => processLecture(selected))}
                    onLocal={() => void mutate(() => processLecture(selected, true))}
                    onPause={() => {
                      pauseRequested.current = true;
                      setPausing(true);
                    }}
                  />
                )}
              {uploadReport?.id === selected && (
                <details
                  key={selected}
                  open={
                    !!uploadReport.pending_passage_ids?.length ||
                    !!uploadReport.manual_drafts ||
                    concepts.some((c) => !c.is_approved && c.title.startsWith("Manual review"))
                  }
                  className="extraction space-y-4 text-sm"
                >
                  <summary className="cursor-pointer font-semibold">
                    Notebook details · {uploadReport.passages_extracted} passages
                    {uploadReport.warnings.length > 0 && " · Read notes"}
                  </summary>
                  {uploadReport.processing?.phase === "complete" && (
                    <LectureProgress
                      progress={uploadReport.processing}
                      running={false}
                      pausing={false}
                      disabled
                      onResume={() => {}}
                      onLocal={() => {}}
                      onPause={() => {}}
                    />
                  )}
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <h3 className="text-lg font-bold text-slate-900">Your lecture at a glance</h3>
                      <p className="mt-1 text-slate-600">
                        {uploadReport.passages_extracted} saved passages · {new Set([
                          ...uploadReport.ocr_pages, ...uploadReport.vision_pages, ...(uploadReport.paddleocr_pages ?? [])
                        ]).size} image-based pages checked
                      </p>
                    </div>
                    <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-semibold">
                      {uploadReport.extraction_mode === "ai"
                        ? "Smart study notes"
                        : uploadReport.extraction_mode === "manual"
                          ? "Review your notes"
                          : "Earlier lecture"}
                    </span>
                  </div>
                  {uploadReport.ai_concepts != null && (
                    <div className="grid gap-2 sm:grid-cols-3">
                      <div className="rounded-xl bg-blue-50 p-3">
                        <p className="text-xs font-semibold text-blue-800">
                          Study topics
                        </p>
                        <p className="text-2xl font-extrabold text-blue-900">{uploadReport.ai_concepts}</p>
                      </div>
                      <div className="rounded-xl bg-slate-100 p-3">
                        <p className="text-xs font-semibold text-slate-700">Topics to review</p>
                        <p className="text-2xl font-extrabold">{uploadReport.ai_review_concepts ?? 0}</p>
                      </div>
                      <div className="rounded-xl bg-amber-50 p-3">
                        <p className="text-xs font-semibold text-amber-900">Notes to finish</p>
                        <p className="text-2xl font-extrabold text-amber-900">
                          {uploadReport.manual_drafts ?? 0}
                        </p>
                      </div>
                    </div>
                  )}
                  {((uploadReport.pending_passage_ids?.length ?? 0) > 0 ||
                    concepts.some((c) => !c.is_approved && c.title.startsWith("Manual review"))) && (
                    <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-amber-950">
                      <p className="font-bold">A few topics still need your attention.</p>
                      <p className="mt-1">
                        Retry from saved passages without uploading again. Saved edits and investigation
                        history are preserved; save any unsaved edits first.
                      </p>
                      <button
                        type="button"
                        className="action mt-3"
                        disabled={busy || sourceLoading}
                        onClick={retryConcepts}
                      >
                        {retrying ? (
                          <span className="ss-spinner" aria-hidden="true" />
                        ) : (
                          <RotateCw size={16} />
                        )}{" "}
                        {retrying ? "Preparing topics…" : "Prepare remaining topics"}
                      </button>
                    </div>
                  )}
                  {uploadReport.warnings.length > 0 && (
                    <details className="rounded-lg bg-slate-50 p-3 text-slate-800">
                      <summary className="cursor-pointer font-semibold">
                        {uploadReport.warnings.length} notes about your lecture
                      </summary>
                      <ul className="mt-2 list-disc pl-5">
                        {uploadReport.warnings.map((w, i) => (
                          <li key={i}>{friendlyLectureNotice(w)}</li>
                        ))}
                      </ul>
                    </details>
                  )}
                </details>
              )}
              {hasPdf && (
                <button
                  type="button"
                  className="download-link"
                  disabled={busy}
                  onClick={() =>
                    void mutate(async () => {
                      const blob = await workspaceApi.originalPdf(selected);
                      const url = URL.createObjectURL(blob);
                      const link = document.createElement("a");
                      link.href = url;
                      link.download = "lecture.pdf";
                      link.click();
                      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
                    })
                  }
                >
                  Download original PDF
                </button>
              )}
              <div className="flex flex-wrap gap-2">
                <input
                  className="input flex-1 min-w-[180px]"
                  aria-label="Search concepts"
                  placeholder="Search concepts…"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                />
                <select
                  className="rounded-xl border border-slate-200 bg-white px-3 py-2"
                  aria-label="Filter concepts"
                  value={conceptFilter}
                  onChange={(e) => setConceptFilter(e.target.value)}
                >
                  <option value="all">All concepts</option>
                  <option value="draft">Needs approval</option>
                  <option value="not_started">Not started</option>
                  <option value="completed">Completed</option>
                  <option value="applied">Applied</option>
                </select>
              </div>
              <p className="text-sm text-slate-600">
                {visibleConcepts.length} of {concepts.length} concepts · Open a topic to study or investigate.
                Quick recall uses approved, saved notes in this list.
              </p>
              {sourceLoading ? (
                <div className="panel" role="status">
                  Loading lecture evidence…
                </div>
              ) : visibleConcepts.length === 0 ? (
                <div className="panel">
                  {concepts.length
                    ? "No concepts match your filters."
                    : uploadReport?.processing && uploadReport.processing.phase !== "complete"
                      ? "Your case notebook is being prepared. Resume processing above if it is paused."
                      : uploadReport?.processing?.phase === "complete" && uploadReport.processing.quality_review
                        ? "No reliable concepts were identified. Your original source is saved; try re-uploading when AI is available."
                        : "No concepts loaded yet."}
                </div>
              ) : (
                <div className="grid items-start gap-4">
                  {visibleConcepts.map((c) => (
                    <ConceptCard
                      key={c.concept_id}
                      index={concepts.indexOf(c)}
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
                  <span>Extracted source preview ({passages.length} passages)</span>
                </summary>
                <label className="mt-3 block text-sm">
                  Filter by page{" "}
                  <select
                    className="ml-2 rounded-lg border p-2"
                    value={sourcePage}
                    onChange={(e) => setSourcePage(e.target.value)}
                  >
                    <option value="all">All pages</option>
                    {Array.from(new Set(passages.map((p) => p.page)))
                      .sort((a, b) => a - b)
                      .map((p) => (
                        <option key={p} value={p}>
                          Page {p}
                        </option>
                      ))}
                  </select>
                </label>
                <div className="mt-4 max-h-96 space-y-3 overflow-y-auto">
                  {passages
                    .filter((p) => sourcePage === "all" || String(p.page) === sourcePage)
                    .map((p) => (
                      <article key={p.passage_id} className="border-l-4 border-blue-300 pl-3">
                        <h3 className="mb-1 text-xs font-bold text-blue-700">Page {p.page}</h3>
                        <p className="whitespace-pre-wrap break-words text-sm text-slate-700">
                          <MathNotes text={p.text} />
                        </p>
                      </article>
                    ))}
                </div>
              </details>
            </section>
          )}

          <footer className="bar-row text-sm text-slate-600">
            <span className="break-all">Signed in as {email}</span>
            <button className="secondary" disabled={busy} onClick={() => void signOut()}>
              <LogOut size={16} />
              Sign out
            </button>
          </footer>
        </>
      )}
    </main>
  );
}
