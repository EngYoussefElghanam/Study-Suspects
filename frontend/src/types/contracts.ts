// frontend/src/types/contracts.ts

export type ConceptStatus = "not_started" | "completed" | "applied";
export type RoundState = "questioning" | "submitted";
export type SuspectId = "A" | "B";

export type DisputeReason =
    | "MY_EXPLANATION_WAS_ACCURATE"
    | "MY_APPLICATION_ANSWER_WAS_CORRECT"
    | "CITATION_OR_PAGE_MISMATCH"
    | "AMBIGUOUS_SUSPECT_STATEMENT";

// ============================================================================
// WORKSPACE CONTRACTS (Student 2)
// ============================================================================

export interface ConceptItem {
    concept_id: string;
    title: string;
    summary: string;
    source_passage_ids: string[];
    page_numbers: number[];
    is_approved: boolean;
    status: ConceptStatus;
    active_round_id: string | null;
}

export interface DocumentConceptsResponse {
    document_id: string;
    title: string;
    concepts: ConceptItem[];
}

export interface UpdateConceptRequest {
    title: string;
    summary: string;
    is_approved: boolean;
}

// ============================================================================
// INVESTIGATION ARENA CONTRACTS (Student 1)
// ============================================================================

export interface SuspectCardData {
    id: SuspectId;
    name: string;
    initial_claim: string;
    cited_pages: number[];
}

export interface SourcePassage {
    passage_id: string;
    page: number;
    text: string;
}

export interface DialogueTurn {
    turn_number: number;
    question: string;
    suspect_a_reply: string;
    suspect_b_reply: string;
    cited_pages: number[];
}

export interface SubmitRoundResponse {
    concept_completed: boolean;
    application_passed: boolean;
    correct_suspect: SuspectId;
    explanation_score: 0 | 1 | 2;
    answer_key: string;
    explanation_feedback: string;
    application_feedback: string;
    source_citations: number[];
}

export interface InvestigationRoundResponse {
    round_id: string;
    concept_id: string;
    concept_title: string;
    state: RoundState;
    questions_remaining: 0 | 1 | 2 | 3;
    suspect_a: SuspectCardData;
    suspect_b: SuspectCardData;
    source_passages: SourcePassage[];
    application_question: string;
    dialogue_history: DialogueTurn[];
    submission_result: SubmitRoundResponse | null;
    disputed_flag: boolean;
}

export interface AskQuestionRequest {
    question: string;
}

export interface AskQuestionResponse extends DialogueTurn {
    questions_remaining: 0 | 1 | 2;
}

export interface SubmitRoundRequest {
    accused_suspect: SuspectId;
    explanation: string;
    application_answer: string;
}

export interface DisputeFeedbackRequest {
    reason: DisputeReason;
    comment?: string;
}

export interface ApiErrorResponse {
    error_code: string;
    message: string;
}
// Workspace HTTP DTOs (v1.1 baseline); all endpoint contracts in docs/API_CONTRACT.md.
export type DocumentProcessingStatus = "uploaded" | "processing" | "ready" | "failed";

export interface UploadDocumentResponse {
    document_id: string;
    title: string;
    status: DocumentProcessingStatus;
    page_count: number;
    concepts_extracted: number;
}

export interface StartRoundRequest { concept_id: string; }
export interface StartRoundResponse { round_id: string; }
export interface DisputeFeedbackResponse { round_id: string; disputed_flag: boolean; }
