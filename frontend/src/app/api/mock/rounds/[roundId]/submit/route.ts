import { NextResponse } from "next/server";
import { blockedInProduction, errorResponse, sessionOf } from "@/lib/mock/http";
import { hasFixture, submitRound } from "@/lib/mock/state";
export async function POST(request: Request, { params }: { params: Promise<{ roundId: string }> }) {
  if (blockedInProduction()) return new Response(null, { status: 404 });
  const { roundId } = await params;
  if (!hasFixture(roundId)) return new Response(null, { status: 404 });
  try { return NextResponse.json(submitRound(sessionOf(request), roundId, await request.json())); }
  catch (error) { return errorResponse(error); }
}
