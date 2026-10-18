"""Deterministic validation. An exact quote existing is necessary but not sufficient for truth."""
from app.ai.schemas import ConceptMapExtraction, PassageInput, RoundSetup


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
        if p.page_number == result.page_number and result.exact_source_quote in p.text_content
    ]
    if not matching:
        raise UngroundedGeneration("Quote is not a verbatim substring on the cited page")
    valid_pages = {p.page_number for p in passages}
    if not set(result.suspect_a_cited_pages).issubset(valid_pages):
        raise UngroundedGeneration("Suspect A cites a page not present in passages")
    if not set(result.suspect_b_cited_pages).issubset(valid_pages):
        raise UngroundedGeneration("Suspect B cites a page not present in passages")
