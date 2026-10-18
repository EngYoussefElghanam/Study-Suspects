import { NextResponse } from "next/server";
import { blockedInProduction, sessionOf } from "@/lib/mock/http";
import { getRound, hasFixture } from "@/lib/mock/state";
export const dynamic = "force-dynamic";
export async function GET(request: Request, { params }: { params: Promise<{ roundId: string }> }) {
  if (blockedInProduction()) return new Response(null, { status: 404 });
  const { roundId } = await params;
  if (!hasFixture(roundId)) return NextResponse.json({ error_code: "NOT_FOUND" }, { status: 404 });
  return NextResponse.json(getRound(sessionOf(request), roundId), { headers: { "Cache-Control": "no-store" } });
}
