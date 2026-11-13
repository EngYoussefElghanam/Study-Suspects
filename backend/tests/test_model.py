from app.ai.schemas import ConceptMapExtraction, RoundSetup
from app.ai.functions import extract_concepts, generate_investigation_round


def test_concept_map_structured_output(sample_passages):

    result = extract_concepts(sample_passages)

    assert result is not None
    assert isinstance(result, ConceptMapExtraction)


def test_round_setup_structured_output(sample_concept, sample_passages):

    result = generate_investigation_round(
        sample_concept,
        sample_passages
    )

    assert result is not None
    assert isinstance(result, RoundSetup)