import "server-only";
import source from "@/mocks/seed_rounds.json";
import privateSource from "../../../server/fixtures/private_seed_rounds.json";
import type { DialogueTurn, InvestigationRoundResponse, SubmitRoundResponse } from "@/types/contracts";

type State = { turns: DialogueTurn[]; submission: SubmitRoundResponse | null; disputed: boolean };
const sessions = new Map<string, State>();
const publicFixtures = source as unknown as Record<string, InvestigationRoundResponse>;
type PrivateFixture = { flawed_suspect: "A"|"B"; answer_key: string; source_citations: number[]; turns: {suspect_a_reply: string; suspect_b_reply: string}[] };
const privateFixtures = privateSource as unknown as Record<string, PrivateFixture>;

function key(session: string, roundId: string) { return `${session}:${roundId}`; }
function getState(session: string, roundId: string): State {
  const sessionKey = key(session, roundId);
  if (!sessions.has(sessionKey)) sessions.set(sessionKey, { turns: [], submission: null, disputed: false });
  return sessions.get(sessionKey)!;
}
export function hasFixture(roundId: string) { return Boolean(publicFixtures[roundId]); }
export function getRound(session: string, roundId: string): InvestigationRoundResponse {
  const state = getState(session, roundId);
  return {
    ...publicFixtures[roundId],
    state: state.submission ? "submitted" : "questioning",
    questions_remaining: (3 - state.turns.length) as 0|1|2|3,
    dialogue_history: state.turns,
    submission_result: state.submission,
  };
}
export function askQuestion(session: string, roundId: string, question: string): DialogueTurn & { questions_remaining: 0|1|2 } {
  const state = getState(session, roundId);
  if (state.submission) throw new Error("ROUND_ALREADY_SUBMITTED");
  if (state.turns.length >= 3) throw new Error("QUESTION_CAP_REACHED");
  if (!question.trim() || question.length > 500) throw new Error("INVALID_QUESTION");
  const sample = privateFixtures[roundId].turns[state.turns.length];
  const turn: DialogueTurn = {
    turn_number: state.turns.length + 1,
    question: question.trim(),
    suspect_a_reply: sample.suspect_a_reply,
    suspect_b_reply: sample.suspect_b_reply,
    cited_pages: [1],
  };
  state.turns.push(turn);
  return { ...turn, questions_remaining: (3 - state.turns.length) as 0|1|2 };
}
export function submitRound(session: string, roundId: string, request: { accused_suspect: "A"|"B"; explanation: string; application_answer: string }): SubmitRoundResponse {
  const state = getState(session, roundId);
  if (state.submission) return state.submission; // Demo idempotency, production requires transactions.
  if (!["A", "B"].includes(request.accused_suspect) || !request.explanation.trim() || !request.application_answer.trim()) throw new Error("INVALID_SUBMISSION");
  const fixture = privateFixtures[roundId];
  const identifiedCorrectly = request.accused_suspect === fixture.flawed_suspect;
  // MOCK-ONLY deterministic heuristic. NOT an actual evaluation of student reasoning.
  const explainedSYN = /SYN/i.test(request.explanation) && /(sequence|increment|number|\+\s*1)/i.test(request.explanation);
  const explanationScore: 0|1|2 = identifiedCorrectly ? (explainedSYN ? 2 : 1) : 0;
  const applicationPassed = /(?:SEQ\s*[=:]\s*500|500\s*(?:for|as)?\s*SEQ)/i.test(request.application_answer)
    && /(?:ACK\s*[=:]\s*101|101\s*(?:for|as)?\s*ACK)/i.test(request.application_answer);
  state.submission = {
    concept_completed: identifiedCorrectly && explanationScore >= 1,
    application_passed: applicationPassed,
    correct_suspect: fixture.flawed_suspect,
    explanation_score: explanationScore,
    answer_key: fixture.answer_key,
    explanation_feedback: explainedSYN && identifiedCorrectly ? "Your explanation identifies the sequence-number issue in this mock case." : "Check which suspect contradicts the source passage about SYN sequence numbers.",
    application_feedback: applicationPassed ? "Demo matcher accepted SEQ = 500 and ACK = 101." : "Demo matcher expected SEQ = 500 and ACK = 101. Live grading is not implemented.",
    source_citations: fixture.source_citations,
  };
  return state.submission;
}
export function disputeRound(session: string, roundId: string) { getState(session, roundId).disputed = true; }
export function isSubmitted(session: string, roundId: string) { return Boolean(getState(session, roundId).submission); }
