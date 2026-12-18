"""Offline regression tests for the real compatible transport, not a fake generator."""
import json

import httpx
import pytest

from app.ai import interface
from app.ai.providers import AIInvalidResponse, AIProviderError, CompatibleProvider, GroqKeyPool, PooledGroqProvider
from app.ai.schemas import RoundSetup


def reply(content, finish='stop'):
    if not isinstance(content, str):
        content = json.dumps(content)
    return httpx.Response(200, json={'choices': [{'message': {'content': content}, 'finish_reason': finish}]})


def setup_transport(monkeypatch, responses, *, pooled=True):
    calls = []
    original = httpx.Client

    def handler(req):
        calls.append(json.loads(req.content))
        return responses.pop(0)

    monkeypatch.setattr(httpx, 'Client', lambda **kw: original(transport=httpx.MockTransport(handler), **kw))
    if pooled:
        provider = PooledGroqProvider('openai/gpt-oss-20b', GroqKeyPool(('key-one', 'key-two')),
                                      'https://api.groq.com/openai/v1', 10)
    else:
        provider = CompatibleProvider('other', 'key', 'https://example.invalid/v1', 10)
    monkeypatch.setattr(interface, 'get_provider', lambda: provider)
    return provider, calls


def round_setup():
    return RoundSetup(suspect_a_name='Ali', suspect_b_name='Salma',
        suspect_a_initial_claim='SYN consumes a number.', suspect_b_initial_claim='SYN does not consume one.',
        suspect_a_cited_pages=[4], suspect_b_cited_pages=[4], flawed_suspect_id='B',
        misconception_logic='SYN is counted.', exact_source_quote='A TCP SYN consumes a sequence number',
        page_number=4, application_question='Which sequence is acknowledged?')


def dialogue(page=4):
    return {'suspect_a_reply': 'SYN uses a number.', 'suspect_b_reply': 'I disagree.', 'cited_pages': [page]}


def test_strict_schema_first_attempt(monkeypatch, sample_passages):
    _, calls = setup_transport(monkeypatch, [reply(dialogue())])
    result = interface.generate_suspect_replies(round_setup(), sample_passages, [], 'How?')
    assert result.cited_pages == [4] and len(calls) == 1
    fmt = calls[0]['response_format']
    assert fmt['type'] == 'json_schema' and fmt['json_schema']['strict'] is True
    shape = fmt['json_schema']['schema']
    assert shape['additionalProperties'] is False
    assert set(shape['required']) == set(shape['properties'])


def test_malformed_and_ungrounded_are_recovered_in_one_budget(monkeypatch, sample_passages):
    _, calls = setup_transport(monkeypatch, [
        reply('not json'), reply(dialogue(999)), reply('```json\n'+json.dumps(dialogue())+'\n```')])
    assert interface.generate_suspect_replies(round_setup(), sample_passages, [], 'How?').cited_pages == [4]
    assert len(calls) == 3
    assert calls[1]['response_format'] == {'type': 'json_object'}
    assert 'response_format' not in calls[2]
    assert all(c['messages'][1] == calls[0]['messages'][1] for c in calls)


def test_strict_rejected_falls_back(monkeypatch, sample_passages):
    _, calls = setup_transport(monkeypatch, [httpx.Response(400, json={'error': {'code': 'unsupported_schema'}}),
                                             reply(dialogue())])
    assert interface.generate_suspect_replies(round_setup(), sample_passages, [], 'How?').cited_pages == [4]
    assert len(calls) == 2


def test_never_returns_invalid_output(monkeypatch, sample_passages):
    _, calls = setup_transport(monkeypatch, [reply(dialogue(999)), reply('no'), reply({'cited_pages': [4]})])
    with pytest.raises(AIInvalidResponse):
        interface.generate_suspect_replies(round_setup(), sample_passages, [], 'How?')
    assert len(calls) == 3


def test_rate_limit_is_not_retried(monkeypatch, sample_passages):
    _, calls = setup_transport(monkeypatch, [reply('bad'), httpx.Response(429, headers={'Retry-After':'30'})])
    with pytest.raises(AIProviderError) as exc:
        interface.generate_suspect_replies(round_setup(), sample_passages, [], 'How?')
    assert exc.value.status == 429 and len(calls) == 2


def test_non_groq_fallback(monkeypatch, sample_passages):
    _, calls = setup_transport(monkeypatch, [reply('bad'), reply(dialogue())], pooled=False)
    assert interface.generate_suspect_replies(round_setup(), sample_passages, [], 'How?').cited_pages == [4]
    assert calls[0]['response_format'] == {'type': 'json_object'}
    assert 'response_format' not in calls[1]


def test_grading_rejects_invalid_score_and_uses_locked_suspect(monkeypatch, sample_passages):
    valid = dict(identified_correct_suspect=False, explanation_score=2,
        explanation_feedback='Correct.', application_passed=True, application_feedback='Correct.',
        source_citations=[4], answer_key_summary='SYN consumes a number.')
    _, calls = setup_transport(monkeypatch, [reply(dict(valid, explanation_score=5)), reply(valid)])
    result = interface.grade_submission(round_setup(), sample_passages, 'B', 'SYN counts', '101')
    assert result.identified_correct_suspect is True and result.explanation_score == 2
    assert len(calls) == 2


def draft(setup, evidence_id):
    return {**{k: v for k, v in setup.items() if k not in (
        'exact_source_quote', 'page_number', 'suspect_a_cited_pages', 'suspect_b_cited_pages')},
        'evidence_id': evidence_id}


def test_round_setup_recovers_unknown_evidence_reference(monkeypatch, sample_passages, sample_concept):
    valid = draft(round_setup().model_dump(), 1)
    _, calls = setup_transport(monkeypatch, [reply(dict(valid, evidence_id=999)), reply(valid), reply(dict(suspect_a='correct', suspect_b='incorrect', application_solvable=True, evidence_supports_correct_claim=True, rubric_consistent=True))])
    result = interface.generate_investigation_round(sample_concept, sample_passages)
    assert result.exact_source_quote in sample_passages[0].text_content
    assert result.exact_source_quote == interface._round_evidence(sample_passages)[1]['quote']
    assert result.page_number == 4
    assert len(calls) == 3
    assert 'exact_source_quote' not in calls[0]['response_format']['json_schema']['schema']['properties']


def test_truncated_and_blank_reply_recovered(monkeypatch, sample_passages):
    _, calls = setup_transport(monkeypatch, [reply(dialogue(), finish='length'),
        reply(dict(dialogue(), suspect_a_reply='  ')), reply(dialogue())])
    assert interface.generate_suspect_replies(round_setup(), sample_passages, [], 'How?').suspect_a_reply
    assert len(calls) == 3


def test_explanation_auto_recovers(monkeypatch):
    from types import SimpleNamespace
    from app.services import lecture_pipeline as pipeline
    provider, calls = setup_transport(monkeypatch, [reply('NONE'),
        reply('Breadth-first search explores vertices in order of increasing distance.')])
    monkeypatch.setattr(pipeline, 'get_provider', lambda: provider)
    result = pipeline.explain_sources('Breadth-first search', [
        SimpleNamespace(id='p1', page_number=1, text_content='Breadth-first search explores vertices in order of increasing distance.')])
    assert 'Breadth-first search' in result and len(calls) == 2


def test_explanation_recovers_html_only_and_truncated_output(monkeypatch):
    from types import SimpleNamespace
    from app.services import lecture_pipeline as pipeline
    provider, calls = setup_transport(monkeypatch, [
        reply('<div style="text-align:center"></div>'),
        reply('Unfinished explanation.', finish='length'),
        reply('Kruskal sorts edges and adds edges only across separate components.')])
    monkeypatch.setattr(pipeline, 'get_provider', lambda: provider)
    result = pipeline.explain_sources('Kruskal', [
        SimpleNamespace(id='p1', page_number=1,
                        text_content='Kruskal sorts edges and adds edges only across separate components.')])
    assert result.startswith('Kruskal') and len(calls) == 3
    assert 'concise standalone explanation' in calls[2]['messages'][0]['content']
