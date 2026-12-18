import json

import pytest

from app.ai import interface
from app.ai.schemas import AssessmentResult, RoundSetup, SuspectDialogueResponse


@pytest.mark.parametrize('original,target', [('A', 'A'), ('A', 'B'), ('B', 'A'), ('B', 'B')])
def test_random_slot_preserves_claims_and_grading(original, target, sample_concept,
                                                    sample_passages, seed_round, monkeypatch):
    generated = seed_round.model_copy(update={
        'flawed_suspect_id': original,
        'suspect_a_cited_pages': [4],
        'suspect_b_cited_pages': [],
        'misconception_logic': f'Suspect {original} confuses payload with SYN.',
    })
    seen = []

    class Provider:
        def generate(self, schema, system, user):
            if schema is RoundSetup:
                return generated
            if schema is interface.RoundAccuracyReview:
                return schema(suspect_a='incorrect' if original == 'A' else 'correct',
                    suspect_b='incorrect' if original == 'B' else 'correct',
                    application_solvable=True, evidence_supports_correct_claim=True, rubric_consistent=True)
            payload = json.loads(user)
            seen.append(payload['internal_round'])
            if schema is SuspectDialogueResponse:
                return schema(suspect_a_reply='A reply', suspect_b_reply='B reply', cited_pages=[4])
            assert schema is AssessmentResult
            return schema(identified_correct_suspect=False, explanation_score=2,
                          explanation_feedback='Good', application_passed=True,
                          application_feedback='Good', source_citations=[4], answer_key_summary='Explanation')

    monkeypatch.setattr(interface, 'get_provider', lambda: Provider())
    monkeypatch.setattr(interface.secrets, 'choice', lambda choices: target)
    result = interface.generate_investigation_round(sample_concept, sample_passages)
    assert result.flawed_suspect_id == target
    assert result.exact_source_quote == generated.exact_source_quote
    assert result.page_number == generated.page_number
    assert result.application_question == generated.application_question
    assert result.misconception_logic == f'Suspect {target} confuses payload with SYN.'
    # Display names belong to the slot, not to the AI-generated identity.
    assert result.suspect_a_name == 'Robin'
    assert result.suspect_b_name == 'Charlie'
    for field in ('initial_claim', 'cited_pages'):
        assert getattr(result, f'suspect_{target.lower()}_{field}') == getattr(generated, f'suspect_{original.lower()}_{field}')
        other_target = 'b' if target == 'A' else 'a'
        other_original = 'b' if original == 'A' else 'a'
        assert getattr(result, f'suspect_{other_target}_{field}') == getattr(generated, f'suspect_{other_original}_{field}')
    assert generated.flawed_suspect_id == original
    persisted = RoundSetup.model_validate_json(result.model_dump_json())
    # Neither dialogue nor grading draws another random slot.
    monkeypatch.setattr(interface.secrets, 'choice', lambda _: pytest.fail('round was randomized again'))
    interface.generate_suspect_replies(persisted, sample_passages, [], 'Why?')
    correct = interface.grade_submission(persisted, sample_passages, target, 'reason', 'answer')
    incorrect = interface.grade_submission(persisted, sample_passages, 'B' if target == 'A' else 'A', 'reason', 'answer')
    assert correct.identified_correct_suspect and correct.concept_completed
    assert not incorrect.identified_correct_suspect and not incorrect.concept_completed
    assert seen == [persisted.model_dump()] * 3
