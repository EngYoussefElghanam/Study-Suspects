"""Offline fixtures for source validation and model orchestration tests."""
import pytest
from app.ai.schemas import PassageInput, ExtractedConceptItem, RoundSetup
from app.services.pdf_parser import ExtractedPassage


@pytest.fixture
def sample_passages():
    return [PassageInput(
        passage_id="p-1", page_number=4,
        text_content="A TCP SYN consumes a sequence number during the three-way handshake. "
                     "The receiver replies with SYN-ACK, then the sender acknowledges it."
    )]


@pytest.fixture
def passages(sample_passages):
    return [ExtractedPassage(**p.model_dump()) for p in sample_passages]


@pytest.fixture
def sample_concept():
    return ExtractedConceptItem(title="TCP handshake", summary="TCP SYN uses one sequence number.",
                                source_passage_ids=["p-1"], page_numbers=[4])


@pytest.fixture
def seed_round():
    return RoundSetup(
        suspect_a_name="Omar", suspect_b_name="Sara",
        suspect_a_initial_claim="SYN consumes one sequence number.", suspect_a_cited_pages=[4],
        suspect_b_initial_claim="SYN consumes no sequence number.", suspect_b_cited_pages=[4],
        flawed_suspect_id="B", misconception_logic="SYN never uses sequence numbers.",
        exact_source_quote="A TCP SYN consumes a sequence number", page_number=4,
        application_question="What happens after SYN-ACK?",
    )


@pytest.fixture(autouse=True)
def default_document_provider(monkeypatch):
    # Keep offline tests independent of the developer's .env.
    # Smart/PaddleOCR tests explicitly opt into their own processing modes.
    monkeypatch.setenv("PDF_EXTRACTION_MODE", "hybrid")
    monkeypatch.setenv("PDF_EXTRACTION_PROVIDER", "groq")
    monkeypatch.setenv("LECTURE_SOURCE_FIRST", "false")

    monkeypatch.setenv("LECTURE_SINGLE_CALL", "false")

    monkeypatch.setenv("LECTURE_QUALITY_REVIEW", "false")
