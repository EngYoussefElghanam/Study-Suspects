# backend/app/ai/interface.py
import os
from openai import OpenAI
from dotenv import load_dotenv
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
from app.ai.prompts import (Concept_SYSTEM_PROMPT
                            ,ROUND_SYSTEM_PROMPT)


load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise RuntimeError("OPENAI_API_KEY is not configured")

client = OpenAI(api_key=api_key)

MODEL = os.getenv("OPENAI_MODEL")

if not MODEL:
    raise RuntimeError("OPENAI_MODEL is not configured")







import json
from typing import List

def extract_concepts(passages: List[PassageInput]) -> ConceptMapExtraction:
    """Extracts core lecture concepts and maps them to valid passage IDs and page numbers."""

    passages_text = json.dumps(
        [passage.model_dump() for passage in passages],
        ensure_ascii=False,
        indent=2
    )

    response = client.responses.parse(
        model=MODEL,
        input=[
            {
                "role": "system",
                "content": Concept_SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": f"Extract concepts from these lecture passages:\n\n{passages_text}"
            }
        ],
        text_format=ConceptMapExtraction,
    )

    result = response.output_parsed

    if result is None:
        raise ValueError("The model did not return a valid ConceptMapExtraction.")

    return result



import json
from typing import List

def generate_investigation_round(
    concept: ExtractedConceptItem,
    passages: List[PassageInput],
) -> RoundSetup:
    """Generates Suspect A & B claims, locks the misconception, and verifies exact_source_quote exists in passages."""

    passages_text = json.dumps(
        [passage.model_dump() for passage in passages],
        ensure_ascii=False,
        indent=2
    )

    concept_text = json.dumps(
        concept.model_dump(),
        ensure_ascii=False,
        indent=2
    )

    response = client.responses.parse(
        model=MODEL,
        input=[
            {
                "role": "system",
                "content": ROUND_SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": (
                    f"Generate an investigation round for this concept:\n\n"
                    f"{concept_text}\n\n"
                    f"Use these source passages as the only evidence:\n\n"
                    f"{passages_text}"
                )
            }
        ],
        text_format=RoundSetup
    )

    result = response.output_parsed

    if result is None:
        raise ValueError("The model did not return a valid RoundSetup.")

    return result
    
    
#   ****to be continued from here****    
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



