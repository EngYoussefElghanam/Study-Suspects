"""Regression for broken MathML plus semantic review. No live APIs or original PDF."""
from types import SimpleNamespace
import pytest

from app.ai import interface
from app.ai.schemas import PassageInput, ExtractedConceptItem, RoundSetup
from app.ai.providers import AIInvalidResponse
from app.services.math_quality import suspect_math_transcription, review_required
from app.services.lecture_pipeline import active_sources, new_job
from app.services.study_text import clean_source_text
from test_structured_recovery import setup_transport, reply, draft

BROKEN = """[PaddleOCR page transcription — verify against original PDF]
## Amdahl's Law
Speedup =
E
x
e
c
u
t
i
o
n
Time after improvement
Time before improvement
Speedup = (1-f)/((1-f)+f/s)
"""
CORROBORATION = """A program runs in 100 seconds. Multiplications account for 80 seconds.
The unaffected part still takes 20 seconds.
Timeimproved = Timeunaffected + Timeaffected/(Improvement Factor)
No finite multiplication speedup can make the entire program five times faster.
"""


@pytest.fixture
def evidence():
    return [PassageInput(passage_id='p16', page_number=16, text_content=BROKEN),
            PassageInput(passage_id='p19', page_number=19, text_content=CORROBORATION)]


@pytest.fixture
def concept():
    return ExtractedConceptItem(title="Amdahl's Law", summary='Study overall speedup.',
                                source_passage_ids=['p16','p19'], page_numbers=[16,19])


def candidate(correct=False):
    setup = RoundSetup(suspect_a_name='Britt', suspect_b_name='Alex',
        suspect_a_initial_claim='If 50% of the program is improved 2X the overall speedup is 2.',
        suspect_b_initial_claim=('Only the affected time decreases. The unaffected part still takes 20 seconds.'
            if correct else 'Speedup = ((1-f)+f/s)/(1-f).'),
        suspect_a_cited_pages=[16], suspect_b_cited_pages=[19 if correct else 16],
        flawed_suspect_id='A', misconception_logic='Unaffected time does not become faster.',
        exact_source_quote='The unaffected part still takes 20 seconds.', page_number=19,
        application_question='Can a finite multiplication speedup produce a 5x overall improvement?').model_dump()
    options = interface._round_evidence([PassageInput(passage_id='p16',page_number=16,text_content=BROKEN),
            PassageInput(passage_id='p19',page_number=19,text_content=CORROBORATION)])
    return draft(setup, next(i for i, o in options.items() if o['quote'] == setup['exact_source_quote']))


def review(a='incorrect', b='correct', **changes):
    return dict(dict(suspect_a=a, suspect_b=b, application_solvable=True,
        evidence_supports_correct_claim=True, rubric_consistent=True), **changes)


def test_detect_math_without_rewriting_ambiguous_fraction(evidence):
    assert suspect_math_transcription(BROKEN)
    assert suspect_math_transcription('x\ny\nz\na\nb\nc\nd\n')
    assert not suspect_math_transcription('BFS uses a queue to visit nodes.')
    assert '(1-f)/((1-f)+f/s)' in clean_source_text(BROKEN)
    assert review_required(evidence)


def test_native_passage_not_suppressed_on_risky_paddle_page():
    rows = [SimpleNamespace(id='ocr',page_number=16,text_content=BROKEN),
            SimpleNamespace(id='native',page_number=16,text_content=CORROBORATION)]
    job = new_job([16], 'paddleocr', source_first=True, single_call=True, quality_review=True)
    job['visual_done'] = [16]
    assert {p.id for p in active_sources(rows,job)} == {'ocr','native'}


def test_both_wrong_rejected_and_replaced(monkeypatch, evidence, concept):
    _, calls = setup_transport(monkeypatch, [
        reply(candidate()), reply(review(b='incorrect')),
        reply(candidate(correct=True)), reply(review())])
    result = interface.generate_investigation_round(concept, evidence)
    assert 'The unaffected part still takes 20 seconds.' in (
        result.suspect_a_initial_claim if result.flawed_suspect_id == 'B' else result.suspect_b_initial_claim)
    assert len(calls) == 4
    assert 'Independently fact-check' in calls[1]['messages'][0]['content']
    assert 'source_quality_warnings' in calls[1]['messages'][1]['content']


def test_uncertain_or_inconsistent_review_never_saved(monkeypatch, evidence, concept):
    _, calls = setup_transport(monkeypatch, [
        reply(candidate()), reply(review(b='uncertain')),
        reply(candidate()), reply(review(rubric_consistent=False)),
        reply(candidate()), reply(review(b='uncertain'))])
    with pytest.raises(AIInvalidResponse):
        interface.generate_investigation_round(concept,evidence)
    assert len(calls) == 6


def test_valid_math_case_two_calls(monkeypatch, evidence, concept):
    _, calls = setup_transport(monkeypatch, [reply(candidate(correct=True)), reply(review())])
    assert interface.generate_investigation_round(concept,evidence)
    assert len(calls) == 2


def test_review_rejects_both_correct_even_if_rubric_says_ok(monkeypatch, evidence, concept):
    _, calls = setup_transport(monkeypatch,[reply(candidate()),reply(review(a='correct')),
        reply(candidate(correct=True)),reply(review())])
    assert interface.generate_investigation_round(concept,evidence)
    assert len(calls) == 4


def test_literal_arithmetic_is_checked_without_eval():
    from app.services.math_quality import arithmetic_contradiction
    assert arithmetic_contradiction('2 * (3 + 1) = 9')
    assert arithmetic_contradiction('Result: $20 + 80 / 2 = 70$')
    assert not arithmetic_contradiction('Result: $20 + 80 / 2 = 60$')
    assert not arithmetic_contradiction('Approximately 1 / 3 = 0.33')
    assert not arithmetic_contradiction('f/s = 2')



def test_malformed_review_retries_same_case(monkeypatch, evidence, concept):
    _, calls = setup_transport(monkeypatch, [
        reply(candidate(correct=True)), reply('not json'), reply(review())])
    result = interface.generate_investigation_round(concept, evidence)
    assert result.exact_source_quote == 'The unaffected part still takes 20 seconds.'
    assert len(calls) == 3
    assert calls[1]['messages'][1] == calls[2]['messages'][1]
    assert calls[2]['response_format']['type'] == 'json_object'


def test_strict_review_rejection_recovers_same_case(monkeypatch, evidence, concept):
    import httpx
    _, calls = setup_transport(monkeypatch, [
        reply(candidate(correct=True)), httpx.Response(400, json={'error': {'code': 'unsupported_schema'}}),
        reply(review())])
    assert interface.generate_investigation_round(concept, evidence)
    assert len(calls) == 3
    assert calls[1]['messages'][1] == calls[2]['messages'][1]



def test_two_invalid_review_formats_recover_same_candidate(monkeypatch, evidence, concept):
    _, calls = setup_transport(monkeypatch, [
        reply(candidate(correct=True)), reply('bad'), reply('still bad'), reply(review())])
    assert interface.generate_investigation_round(concept, evidence)
    assert len(calls) == 4
    assert all(call['messages'][1] == calls[1]['messages'][1] for call in calls[1:])
    assert 'response_format' not in calls[3]


def test_global_budget_bounds_nested_recovery(monkeypatch, evidence, concept):
    _, calls = setup_transport(monkeypatch, [
        reply(candidate(correct=True)), reply('bad'), reply('bad'), reply('bad'),
        reply(candidate(correct=True)), reply('bad'), reply('bad')])
    with pytest.raises(AIInvalidResponse):
        interface.generate_investigation_round(concept, evidence)
    assert len(calls) == 7
