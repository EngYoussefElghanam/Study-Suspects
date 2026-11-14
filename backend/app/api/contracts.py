"""Public REST DTOs matching docs/API_CONTRACT.md, deliberately separate from private AI schemas."""
from typing import Literal
from pydantic import BaseModel, Field


class UploadDocumentResponse(BaseModel):
    document_id: str
    title: str
    status: Literal['uploaded', 'processing', 'ready', 'failed']
    page_count: int
    concepts_extracted: int


class ConceptItem(BaseModel):
    concept_id: str
    title: str
    summary: str
    source_passage_ids: list[str]
    page_numbers: list[int]
    is_approved: bool
    status: Literal['not_started', 'completed', 'applied']
    active_round_id: str | None


class DocumentConceptsResponse(BaseModel):
    document_id: str
    title: str
    concepts: list[ConceptItem]


class UpdateConceptRequest(BaseModel):
    title: str = Field(min_length=1, max_length=250)
    summary: str = Field(max_length=10000)
    is_approved: bool


class StartRoundRequest(BaseModel):
    concept_id: str


class StartRoundResponse(BaseModel):
    round_id: str


class SuspectCardData(BaseModel):
    id: Literal['A', 'B']
    name: str
    initial_claim: str
    cited_pages: list[int]


class SourcePassageDTO(BaseModel):
    passage_id: str
    page: int
    text: str


class DialogueTurnDTO(BaseModel):
    turn_number: int
    question: str
    suspect_a_reply: str
    suspect_b_reply: str
    cited_pages: list[int]


class SubmitRoundResponse(BaseModel):
    concept_completed: bool
    application_passed: bool
    correct_suspect: Literal['A', 'B']
    explanation_score: Literal[0, 1, 2]
    answer_key: str
    explanation_feedback: str
    application_feedback: str
    source_citations: list[int]


class InvestigationRoundResponse(BaseModel):
    round_id: str
    concept_id: str
    concept_title: str
    state: Literal['questioning', 'submitted']
    questions_remaining: Literal[0, 1, 2, 3]
    suspect_a: SuspectCardData
    suspect_b: SuspectCardData
    source_passages: list[SourcePassageDTO]
    application_question: str
    dialogue_history: list[DialogueTurnDTO]
    submission_result: SubmitRoundResponse | None
    disputed_flag: bool = False


class AskQuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class AskQuestionResponse(DialogueTurnDTO):
    questions_remaining: Literal[0, 1, 2]


class SubmitRoundRequest(BaseModel):
    accused_suspect: Literal['A', 'B']
    explanation: str = Field(min_length=1, max_length=10000)
    application_answer: str = Field(min_length=1, max_length=10000)


class DisputeFeedbackRequest(BaseModel):
    reason: Literal['MY_EXPLANATION_WAS_ACCURATE', 'MY_APPLICATION_ANSWER_WAS_CORRECT', 'CITATION_OR_PAGE_MISMATCH', 'AMBIGUOUS_SUSPECT_STATEMENT']
    comment: str = Field(default='', max_length=2000)


class DisputeFeedbackResponse(BaseModel):
    round_id: str
    disputed_flag: bool


class DocumentSummary(BaseModel):
    document_id: str
    title: str
    status: str
    page_count: int
    created_at: str
    concepts_total: int
    concepts_completed: int
    concepts_applied: int
    active_round_id: str | None
