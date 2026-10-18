# backend/app/ai/interface.py
from typing import List
from app.ai.schemas import (
    AssessmentResult,
    ConceptMapExtraction,
    DialogueTurn,
     ExtractedConceptItem,
    PassageInput,
    RoundSetup,
    SuspectDialogueResponse,
)

def extract_concepts(passages: List[PassageInput]) -> ConceptMapExtraction:
    """Extracts core lecture concepts and maps them to valid passage IDs and page numbers."""
    raise NotImplementedError

def generate_investigation_round(
    concept: ExtractedConceptItem,
    passages: List[PassageInput],
) -> RoundSetup:
    """Generates Suspect A & B claims, locks the misconception, and verifies exact_source_quote exists in passages."""
    raise NotImplementedError

def generate_suspect_replies(
    round_context: RoundSetup,
    passages: List[PassageInput],
    dialogue_history: List[DialogueTurn],
    student_question: str,
) -> SuspectDialogueResponse:
    """Generates in-character replies for both suspects without leaking the answer key."""
    raise NotImplementedError

def grade_submission(
    round_context: RoundSetup,
    passages: List[PassageInput],
    selected_suspect: str,
    student_explanation: str,
    student_application_answer: str,
) -> AssessmentResult:
    """Grades both the misconception diagnosis and the transfer application answer strictly against the source."""
    raise NotImplementedError