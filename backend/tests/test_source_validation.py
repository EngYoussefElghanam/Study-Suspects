
import pytest

from app.services.pdf_parser import ExtractedPassage
from app.ai.schemas import RoundSetup
from app.ai.validation import (
    validate_passage_ids,
    validate_source_citation,
)


def test_passage_id(passages: list[ExtractedPassage]):
    assert validate_passage_ids(passages)


def test_valid_source_citation(
    passages: list[ExtractedPassage],
    seed_round: RoundSetup,
):
    # Find the passage containing the exact source quote
    matching_passages = [
        passage for passage in passages
        if seed_round.exact_source_quote in passage.text_content
    ]

    assert matching_passages

    passage = matching_passages[0]

    assert passage.page_number == seed_round.page_number

    assert validate_source_citation(
        passages=passages,
        passage_id=passage.passage_id,
        page_number=seed_round.page_number,
        exact_quote=seed_round.exact_source_quote,
    )


def test_unknown_passage_id(passages: list[ExtractedPassage]):
    existing_ids = {passage.passage_id for passage in passages}

    unknown_id = "__unknown_passage_id__"
    assert unknown_id not in existing_ids

    with pytest.raises(ValueError, match="Unknown passage ID"):
        validate_source_citation(
            passages=passages,
            passage_id=unknown_id,
            page_number=1,
            exact_quote="Any quote",
        )


def test_incorrect_page_number(
    passages: list[ExtractedPassage],
    seed_round: RoundSetup,
):
    matching_passages = [
        passage for passage in passages
        if seed_round.exact_source_quote in passage.text_content
    ]

    assert matching_passages

    passage = matching_passages[0]
    wrong_page = passage.page_number + 1

    with pytest.raises(ValueError, match="Incorrect page number"):
        validate_source_citation(
            passages=passages,
            passage_id=passage.passage_id,
            page_number=wrong_page,
            exact_quote=seed_round.exact_source_quote,
        )


def test_nonexistent_exact_quote(
    passages: list[ExtractedPassage],
    seed_round: RoundSetup,
):
    matching_passages = [
        passage for passage in passages
        if seed_round.exact_source_quote in passage.text_content
    ]

    assert matching_passages

    passage = matching_passages[0]

    nonexistent_quote = "__this_quote_does_not_exist__"

    with pytest.raises(ValueError, match="Exact quote not found"):
        validate_source_citation(
            passages=passages,
            passage_id=passage.passage_id,
            page_number=passage.page_number,
            exact_quote=nonexistent_quote,
        )


