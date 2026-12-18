"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { Send, ScanSearch, ArrowLeft } from "lucide-react";
import { roundApi, dataMode } from "@/lib/api";
import { useRouter } from "next/navigation";
import { SourceDrawer } from "./SourceDrawer";
import { SuspectArena } from "./SuspectArena";
import { DiagnosisModal } from "./DiagnosisModal";
import { FeedbackReport } from "./FeedbackReport";

export function InvestigationClient({ roundId }: { roundId: string }) {
  const queryClient = useQueryClient();
  const router = useRouter();

  const [question, setQuestion] = useState("");
  const [ready, setReady] = useState(false);
  const [error, setError] = useState("");

  const requestKey = useRef({ question: "", key: "" });
  const askField = useRef<HTMLInputElement>(null);
  const [started, setStarted] = useState(false);
  const diagnoseBtnRef = useRef<HTMLButtonElement | null>(null);

  const query = useQuery({
    queryKey: ["round", roundId],
    queryFn: () => roundApi.get(roundId),
  });

  const refresh = () =>
    queryClient.invalidateQueries({
      queryKey: ["round", roundId],
    });

  const ask = useMutation({
    mutationFn: () => {
      if (requestKey.current.question !== question || !requestKey.current.key)
        requestKey.current = {
          question,
          key:
            crypto.randomUUID?.() ??
            Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) =>
              b.toString(16).padStart(2, "0"),
            ).join(""),
        };
      return roundApi.ask(roundId, { question }, requestKey.current.key);
    },
    onSuccess: async () => {
      requestKey.current = { question: "", key: "" };
      setQuestion("");
      setError("");
      await refresh();
      requestAnimationFrame(() => {
        const latest = document.querySelectorAll<HTMLElement>(".witness-card .turn:last-child");
        Array.from(latest)
          .find((el) => el.offsetWidth > 0)
          ?.scrollIntoView({ block: "center" });
      });
    },
    onMutate: () => setError(""),
    onError: (e: Error) => setError(e.message),
  });

  const submit = useMutation({
    mutationFn: (data: Parameters<typeof roundApi.submit>[1]) => roundApi.submit(roundId, data),
    onSuccess: async () => {
      await refresh();
      setReady(false);
      setError("");
    },
    onMutate: () => setError(""),
    onError: (e: Error) => setError(e.message),
  });

  const discard = useMutation({
    mutationFn: () => roundApi.discard(roundId),
    onSuccess: () => router.replace("/"),
    onError: (e: Error) => setError(e.message),
  });

  const dispute = useMutation({
    mutationFn: (data: Parameters<typeof roundApi.dispute>[1]) => roundApi.dispute(roundId, data),
    onError: (e: Error) => setError(e.message),
  });

  const closeDiagnosis = () => {
    setReady(false);
    requestAnimationFrame(() => {
      diagnoseBtnRef.current?.focus();
    });
  };

  useEffect(() => {
    if (!ready || submit.isPending) return;

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !document.querySelector("dialog[open],details[open]")) {
        setReady(false);
        requestAnimationFrame(() => {
          diagnoseBtnRef.current?.focus();
        });
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [ready, submit.isPending]);

  if (query.isPending) {
    return (
      <main className="mx-auto max-w-5xl px-4 py-16">
        <div role="status" aria-live="polite" className="panel flex items-center gap-3">
          <span className="h-3 w-3 animate-pulse rounded-full bg-royal" />
          <p className="font-medium text-muted">Loading investigation...</p>
        </div>
      </main>
    );
  }

  if (query.isError || !query.data) {
    return (
      <main className="mx-auto max-w-5xl px-4 py-16">
        <section className="panel space-y-4">
          <h1 className="text-xl font-bold text-ink">Investigation unavailable</h1>

          <p className="text-sm text-muted" role="alert" aria-live="assertive">
            {query.error?.message ?? "Round not found"}
          </p>

          <button
            type="button"
            className="secondary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
            onClick={() => void query.refetch()}
          >
            Try again
          </button>
        </section>
      </main>
    );
  }

  const data = query.data;
  const ended = data.state === "submitted";

  const title = data.concept_title.replace(/\s*[—–-]\s*Synthetic Demo$/i, "");

  return (
    <main className="desk investigation space-y-5">
      <header className="ss-enter">
        <div className="bar-row mb-4">
          <Link href="/" className="back-desk">
            <ArrowLeft size={16} />
            Workspace
          </Link>
          <span className="kicker">{ended ? "Case closed" : "Investigation active"}</span>
        </div>
        <div className="case-heading">
          <div className="min-w-0">
            <h1 className="break-words">{title}</h1>
            <p>
              {ended
                ? "Review the evidence and your marks."
                : "One classmate is mistaken. Compare their claims with the evidence."}
            </p>
          </div>
          {!ended && (
            <div className="flex flex-wrap items-center gap-5">
              <div>
                <div className="text-sm font-semibold">{data.questions_remaining} / 3 questions left</div>
                <div className="question-dots" aria-hidden="true">
                  {[0, 1, 2].map((i) => (
                    <i key={i} data-lit={i < data.questions_remaining} />
                  ))}
                </div>
              </div>
              <button
                ref={diagnoseBtnRef}
                type="button"
                disabled={ask.isPending || submit.isPending || discard.isPending}
                className="action"
                onClick={() => {
                  setStarted(true);
                  setReady(true);
                  requestAnimationFrame(() =>
                    document.getElementById("verdict")?.scrollIntoView({ block: "start" }),
                  );
                }}
              >
                <ScanSearch size={18} />
                Diagnose now
              </button>
              {dataMode !== "mock" && (
                <button type="button" className="secondary"
                  disabled={ask.isPending || submit.isPending || discard.isPending}
                  onClick={() => {
                    if (window.confirm("Discard this unfinished investigation and start a new one from the workspace? Your lecture and completed marks are kept.")) {
                      discard.mutate();
                    }
                  }}>
                  {discard.isPending ? "Closing case…" : "Replace this case"}
                </button>
              )}
            </div>
          )}
        </div>
      </header>
      <ol className="ss-case-trail" aria-label="Investigation stages">
        {["Interview suspects", "Submit diagnosis", "Review feedback"].map((label, i) => {
          const stage = ended ? 2 : ready || !data.questions_remaining ? 1 : 0;
          return (
            <li
              key={label}
              className={i === stage ? "ss-trail-current" : i < stage ? "ss-trail-past" : ""}
              aria-current={i === stage ? "step" : undefined}
            >
              <span aria-hidden="true">{i < stage ? "✓" : i + 1}</span>
              <span>{label}</span>
            </li>
          );
        })}
      </ol>
      <section aria-label="Compare both suspects">
        <SuspectArena a={data.suspect_a} b={data.suspect_b} history={data.dialogue_history} />
      </section>

      <SourceDrawer passages={data.source_passages} />

      {!ready && !ended && data.questions_remaining > 0 && (
        <form
          className="panel space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            if (!question.trim() || data.questions_remaining === 0 || ask.isPending) {
              return;
            }
            ask.mutate();
          }}
        >
          <label className="block text-xl font-bold" htmlFor="student-question">
            Ask both suspects
          </label>
          <p id="student-question-help" className="text-sm text-muted">
            Write your own question or edit a suggestion before sending.
          </p>
          <div className="prompt-row">
            {[
              ["Example", "Can you walk me through a concrete example of your claim?"],
              ["Evidence", "Which part of the lecture supports your reasoning, and why?"],
              ["Edge case", "Under what conditions would your explanation stop working?"],
            ].map(([label, text]) => (
              <button
                key={label}
                type="button"
                disabled={ask.isPending || !!question.trim()}
                title={text}
                onClick={() => {
                  setQuestion(text);
                  askField.current?.focus();
                }}
              >
                {label}
              </button>
            ))}
            {question && (
              <button
                type="button"
                disabled={ask.isPending}
                onClick={() => {
                  setQuestion("");
                  askField.current?.focus();
                }}
              >
                Clear
              </button>
            )}
          </div>
          <div className="flex flex-col gap-3 sm:flex-row">
            <input
              ref={askField}
              id="student-question"
              type="text"
              maxLength={500}
              aria-describedby="student-question-help"
              value={question}
              disabled={data.questions_remaining === 0 || ask.isPending}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="What would happen if...?"
              className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm text-slate-800 placeholder-slate-400 shadow-sm transition-all focus-visible:border-blue-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500/30 disabled:bg-slate-100 disabled:text-slate-400"
            />

            <button
              className="action focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-offset-2 sm:min-w-28"
              disabled={!question.trim() || data.questions_remaining === 0 || ask.isPending}
              type="submit"
            >
              {ask.isPending ? <span className="ss-spinner" aria-hidden="true" /> : <Send size={16} />}
              {ask.isPending ? "Thinking..." : "Ask"}
            </button>
          </div>

          {ask.isPending && (
            <p role="status" className="ss-thinking">
              <span className="ss-thinking-dots" aria-hidden="true">
                <i />
                <i />
                <i />
              </span>{" "}
              Both suspects are checking the lecture evidence…
            </p>
          )}
        </form>
      )}

      {error && (
        <div
          role="alert"
          aria-live="assertive"
          className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
        >
          <p className="font-bold">Please try again</p>
          <p className="mt-1">{error}</p>
        </div>
      )}

      {!ended && (started || data.questions_remaining === 0) && (
        <section
          className="space-y-3"
          id="verdict"
          hidden={!ready && data.questions_remaining > 0}
          aria-label="Final diagnosis"
        >
          {data.questions_remaining === 0 && (
            <p role="status" className="text-sm text-muted">
              All three questions used. Review the replies above before making your diagnosis.
            </p>
          )}
          {ready && data.questions_remaining > 0 && (
            <div className="flex justify-end">
              <button
                type="button"
                disabled={submit.isPending}
                onClick={closeDiagnosis}
                className="secondary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
              >
                Back to questions
              </button>
            </div>
          )}

          <DiagnosisModal
            names={{ A: data.suspect_a.name, B: data.suspect_b.name }}
            active={ready}
            applicationQuestion={data.application_question}
            onSubmit={(d) => submit.mutate(d)}
            busy={submit.isPending}
          />
        </section>
      )}

      {ended && data.submission_result && (
        <FeedbackReport
          disputed={data.disputed_flag}
          result={data.submission_result}
          busy={dispute.isPending}
          onDispute={(d) => dispute.mutateAsync(d)}
        />
      )}

      {ended && (
        <Link href="/" className="secondary">
          <ArrowLeft size={17} />
          Back to lectures
        </Link>
      )}
    </main>
  );
}
