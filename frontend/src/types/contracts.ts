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
    source_first?: boolean;
    explanation?: {parts: {text: string; pages: number[]}[]; total: number} | null;
}

export interface LectureProcessing {
    phase: "vision" | "map" | "organize" | "review" | "write" | "complete";
    extraction_provider?: "groq" | "paddleocr" | "auto" | "local";
    source_first?: boolean;
    single_call?: boolean;
    quality_review?: boolean;
    unmapped_count?: number;
    ai_provider?: string | null;
    bundled?: boolean;
    map_issue?: string | null;
    review_issue?: string | null;
    review_result?: "reviewed" | "partial" | "fallback" | "skipped" | null;
    mapping_result?: "ai" | "partial" | "local" | null;
    remote_state?: "submitted" | "pending" | "running" | "done" | "failed" | "not_needed" | "retrying" | "fallback" | "fallback_done" | null;
    ocr_fallback?: boolean;
    fallback_pages_done?: number;
    fallback_pages_total?: number;
    local_grouping?: boolean;
    cache_hit?: boolean;
    poll_at?: string | null;
    visual_total: number;
    visual_done: number;
    mapped_passages: number;
    source_total?: number | null;
    topics_total: number;
    topics_done: number;
    error?: string | null;
    retry_at?: string | null;
}

export interface ExtractionReport {
    processing?: LectureProcessing;
    warnings: string[];
    ocr_pages: number[];
    vision_pages: number[];
    paddleocr_pages?: number[];
    passages_extracted: number;
    extraction_mode?: "ai" | "manual";
    ai_concepts?: number;
    ai_review_concepts?: number;
    manual_drafts?: number;
    pending_passage_ids?: string[];
}

export interface DocumentConceptsResponse {
    document_id: string;
    title: string;
    concepts: ConceptItem[];
    extraction_report?: ExtractionReport | null;
    has_pdf?: boolean;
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
    math_uncertain?: boolean;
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
    selected_suspect?: SuspectId | null;
    suspect_correct?: boolean | null;
    suspect_points?: number | null;
    application_points?: number | null;
    total_score?: number | null;
    max_score?: number;
    suspect_feedback?: string | null;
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
    passages_extracted: number;
    warnings: string[];
    ocr_pages: number[];
    vision_pages: number[];
    paddleocr_pages?: number[];
    ai_concepts?: number;
    ai_review_concepts?: number;
    manual_drafts?: number;
    extraction_mode?: "ai" | "manual";
}

export interface StartRoundRequest { concept_id: string; }
export interface StartRoundResponse { round_id: string; }
export interface DisputeFeedbackResponse { round_id: string; disputed_flag: boolean; }
