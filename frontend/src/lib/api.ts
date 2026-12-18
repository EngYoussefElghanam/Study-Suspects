import type {
  InvestigationRoundResponse,
  AskQuestionResponse,
  AskQuestionRequest,
  SubmitRoundRequest,
  SubmitRoundResponse,
  DisputeFeedbackRequest,
  DocumentConceptsResponse,
  ConceptItem,
  UpdateConceptRequest,
  UploadDocumentResponse,
  StartRoundResponse,
  SourcePassage,
} from "@/types/contracts";
import { createClient } from "@/lib/supabase/client";

export const dataMode = process.env.NEXT_PUBLIC_DATA_MODE ?? "mock";
const base =
  dataMode === "mock"
    ? "/api/mock"
    : `${(process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000").replace(/\/$/, "")}/api`;

export interface DocumentSummary {
  document_id: string;
  title: string;
  status: string;
  page_count: number;
  created_at: string;
  concepts_total: number;
  concepts_completed: number;
  concepts_applied: number;
  active_round_id: string | null;
}

function demoSession(): string {
  if (typeof window === "undefined") return "server";
  const found = sessionStorage.getItem("study-suspects-demo-session");
  if (found) return found;
  const generated = crypto.randomUUID();
  sessionStorage.setItem("study-suspects-demo-session", generated);
  return generated;
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  if (init?.body && !(init.body instanceof FormData))
    headers.set("Content-Type", "application/json");
  if (dataMode === "mock") {
    headers.set("X-Demo-Session", demoSession());
  } else {
    const {
      data: { session },
      error,
    } = await createClient().auth.getSession();
    if (error || !session?.access_token)
      throw new Error("Please sign in to continue.");
    headers.set("Authorization", `Bearer ${session.access_token}`);
  }
  let response: Response;
  try {
    response = await fetch(`${base}${path}`, {
      ...init,
      headers,
      cache: "no-store",
    });
  } catch {
    throw new Error(
      "We couldn’t connect to your study workspace. Check your connection and try again.",
    );
  }
  if (!response.ok) {
    const details = await response.json().catch(() => ({}));
    const code = details.error_code || details.detail?.error_code;
    if (code === "INVALID_AI_RESPONSE" || code === "UNGROUNDED_AI_OUTPUT") {
      throw new Error("We couldn’t prepare a reliable response this time. Your progress is safe. Please try again.");
    }
    if (code === "AI_NOT_CONFIGURED" || code === "AI_NOT_READY" ||
        (code === "AI_UNAVAILABLE" && !response.headers.get("Retry-After"))) {
      throw new Error("The study assistant is temporarily unavailable. Your progress is safe. Please try again later.");
    }
    const fallbackMessage =
      response.status === 409
        ? "This action conflicts with the current round state (it may already have been submitted)."
        : response.status === 401
          ? "Your session has expired. Please sign in again."
          : `Request failed (${response.status})`;

    throw new Error(
      details.message ||
        details.detail?.message ||
        details.detail ||
        fallbackMessage,
    );
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const roundApi = {
  discard: (id: string) => call<void>(`/rounds/${encodeURIComponent(id)}/discard`, { method: "POST" }),
  get: (id: string) =>
    call<InvestigationRoundResponse>(`/rounds/${encodeURIComponent(id)}`),
  ask: (id: string, data: AskQuestionRequest, requestKey: string) =>
    call<AskQuestionResponse>(`/rounds/${encodeURIComponent(id)}/ask`, {
      method: "POST",
      body: JSON.stringify(data),
      headers: { "Idempotency-Key": requestKey },
    }),
  submit: (id: string, data: SubmitRoundRequest) =>
    call<SubmitRoundResponse>(`/rounds/${encodeURIComponent(id)}/submit`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  dispute: (id: string, data: DisputeFeedbackRequest) =>
    call<{ round_id: string; disputed_flag: boolean }>(
      `/rounds/${encodeURIComponent(id)}/dispute`,
      { method: "POST", body: JSON.stringify(data) },
    ),
};

export const workspaceApi = {
  documents: () => call<DocumentSummary[]>("/documents"),
  deleteDocument: (id: string) =>
    call<void>(`/documents/${encodeURIComponent(id)}`, { method: "DELETE" }),
  originalPdf: async (id: string) => {
    const { data: { session } } = await createClient().auth.getSession();
    if (!session?.access_token) throw new Error("Please sign in to continue.");
    const response = await fetch(`${base}/documents/${encodeURIComponent(id)}/pdf`, {headers: {Authorization: `Bearer ${session.access_token}`}, cache: "no-store"});
    if (!response.ok) throw new Error("Could not retrieve the original PDF.");
    return response.blob();
  },
  upload: (body: FormData) =>
    call<UploadDocumentResponse>("/documents/upload", { method: "POST", body }),
  concepts: (id: string) =>
    call<DocumentConceptsResponse>(
      `/documents/${encodeURIComponent(id)}/concepts`,
    ),
  advanceLecture: (id: string, localTopics = false) =>
    call<DocumentConceptsResponse>(`/documents/${encodeURIComponent(id)}/advance${localTopics ? "?local_topics=true" : ""}`, {method: "POST"}),
  retryConcepts: (id: string) =>
    call<DocumentConceptsResponse>(`/documents/${encodeURIComponent(id)}/retry-concepts`, {method: "POST"}),
  passages: (id: string) =>
    call<SourcePassage[]>(`/documents/${encodeURIComponent(id)}/passages`),
  explainConcept: (id: string) => call<ConceptItem>(`/concepts/${encodeURIComponent(id)}/explain`, {method: "POST"}),
  updateConcept: (id: string, body: UpdateConceptRequest) =>
    call<ConceptItem>(`/concepts/${encodeURIComponent(id)}`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),
  startRound: (id: string) =>
    call<StartRoundResponse>("/rounds/start", {
      method: "POST",
      body: JSON.stringify({ concept_id: id }),
    }),
};
