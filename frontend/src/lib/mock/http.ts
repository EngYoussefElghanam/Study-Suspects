import { NextResponse } from "next/server";
export function blockedInProduction() {
  return process.env.NODE_ENV === "production";
}
export function errorResponse(err: unknown) {
  const code = err instanceof Error ? err.message : "MOCK_ERROR";
  const status = code === "QUESTION_CAP_REACHED" || code === "ROUND_ALREADY_SUBMITTED" ? 409 : 400;
  return NextResponse.json({ error_code: code, message: code.replaceAll("_", " ") }, { status });
}
export function sessionOf(request: Request) {
  // Unauthenticated, local-only fixture isolation. Production must use verified JWT subject.
  return request.headers.get("x-demo-session")?.slice(0, 100) || "local-smoke-test";
}
