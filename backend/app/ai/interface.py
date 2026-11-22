# backend/app/ai/interface.py
import os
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
from app.ai.prompts import *

from .providers import*

import os
from openai import OpenAI
from dotenv import load_dotenv
import json
from typing import List







load_dotenv()

# model settings 
provider = GroqProvider()
MODEL=provider.model
client = OpenAI(
    api_key=provider.api_key,
    base_url=provider.base_url
)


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
    
     

def generate_suspect_replies(
    round_context: RoundSetup,
    passages: List[PassageInput],
    dialogue_history: List[DialogueTurn],
    student_question: str,
) -> SuspectDialogueResponse:
    """Generates in-character replies for both suspects without leaking the answer key."""

    internal_context = round_context.model_dump(mode="json")

    source_passages = [
        passage.model_dump(mode="json")
        for passage in passages
    ]

    conversation_history = [
        turn.model_dump(mode="json")
        for turn in dialogue_history
    ]

    system_prompt = Suspect_GENERATION_SYSTEM_PROMPT

    user_prompt = f"""
INTERNAL ROUND CONTEXT:
{json.dumps(internal_context, ensure_ascii=False)}

AVAILABLE SOURCE PASSAGES:
{json.dumps(source_passages, ensure_ascii=False)}

PREVIOUS DIALOGUE:
{json.dumps(conversation_history, ensure_ascii=False)}

STUDENT QUESTION:
{student_question}

EXPECTED OUTPUT SCHEMA:
{json.dumps(
    SuspectDialogueResponse.model_json_schema(),
    ensure_ascii=False
)}

Generate both suspects' replies.
Return the result as a single valid JSON object that matches the schema above.
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.7,
    )

    content = response.choices[0].message.content

    if not content:
        raise ValueError("LLM returned an empty response.")

    return SuspectDialogueResponse.model_validate_json(content)



import json
from typing import List


def grade_submission(
    round_context: RoundSetup,
    passages: List[PassageInput],
    selected_suspect: str,
    student_explanation: str,
    student_application_answer: str,
) -> AssessmentResult:
    """Grades both the misconception diagnosis and the transfer application answer strictly against the source."""

    # 1. Prepare internal round context and answer key.
    internal_context = round_context.model_dump(mode="json")

    # 2. Prepare source passages.
    source_passages = [
        passage.model_dump(mode="json")
        for passage in passages
    ]

    # 3. Collect the student's submission.
    student_submission = {
        "selected_suspect": selected_suspect,
        "explanation": student_explanation,
        "application_answer": student_application_answer,
    }

    # 4. Build the grading prompt.
    user_prompt = f"""
INTERNAL ROUND CONTEXT AND ANSWER KEY:
{json.dumps(internal_context, ensure_ascii=False)}

SOURCE PASSAGES:
{json.dumps(source_passages, ensure_ascii=False)}

STUDENT SUBMISSION:
{json.dumps(student_submission, ensure_ascii=False)}

EXPECTED OUTPUT SCHEMA:
{json.dumps(
    AssessmentResult.model_json_schema(),
    ensure_ascii=False
)}

Evaluate the student's submission according to the grading
instructions.

Evaluate suspect selection, misconception diagnosis,
and transfer application independently.

Use the available scoring criteria and provide specific
feedback for each assessment component.

Return the final assessment as valid JSON.
"""

    # 5. Call the LLM.
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": GRADING_SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )

    # 6. Extract the generated assessment.
    content = response.choices[0].message.content

    if not content:
        raise ValueError("LLM returned an empty assessment.")

    # 7. Validate and return the assessment.
    return AssessmentResult.model_validate_json(content)