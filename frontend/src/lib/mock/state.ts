import "server-only";
import { randomInt } from "node:crypto";
import source from "@/mocks/seed_rounds.json";
import privateSource from "../../../server/fixtures/private_seed_rounds.json";
import type { DialogueTurn, InvestigationRoundResponse, SubmitRoundResponse } from "@/types/contracts";

type State = { swapped: boolean; turns: DialogueTurn[]; submission: SubmitRoundResponse | null; disputed: boolean; requestKeys: Record<string, number> };
const sessions = new Map<string, State>();
const publicFixtures = source as unknown as Record<string, InvestigationRoundResponse>;
type PrivateFixture = { flawed_suspect: "A"|"B"; answer_key: string; source_citations: number[]; turns: {suspect_a_reply: string; suspect_b_reply: string}[] };
const privateFixtures = privateSource as unknown as Record<string, PrivateFixture>;

function key(session: string, roundId: string) { return `${session}:${roundId}`; }
function getState(session: string, roundId: string): State {
  const sessionKey = key(session, roundId);
  if (!sessions.has(sessionKey)) sessions.set(sessionKey, { swapped: randomInt(2) === 1, turns: [], submission: null, disputed: false, requestKeys: {} });
  return sessions.get(sessionKey)!;
}
export function hasFixture(roundId: string) { return Boolean(publicFixtures[roundId]); }
export function getRound(session: string, roundId: string): InvestigationRoundResponse {
  const state = getState(session, roundId);
  return {
    ...publicFixtures[roundId],
    suspect_a: { ...(state.swapped ? publicFixtures[roundId].suspect_b : publicFixtures[roundId].suspect_a), id: "A" },
    suspect_b: { ...(state.swapped ? publicFixtures[roundId].suspect_a : publicFixtures[roundId].suspect_b), id: "B" },
    state: state.submission ? "submitted" : "questioning",
    questions_remaining: (3 - state.turns.length) as 0|1|2|3,
    dialogue_history: state.turns,
    submission_result: state.submission,
    disputed_flag: state.disputed,
  };
}
export function askQuestion(session: string, roundId: string, question: string, requestKey?: string): DialogueTurn & { questions_remaining: 0|1|2 } {
  const state = getState(session, roundId);
  if (requestKey && state.requestKeys[requestKey] !== undefined) {
    const previous = state.turns[state.requestKeys[requestKey]];
    if (previous.question !== question.trim()) throw new Error("REUSED_REQUEST_KEY");
    return {...previous, questions_remaining: (3 - previous.turn_number) as 0|1|2};
  }
  if (state.submission) throw new Error("ROUND_ALREADY_SUBMITTED");
  if (state.turns.length >= 3) throw new Error("QUESTION_CAP_REACHED");
  if (!question.trim() || question.length > 500) throw new Error("INVALID_QUESTION");
  const sample = privateFixtures[roundId].turns[state.turns.length];
  const pages = publicFixtures[roundId]?.source_passages?.map(p => p.page) ?? [1];
  const turn: DialogueTurn = {
    turn_number: state.turns.length + 1,
    question: question.trim(),
    suspect_a_reply: state.swapped ? sample.suspect_b_reply : sample.suspect_a_reply,
    suspect_b_reply: state.swapped ? sample.suspect_a_reply : sample.suspect_b_reply,
    cited_pages: [...new Set(pages)],
  };
  state.turns.push(turn);
  if (requestKey) state.requestKeys[requestKey] = state.turns.length - 1;
  return { ...turn, questions_remaining: (3 - state.turns.length) as 0|1|2 };
}
export function submitRound(session: string, roundId: string, request: { accused_suspect: "A"|"B"; explanation: string; application_answer: string }): SubmitRoundResponse {
  const state = getState(session, roundId);
  if (state.submission) return state.submission; // Demo idempotency, production requires transactions.
  if (!["A", "B"].includes(request.accused_suspect) || !request.explanation.trim() || !request.application_answer.trim()) throw new Error("INVALID_SUBMISSION");
  const fixture = privateFixtures[roundId];
  const correctSuspect = state.swapped ? (fixture.flawed_suspect === "A" ? "B" : "A") : fixture.flawed_suspect;
  const identifiedCorrectly = request.accused_suspect === correctSuspect;
  // MOCK-ONLY deterministic heuristic. NOT an actual evaluation of student reasoning.
  const isTCP = roundId === "demo-tcp-handshake";
  const explained = isTCP
    ? /SYN/i.test(request.explanation) && /(sequence|increment|number|\+\s*1)/i.test(request.explanation)
    : /overload/i.test(request.explanation) && /overrid/i.test(request.explanation)
      && /(signature|parameter|binding|inherit)/i.test(request.explanation);
  const explanationScore: 0|1|2 = explained ? 2 : 0;
  const applicationPassed = isTCP
    ? /(?:SEQ\s*[=:]\s*500|500\s*(?:for|as)?\s*SEQ)/i.test(request.application_answer)
      && /(?:ACK\s*[=:]\s*101|101\s*(?:for|as)?\s*ACK)/i.test(request.application_answer)
    : /overload/i.test(request.application_answer) && /(parameter|signature)/i.test(request.application_answer);
  state.submission = {
    concept_completed: identifiedCorrectly && explanationScore >= 1,
    application_passed: applicationPassed,
    correct_suspect: correctSuspect,
    selected_suspect: request.accused_suspect,
    suspect_correct: identifiedCorrectly,
    suspect_points: identifiedCorrectly ? 2 : 0,
    application_points: applicationPassed ? 2 : 0,
    total_score: (identifiedCorrectly ? 2 : 0) + explanationScore + (applicationPassed ? 2 : 0),
    max_score: 6,
    suspect_feedback: identifiedCorrectly ? `Correct: Suspect ${correctSuspect} held the misconception.` : `You selected ${request.accused_suspect}, but the flawed suspect was ${correctSuspect}. You lost 2 marks.` ,
    explanation_score: explanationScore,
    answer_key: state.swapped ? fixture.answer_key.replace(/\b(suspect\s+)([AB])\b/gi,
      (_, prefix: string, label: string) => prefix + (label.toUpperCase() === "A" ? "B" : "A")) : fixture.answer_key,
    explanation_feedback: explained ? "The illustrative demo matcher accepted your reasoning." : "Review the source passage and compare both suspects. This is only demo scoring.",
    application_feedback: applicationPassed ? "Illustrative demo matcher accepted your application answer." : "Illustrative demo matcher did not recognize the expected application answer. This is not AI grading.",
    source_citations: fixture.source_citations,
  };
  return state.submission;
}
export function disputeRound(session: string, roundId: string) { getState(session, roundId).disputed = true; }
export function isSubmitted(session: string, roundId: string) { return Boolean(getState(session, roundId).submission); }
