"""Every subject needs a semantic review, including prose without math markers."""
import json
import pytest
from app.ai import interface
from app.ai.schemas import PassageInput, ExtractedConceptItem
from app.ai.providers import AIInvalidResponse
from test_structured_recovery import setup_transport, reply

TEXT = 'Greedy algorithms make a locally optimal choice at each step. Correctness and running time depend on the particular problem and implementation.'


def verdict(a='correct', b='incorrect'):
    return dict(suspect_a=a, suspect_b=b, application_solvable=True,
                evidence_supports_correct_claim=True, rubric_consistent=True)


def candidate(bad=False):
    return dict(suspect_a_name='Alex', suspect_b_name='Sam',
        suspect_a_initial_claim=('Greedy algorithms always run in linear time.' if bad
            else 'A greedy algorithm chooses a locally optimal option at each step.'),
        suspect_b_initial_claim='A greedy algorithm always produces a globally optimal solution.',
        flawed_suspect_id='B', misconception_logic='Local choices need not imply global optimality.',
        application_question='Does choosing a local best option by itself prove global optimality?',
        evidence_id=1)


def inputs():
    return (ExtractedConceptItem(title='Greedy algorithms', summary=TEXT,
        source_passage_ids=['p1'], page_numbers=[1]),
        [PassageInput(passage_id='p1', page_number=1, text_content=TEXT)])


def test_plain_prose_both_wrong_is_replaced_before_return(monkeypatch):
    _, calls = setup_transport(monkeypatch, [
        reply(candidate(True)), reply(verdict('incorrect', 'incorrect')),
        reply(candidate()), reply(verdict())])
    result = interface.generate_investigation_round(*inputs())
    assert 'always run in linear time' not in result.suspect_a_initial_claim + result.suspect_b_initial_claim
    assert len(calls) == 4
    review_payload = json.loads(calls[1]['messages'][1]['content'])['proposed_case']
    assert 'flawed_suspect_id' not in review_payload and 'misconception_logic' not in review_payload


@pytest.mark.parametrize('a,b', [('incorrect','incorrect'), ('correct','correct'), ('uncertain','incorrect')])
def test_invalid_case_never_returned_when_all_reviews_reject(monkeypatch, a, b):
    _, calls = setup_transport(monkeypatch,
        [item for _ in range(3) for item in (reply(candidate(True)), reply(verdict(a,b)))])
    with pytest.raises(AIInvalidResponse):
        interface.generate_investigation_round(*inputs())
    assert len(calls) == 6


def test_valid_plain_prose_always_gets_review(monkeypatch):
    _, calls = setup_transport(monkeypatch, [reply(candidate()), reply(verdict())])
    assert interface.generate_investigation_round(*inputs())
    assert len(calls) == 2


@pytest.mark.parametrize('target', ['A', 'B'])
def test_suspect_names_never_reveal_the_answer(monkeypatch, target):
    draft = candidate()
    draft.update(suspect_a_name='Dr. Accurate', suspect_b_name='Prof. Misconception',
                 misconception_logic='Prof. Misconception wrongly assumes global optimality.')
    monkeypatch.setattr(interface.secrets, 'choice', lambda _: target)
    _, calls = setup_transport(monkeypatch, [reply(draft), reply(verdict())])
    result = interface.generate_investigation_round(*inputs())
    assert result.suspect_a_name == interface.SUSPECT_NAMES['A']
    assert result.suspect_b_name == interface.SUSPECT_NAMES['B']
    assert result.flawed_suspect_id == target
    assert result.misconception_logic.startswith(interface.SUSPECT_NAMES[target])
    assert 'Prof. Misconception' not in result.model_dump_json()
    assert 'Dr. Accurate' not in calls[1]['messages'][1]['content']
    assert result.exact_source_quote in TEXT
