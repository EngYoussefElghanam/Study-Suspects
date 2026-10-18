import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from app.main import app
from app.ai.schemas import ConceptMapExtraction, RoundSetup, PassageInput, ExtractedConceptItem, SuspectDialogueResponse, AssessmentResult
from app.ai.validation import validate_concept_map, validate_round_setup, UngroundedGeneration


client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_scaffold_does_not_fake_live_round():
    result = client.get("/api/rounds/example")
    assert result.status_code == 501
    assert result.json()["detail"]["error_code"] == "NOT_IMPLEMENTED"


def test_openai_models_have_no_omissible_fields():
    for schema in (ConceptMapExtraction, RoundSetup):
        definitions = schema.model_json_schema()
        assert set(definitions.get("properties", {})) == set(definitions.get("required", []))


def test_round_setup_requires_suspect_names():
    with pytest.raises(ValidationError):
        RoundSetup.model_validate({})


def test_grounding_validation():
    passage = PassageInput(passage_id="p-1", page_number=4, text_content="TCP SYN consumes a number.")
    c = ExtractedConceptItem(title="TCP", summary="SYN", source_passage_ids=["p-1"], page_numbers=[4])
    validate_concept_map(ConceptMapExtraction(concepts=[c]), [passage])
    with pytest.raises(UngroundedGeneration):
        validate_concept_map(ConceptMapExtraction(concepts=[c.model_copy(update={"page_numbers": [5]})]), [passage])
    good = RoundSetup(
        suspect_a_name="Omar", suspect_b_name="Sara",
        suspect_a_initial_claim="SYN consumes a number.", suspect_a_cited_pages=[4],
        suspect_b_initial_claim="SYN consumes none.", suspect_b_cited_pages=[4],
        flawed_suspect_id="B", misconception_logic="Confuses payload with SYN flag.",
        exact_source_quote="TCP SYN consumes a number.", page_number=4,
        application_question="How would the ACK change?",
    )
    validate_round_setup(good, [passage])
    with pytest.raises(UngroundedGeneration):
        validate_round_setup(good.model_copy(update={"exact_source_quote": "not in PDF"}), [passage])


def test_structured_output_json_schema_avoids_unsupported_constraints():
    # OpenAI strict Structured Outputs supports a restricted JSON-Schema subset.
    from json import dumps
    forbidden = ('"minItems"', '"maxItems"', '"minimum"', '"maximum"')
    for model in (ConceptMapExtraction, RoundSetup, SuspectDialogueResponse, AssessmentResult):
        schema = model.model_json_schema()
        serialized = dumps(schema)
        assert all(token not in serialized for token in forbidden)
        assert schema["additionalProperties"] is False
