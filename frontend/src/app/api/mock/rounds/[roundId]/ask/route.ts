import { NextResponse } from "next/server";
import { blockedInProduction, errorResponse, sessionOf } from "@/lib/mock/http";
import { askQuestion, hasFixture } from "@/lib/mock/state";
export async function POST(request: Request, { params }: { params: Promise<{ roundId: string }> }) {
  if (blockedInProduction()) return new Response(null, { status: 404 });
  const { roundId } = await params;
  if (!hasFixture(roundId)) return new Response(null, { status: 404 });
  try {
    const body = await request.json();
    return NextResponse.json(askQuestion(sessionOf(request), roundId, body.question, request.headers.get("Idempotency-Key") || undefined));
  } catch (error) { return errorResponse(error); }
}
