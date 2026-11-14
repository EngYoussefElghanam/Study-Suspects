"""Student 2 owned authenticated workspace, document and investigation REST API.

Student 3's AI interface is invoked only with AI_MODE=live. No synthetic grading
is advertised as real AI. All private setup/rubric fields remain on the server.
"""
import os
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ai import interface as ai
from app.ai.providers import AIConfigurationError, AIProviderError, AIInvalidResponse
from app.ai.schemas import PassageInput, ExtractedConceptItem, RoundSetup, ConceptMapExtraction, SuspectDialogueResponse, AssessmentResult, DialogueTurn
from app.ai.validation import validate_concept_map, validate_round_setup, UngroundedGeneration
from app.api.auth import CurrentUser, get_current_user
from app.api.contracts import (
    UploadDocumentResponse, ConceptItem, DocumentConceptsResponse, UpdateConceptRequest,
    StartRoundRequest, StartRoundResponse, InvestigationRoundResponse, SuspectCardData,
    SourcePassageDTO, DialogueTurnDTO, AskQuestionRequest, AskQuestionResponse,
    SubmitRoundRequest, SubmitRoundResponse, DisputeFeedbackRequest, DisputeFeedbackResponse,
    DocumentSummary,
)
from app.models import get_session, User, Document, SourcePassage, Concept, InvestigationRound, RoundRecord
from app.services.pdf_parser import MAX_BYTES, ExtractionError, extract_pdf_passages, extract_note_passages
from app.services.storage import store_pdf

router = APIRouter()
Auth = Annotated[CurrentUser, Depends(get_current_user)]
DB = Annotated[Session, Depends(get_session)]


def uid(prefix: str) -> str:
    return f'{prefix}_{uuid.uuid4().hex}'


def problem(status: int, code: str, message: str):
    raise HTTPException(status_code=status, detail={'error_code': code, 'message': message})


def ai_enabled() -> bool:
    return os.getenv('AI_MODE', 'disabled').lower() == 'live'


def safe_ai_call(func_, *args):
    if not ai_enabled():
        problem(503, 'AI_NOT_READY', 'Live AI is disabled. Configure a provider, set AI_MODE=live, and restart the backend.')
    try:
        return func_(*args)
    except NotImplementedError:
        problem(503, 'AI_NOT_READY', 'The AI implementation has not been provided yet by Student 3.')
    except AIConfigurationError:
        problem(503, 'AI_NOT_CONFIGURED', 'Select a valid AI provider, model, and API key on the server.')
    except AIProviderError:
        problem(503, 'AI_UNAVAILABLE', 'The selected AI provider is unavailable. No questions or answers were saved.')
    except AIInvalidResponse:
        problem(422, 'INVALID_AI_RESPONSE', 'The model did not return valid structured data.')
    except (UngroundedGeneration, ValueError):
        problem(422, 'UNGROUNDED_AI_OUTPUT', 'AI result failed source-validation checks.')
    except Exception:
        problem(503, 'AI_UNAVAILABLE', 'The AI service is temporarily unavailable. No answer or question has been saved.')


def ensure_user(db: Session, user: CurrentUser):
    row = db.get(User, user.id)
    if row is None:
        db.add(User(id=user.id, email=user.email))
    elif row.email != user.email:
        row.email = user.email
    db.flush()


def my_document(db: Session, user: CurrentUser, doc_id: str) -> Document:
    result = db.scalar(select(Document).where(Document.id == doc_id, Document.user_id == user.id))
    if not result:
        problem(404, 'NOT_FOUND', 'Document not found.')
    return result


def my_concept(db: Session, user: CurrentUser, concept_id: str) -> Concept:
    result = db.scalar(select(Concept).join(Document).where(Concept.id == concept_id, Document.user_id == user.id))
    if not result:
        problem(404, 'NOT_FOUND', 'Concept not found.')
    return result


def my_round(db: Session, user: CurrentUser, round_id: str) -> InvestigationRound:
    result = db.scalar(select(InvestigationRound).where(InvestigationRound.id == round_id, InvestigationRound.user_id == user.id))
    if not result:
        problem(404, 'NOT_FOUND', 'Round not found.')
    return result


def passages_for_concept(db: Session, concept: Concept) -> list[SourcePassage]:
    ids = concept.source_passage_ids or []
    rows = db.scalars(select(SourcePassage).where(
        SourcePassage.document_id == concept.document_id,
        SourcePassage.id.in_(ids),
    ).order_by(SourcePassage.page_number, SourcePassage.id)).all()
    return list(rows)


def passages_for_ai(rows: list[SourcePassage]) -> list[PassageInput]:
    return [PassageInput(passage_id=p.id, page_number=p.page_number, text_content=p.text_content) for p in rows]


def public_concept(db: Session, concept: Concept) -> ConceptItem:
    active_id = db.scalar(select(InvestigationRound.id).where(
        InvestigationRound.concept_id == concept.id, InvestigationRound.state == 'questioning'
    ).order_by(InvestigationRound.created_at.desc()).limit(1))
    return ConceptItem(concept_id=concept.id, title=concept.title, summary=concept.summary,
        source_passage_ids=concept.source_passage_ids or [], page_numbers=concept.page_numbers or [],
        is_approved=concept.is_approved, status=concept.status, active_round_id=active_id)


def public_round(db: Session, round_: InvestigationRound) -> InvestigationRoundResponse:
    setup = RoundSetup.model_validate(round_.private_setup)
    rows = passages_for_concept(db, round_.concept)
    record = round_.record
    history = (record.dialogue_history_json or []) if record else []
    return InvestigationRoundResponse(
        round_id=round_.id, concept_id=round_.concept_id, concept_title=round_.concept.title,
        state=round_.state, questions_remaining=max(0, 3 - round_.questions_asked_count),
        suspect_a=SuspectCardData(id='A', name=setup.suspect_a_name,
            initial_claim=setup.suspect_a_initial_claim, cited_pages=setup.suspect_a_cited_pages),
        suspect_b=SuspectCardData(id='B', name=setup.suspect_b_name,
            initial_claim=setup.suspect_b_initial_claim, cited_pages=setup.suspect_b_cited_pages),
        source_passages=[SourcePassageDTO(passage_id=p.id, page=p.page_number, text=p.text_content) for p in rows],
        application_question=setup.application_question,
        dialogue_history=[DialogueTurnDTO.model_validate({k: v for k, v in turn.items() if k != 'idempotency_key'}) for turn in history],
        submission_result=SubmitRoundResponse.model_validate(record.grading_feedback_json) if (round_.state == 'submitted' and record and record.grading_feedback_json) else None,
        disputed_flag=bool(record.disputed_flag) if record else False,
    )


def check_pages(pages: list[int], rows: list[SourcePassage]):
    if not pages or not set(pages).issubset({p.page_number for p in rows}):
        problem(422, 'UNGROUNDED_AI_OUTPUT', 'AI returned citations not present in the approved source passages.')


@router.get('/health')
def health() -> dict[str, str]:
    return {'status': 'ok', 'service': 'study-suspects-api'}


@router.get('/api/me', response_model=CurrentUser)
async def get_my_profile(user: Auth):
    return user


@router.post('/api/documents/upload', response_model=UploadDocumentResponse, status_code=201)
async def upload_document(user: Auth, db: DB, file: UploadFile | None = File(None),
                          raw_text: str | None = Form(None), title: str | None = Form(None)):
    if (file is None) == (raw_text is None or not raw_text.strip()):
        problem(422, 'INVALID_INPUT', 'Provide exactly one PDF file or typed notes.')
    filename = (file.filename or '') if file else ''
    clean_title = (title or filename.rsplit('.', 1)[0] or 'Typed notes').strip()[:250]
    if not clean_title:
        problem(422, 'INVALID_TITLE', 'A document title is required.')
    data = b''
    page_count = 1
    if file:
        if not filename.lower().endswith('.pdf') or file.content_type not in ('application/pdf', 'application/x-pdf', 'application/octet-stream', None):
            problem(415, 'UNSUPPORTED_TYPE', 'Only selectable-text PDF files are supported.')
        data = await file.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            problem(413, 'FILE_TOO_LARGE', 'PDF exceeds the 15 MB limit.')
        try:
            extracted = extract_pdf_passages(data)
            import fitz
            with fitz.open(stream=data, filetype='pdf') as pdf:
                page_count = len(pdf)
        except ExtractionError as exc:
            problem(422, exc.code, str(exc))
    else:
        if len(raw_text.encode('utf-8')) > MAX_BYTES:
            problem(413, 'NOTES_TOO_LARGE', 'Notes exceed the 15 MB limit.')
        try:
            extracted = extract_note_passages(raw_text)
        except ExtractionError as exc:
            problem(422, exc.code, str(exc))
    doc_id = uid('doc')
    saved_path = None
    ensure_user(db, user)
    doc = Document(id=doc_id, user_id=user.id, title=clean_title, status='ready',
                   storage_path=saved_path, page_count=page_count)
    db.add(doc)
    passages = []
    for passage in extracted:
        row = SourcePassage(id=uid('pas'), document_id=doc_id,
                            page_number=passage.page_number, text_content=passage.text_content)
        passages.append(row)
        db.add(row)
    db.flush()
    ai_inputs = passages_for_ai(passages)
    extraction_mode = os.getenv('CONCEPT_EXTRACTION_MODE', 'ai').strip().lower()
    if extraction_mode not in ('ai', 'manual'):
        problem(503, 'INVALID_CONFIGURATION', 'CONCEPT_EXTRACTION_MODE must be ai or manual.')
    if ai_enabled() and extraction_mode == 'ai':
        result = await run_in_threadpool(safe_ai_call, ai.extract_concepts, ai_inputs)
        try:
            result = ConceptMapExtraction.model_validate(result)
            validate_concept_map(result, ai_inputs)
        except (ValueError, UngroundedGeneration):
            problem(422, 'UNGROUNDED_AI_OUTPUT', 'Generated concepts did not cite this document correctly.')
        items = result.concepts
        approved = True
    else:
        # Explicitly manual drafts, not hallucinated AI concepts. User edits/approves before play.
        items = [ExtractedConceptItem(title=f'Manual review — page {p.page_number}',
                 summary=p.text_content[:240], source_passage_ids=[p.id], page_numbers=[p.page_number])
                 for p in passages[:12]]
        approved = False
    # Only persist the original PDF after generation succeeds; avoid orphan files
    # when the selected provider fails before the database transaction commits.
    if file:
        try:
            saved_path = store_pdf(data, f'{user.id}/{doc_id}.pdf')
            doc.storage_path = saved_path
        except Exception:
            db.rollback()
            problem(503, 'STORAGE_UNAVAILABLE', 'Private file storage is not configured or unavailable.')
    for item in items:
        db.add(Concept(id=uid('con'), document_id=doc_id, title=item.title,
            summary=item.summary, source_passage_ids=item.source_passage_ids,
            page_numbers=item.page_numbers, is_approved=approved, status='not_started'))
    db.commit()
    return UploadDocumentResponse(document_id=doc_id, title=clean_title, status='ready',
                                   page_count=doc.page_count, concepts_extracted=len(items) if approved else 0)


@router.get('/api/documents', response_model=list[DocumentSummary])
def list_documents(user: Auth, db: DB):
    documents = db.scalars(select(Document).where(Document.user_id == user.id)
                            .order_by(Document.created_at.desc())).all()
    result = []
    for document in documents:
        concepts = db.scalars(select(Concept).where(Concept.document_id == document.id)).all()
        active_id = db.scalar(select(InvestigationRound.id).join(Concept)
                              .where(Concept.document_id == document.id,
                                     InvestigationRound.user_id == user.id,
                                     InvestigationRound.state == 'questioning')
                              .order_by(InvestigationRound.created_at.desc()).limit(1))
        result.append(DocumentSummary(document_id=document.id, title=document.title, status=document.status,
            page_count=document.page_count, created_at=document.created_at.isoformat(),
            concepts_total=len(concepts), concepts_completed=sum(c.status in ('completed', 'applied') for c in concepts),
            concepts_applied=sum(c.status == 'applied' for c in concepts), active_round_id=active_id))
    return result


@router.get('/api/documents/{document_id}/passages', response_model=list[SourcePassageDTO])
def get_passages(document_id: str, user: Auth, db: DB):
    my_document(db, user, document_id)
    rows = db.scalars(select(SourcePassage).where(SourcePassage.document_id == document_id)
                      .order_by(SourcePassage.page_number, SourcePassage.id)).all()
    return [SourcePassageDTO(passage_id=p.id, page=p.page_number, text=p.text_content) for p in rows]


@router.get('/api/documents/{document_id}/concepts', response_model=DocumentConceptsResponse)
def concepts(document_id: str, user: Auth, db: DB):
    doc = my_document(db, user, document_id)
    items = db.scalars(select(Concept).where(Concept.document_id == document_id)).all()
    return DocumentConceptsResponse(document_id=doc.id, title=doc.title,
                                    concepts=[public_concept(db, c) for c in items])


@router.put('/api/concepts/{concept_id}', response_model=ConceptItem)
def update_concept(concept_id: str, body: UpdateConceptRequest, user: Auth, db: DB):
    concept = my_concept(db, user, concept_id)
    concept.title = body.title.strip()
    concept.summary = body.summary.strip()
    concept.is_approved = body.is_approved
    if not concept.title:
        problem(422, 'INVALID_TITLE', 'A concept title is required.')
    db.commit()
    return public_concept(db, concept)


@router.post('/api/rounds/start', response_model=StartRoundResponse)
def start_round(body: StartRoundRequest, user: Auth, db: DB):
    concept = my_concept(db, user, body.concept_id)
    if not concept.is_approved:
        problem(409, 'CONCEPT_NOT_APPROVED', 'Review and approve the concept before starting.')
    ongoing = db.scalar(select(InvestigationRound).where(
        InvestigationRound.concept_id == concept.id, InvestigationRound.user_id == user.id,
        InvestigationRound.state == 'questioning').limit(1))
    if ongoing:
        return StartRoundResponse(round_id=ongoing.id)
    rows = passages_for_concept(db, concept)
    if not rows:
        problem(422, 'MISSING_SOURCE', 'Concept has no usable source passages.')
    src = passages_for_ai(rows)
    item = ExtractedConceptItem(title=concept.title, summary=concept.summary,
                                source_passage_ids=concept.source_passage_ids,
                                page_numbers=concept.page_numbers)
    setup = safe_ai_call(ai.generate_investigation_round, item, src)
    try:
        setup = RoundSetup.model_validate(setup)
        validate_round_setup(setup, src)
    except (ValueError, UngroundedGeneration):
        problem(422, 'UNGROUNDED_AI_OUTPUT', 'Generated round did not match the lecture source.')
    ensure_user(db, user)
    round_ = InvestigationRound(id=uid('rnd'), concept_id=concept.id, user_id=user.id,
                                private_setup=setup.model_dump(), questions_asked_count=0, state='questioning')
    db.add(round_)
    db.add(RoundRecord(id=uid('rec'), round_id=round_.id, dialogue_history_json=[]))
    try:
        db.commit()
    except IntegrityError:
        # Two concurrent callers may both try to start the same concept.
        # The partial unique index permits only one active round; return that one.
        db.rollback()
        existing = db.scalar(select(InvestigationRound).where(
            InvestigationRound.user_id == user.id, InvestigationRound.concept_id == concept.id,
            InvestigationRound.state == 'questioning').limit(1))
        if existing:
            return StartRoundResponse(round_id=existing.id)
        raise
    return StartRoundResponse(round_id=round_.id)


@router.get('/api/rounds/{round_id}', response_model=InvestigationRoundResponse)
def get_round(round_id: str, user: Auth, db: DB):
    return public_round(db, my_round(db, user, round_id))


@router.post('/api/rounds/{round_id}/ask', response_model=AskQuestionResponse)
def ask(round_id: str, body: AskQuestionRequest, user: Auth, db: DB,
        idempotency_key: Annotated[str | None, Header(alias='Idempotency-Key', max_length=100)] = None):
    question = body.question.strip()
    if not question:
        problem(422, 'INVALID_QUESTION', 'Question cannot be blank.')
    try:
        round_ = my_round(db, user, round_id)
        record = round_.record
        history = list(record.dialogue_history_json or [])
        if idempotency_key:
            for previous in history:
                if previous.get('idempotency_key') == idempotency_key:
                    if previous.get('question') != question:
                        problem(409, 'REUSED_REQUEST_KEY', 'This request key was used with different content.')
                    return AskQuestionResponse(**{k: v for k, v in previous.items() if k != 'idempotency_key'},
                                               questions_remaining=3 - previous['turn_number'])
        if round_.state != 'questioning':
            problem(409, 'ROUND_ALREADY_SUBMITTED', 'Round has already been submitted.')
        # Conditional UPDATE obtains PG row lock; SQLite obtains write lock. Roll back if AI fails.
        updated = db.execute(update(InvestigationRound).where(
            InvestigationRound.id == round_id, InvestigationRound.user_id == user.id,
            InvestigationRound.state == 'questioning', InvestigationRound.questions_asked_count < 3,
        ).values(questions_asked_count=InvestigationRound.questions_asked_count + 1)
            .returning(InvestigationRound.questions_asked_count)).scalar_one_or_none()
        if updated is None:
            problem(409, 'QUESTION_CAP_REACHED', 'Only three questions are allowed per round.')
        # Another request with this key might have finished while our UPDATE waited.
        # Refresh under the acquired write lock and release our reserved turn if so.
        db.refresh(record)
        history = list(record.dialogue_history_json or [])
        if idempotency_key:
            for previous in history:
                if previous.get('idempotency_key') == idempotency_key:
                    db.rollback()  # Undo our extra question increment.
                    if previous.get('question') != question:
                        problem(409, 'REUSED_REQUEST_KEY', 'This request key was used with different content.')
                    return AskQuestionResponse(**{k: v for k, v in previous.items() if k != 'idempotency_key'},
                                               questions_remaining=3 - previous['turn_number'])
        rows = passages_for_concept(db, round_.concept)
        setup = RoundSetup.model_validate(round_.private_setup)
        replies = safe_ai_call(ai.generate_suspect_replies, setup, passages_for_ai(rows),
            [DialogueTurn(turn_number=t['turn_number'], student_question=t['question'],
                suspect_a_reply=t['suspect_a_reply'], suspect_b_reply=t['suspect_b_reply'],
                cited_pages=t['cited_pages']) for t in history], question)
        try:
            replies = SuspectDialogueResponse.model_validate(replies)
        except ValueError:
            problem(422, 'INVALID_AI_RESPONSE', 'AI dialogue response does not match the agreed schema.')
        check_pages(replies.cited_pages, rows)
        turn = {'turn_number': updated, 'question': question,
                'suspect_a_reply': replies.suspect_a_reply, 'suspect_b_reply': replies.suspect_b_reply,
                'cited_pages': replies.cited_pages}
        if idempotency_key:
            turn['idempotency_key'] = idempotency_key
        record.dialogue_history_json = history + [turn]
        db.commit()
        return AskQuestionResponse(**{k: v for k, v in turn.items() if k != 'idempotency_key'},
                                   questions_remaining=3-updated)
    except Exception:
        db.rollback()
        raise


@router.post('/api/rounds/{round_id}/submit', response_model=SubmitRoundResponse)
def submit(round_id: str, body: SubmitRoundRequest, user: Auth, db: DB):
    if not body.explanation.strip() or not body.application_answer.strip():
        problem(422, 'INVALID_SUBMISSION', 'Explanation and application answer are required.')
    try:
        round_ = my_round(db, user, round_id)
        # Serialize submit/retry concurrent requests (including when status has already changed).
        db.execute(update(InvestigationRound).where(
            InvestigationRound.id == round_id, InvestigationRound.user_id == user.id)
            .values(state=InvestigationRound.state))
        db.refresh(round_)
        record = round_.record
        db.refresh(record)
        if record.grading_feedback_json is not None:
            return SubmitRoundResponse.model_validate(record.grading_feedback_json)
        if round_.state != 'questioning':
            problem(409, 'ROUND_ALREADY_SUBMITTED', 'The round is no longer open.')
        rows = passages_for_concept(db, round_.concept)
        setup = RoundSetup.model_validate(round_.private_setup)
        assessment = safe_ai_call(ai.grade_submission, setup, passages_for_ai(rows),
            body.accused_suspect, body.explanation.strip(), body.application_answer.strip())
        try:
            assessment = AssessmentResult.model_validate(assessment)
        except ValueError:
            problem(422, 'INVALID_AI_RESPONSE', 'AI grading result is not valid.')
        check_pages(assessment.source_citations, rows)
        result = SubmitRoundResponse(concept_completed=assessment.concept_completed,
            application_passed=assessment.application_passed, correct_suspect=setup.flawed_suspect_id,
            explanation_score=assessment.explanation_score, answer_key=assessment.answer_key_summary,
            explanation_feedback=assessment.explanation_feedback,
            application_feedback=assessment.application_feedback, source_citations=assessment.source_citations)
        record.student_diagnosis = body.accused_suspect
        record.student_explanation = body.explanation.strip()
        record.student_app_answer = body.application_answer.strip()
        record.grading_feedback_json = result.model_dump()
        round_.state = 'submitted'
        if result.concept_completed:
            round_.concept.status = 'applied' if result.application_passed else 'completed'
        db.commit()
        return result
    except Exception:
        db.rollback()
        raise


@router.post('/api/rounds/{round_id}/dispute', response_model=DisputeFeedbackResponse)
def dispute(round_id: str, body: DisputeFeedbackRequest, user: Auth, db: DB):
    round_ = my_round(db, user, round_id)
    if round_.state != 'submitted':
        problem(409, 'NOT_SUBMITTED', 'Submit your diagnosis before disputing feedback.')
    record = round_.record
    record.disputed_flag = True
    record.dispute_reason = body.reason
    record.dispute_comment = body.comment
    db.commit()
    return DisputeFeedbackResponse(round_id=round_.id, disputed_flag=True)
