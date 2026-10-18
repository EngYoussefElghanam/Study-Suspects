import type {
  InvestigationRoundResponse, AskQuestionResponse, AskQuestionRequest,
  SubmitRoundRequest, SubmitRoundResponse, DisputeFeedbackRequest,
} from "@/types/contracts";

const mode = process.env.NEXT_PUBLIC_DATA_MODE ?? "mock";
const base = mode === "mock" ? "/api/mock" : `${process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000"}/api`;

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
  if (init?.body) headers.set("Content-Type", "application/json");
  if (mode === "mock") headers.set("X-Demo-Session", demoSession());
  // LIVE TODO (Student 2): pass verified Supabase session's access_token as Bearer.
  // Never use service role keys or OpenAI keys in the browser.
  const response = await fetch(`${base}${path}`, { ...init, headers, cache: "no-store" });
  if (!response.ok) {
    const details = await response.json().catch(() => ({}));
    throw new Error(details.message || details.detail?.message || `Request failed (${response.status})`);
  }
  return (await response.json()) as T;
}
export const roundApi = {
  get: (id: string) => call<InvestigationRoundResponse>(`/rounds/${encodeURIComponent(id)}`),
  ask: (id: string, data: AskQuestionRequest) => call<AskQuestionResponse>(`/rounds/${encodeURIComponent(id)}/ask`, { method: "POST", body: JSON.stringify(data) }),
  submit: (id: string, data: SubmitRoundRequest) => call<SubmitRoundResponse>(`/rounds/${encodeURIComponent(id)}/submit`, { method: "POST", body: JSON.stringify(data) }),
  dispute: (id: string, data: DisputeFeedbackRequest) => call<{round_id: string; disputed_flag: boolean}>(`/rounds/${encodeURIComponent(id)}/dispute`, { method: "POST", body: JSON.stringify(data) }),
};
