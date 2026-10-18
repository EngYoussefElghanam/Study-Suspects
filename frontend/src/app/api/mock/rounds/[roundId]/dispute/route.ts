import { NextResponse } from "next/server";
import { blockedInProduction, sessionOf } from "@/lib/mock/http";
import { hasFixture, isSubmitted, disputeRound } from "@/lib/mock/state";
export async function POST(request: Request, { params }: { params: Promise<{ roundId: string }> }) {
  if (blockedInProduction()) return new Response(null, { status: 404 });
  const { roundId } = await params;
  if (!hasFixture(roundId)) return new Response(null, { status: 404 });
  if (!isSubmitted(sessionOf(request), roundId)) return NextResponse.json({ error_code: "ROUND_NOT_SUBMITTED" }, { status: 409 });
  const body = await request.json();
  if (!["MY_EXPLANATION_WAS_ACCURATE", "MY_APPLICATION_ANSWER_WAS_CORRECT", "CITATION_OR_PAGE_MISMATCH", "AMBIGUOUS_SUSPECT_STATEMENT"].includes(body.reason)) return NextResponse.json({error_code: "INVALID_DISPUTE_REASON"}, {status: 422});
  disputeRound(sessionOf(request), roundId);
  return NextResponse.json({round_id:roundId, disputed_flag:true});
}
