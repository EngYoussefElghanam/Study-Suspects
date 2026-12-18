from app.ai import interface
from app.ai.schemas import ConceptMapExtraction, RoundSetup


def test_concept_map_structured_output(sample_passages, monkeypatch):
    class Provider:
        def generate(self, schema, system, user):
            return schema.model_validate({'concepts':[{'title':'TCP handshake','summary':'SYN consumes a sequence number.', 'evidence':[{'passage_id':'p-1','quote':'A TCP SYN consumes a sequence number'}]}]})
    monkeypatch.setattr(interface,'get_provider',lambda:Provider())
    result = interface.extract_concepts(sample_passages)
    assert isinstance(result, ConceptMapExtraction)
    assert result.concepts[0].page_numbers == [4]


def test_round_setup_structured_output(sample_concept, sample_passages, seed_round, monkeypatch):
    class Provider:
        def generate(self, schema, system, user):
            if schema is interface.RoundAccuracyReview:
                return schema(suspect_a='correct', suspect_b='incorrect', application_solvable=True,
                    evidence_supports_correct_claim=True, rubric_consistent=True)
            return seed_round
    monkeypatch.setattr(interface,'get_provider',lambda:Provider())
    assert isinstance(interface.generate_investigation_round(sample_concept,sample_passages), RoundSetup)
