"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  FileText,
  UploadCloud,
  BookOpen,
  CheckCircle2,
  ArrowRight,
  LogOut,
  RotateCw,
} from "lucide-react";
import { createClient } from "@/lib/supabase/client";
import { dataMode, workspaceApi, type DocumentSummary } from "@/lib/api";
import type { ConceptItem, SourcePassage } from "@/types/contracts";

function ConceptCard({
  concept,
  onSave,
  onStart,
  busy,
}: {
  concept: ConceptItem;
  onSave: (
    id: string,
    title: string,
    summary: string,
    approved: boolean,
  ) => Promise<void>;
  onStart: (concept: ConceptItem) => Promise<void>;
  busy: boolean;
}) {
  const [title, setTitle] = useState(concept.title);
  const [summary, setSummary] = useState(concept.summary);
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
    <article className="panel min-w-0 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-semibold uppercase tracking-wide text-blue-700">
          {concept.status.replace("_", " ")}
        </span>
        <span className="text-xs text-slate-600">
          {concept.page_numbers.map((p) => `Page ${p}`).join(", ")}
        </span>
      </div>

      <label className="block text-sm font-medium text-ink">
        Concept title
        <input
          aria-label="Concept title"
          value={title}
          maxLength={250}
          onChange={(e) => setTitle(e.target.value)}
          className="input mt-1"
        />
      </label>

      <label className="block text-sm font-medium text-ink">
        Source-grounded summary
        <textarea
          aria-label="Concept summary"
          value={summary}
          rows={3}
          maxLength={10000}
          onChange={(e) => setSummary(e.target.value)}
          className="input mt-1"
        />
      </label>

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
          Manual source draft; AI extraction is not enabled. Edit and approve it
          yourself.
        </p>
      )}

      <div className="flex flex-wrap gap-2 pt-1">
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
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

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
      return;
    }
    let active = true;
    setError("");
    void Promise.all([
      workspaceApi.concepts(selected),
      workspaceApi.passages(selected),
    ])
      .then(([result, sourceRows]) => {
        if (active) {
          setConcepts(result.concepts);
          setPassages(sourceRows);
        }
      })
      .catch((e) => {
        if (active) setError(e.message);
      });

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

  const upload = (event: FormEvent) => {
    event.preventDefault();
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
      await loadDocs();
      setSelected(doc.document_id);
      setTitle("");
      setFile(null);
      setRawText("");
      setSuccess(
        `Saved ${doc.title}. Review the source passages and concepts below.`,
      );
    });
  };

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
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div className="min-w-0">
          <p className="text-sm font-bold uppercase tracking-widest text-blue-700">
            Study Suspects
          </p>
          <h1 className="mt-2 break-words text-3xl font-bold md:text-4xl">
            Your study workspace
          </h1>
          <p className="mt-2 text-slate-600">
            Upload a lecture, review the concepts, and investigate reasoning.
          </p>
        </div>
        {email && (
          <button
            type="button"
            className="secondary inline-flex items-center gap-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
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
              <div key={item.label} className="panel">
                <p className="text-sm text-slate-600">{item.label}</p>
                <p className="mt-2 text-3xl font-bold">{item.count}</p>
              </div>
            ))}
          </section>

          <section className="panel space-y-4">
            <div className="flex items-center gap-2">
              <UploadCloud size={22} aria-hidden="true" />
              <h2 className="text-xl font-bold">Add lecture material</h2>
            </div>
            <p className="text-sm text-slate-600">
              Selectable-text PDFs up to 15 MB or typed notes.
              Scanned/image-only PDFs are outside this release.
            </p>
            <form className="space-y-3" onSubmit={upload}>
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

              <button
                type="submit"
                className="action inline-flex items-center gap-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
                disabled={busy}
              >
                <UploadCloud size={18} aria-hidden="true" />
                <span>{busy ? "Working…" : "Extract and save"}</span>
              </button>
            </form>
          </section>

          <section className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-2xl font-bold">Your lectures</h2>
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
                  <button
                    key={doc.document_id}
                    type="button"
                    onClick={() => setSelected(doc.document_id)}
                    className={`min-w-0 space-y-2 rounded-xl border p-4 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 ${
                      selected === doc.document_id
                        ? "border-blue-600 bg-blue-50"
                        : "border-slate-200 bg-white hover:border-blue-300"
                    }`}
                  >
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
                      {doc.concepts_completed} completed
                    </p>
                    {doc.active_round_id && (
                      <span className="inline-block text-xs font-medium text-blue-700">
                        Investigation in progress
                      </span>
                    )}
                  </button>
                ))}
              </div>
            )}
          </section>

          {selected && (
            <section className="space-y-5">
              <h2 className="flex items-center gap-2 text-2xl font-bold">
                <BookOpen size={22} aria-hidden="true" />
                <span>Concept review</span>
              </h2>
              <p className="text-sm text-slate-600">
                Select your lecture above; edit draft concepts to match your
                source, approve, then begin a round. Completion and application
                are tracked separately.
              </p>

              {concepts.length === 0 ? (
                <div className="panel">No concepts loaded yet.</div>
              ) : (
                <div className="grid gap-4 md:grid-cols-2">
                  {concepts.map((c) => (
                    <ConceptCard
                      key={c.concept_id}
                      concept={c}
                      onSave={saveConcept}
                      onStart={startRound}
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
                <div className="mt-4 max-h-96 space-y-3 overflow-y-auto">
                  {passages.map((p) => (
                    <article
                      key={p.passage_id}
                      className="border-l-4 border-blue-300 pl-3"
                    >
                      <h3 className="mb-1 text-xs font-bold text-blue-700">
                        Page {p.page}
                      </h3>
                      <p className="whitespace-pre-wrap break-words text-sm text-slate-700">
                        {p.text}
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
