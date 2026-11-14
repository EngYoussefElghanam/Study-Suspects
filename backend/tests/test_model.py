"""No real API credentials or network needed: validate task/provider separation."""
from app.ai import interface as ai
from app.ai.schemas import (
    ConceptMapExtraction, RoundSetup, SuspectDialogueResponse, AssessmentResult,
)


class FakeProvider:
    def __init__(self, results):
        self.results = results
        self.calls = []

    def generate(self, schema, system_prompt, user_prompt):
        self.calls.append((schema, system_prompt, user_prompt))
        return self.results[schema]


def test_all_four_ai_operations_independent_of_vendor(monkeypatch, sample_passages,
                                                      sample_concept, seed_round):
    concept_map = ConceptMapExtraction(concepts=[sample_concept])
    reply = SuspectDialogueResponse(suspect_a_reply="SYN consumes one number.",
                                    suspect_b_reply="I think SYN consumes none.", cited_pages=[4])
    # Deliberately dishonest provider field; app must correct it from the private key.
    grade = AssessmentResult(identified_correct_suspect=True, explanation_score=2,
                             explanation_feedback="Correctly named the sequence issue (p. 4).",
                             application_passed=True,
                             application_feedback="Correct transfer after SYN-ACK.",
                             source_citations=[4], answer_key_summary="B is wrong; SYN uses a number.")
    provider = FakeProvider({ConceptMapExtraction: concept_map, RoundSetup: seed_round,
                             SuspectDialogueResponse: reply, AssessmentResult: grade})
    monkeypatch.setattr(ai, "get_provider", lambda: provider)
    assert ai.extract_concepts(sample_passages) == concept_map
    assert ai.generate_investigation_round(sample_concept, sample_passages) == seed_round
    assert ai.generate_suspect_replies(seed_round, sample_passages, [], "Why?") == reply
    result = ai.grade_submission(seed_round, sample_passages, "A", "SYN consumes one number", "ACK")
    assert result.identified_correct_suspect is False
    assert result.concept_completed is False
    assert [call[0] for call in provider.calls] == [
        ConceptMapExtraction, RoundSetup, SuspectDialogueResponse, AssessmentResult]


def test_no_ai_setup_required_on_import(monkeypatch):
    monkeypatch.delenv("AI_MODEL", raising=False)
    monkeypatch.delenv("AI_API_KEY", raising=False)
    # Modules can be imported without initializing a provider or making HTTP calls.
    assert callable(ai.extract_concepts)
