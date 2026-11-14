"""Student 2 end-to-end backend tests with a test database and fake AI adapter.

The fake functions only verify integration plumbing. They are NOT Student 3's real AI.
"""
from pathlib import Path

import fitz
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.api.auth import CurrentUser, get_current_user
from app.models import Base, get_session
from app.ai import interface as ai
from app.ai.schemas import ConceptMapExtraction, ExtractedConceptItem, RoundSetup, SuspectDialogueResponse, AssessmentResult


@pytest.fixture
def env(tmp_path: Path, monkeypatch):
    engine = create_engine(f'sqlite:///{tmp_path / "integration.db"}', connect_args={'check_same_thread': False, 'timeout': 10})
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


def test_provider_independent_full_live_flow(env, monkeypatch):
    """Actual AI interface functions, DB, HTTP and UI contracts working together, offline provider."""
    client, _, _, _ = env
    from app.ai.schemas import RoundSetup, SuspectDialogueResponse, AssessmentResult
    import app.ai.interface as interface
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
            if schema is RoundSetup:
                return RoundSetup(
                    suspect_a_name='Ali', suspect_b_name='Salma',
                    suspect_a_initial_claim='SYN uses a number', suspect_a_cited_pages=[1],
                    suspect_b_initial_claim='SYN never uses a number', suspect_b_cited_pages=[1],
                    flawed_suspect_id='B', misconception_logic='SYN not counted',
                    exact_source_quote='SYN consumes a sequence number', page_number=1,
                    application_question='What will acknowledge the SYN?')
            if schema is SuspectDialogueResponse:
                return SuspectDialogueResponse(suspect_a_reply='SYN uses one number.',
                    suspect_b_reply='I believe SYN uses none.', cited_pages=[1])
            if schema is AssessmentResult:
                return AssessmentResult(
                    identified_correct_suspect=False, explanation_score=2,
                    explanation_feedback='The student explained the SYN numbering error.',
                    application_passed=True, application_feedback='Good transfer.',
                    source_citations=[1], answer_key_summary='B is incorrect because SYN uses a number.')
            raise AssertionError(f'Unexpected generation operation: {schema.__name__}')

    monkeypatch.setattr(interface, 'get_provider', lambda: FakeModel())
    res = client.post('/api/rounds/start', json={'concept_id': cid})
    assert res.status_code == 200, res.text
    rid = res.json()['round_id']
    r = client.post(f'/api/rounds/{rid}/ask', json={'question':'How does SYN work?'},
                    headers={'Idempotency-Key':'provider-round-key'})
    assert r.status_code == 200, r.text
    assert r.json()['questions_remaining'] == 2
    report = client.post(f'/api/rounds/{rid}/submit', json={
        'accused_suspect':'B', 'explanation':'SYN consumes a sequence number',
        'application_answer':'SYN-ACK acknowledges the SYN',
    })
    assert report.status_code == 200, report.text
    assert report.json()['concept_completed'] is True
    assert report.json()['application_passed'] is True
    assert client.get(f'/api/rounds/{rid}').json()['submission_result'] == report.json()
    assert calls == ['RoundSetup', 'SuspectDialogueResponse', 'AssessmentResult']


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
