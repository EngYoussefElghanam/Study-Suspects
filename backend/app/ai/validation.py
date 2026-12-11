"""Deterministic validation. An exact quote existing is necessary but not sufficient for truth."""
from app.ai.schemas import ConceptMapExtraction, PassageInput, RoundSetup
from collections.abc import Sequence

from app.services.pdf_parser import ExtractedPassage, VISION_LABEL

class UngroundedGeneration(ValueError):
    pass


def validate_concept_map(result: ConceptMapExtraction, passages: list[PassageInput]) -> None:
    by_id = {p.passage_id: p for p in passages}
    for concept in result.concepts:
        if not all(passage_id in by_id for passage_id in concept.source_passage_ids):
            raise UngroundedGeneration("A concept cites an unknown passage ID")
        expected_pages = {by_id[p_id].page_number for p_id in concept.source_passage_ids}
        if set(concept.page_numbers) != expected_pages:
            raise UngroundedGeneration("Concept page numbers do not match cited passage IDs")


def validate_round_setup(result: RoundSetup, passages: list[PassageInput]) -> None:
    matching = [
        p for p in passages
        if p.page_number == result.page_number and not p.text_content.startswith(VISION_LABEL)
        and result.exact_source_quote.strip() and result.exact_source_quote in p.text_content
    ]
    if not matching:
        raise UngroundedGeneration("Quote is not a verbatim substring on the cited page")
    valid_pages = {p.page_number for p in passages}
    if not set(result.suspect_a_cited_pages).issubset(valid_pages):
        raise UngroundedGeneration("Suspect A cites a page not present in passages")
    if not set(result.suspect_b_cited_pages).issubset(valid_pages):
        raise UngroundedGeneration("Suspect B cites a page not present in passages")





def validate_passage_ids(
    passages: Sequence[ExtractedPassage],
) -> bool:
    """Ensure every passage has a unique, non-empty ID."""

    passage_ids = [passage.passage_id for passage in passages]

    if any(not passage_id.strip() for passage_id in passage_ids):
        raise ValueError("Passage ID cannot be empty")

    if len(passage_ids) != len(set(passage_ids)):
        raise ValueError("Duplicate passage IDs found")

    return True


def validate_source_citation(
    passages: Sequence[ExtractedPassage],
    passage_id: str,
    page_number: int,
    exact_quote: str,
) -> bool:
    """Validate passage ID, page number, and exact quote."""

    validate_passage_ids(passages)

    passage = next(
        (
            item for item in passages
            if item.passage_id == passage_id
        ),
        None,
    )

    if passage is None:
        raise ValueError(f"Unknown passage ID: {passage_id}")

    if passage.page_number != page_number:
        raise ValueError(
            f"Incorrect page number: expected {passage.page_number}, "
            f"got {page_number}"
        )

    if not exact_quote or not exact_quote.strip():
        raise ValueError("Exact quote cannot be empty")

    if exact_quote not in passage.text_content:
        raise ValueError("Exact quote not found in the referenced passage")

    return True
