"""Student 2 end-to-end backend tests with a test database and fake AI adapter.

The fake functions only verify integration plumbing. They are NOT Student 3's real AI.
"""
from pathlib import Path

import fitz
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.api.auth import CurrentUser, get_current_user
from app.models import Base, get_session
from app.ai import interface as ai
from app.ai.schemas import ConceptMapExtraction, ExtractedConceptItem, RoundSetup, SuspectDialogueResponse, AssessmentResult


@pytest.fixture
def env(tmp_path: Path, monkeypatch):
    engine = create_engine(f'sqlite:///{tmp_path / "integration.db"}', connect_args={'check_same_thread': False, 'timeout': 10})
    @event.listens_for(engine, "connect")
    def foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
    identity = {'id': 'user-alice', 'email': 'alice@example.test'}

    def mock_user():
        return CurrentUser(**identity)

    def session_override():
        with SessionLocal() as session:
            yield session

    app.dependency_overrides[get_current_user] = mock_user
    app.dependency_overrides[get_session] = session_override
    monkeypatch.setenv('PRIVATE_UPLOAD_DIR', str(tmp_path / 'private'))
    monkeypatch.setenv('STORAGE_BACKEND', 'local')
    monkeypatch.setenv('APP_ENV', 'development')
    monkeypatch.setenv('AI_MODE', 'disabled')
    # Tests must not inherit CONCEPT_EXTRACTION_MODE=manual from the developer's .env.
    monkeypatch.setenv('CONCEPT_EXTRACTION_MODE', 'manual')
    with TestClient(app) as client:
        yield client, identity, monkeypatch, tmp_path
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def fake_ai(env):
    client, identity, monkeypatch, tmp = env
    calls = {'concepts': 0, 'setup': 0, 'ask': 0, 'grade': 0}

    def extract(passages):
        calls['concepts'] += 1
        p = passages[0]
        return ConceptMapExtraction(concepts=[ExtractedConceptItem(
            title='TCP handshake', summary='SYN uses sequence numbers',
            source_passage_ids=[p.passage_id], page_numbers=[p.page_number])])

    def setup(concept, passages):
        calls['setup'] += 1
        p = passages[0]
        return RoundSetup(suspect_a_name='Omar', suspect_b_name='Sara',
            suspect_a_initial_claim='SYN consumes a sequence number', suspect_a_cited_pages=[p.page_number],
            suspect_b_initial_claim='SYN consumes no number', suspect_b_cited_pages=[p.page_number],
            flawed_suspect_id='B', misconception_logic='payload vs SYN',
            exact_source_quote='SYN consumes a sequence number', page_number=p.page_number,
            application_question='What will ACK be?')

    def ask(round_context, passages, history, question):
        calls['ask'] += 1
        return SuspectDialogueResponse(suspect_a_reply='One number is used.',
            suspect_b_reply='No sequence number is consumed.', cited_pages=[passages[0].page_number])

    def grade(round_context, passages, accused, explanation, app_answer):
        calls['grade'] += 1
        return AssessmentResult(identified_correct_suspect=accused == 'B',
            explanation_score=2 if accused == 'B' else 0, explanation_feedback='Good reasoning.',
            application_passed=app_answer == '101', application_feedback='Check ACK.',
            source_citations=[passages[0].page_number], answer_key_summary='B is flawed: SYN consumes one.')

    monkeypatch.setattr(ai, 'extract_concepts', extract)
    monkeypatch.setattr(ai, 'generate_investigation_round', setup)
    monkeypatch.setattr(ai, 'generate_suspect_replies', ask)
    monkeypatch.setattr(ai, 'grade_submission', grade)
    monkeypatch.setenv('AI_MODE', 'live')
    # These tests explicitly exercise AI extraction; the user-facing demo uses manual mode.
    monkeypatch.setenv('CONCEPT_EXTRACTION_MODE', 'ai')
    return calls


def notes(client):
    return client.post('/api/documents/upload', data={
        'title': 'Network lecture',
        'raw_text': ('SYN consumes a sequence number, while ACK acknowledges the SYN. '
                     'The three-way handshake includes SYN, SYN-ACK and ACK. ') * 3,
    })


def test_notes_drafts_edit_ownership(env):
    client, identity, _, _ = env
    res = notes(client)
    assert res.status_code == 201, res.text
    doc = res.json()
    assert doc['status'] == 'ready' and doc['concepts_extracted'] == 0
    concept = client.get(f'/api/documents/{doc["document_id"]}/concepts').json()['concepts'][0]
    assert not concept['is_approved']
    assert concept['title'].startswith('Manual review')
    assert concept['page_numbers'] == [1]
    assert client.get('/api/documents').json()[0]['concepts_total'] > 0
    assert client.get(f'/api/documents/{doc["document_id"]}/passages').json()[0]['page'] == 1
    res = client.post('/api/rounds/start', json={'concept_id': concept['concept_id']})
    assert res.status_code == 409
    res = client.put(f'/api/concepts/{concept["concept_id"]}', json={
        'title': 'SYN handshakes', 'summary': 'Uses sequence numbers', 'is_approved': True})
    assert res.status_code == 200
    assert res.json()['is_approved']
    identity.update(id='user-bob', email='bob@example.test')
    assert client.get(f'/api/documents/{doc["document_id"]}/concepts').status_code == 404
    assert client.get(f'/api/documents/{doc["document_id"]}/passages').status_code == 404
    assert client.put(f'/api/concepts/{concept["concept_id"]}', json={
        'title': 'stolen', 'summary': '', 'is_approved': True}).status_code == 404
    assert client.post('/api/rounds/start', json={'concept_id': concept['concept_id']}).status_code == 404


def test_pdf_sparse_cover_upload_and_validation(env):
    client, _, _, temp = env
    pdf = fitz.open()
    pdf.new_page()  # sparse cover
    page = pdf.new_page()
    page.insert_text((40, 80), 'SYN consumes a sequence number and TCP includes SYN-ACK. ' * 3)
    data = pdf.tobytes()
    pdf.close()
    res = client.post('/api/documents/upload', files={'file': ('lecture.pdf', data, 'application/pdf')}, data={'title': 'Lecture PDF'})
    assert res.status_code == 201, res.text
    item = res.json()
    assert item['page_count'] == 2
    rows = client.get(f'/api/documents/{item["document_id"]}/passages').json()
    assert rows and all(row['page'] == 2 for row in rows)
    assert any(temp.joinpath('private').rglob('*.pdf'))
    bad = client.post('/api/documents/upload', files={'file': ('bad.pdf', b'not a pdf', 'application/pdf')})
    assert bad.status_code == 422 and bad.json()['error_code'] == 'INVALID_PDF'
    too_small = client.post('/api/documents/upload', data={'raw_text': 'abc'})
    assert too_small.status_code == 422 and too_small.json()['error_code'] == 'NOTES_TOO_SHORT'


def test_real_api_boundary_round_cap_resume_submit_retry_and_privacy(env, fake_ai):
    client, identity, monkeypatch, _ = env
    doc = notes(client)
    assert doc.status_code == 201, doc.text
    doc_id = doc.json()['document_id']
    concept = client.get(f'/api/documents/{doc_id}/concepts').json()['concepts'][0]
    assert concept['is_approved'] and fake_ai['concepts'] == 1
    start = client.post('/api/rounds/start', json={'concept_id': concept['concept_id']})
    assert start.status_code == 200, start.text
    round_id = start.json()['round_id']
    assert client.post('/api/rounds/start', json={'concept_id': concept['concept_id']}).json()['round_id'] == round_id
    state = client.get(f'/api/rounds/{round_id}')
    assert state.status_code == 200
    state = state.json()
    assert state['submission_result'] is None and state['questions_remaining'] == 3
    for secret in ['flawed_suspect', 'misconception_logic', 'hidden_answer_key', 'answer_key']:
        assert secret not in str(state)
    identity.update(id='user-bob', email='bob@example.test')
    assert client.get(f'/api/rounds/{round_id}').status_code == 404
    assert client.post(f'/api/rounds/{round_id}/ask', json={'question': 'hi'}).status_code == 404
    assert client.post(f'/api/rounds/{round_id}/submit', json={
        'accused_suspect':'B', 'explanation':'test', 'application_answer':'101'}).status_code == 404
    identity.update(id='user-alice', email='alice@example.test')
    first = client.post(f'/api/rounds/{round_id}/ask', json={'question': 'what?'}, headers={'Idempotency-Key': 'same-key'})
    assert first.status_code == 200, first.text
    assert first.json()['questions_remaining'] == 2
    repeated = client.post(f'/api/rounds/{round_id}/ask', json={'question': 'what?'}, headers={'Idempotency-Key': 'same-key'})
    assert repeated.status_code == 200 and repeated.json() == first.json()
    assert fake_ai['ask'] == 1
    mismatch = client.post(f'/api/rounds/{round_id}/ask', json={'question': 'different?'}, headers={'Idempotency-Key': 'same-key'})
    assert mismatch.status_code == 409
    for i in range(2):
        assert client.post(f'/api/rounds/{round_id}/ask', json={'question': f'turn {i}'}).status_code == 200
    assert client.post(f'/api/rounds/{round_id}/ask', json={'question':'fourth question'}).status_code == 409
    assert client.get(f'/api/rounds/{round_id}').json()['questions_remaining'] == 0
    monkeypatch.setattr(ai, 'generate_suspect_replies', lambda *args: (_ for _ in ()).throw(RuntimeError('model failure')))
    assert client.post(f'/api/rounds/{round_id}/ask', json={'question':'fourth question'}).status_code == 409
    submit = client.post(f'/api/rounds/{round_id}/submit', json={'accused_suspect':'B', 'explanation':'SYN uses one sequence number', 'application_answer':'101'})
    assert submit.status_code == 200, submit.text
    assert submit.json()['concept_completed'] and submit.json()['application_passed']
    assert client.post(f'/api/rounds/{round_id}/submit', json={'accused_suspect':'A', 'explanation':'wrong', 'application_answer':'no'}).json() == submit.json()
    assert fake_ai['grade'] == 1
    refreshed = client.get(f'/api/rounds/{round_id}').json()
    assert refreshed['state'] == 'submitted' and len(refreshed['dialogue_history']) == 3
    assert refreshed['submission_result']['answer_key'] == submit.json()['answer_key']
    progress = client.get('/api/documents').json()[0]
    assert progress['concepts_completed'] == 1 and progress['concepts_applied'] == 1
    dispute = client.post(f'/api/rounds/{round_id}/dispute', json={'reason':'MY_EXPLANATION_WAS_ACCURATE', 'comment':'please check'})
    assert dispute.status_code == 200 and dispute.json()['disputed_flag']
    assert client.get(f'/api/rounds/{round_id}').json()['disputed_flag'] is True
    assert client.post(f'/api/rounds/{round_id}/ask', json={'question':'after submit'}).status_code == 409


def test_failed_ai_dialogue_does_not_consume_question(env, fake_ai):
    client, _, monkeypatch, _ = env
    doc = notes(client).json()
    concept = client.get(f'/api/documents/{doc["document_id"]}/concepts').json()['concepts'][0]
    rid = client.post('/api/rounds/start', json={'concept_id':concept['concept_id']}).json()['round_id']
    def fail(*args): raise RuntimeError('LLM down')
    monkeypatch.setattr(ai, 'generate_suspect_replies', fail)
    res = client.post(f'/api/rounds/{rid}/ask', json={'question':'Can you explain?'})
    assert res.status_code == 503
    assert client.get(f'/api/rounds/{rid}').json()['questions_remaining'] == 3
    assert not client.get(f'/api/rounds/{rid}').json()['dialogue_history']


def test_simultaneous_same_request_key_only_counts_once(env, fake_ai):
    from concurrent.futures import ThreadPoolExecutor
    from time import sleep
    client, _, monkeypatch, _ = env
    doc = notes(client).json()
    concept = client.get(f'/api/documents/{doc["document_id"]}/concepts').json()['concepts'][0]
    rid = client.post('/api/rounds/start', json={'concept_id': concept['concept_id']}).json()['round_id']

    def slow_dialogue(round_context, passages, history, question):
        sleep(0.1)
        return SuspectDialogueResponse(suspect_a_reply='A', suspect_b_reply='B', cited_pages=[1])

    monkeypatch.setattr(ai, 'generate_suspect_replies', slow_dialogue)

    def run():
        return client.post(f'/api/rounds/{rid}/ask', json={'question': 'What about ACK?'},
                           headers={'Idempotency-Key': 'shared-key'})

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: run(), range(2)))
    assert all(r.status_code == 200 for r in results), [(r.status_code, r.text) for r in results]
    assert results[0].json() == results[1].json()
    state = client.get(f'/api/rounds/{rid}').json()
    assert state['questions_remaining'] == 2 and len(state['dialogue_history']) == 1


def test_fourth_question_during_two_final_asks(env, fake_ai):
    from concurrent.futures import ThreadPoolExecutor
    from time import sleep
    client, _, monkeypatch, _ = env
    doc = notes(client).json()
    concept = client.get(f'/api/documents/{doc["document_id"]}/concepts').json()['concepts'][0]
    rid = client.post('/api/rounds/start', json={'concept_id': concept['concept_id']}).json()['round_id']
    for i in range(2):
        assert client.post(f'/api/rounds/{rid}/ask', json={'question':f'first {i}'}).status_code == 200

    def slow_dialogue(round_context, passages, history, question):
        sleep(.1)
        return SuspectDialogueResponse(suspect_a_reply='A', suspect_b_reply='B', cited_pages=[1])
    monkeypatch.setattr(ai, 'generate_suspect_replies', slow_dialogue)

    def run(i):
        return client.post(f'/api/rounds/{rid}/ask', json={'question': f'final {i}'})
    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = [r.status_code for r in pool.map(run, [1, 2])]
    assert sorted(statuses) == [200, 409], statuses
    state = client.get(f'/api/rounds/{rid}').json()
    assert state['questions_remaining'] == 0 and len(state['dialogue_history']) == 3


def test_simultaneous_submissions_grade_once(env, fake_ai):
    from concurrent.futures import ThreadPoolExecutor
    from time import sleep
    client, _, monkeypatch, _ = env
    doc = notes(client).json()
    concept = client.get(f'/api/documents/{doc["document_id"]}/concepts').json()['concepts'][0]
    rid = client.post('/api/rounds/start', json={'concept_id': concept['concept_id']}).json()['round_id']
    called = []

    def slow_grade(round_context, passages, accused, explanation, app_answer):
        called.append('graded')
        sleep(0.1)
        return AssessmentResult(identified_correct_suspect=True, explanation_score=2,
            explanation_feedback='Well done', application_passed=True,
            application_feedback='Correct', source_citations=[1], answer_key_summary='B is incorrect')

    monkeypatch.setattr(ai, 'grade_submission', slow_grade)
    payload = {'accused_suspect': 'B', 'explanation':'Source proof', 'application_answer':'101'}
    def run():
        return client.post(f'/api/rounds/{rid}/submit', json=payload)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: run(), [1, 2]))
    assert all(r.status_code == 200 for r in results), [(r.status_code,r.text) for r in results]
    assert results[0].json() == results[1].json()
    assert called == ['graded']


def test_invalid_ai_citation_rolls_back_question(env, fake_ai):
    client, _, monkeypatch, _ = env
    doc = notes(client).json()
    concept = client.get(f'/api/documents/{doc["document_id"]}/concepts').json()['concepts'][0]
    rid = client.post('/api/rounds/start', json={'concept_id': concept['concept_id']}).json()['round_id']
    monkeypatch.setattr(ai, 'generate_suspect_replies', lambda *args: SuspectDialogueResponse(
        suspect_a_reply='A', suspect_b_reply='B', cited_pages=[999]))
    resp = client.post(f'/api/rounds/{rid}/ask', json={'question': 'What happens?'})
    assert resp.status_code == 422 and resp.json()['error_code'] == 'UNGROUNDED_AI_OUTPUT'
    assert client.get(f'/api/rounds/{rid}').json()['questions_remaining'] == 3


@pytest.mark.parametrize("target,accused", [("A", "A"), ("A", "B"), ("B", "A"), ("B", "B")])
def test_provider_independent_full_live_flow(env, monkeypatch, target, accused):
    """Actual AI interface functions, DB, HTTP and UI contracts working together, offline provider."""
    client, _, _, _ = env
    from app.ai.schemas import RoundSetup, SuspectDialogueResponse, AssessmentResult
    import app.ai.interface as interface
    import json
    monkeypatch.setattr(interface.secrets, "choice", lambda choices: target)
    monkeypatch.setenv('AI_MODE', 'live')
    monkeypatch.setenv('CONCEPT_EXTRACTION_MODE', 'manual')
    doc = notes(client)
    assert doc.status_code == 201, doc.text
    document_id = doc.json()['document_id']
    concept = client.get(f'/api/documents/{document_id}/concepts').json()['concepts'][0]
    assert concept['is_approved'] is False
    cid = concept['concept_id']
    assert client.put(f'/api/concepts/{cid}', json={
        'title':'TCP SYN', 'summary':'SYN consumes a sequence number', 'is_approved':True,
    }).status_code == 200
    calls = []

    class FakeModel:
        def generate(self, schema, system_prompt, user_prompt):
            calls.append(schema.__name__)
            if schema is interface.RoundAccuracyReview:
                return schema(suspect_a='correct', suspect_b='incorrect', application_solvable=True,
                    evidence_supports_correct_claim=True, rubric_consistent=True)
            if schema is RoundSetup:
                return RoundSetup(
                    suspect_a_name='Ali', suspect_b_name='Salma',
                    suspect_a_initial_claim='SYN uses a number', suspect_a_cited_pages=[1],
                    suspect_b_initial_claim='SYN never uses a number', suspect_b_cited_pages=[1],
                    flawed_suspect_id='B', misconception_logic='SYN not counted',
                    exact_source_quote='SYN consumes a sequence number', page_number=1,
                    application_question='What will acknowledge the SYN?')
            if schema is SuspectDialogueResponse:
                context = json.loads(user_prompt)['internal_round']
                assert context['flawed_suspect_id'] == target
                correct_reply = 'SYN uses one number.'
                flawed_reply = 'I believe SYN uses none.'
                return SuspectDialogueResponse(
                    suspect_a_reply=flawed_reply if target == 'A' else correct_reply,
                    suspect_b_reply=flawed_reply if target == 'B' else correct_reply,
                    cited_pages=[1])
            if schema is AssessmentResult:
                payload = json.loads(user_prompt)
                assert payload['internal_round']['flawed_suspect_id'] == target
                assert payload['submission']['selected_suspect'] == accused
                return AssessmentResult(
                    identified_correct_suspect=False, explanation_score=2,
                    explanation_feedback='The student explained the SYN numbering error.',
                    application_passed=True, application_feedback='Good transfer.',
                    source_citations=[1], answer_key_summary=f'{target} is incorrect because SYN uses a number.')
            raise AssertionError(f'Unexpected generation operation: {schema.__name__}')

    monkeypatch.setattr(interface, 'get_provider', lambda: FakeModel())
    res = client.post('/api/rounds/start', json={'concept_id': cid})
    assert res.status_code == 200, res.text
    rid = res.json()['round_id']
    round_view = client.get(f'/api/rounds/{rid}')
    assert round_view.status_code == 200, round_view.text
    assert round_view.json()[f'suspect_{target.lower()}']['name'] == interface.SUSPECT_NAMES[target]
    assert round_view.json()[f'suspect_{target.lower()}']['initial_claim'] == 'SYN never uses a number'
    r = client.post(f'/api/rounds/{rid}/ask', json={'question':'How does SYN work?'},
                    headers={'Idempotency-Key':'provider-round-key'})
    assert r.status_code == 200, r.text
    assert r.json()['questions_remaining'] == 2
    report = client.post(f'/api/rounds/{rid}/submit', json={
        'accused_suspect':accused, 'explanation':'SYN consumes a sequence number',
        'application_answer':'SYN-ACK acknowledges the SYN',
    })
    assert report.status_code == 200, report.text
    assert report.json()['correct_suspect'] == target
    assert report.json()['concept_completed'] is (accused == target)
    assert report.json()['application_passed'] is True
    assert client.get(f'/api/rounds/{rid}').json()['submission_result'] == report.json()
    assert calls == ['RoundSetup', 'RoundAccuracyReview', 'SuspectDialogueResponse', 'AssessmentResult']


def test_missing_model_returns_503_without_barring_notes_upload(env, monkeypatch):
    client, _, _, _ = env
    monkeypatch.setenv('AI_MODE', 'live')
    monkeypatch.setenv('CONCEPT_EXTRACTION_MODE', 'manual')
    monkeypatch.setenv('AI_TRANSPORT', 'compatible')
    monkeypatch.setenv('AI_MODEL', '')
    doc = notes(client)
    assert doc.status_code == 201
    cid = client.get(f'/api/documents/{doc.json()["document_id"]}/concepts').json()['concepts'][0]['concept_id']
    client.put(f'/api/concepts/{cid}',json={'title':'TCP','summary':'SYN number','is_approved':True})
    res = client.post('/api/rounds/start',json={'concept_id':cid})
    assert res.status_code == 503 and res.json()['error_code'] == 'AI_NOT_CONFIGURED'


def test_original_pdf_and_persisted_extraction_report(env):
    client, identity, _, _ = env
    data = (Path(__file__).parents[2] / 'demo/Networks_Lecture_Showcase.pdf').read_bytes()
    res = client.post('/api/documents/upload', files={'file':('lecture.pdf',data,'application/pdf')})
    assert res.status_code == 201, res.text
    doc = res.json(); did=doc['document_id']
    assert doc['page_count']==4 and doc['passages_extracted']>0
    result = client.get(f'/api/documents/{did}/concepts').json()
    assert result['has_pdf'] and result['extraction_report']['passages_extracted']==doc['passages_extracted']
    assert client.get(f'/api/documents/{did}/pdf').content==data
    identity.update(id='user-other',email='other@example.test')
    assert client.get(f'/api/documents/{did}/pdf').status_code==404


def test_invalid_ai_upload_preserves_pdf_and_full_unapproved_drafts(env):
    from app.ai.providers import AIInvalidResponse
    client, _, monkeypatch, _ = env
    monkeypatch.setenv('AI_MODE', 'live')
    monkeypatch.setenv('CONCEPT_EXTRACTION_MODE', 'ai')
    def fail(_):
        raise AIInvalidResponse('simulated repeated invalid data')
    monkeypatch.setattr(ai, 'extract_concepts', fail)
    data = (Path(__file__).parents[2] / 'demo/Networks_Lecture_Showcase.pdf').read_bytes()
    res = client.post('/api/documents/upload', files={'file': ('scan.pdf', data, 'application/pdf')})
    assert res.status_code == 201, res.text
    info = res.json(); did = info['document_id']
    assert info['concepts_extracted'] == 0 and info['warnings']
    result = client.get(f'/api/documents/{did}/concepts').json()
    assert result['extraction_report']['warnings'] == info['warnings']
    passages = {p['passage_id']: p['text'] for p in client.get(f'/api/documents/{did}/passages').json()}
    assert result['concepts'] and any(len(c['summary']) > 240 for c in result['concepts'])
    for c in result['concepts']:
        assert not c['is_approved'] and c['title'].startswith('Manual review')
        assert c['summary'] == passages[c['source_passage_ids'][0]]
    assert client.get(f'/api/documents/{did}/pdf').content == data
    assert client.post('/api/rounds/start', json={'concept_id':result['concepts'][0]['concept_id']}).status_code == 409


def test_partial_recovery_upload_approval_and_warning(env):
    client, _, monkeypatch, _ = env
    monkeypatch.setenv('AI_MODE', 'live')
    monkeypatch.setenv('CONCEPT_EXTRACTION_MODE', 'ai')
    def extract(passages):
        p = passages[0]
        items = [ExtractedConceptItem(title=t, summary='SYN sequence number', source_passage_ids=[p.passage_id], page_numbers=[p.page_number]) for t in ('Verified', 'Recovered')]
        return ai.ConceptExtractionReport(concepts=items, draft_titles=['Recovered'], warnings=['Recovered concept needs approval.'])
    monkeypatch.setattr(ai, 'extract_concepts', extract)
    res = notes(client)
    assert res.status_code == 201, res.text
    assert res.json()['concepts_extracted'] == 1
    result = client.get(f'/api/documents/{res.json()["document_id"]}/concepts').json()
    assert {c['title']: c['is_approved'] for c in result['concepts']} == {'Verified': True, 'Recovered': False}
    assert result['extraction_report']['warnings'] == ['Recovered concept needs approval.']


@pytest.mark.parametrize('accused,answer,expected', [('A','wrong',0), ('A','101',2), ('B','wrong',4), ('B','101',6)])
def test_independent_marks_and_notes(env, fake_ai, accused, answer, expected):
    client, _, _, _ = env
    doc = notes(client).json()
    concept = client.get(f'/api/documents/{doc["document_id"]}/concepts').json()['concepts'][0]
    rid = client.post('/api/rounds/start', json={'concept_id':concept['concept_id']}).json()['round_id']
    response = client.post(f'/api/rounds/{rid}/submit', json={'accused_suspect':accused, 'explanation':'SYN uses one number', 'application_answer':answer})
    assert response.status_code == 200, response.text
    result = response.json()
    assert result['total_score'] == expected and result['max_score'] == 6
    assert result['suspect_points'] == (2 if accused == 'B' else 0)
    assert result['application_points'] == (2 if answer == '101' else 0)
    assert result['suspect_correct'] is (accused == 'B')
    assert bool(result['suspect_feedback']) and bool(result['application_feedback'])
    if accused == 'A':
        assert 'lost 2' in result['suspect_feedback']
    assert client.get(f'/api/rounds/{rid}').json()['submission_result'] == result


def test_ai_retry_restores_saved_draft_without_upload(env):
    client, identity, monkeypatch, _ = env
    monkeypatch.setenv('AI_MODE', 'live')
    monkeypatch.setenv('CONCEPT_EXTRACTION_MODE', 'ai')
    from app.ai.providers import AIProviderError
    def fail(_):
        raise AIProviderError('rate limit', status=429)
    monkeypatch.setattr(ai, 'extract_concepts', fail)
    res = notes(client)
    assert res.status_code == 201, res.text
    did = res.json()['document_id']
    assert res.json()['ai_concepts'] == 0 and res.json()['manual_drafts'] == 1
    assert any('study assistant is busy' in w and '60 seconds' in w for w in res.json()['warnings'])
    url = f'/api/documents/{did}/retry-concepts'
    original = client.get(f'/api/documents/{did}/concepts').json()
    assert original['extraction_report']['pending_passage_ids']
    assert client.post(url).status_code == 503
    assert client.get(f'/api/documents/{did}/concepts').json() == original
    identity.update(id='user-bob', email='bob@example.test')
    assert client.post(url).status_code == 404
    identity.update(id='user-alice', email='alice@example.test')
    def recover(inputs):
        p = inputs[0]
        return ai.ConceptExtractionReport(concepts=[ExtractedConceptItem(title='TCP SYN', summary='SYN consumes one sequence number.', source_passage_ids=[p.passage_id], page_numbers=[p.page_number])], draft_titles=['TCP SYN'])
    monkeypatch.setattr(ai, 'extract_concepts', recover)
    response = client.post(url)
    assert response.status_code == 200, response.text
    result = response.json()
    assert len(result['concepts']) == 1 and result['concepts'][0]['title'] == 'TCP SYN'
    assert not result['concepts'][0]['is_approved']
    assert result['extraction_report']['ai_concepts'] == 1
    assert result['extraction_report']['ai_review_concepts'] == 1
    assert result['extraction_report']['manual_drafts'] == 0
    assert result['extraction_report']['pending_passage_ids'] == []
    assert client.post(url).json() == result


def test_retry_preserves_edited_draft(env):
    client, _, monkeypatch, _ = env
    doc = notes(client).json(); did = doc['document_id']
    old = client.get(f'/api/documents/{did}/concepts').json()['concepts'][0]
    assert client.put(f'/api/concepts/{old["concept_id"]}',json={'title':'My own notes','summary':'Student edit','is_approved':True}).status_code == 200
    monkeypatch.setenv('AI_MODE','live'); monkeypatch.setenv('CONCEPT_EXTRACTION_MODE','ai')
    def recover(inputs):
        p=inputs[0]
        return ConceptMapExtraction(concepts=[ExtractedConceptItem(title='AI concept',summary='SYN numbering',source_passage_ids=[p.passage_id],page_numbers=[p.page_number])])
    monkeypatch.setattr(ai,'extract_concepts',recover)
    res=client.post(f'/api/documents/{did}/retry-concepts')
    assert res.status_code == 200, res.text
    items={c['title']:c for c in res.json()['concepts']}
    assert items['My own notes']['summary']=='Student edit' and items['My own notes']['is_approved']
    assert 'AI concept' in items


def test_ai_disabled_does_not_silently_enter_manual_mode(env):
    client, _, monkeypatch, _ = env
    monkeypatch.setenv('CONCEPT_EXTRACTION_MODE','ai')
    assert notes(client).json()['error_code']=='AI_NOT_READY'


def test_smart_lecture_checkpoints_resume_and_review(env):
    from app.services import lecture_pipeline as pipeline
    from app.ai.providers import AIProviderError
    import json
    client, identity, monkeypatch, _ = env
    monkeypatch.setenv('PDF_EXTRACTION_MODE','smart')
    monkeypatch.setenv('PDF_VISION_MODEL','fake-vision')
    monkeypatch.setenv('AI_MODE','live')
    monkeypatch.setenv('CONCEPT_EXTRACTION_MODE','ai')
    # A PDF with a native math slide, hence selected for vision.
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((40,70), 'Gradient descent minimizes a differentiable objective. The learning rate controls the update step.')
        data = doc.tobytes()
    state = {'vision':0,'map':0,'group':0,'note':0,'fail':True}
    class Provider:
        def complete(self,messages,*,model=None):
            if model:
                state['vision']+=1
                assert 'data:image/png;base64,' in messages[1]['content'][1]['image_url']['url']
                return r'Gradient descent minimizes the cost. The update is $w_{t+1}=w_t-\alpha g_t$. The learning rate determines the step size.'
            state['note']+=1
            return r'Gradient descent minimizes the cost function. Update: $w_{t+1}=w_t-\alpha g_t$. The learning rate controls step size. (Page 1)'
        def generate(self,schema,system,payload):
            data=json.loads(payload)
            if schema is pipeline.TopicMap:
                state['map']+=1
                if state['fail']:
                    state['fail']=False
                    raise AIProviderError('limited',status=429,retry_after=0.001)
                return {'topics':[{'title':'Gradient descent','source_ids':[x['id'] for x in data['sources']]}], 'non_teaching_ids':[]}
            state['group']+=1
            return {'groups':[{'title':'Gradient descent','topic_ids':[x['id'] for x in data['topics']]}]}
    monkeypatch.setattr(pipeline,'get_provider',lambda:Provider())
    upload=client.post('/api/documents/upload',files={'file':('lecture.pdf',data,'application/pdf')})
    assert upload.status_code==201,upload.text
    assert upload.json()['status']=='processing' and upload.json()['manual_drafts']==0
    did=upload.json()['document_id']; endpoint=f'/api/documents/{did}/advance'
    assert state['vision']==0  # upload saved before AI
    first=client.post(endpoint).json()
    assert first['extraction_report']['processing']['visual_done']==1
    assert '_job' not in first['extraction_report']
    assert state['vision']==1
    assert client.post(endpoint).json()['extraction_report']['processing']['phase']=='map'
    paused=client.post(endpoint).json()['extraction_report']['processing']
    assert paused['error']=='The study assistant is busy. Your lecture is saved.' and paused['retry_at']
    assert client.get(f'/api/documents/{did}/pdf').content==data
    identity.update(id='user-bob',email='bob@example.test')
    assert client.post(endpoint).status_code==404
    identity.update(id='user-alice',email='alice@example.test')
    import time
    time.sleep(.01)
    for _ in range(10):
        result=client.post(endpoint)
        assert result.status_code==200,result.text
        result=result.json()
        if result['extraction_report']['processing']['phase']=='complete':break
    assert result['extraction_report']['processing']['phase']=='complete',result
    assert state['vision']==1 and state['map']==2 and state['note']==1
    assert result['extraction_report']['manual_drafts']==0
    assert len(result['concepts'])==1 and not result['concepts'][0]['is_approved']
    assert result['concepts'][0]['page_numbers']==[1]
    assert '$w_' in result['concepts'][0]['summary']
    assert client.get('/api/documents').json()[0]['status']=='ready'
    assert client.post(endpoint).json()['concepts']==result['concepts']
    assert state['note']==1


def test_smart_lecture_rejects_unknown_source_without_manual_fallback(env):
    from app.services import lecture_pipeline as pipeline
    client, _, monkeypatch, _ = env
    monkeypatch.setenv('PDF_EXTRACTION_MODE','smart')
    monkeypatch.setenv('AI_MODE','live')
    monkeypatch.setenv('CONCEPT_EXTRACTION_MODE','ai')
    class Provider:
        def generate(self,*args):
            return {'topics':[{'title':'Invalid','source_ids':[999]}], 'non_teaching_ids':[]}
    monkeypatch.setattr(pipeline,'get_provider',lambda:Provider())
    did=notes(client).json()['document_id']; endpoint=f'/api/documents/{did}/advance'
    client.post(endpoint)
    result=client.post(endpoint).json()
    assert result['extraction_report']['processing']['error']
    assert result['extraction_report']['processing']['mapped_passages']==0
    assert result['extraction_report']['manual_drafts']==0 and result['concepts']==[]
    assert client.get(f'/api/documents/{did}/passages').json()


def test_paddleocr_full_document_flow(env):
    import json
    from app.services import lecture_pipeline as pipeline, paddleocr
    from app.models import Document
    from sqlalchemy import select
    from app.models import get_session
    client, identity, monkeypatch, _ = env
    for key,value in {'PDF_EXTRACTION_MODE':'smart','PDF_EXTRACTION_PROVIDER':'paddleocr','AI_MODE':'live','CONCEPT_EXTRACTION_MODE':'ai'}.items():
        monkeypatch.setenv(key,value)
    with fitz.open() as pdf:
        for _ in range(2):
            page=pdf.new_page();page.insert_text((50,50),'Linear regression estimates a continuous target from a set of input features.')
        original=pdf.tobytes()
    submissions=[]
    monkeypatch.setattr(paddleocr,'submit',lambda data:submissions.append(data) or 'remote-id')
    monkeypatch.setattr(paddleocr,'status',lambda id:{'state':'done'})
    monkeypatch.setattr(paddleocr,'fetch',lambda data,count:['Regression predicts continuous targets.','The cost is the squared error of predicted and true targets.'])
    class Provider:
        def generate(self,schema,system,payload):
            data=json.loads(payload)
            if schema is pipeline.TopicMap:
                assert all(paddleocr.PADDLE_LABEL in s['text'] for s in data['sources'])
                return {'topics':[{'title':'Regression','source_ids':[s['id'] for s in data['sources']]}],'non_teaching_ids':[]}
            return {'groups':[{'title':'Regression','topic_ids':[t['id'] for t in data['topics']]}]}
        def complete(self,messages):return 'Regression predicts continuous targets and minimizes squared prediction error. (Pages 1–2)'
    monkeypatch.setattr(pipeline,'get_provider',lambda:Provider())
    up=client.post('/api/documents/upload',files={'file':('regression.pdf',original,'application/pdf')})
    assert up.status_code==201,up.text
    did=up.json()['document_id']; endpoint=f'/api/documents/{did}/advance'
    assert submissions==[]
    first=client.post(endpoint).json()['extraction_report']['processing']
    assert first['extraction_provider']=='paddleocr' and first['visual_total']==2
    assert submissions==[original]
    # Simulate time passing between browser polls without sleeping in tests.
    generator=app.dependency_overrides[get_session]()
    session=next(generator)
    try:
        doc=session.scalar(select(Document).where(Document.id==did))
        report=dict(doc.extraction_report); job=dict(report['_job']);job['poll_at']=None;report['_job']=job;doc.extraction_report=report;session.commit()
    finally:
        generator.close()
    identity.update(id='user-bob',email='bob@example.test')
    assert client.post(endpoint).status_code==404
    identity.update(id='user-alice',email='alice@example.test')
    for _ in range(10):
        response=client.post(endpoint);assert response.status_code==200,response.text
        final=response.json()
        if final['extraction_report']['processing']['phase']=='complete':break
    assert final['extraction_report']['processing']['phase']=='complete'
    assert final['extraction_report']['paddleocr_pages']==[1,2]
    assert final['extraction_report']['vision_pages']==[] and final['extraction_report']['manual_drafts']==0
    assert final['concepts'][0]['page_numbers']==[1,2] and submissions==[original]
    assert '_job' not in final['extraction_report']


def test_paddle_duplicate_advance_does_not_submit_twice(env):
    from threading import Event
    from concurrent.futures import ThreadPoolExecutor
    from app.services import paddleocr
    client, _, monkeypatch, _ = env
    for key,value in {'PDF_EXTRACTION_MODE':'smart','PDF_EXTRACTION_PROVIDER':'paddleocr','AI_MODE':'live','CONCEPT_EXTRACTION_MODE':'ai'}.items():
        monkeypatch.setenv(key,value)
    with fitz.open() as pdf:
        pdf.new_page(); original=pdf.tobytes()
    entered, release = Event(), Event()
    calls=[]
    def submit(data):
        calls.append(data);entered.set()
        assert release.wait(5)
        return 'job-1'
    monkeypatch.setattr(paddleocr,'submit',submit)
    response=client.post('/api/documents/upload',files={'file':('lecture.pdf',original,'application/pdf')})
    assert response.status_code==201,response.text
    endpoint=f"/api/documents/{response.json()['document_id']}/advance"
    with ThreadPoolExecutor(max_workers=2) as pool:
        first=pool.submit(client.post,endpoint)
        try:
            assert entered.wait(5)
            second=pool.submit(client.post,endpoint)
            assert second.result(timeout=5).status_code==200
        finally:
            release.set()
        assert first.result(timeout=5).status_code==200
    assert calls==[original]


def test_source_first_resume_old_job_and_optional_explanation(env):
    from app.services import lecture_pipeline as pipeline
    from app.models import Document, SourcePassage, Concept
    from datetime import datetime, timezone, timedelta
    client, identity, monkeypatch, _ = env
    monkeypatch.setenv('AI_MODE','live')
    monkeypatch.setenv('CONCEPT_EXTRACTION_MODE','manual')
    did=notes(client).json()['document_id']
    generator=app.dependency_overrides[get_session](); session=next(generator)
    try:
        doc=session.get(Document,did)
        row=session.query(SourcePassage).filter_by(document_id=did).first()
        first=session.query(Concept).filter_by(document_id=did).first()
        first.title='Existing edited topic';first.summary='Preserve my edited text';first.is_approved=True
        old_id=first.id
        job=pipeline.new_job([], 'paddleocr')
        job.update(phase='write', plan=[{'title':'Existing edited topic','ids':[row.id]}, {'title':'SYN numbering','ids':[row.id]}], written=1,
                   note_offset=1,note_parts=['bad incomplete notes'],error='invalid data',retry_at=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat())
        doc.extraction_report={'_job':job,'warnings':[]};doc.status='processing';session.commit()
    finally:generator.close()
    monkeypatch.setenv('LECTURE_SOURCE_FIRST','true')
    monkeypatch.setattr(pipeline,'get_provider',lambda:pytest.fail('Resume must not call AI'))
    result=client.post(f'/api/documents/{did}/advance')
    assert result.status_code==200,result.text
    data=result.json();assert data['extraction_report']['processing']['phase']=='complete'
    assert data['extraction_report']['manual_drafts']==0
    assert len(data['concepts'])==2
    old=next(c for c in data['concepts'] if c['concept_id']==old_id)
    assert old['summary']=='Preserve my edited text' and old['is_approved']
    concept=next(c for c in data['concepts'] if c['concept_id']!=old_id)
    assert concept['source_first'] and not concept['is_approved'] and 'SYN' in concept['summary']
    assert 'bad incomplete' not in concept['summary']
    cid=concept['concept_id']; endpoint=f'/api/concepts/{cid}/explain'
    calls=[]
    class Provider:
        def complete(self,messages):
            calls.append(messages)
            return 'The SYN consumes a sequence number during connection establishment.'
    monkeypatch.setattr(pipeline,'get_provider',lambda:Provider())
    identity.update(id='user-bob',email='bob@example.test')
    assert client.post(endpoint).status_code==404 and not calls
    identity.update(id='user-alice',email='alice@example.test')
    res=client.post(endpoint); assert res.status_code==200,res.text
    explanation=res.json()['explanation'];assert explanation['total']==1 and len(explanation['parts'])==1
    assert res.json()['summary']==concept['summary']
    assert client.post(endpoint).json()['explanation']==explanation and len(calls)==1
    assert client.post(f'/api/documents/{did}/advance').json()['concepts']==client.get(f'/api/documents/{did}/concepts').json()['concepts']
    assert '_explanations' not in client.get(f'/api/documents/{did}/concepts').json()['extraction_report']


def test_source_first_auto_local_and_paddle_cache_is_owner_scoped(env):
    from app.services import lecture_pipeline as pipeline, paddleocr
    from app.models import Document
    import json
    client, identity, monkeypatch, _ = env
    for key,value in {'PDF_EXTRACTION_MODE':'smart','PDF_EXTRACTION_PROVIDER':'auto','AI_MODE':'live','CONCEPT_EXTRACTION_MODE':'ai','LECTURE_SOURCE_FIRST':'true'}.items():
        monkeypatch.setenv(key,value)
    with fitz.open() as pdf:
        pdf.new_page().insert_text((40,50),'A stack is a last in first out structure. Push adds an item and pop removes an item.')
        pdf.new_page().insert_text((40,50),'The gradient descent update follows the derivative of the loss function.')
        original=pdf.tobytes()
    calls=[]
    def submit(data):
        with fitz.open(stream=data,filetype='pdf') as doc:
            assert len(doc)==1
            assert 'gradient' in doc[0].get_text()
        calls.append('submit');return 'job'
    monkeypatch.setattr(paddleocr,'submit',submit)
    monkeypatch.setattr(paddleocr,'status',lambda id:{'state':'done'})
    monkeypatch.setattr(paddleocr,'fetch',lambda data,count:[r'Gradient descent updates parameters using $w-\alpha g$.'])
    class Provider:
        def generate(self,schema,system,payload):
            data=json.loads(payload)
            if schema is pipeline.TopicMap:
                return {'topics':[{'title':f'Topic {x["page"]}','source_ids':[x['id']]} for x in data['sources']],'non_teaching_ids':[]}
            return {'groups':[{'title':t['title'],'topic_ids':[t['id']]} for t in data['topics']]}
        def complete(self,*args):pytest.fail('No mandatory notes generation')
    monkeypatch.setattr(pipeline,'get_provider',lambda:Provider())
    def upload():
        res=client.post('/api/documents/upload',files={'file':('mixed.pdf',original,'application/pdf')})
        assert res.status_code==201,res.text
        return res.json()['document_id']
    did=upload();endpoint=f'/api/documents/{did}/advance'
    assert client.post(endpoint).json()['extraction_report']['processing']['remote_state']=='submitted'
    generator=app.dependency_overrides[get_session]();session=next(generator)
    try:
        doc=session.get(Document,did);report=dict(doc.extraction_report);job=dict(report['_job']);job['poll_at']=None;report['_job']=job;doc.extraction_report=report;session.commit()
    finally:generator.close()
    for _ in range(10):
        res=client.post(endpoint);assert res.status_code==200,res.text
        data=res.json()
        if data['extraction_report']['processing']['phase']=='complete':break
    assert data['extraction_report']['processing']['phase']=='complete'
    assert data['extraction_report']['paddleocr_pages']==[2]
    assert len(data['concepts'])==2 and all(c['source_first'] for c in data['concepts'])
    assert {c['page_numbers'][0] for c in data['concepts']}=={1,2}
    assert calls==['submit']
    second=upload(); cached=client.get(f'/api/documents/{second}/concepts').json()['extraction_report']['processing']
    assert cached['cache_hit'] and cached['phase']=='map' and cached['visual_done']==1
    assert calls==['submit']
    identity.update(id='user-bob',email='bob@example.test')
    third=upload();progress=client.get(f'/api/documents/{third}/concepts').json()['extraction_report']['processing']
    assert not progress['cache_hit'] and progress['phase']=='vision'
    client.post(f'/api/documents/{third}/advance')
    assert calls==['submit','submit']


def test_source_first_explicit_local_publish_bypasses_mapping_rate_limit(env):
    from app.services import lecture_pipeline as pipeline
    from app.ai.providers import AIProviderError
    client, identity, monkeypatch, _ = env
    for key,value in {'PDF_EXTRACTION_MODE':'smart','AI_MODE':'live','CONCEPT_EXTRACTION_MODE':'ai','LECTURE_SOURCE_FIRST':'true'}.items():
        monkeypatch.setenv(key,value)
    class Limited:
        def generate(self,*args):raise AIProviderError('limited',status=429,retry_after=300)
    monkeypatch.setattr(pipeline,'get_provider',lambda:Limited())
    did=notes(client).json()['document_id']; endpoint=f'/api/documents/{did}/advance'
    assert client.post(endpoint).json()['extraction_report']['processing']['phase']=='map'
    paused=client.post(endpoint).json()['extraction_report']['processing']
    assert paused['error'] and paused['retry_at']
    monkeypatch.setattr(pipeline,'get_provider',lambda:pytest.fail('Local publication must not initialize AI'))
    identity.update(id='user-bob',email='bob@example.test')
    assert client.post(endpoint+'?local_topics=true').status_code==404
    identity.update(id='user-alice',email='alice@example.test')
    result=client.post(endpoint+'?local_topics=true');assert result.status_code==200,result.text
    data=result.json(); progress=data['extraction_report']['processing']
    assert progress['phase']=='complete' and progress['local_grouping'] and not progress['retry_at']
    assert data['concepts'] and all(c['source_first'] for c in data['concepts'])
    assert data['extraction_report']['manual_drafts']==0
    assert client.post(endpoint).json()['concepts']==data['concepts']


@pytest.mark.parametrize('outcome', ['valid', 'partial', 'invalid', 'rate_limit', 'truncated'])
def test_fast_notebook_makes_at_most_one_http_call(env, outcome):
    import json
    import httpx
    from app.services import lecture_pipeline as pipeline
    from app.ai.providers import CompatibleProvider
    client, _, monkeypatch, _ = env
    monkeypatch.setenv('AI_MODE', 'live')
    monkeypatch.setenv('CONCEPT_EXTRACTION_MODE', 'ai')
    monkeypatch.setenv('PDF_EXTRACTION_MODE', 'smart')
    monkeypatch.setenv('PDF_EXTRACTION_PROVIDER', 'local')
    monkeypatch.setenv('LECTURE_SINGLE_CALL', 'true')
    calls = []
    original_client = httpx.Client
    def handler(request):
        body = json.loads(request.content)
        calls.append(body)
        sources = json.loads(body['messages'][1]['content'])['sources']
        ids = [p['id'] for p in sources]
        if outcome == 'rate_limit':
            return httpx.Response(429, headers={'Retry-After': '0'}, json={'error': {'code': 'rate_limit_exceeded'}})
        if outcome == 'invalid':
            content = 'not JSON'
        elif outcome == 'partial':
            content = json.dumps({'topics': [{'title': 'TCP numbering', 'source_ids': ids[:1]}, {'title':'Invalid', 'source_ids':[999]}]})
        else:
            content = '```json\n' + json.dumps({'topics':[{'title':'TCP numbering','source_ids':ids}]}) + '\n```'
        return httpx.Response(200, json={'choices':[{'message':{'content':content}, 'finish_reason':'length' if outcome == 'truncated' else 'stop'}]})
    monkeypatch.setattr(httpx, 'Client', lambda **kwargs: original_client(transport=httpx.MockTransport(handler), **kwargs))
    monkeypatch.setattr(pipeline, 'get_provider', lambda: CompatibleProvider('test','fake','https://example.invalid/v1',90))
    raw = 'TCP SYN consumes a sequence number. The initial acknowledgement identifies the next expected byte.\n\n' * 50
    upload = client.post('/api/documents/upload', data={'raw_text':raw,'title':'Fast notebook'})
    assert upload.status_code == 201, upload.text
    did = upload.json()['document_id']
    for _ in range(3):
        response = client.post(f'/api/documents/{did}/advance')
        assert response.status_code == 200, response.text
        data = response.json()
        if data['extraction_report']['processing']['phase'] == 'complete':
            break
    report = data['extraction_report']
    assert report['processing']['phase'] == 'complete'
    assert report['processing']['single_call']
    assert len(calls) == 1
    assert report['processing']['mapping_result'] == {'valid':'ai','partial':'partial','invalid':'local','rate_limit':'local','truncated':'local'}[outcome]
    assert report['manual_drafts'] == 0
    assert data['concepts'] and all(c['source_first'] and not c['is_approved'] for c in data['concepts'])
    assert len({s for c in data['concepts'] for s in c['source_passage_ids']}) == report['passages_extracted']
    # Polling or reopening completed jobs doesn't repeat the AI call.
    assert client.post(f'/api/documents/{did}/advance').status_code == 200
    assert len(calls) == 1


def test_delete_lecture_removes_pdf_concepts_rounds_and_records_only_for_owner(env, fake_ai):
    from sqlalchemy import select, func
    from app.models import Document, SourcePassage, Concept, InvestigationRound, RoundRecord, User
    client, identity, _, temp = env
    with fitz.open() as pdf:
        page = pdf.new_page()
        page.insert_text((40, 80), 'SYN consumes a sequence number during the TCP handshake. ' * 2)
        data = pdf.tobytes()
    doc = client.post('/api/documents/upload', files={'file': ('delete-me.pdf', data, 'application/pdf')})
    assert doc.status_code == 201, doc.text
    did = doc.json()['document_id']
    cid = client.get(f'/api/documents/{did}/concepts').json()['concepts'][0]['concept_id']
    rid = client.post('/api/rounds/start', json={'concept_id': cid}).json()['round_id']
    assert client.post(f'/api/rounds/{rid}/ask', json={'question': 'What is SYN?'}).status_code == 200
    assert client.post(f'/api/rounds/{rid}/submit', json={'accused_suspect':'B', 'explanation':'SYN consumes a sequence number', 'application_answer':'101'}).status_code == 200
    other = notes(client).json()['document_id']
    identity.update(id='user-bob', email='bob@example.test')
    bob = notes(client).json()['document_id']
    assert client.delete(f'/api/documents/{did}').status_code == 404
    assert list(temp.joinpath('private').rglob('*.pdf'))
    identity.update(id='user-alice', email='alice@example.test')
    response = client.delete(f'/api/documents/{did}')
    assert response.status_code == 204 and response.content == b''
    assert not list(temp.joinpath('private').rglob('*.pdf'))
    assert client.delete(f'/api/documents/{did}').status_code == 404
    for suffix in ('concepts', 'passages', 'pdf'):
        assert client.get(f'/api/documents/{did}/{suffix}').status_code == 404
    assert client.get(f'/api/rounds/{rid}').status_code == 404
    assert client.get('/api/documents').json()[0]['document_id'] == other
    engine = create_engine(f'sqlite:///{temp / "integration.db"}')
    with sessionmaker(bind=engine)() as db:
        assert db.get(Document, did) is None
        assert db.get(Concept, cid) is None
        assert db.get(InvestigationRound, rid) is None
        assert db.scalar(select(func.count()).select_from(RoundRecord).where(RoundRecord.round_id == rid)) == 0
        assert db.scalar(select(func.count()).select_from(SourcePassage).where(SourcePassage.document_id == did)) == 0
        assert db.get(Document, other) is not None and db.get(Document, bob) is not None
        assert db.get(User, 'user-alice') is not None
    engine.dispose()


def test_delete_storage_error_rolls_back_and_can_retry(env):
    from app.api import routes
    client, _, monkeypatch, temp = env
    with fitz.open() as pdf:
        page = pdf.new_page()
        page.insert_text((40, 80), 'SYN consumes a sequence number during the TCP handshake. ' * 2)
        data = pdf.tobytes()
    did = client.post('/api/documents/upload', files={'file': ('retry.pdf', data, 'application/pdf')}).json()['document_id']
    real = routes.delete_pdf
    def fail(_):
        raise OSError('storage offline')
    monkeypatch.setattr(routes, 'delete_pdf', fail)
    assert client.delete(f'/api/documents/{did}').status_code == 503
    assert client.get(f'/api/documents/{did}/concepts').json()['concepts']
    assert client.get(f'/api/documents/{did}/pdf').content == data
    monkeypatch.setattr(routes, 'delete_pdf', real)
    assert client.delete(f'/api/documents/{did}').status_code == 204
    assert not list(temp.joinpath('private').rglob('*.pdf'))


def test_delete_paused_lecture_and_reject_during_active_step(env):
    from app.api import routes
    client, _, monkeypatch, _ = env
    monkeypatch.setenv('AI_MODE', 'live')
    monkeypatch.setenv('CONCEPT_EXTRACTION_MODE', 'ai')
    monkeypatch.setenv('PDF_EXTRACTION_MODE', 'smart')
    monkeypatch.setenv('LECTURE_SINGLE_CALL', 'true')
    did = notes(client).json()['document_id']
    lock = routes._advance_locks[hash(did) % len(routes._advance_locks)]
    with lock:
        assert client.delete(f'/api/documents/{did}').status_code == 409
    assert client.delete(f'/api/documents/{did}').status_code == 204
    assert client.post(f'/api/documents/{did}/advance').status_code == 404
    assert client.get('/api/documents').json() == []


def test_sqlite_engine_enforces_foreign_keys(monkeypatch, tmp_path):
    from app.models import get_engine
    from sqlalchemy import text
    get_engine.cache_clear()
    monkeypatch.setenv('APP_ENV', 'development')
    monkeypatch.setenv('DATABASE_URL', f'sqlite:///{tmp_path / "fk.db"}')
    engine = get_engine()
    try:
        with engine.connect() as connection:
            assert connection.scalar(text('PRAGMA foreign_keys')) == 1
    finally:
        engine.dispose()
        get_engine.cache_clear()


def test_quality_review_is_durable_before_publishing(env):
    import json
    from app.services import lecture_pipeline as pipeline
    client, _, monkeypatch, _ = env
    for key, value in {'AI_MODE':'live','CONCEPT_EXTRACTION_MODE':'ai',
                       'PDF_EXTRACTION_MODE':'smart','PDF_EXTRACTION_PROVIDER':'local',
                       'LECTURE_SINGLE_CALL':'true','LECTURE_QUALITY_REVIEW':'true'}.items():
        monkeypatch.setenv(key, value)
    calls = []
    class Reviewer:
        def complete(self, messages, **kwargs):
            data = json.loads(messages[1]['content'])
            calls.append(data)
            if 'sources' in data:
                return json.dumps({'topics':[{'title':'TCP numbering','source_ids':[p['id'] for p in data['sources']]}]})
            return json.dumps({'groups':[{'title':'TCP sequence numbers','topic_ids':[t['id'] for t in data['topics']]}]})
    monkeypatch.setattr(pipeline, 'get_provider', lambda: Reviewer())
    did = notes(client).json()['document_id']
    endpoint = f'/api/documents/{did}/advance'
    assert client.post(endpoint).json()['extraction_report']['processing']['phase'] == 'map'
    mapped = client.post(endpoint).json()
    assert mapped['extraction_report']['processing']['phase'] == 'review'
    assert not mapped['concepts'] and len(calls) == 1
    complete = client.post(endpoint).json()
    assert complete['extraction_report']['processing']['review_result'] == 'reviewed'
    assert complete['concepts'][0]['title'] == 'TCP sequence numbers'
    assert not complete['concepts'][0]['is_approved']
    assert len(calls) == 2
    assert client.post(endpoint).json()['extraction_report']['processing']['phase'] == 'complete'
    assert len(calls) == 2


def test_recovery_does_not_spend_questions_or_save_bad_grades(env, fake_ai):
    from app.ai.providers import AIInvalidResponse
    client, _, monkeypatch, _ = env
    doc = notes(client).json()
    concept = client.get(f'/api/documents/{doc["document_id"]}/concepts').json()['concepts'][0]
    rid = client.post('/api/rounds/start', json={'concept_id': concept['concept_id']}).json()['round_id']
    def fail(*args):
        raise AIInvalidResponse('private structured output diagnostic')
    monkeypatch.setattr(ai, 'generate_suspect_replies', fail)
    monkeypatch.setattr(ai, 'grade_submission', fail)
    res = client.post(f'/api/rounds/{rid}/ask', json={'question': 'Why?'})
    assert res.status_code == 422
    assert res.json()['error_code'] == 'INVALID_AI_RESPONSE'
    assert 'progress is safe' in res.json()['message'] and 'private' not in res.text
    assert client.get(f'/api/rounds/{rid}').json()['questions_remaining'] == 3
    res = client.post(f'/api/rounds/{rid}/submit', json={
        'accused_suspect': 'B', 'explanation': 'SYN counts', 'application_answer': '101'})
    assert res.status_code == 422 and 'progress is safe' in res.json()['message']
    active = client.get(f'/api/rounds/{rid}').json()
    assert active['questions_remaining'] == 3 and active.get('submission_result') is None


def test_replace_unfinished_case_preserves_lecture_and_other_users(env, fake_ai):
    client, identity, _, _ = env
    doc = notes(client).json()
    concept = client.get(f'/api/documents/{doc["document_id"]}/concepts').json()['concepts'][0]
    rid = client.post('/api/rounds/start', json={'concept_id': concept['concept_id']}).json()['round_id']
    identity.update(id='user-bob', email='bob@example.test')
    assert client.post(f'/api/rounds/{rid}/discard').status_code == 404
    identity.update(id='user-alice', email='alice@example.test')
    assert client.post(f'/api/rounds/{rid}/discard').status_code == 204
    assert client.post(f'/api/rounds/{rid}/discard').status_code == 204
    assert client.get(f'/api/rounds/{rid}').status_code == 404
    assert client.get(f'/api/documents/{doc["document_id"]}/concepts').status_code == 200
    new_id = client.post('/api/rounds/start', json={'concept_id': concept['concept_id']}).json()['round_id']
    assert new_id != rid
    res = client.post(f'/api/rounds/{new_id}/submit', json={
        'accused_suspect':'B', 'explanation':'SYN consumes one', 'application_answer':'101'})
    assert res.status_code == 200
    assert client.post(f'/api/rounds/{new_id}/discard').status_code == 409


def test_live_round_draft_is_bound_to_saved_source_and_reused(env):
    from test_structured_recovery import setup_transport, reply
    client, _, monkeypatch, _ = env
    monkeypatch.setenv('AI_MODE', 'live')
    doc = notes(client).json()
    concept = client.get(f'/api/documents/{doc["document_id"]}/concepts').json()['concepts'][0]
    cid = concept['concept_id']
    assert client.put(f'/api/concepts/{cid}', json={
        'title': 'TCP handshake', 'summary': 'SYN consumes a number.', 'is_approved': True}).status_code == 200
    draft = dict(suspect_a_name='Ali', suspect_b_name='Salma',
        suspect_a_initial_claim='SYN consumes a sequence number.',
        suspect_b_initial_claim='SYN consumes no sequence number.',
        flawed_suspect_id='B', misconception_logic='SYN uses a number.',
        application_question='What does ACK acknowledge?', evidence_id=1)
    _, calls = setup_transport(monkeypatch, [
        reply(dict(draft, evidence_id=999)), reply(draft), reply(dict(suspect_a='correct', suspect_b='incorrect', application_solvable=True, evidence_supports_correct_claim=True, rubric_consistent=True))])
    response = client.post('/api/rounds/start', json={'concept_id': cid})
    assert response.status_code == 200, response.text
    rid = response.json()['round_id']
    public = client.get(f'/api/rounds/{rid}').json()
    assert public['suspect_a']['cited_pages'] == [1]
    assert public['suspect_b']['cited_pages'] == [1]
    assert public['questions_remaining'] == 3
    assert 'flawed_suspect_id' not in public
    assert client.post('/api/rounds/start', json={'concept_id': cid}).json()['round_id'] == rid
    assert len(calls) == 3


def test_existing_cover_cards_are_hidden_without_deleting_pdf_sources(env):
    from app.models import User, Document, SourcePassage, Concept
    client, identity, _, _ = env
    cover = ("Lecture 12 – Neural Networks\n\n"
             "Compiled from Andrew Ng's lectures and youtube videos\n\n"
             "Compiled and discussed by Noha A Yousri")
    with sessionmaker(bind=create_engine(f'sqlite:///{env[3] / "integration.db"}'))() as session:
        session.add(User(id=identity['id'], email=identity['email']))
        session.add(Document(id='doc-cover', user_id=identity['id'], title='Neural Networks',
                             page_count=2, extraction_report={'_source_first_ids':['cover-card','lesson-card']}))
        session.flush()
        session.add_all([
            SourcePassage(id='cover-source', document_id='doc-cover', page_number=1, text_content=cover),
            SourcePassage(id='lesson-source', document_id='doc-cover', page_number=2,
                          text_content='A neuron combines weighted inputs and uses an activation function.'),
            Concept(id='cover-card', document_id='doc-cover', title='Neural Networks',
                    summary=cover, source_passage_ids=['cover-source'], page_numbers=[1], is_approved=True),
            Concept(id='lesson-card', document_id='doc-cover', title='Neurons',
                    summary='Neurons compute weighted inputs.', source_passage_ids=['lesson-source'], page_numbers=[2]),
        ])
        session.commit()
        response = client.get('/api/documents/doc-cover/concepts')
        assert response.status_code == 200
        assert [c['concept_id'] for c in response.json()['concepts']] == ['lesson-card']
        assert client.get('/api/documents').json()[0]['concepts_total'] == 1
        assert {p['passage_id'] for p in client.get('/api/documents/doc-cover/passages').json()} == {'cover-source', 'lesson-source'}
        assert client.post('/api/rounds/start', json={'concept_id':'cover-card'}).status_code == 422
        assert session.get(Concept, 'cover-card') is not None
