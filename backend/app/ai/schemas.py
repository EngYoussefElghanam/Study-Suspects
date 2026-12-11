from typing import List, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictBaseModel(BaseModel):
    """Base model enforcing strict schema validation for OpenAI Structured Outputs."""
    model_config = ConfigDict(extra="forbid")


# =====================================================================
# 1. INPUT MODELS (Passed from Student 2's DB/Parser into Student 3's AI)
# =====================================================================

class PassageInput(StrictBaseModel):
    passage_id: str = Field(..., description="Unique identifier for the extracted passage.")
    page_number: int = Field(..., ge=1, description="1-indexed PDF page number.")
    text_content: str = Field(..., min_length=1, description="Extracted lecture text.")


class DialogueTurn(StrictBaseModel):
    turn_number: int = Field(..., ge=1, le=3)
    student_question: str
    suspect_a_reply: str
    suspect_b_reply: str
    cited_pages: List[int]


# =====================================================================
# 2. OPENAI STRUCTURED OUTPUT SCHEMAS (Owned by Student 3)
# =====================================================================

class ExtractedConceptItem(StrictBaseModel):
    """One source-backed concept with trusted passage references."""

    @field_validator("source_passage_ids", "page_numbers")
    @classmethod
    def nonempty_sources(cls, value: list) -> list:
        if not value:
            raise ValueError("source references cannot be empty")
        return value

    title: str = Field(..., description="Concise concept title from the lecture.")
    summary: str = Field(..., description="Detailed source-grounded study notes for the concept, including all relevant details present in its passages.")
    source_passage_ids: List[str] = Field(
        ..., description="Exact IDs of passages grounding this concept."
    )
    page_numbers: List[int] = Field(
        ..., description="Page numbers corresponding to the source passages."
    )


class ConceptMapExtraction(StrictBaseModel):
    """Schema 1: Output of extract_concepts(passages)."""

    @field_validator("concepts")
    @classmethod
    def nonempty_concepts(cls, value: list) -> list:
        if not value:
            raise ValueError("at least one concept is required")
        return value

    concepts: List[ExtractedConceptItem] = Field(
        ..., description="Extracted core concepts mapped to passages and pages."
    )


class RoundSetup(StrictBaseModel):
    """Schema 2: Output of generate_investigation_round(concept, passages)."""

    @field_validator("page_number")
    @classmethod
    def positive_page(cls, value: int) -> int:
        if value < 1:
            raise ValueError("page_number must be >= 1")
        return value

    suspect_a_name: str = Field(..., description="Name of Suspect A.")
    suspect_b_name: str = Field(..., description="Name of Suspect B.")
    suspect_a_initial_claim: str = Field(
        ..., description="Suspect A's opening statement about the concept."
    )
    suspect_a_cited_pages: List[int] = Field(
        ..., description="Pages Suspect A cites in their initial claim."
    )
    suspect_b_initial_claim: str = Field(
        ..., description="Suspect B's opening statement about the concept."
    )
    suspect_b_cited_pages: List[int] = Field(
        ..., description="Pages Suspect B cites in their initial claim."
    )
    flawed_suspect_id: Literal["A", "B"] = Field(
        ..., description="Which suspect holds the misconception ('A' or 'B')."
    )
    misconception_logic: str = Field(
        ..., description="Internal rule explaining the exact flaw the suspect must defend."
    )
    exact_source_quote: str = Field(
        ..., description="Verbatim substring from the provided passages proving the truth."
    )
    page_number: int = Field(
        ..., description="Exact page number where exact_source_quote appears."
    )
    application_question: str = Field(
        ..., description="Scenario-based transfer question testing concept application."
    )


class SuspectDialogueResponse(StrictBaseModel):
    """Schema 3: Output of generate_suspect_replies(...)."""

    @field_validator("cited_pages")
    @classmethod
    def cited_pages_not_empty(cls, value: list[int]) -> list[int]:
        if not value:
            raise ValueError("cited_pages cannot be empty")
        return value

    suspect_a_reply: str = Field(
        ..., description="Suspect A's in-character response to the student's question."
    )
    suspect_b_reply: str = Field(
        ..., description="Suspect B's in-character response to the student's question."
    )
    cited_pages: List[int] = Field(
        ..., description="Valid lecture page numbers referenced in this turn."
    )


class AssessmentResult(StrictBaseModel):
    """Schema 4: Output of grade_submission(...)"""
    identified_correct_suspect: bool = Field(
        ..., description="True if selected_suspect matches flawed_suspect_id."
    )
    explanation_score: int = Field(
        ..., description="0 = incorrect, 1 = partial, 2 = accurate & source-grounded."
    )
    explanation_feedback: str = Field(
        ..., description="Source-linked feedback explaining what the student got right or wrong."
    )
    application_passed: bool = Field(
        ..., description="True if the student accurately solved the transfer application question."
    )
    application_feedback: str = Field(
        ..., description="Detailed feedback on the student's application answer."
    )
    source_citations: List[int] = Field(
        ..., description="Lecture page numbers supporting the grading feedback."
    )
    answer_key_summary: str = Field(
        ..., description="Clear reveal of the flawed suspect's misconception and page citation."
    )

    @field_validator("explanation_score")
    @classmethod
    def valid_explanation_score(cls, value: int) -> int:
        if value not in (0, 1, 2):
            raise ValueError("explanation_score must be 0, 1, or 2")
        return value

    @property
    def concept_completed(self) -> bool:
        """A concept is completed if the student identified the suspect and scored >= 1 on explanation."""
        return self.identified_correct_suspect and self.explanation_score >= 1
