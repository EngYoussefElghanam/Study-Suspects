"""Student 2 owned authenticated workspace, document and investigation REST API.

Student 3's AI interface is invoked only with AI_MODE=live. No synthetic grading
is advertised as real AI. All private setup/rubric fields remain on the server.
"""
import os
import logging
import uuid
import hashlib
import math
from threading import Lock
from datetime import datetime, timezone, timedelta
from pydantic import ValidationError
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool
from sqlalchemy import select, update, delete, exists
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
from app.services.pdf_parser import MAX_BYTES, ExtractionError, extract_pdf, extract_note_passages, VISION_LABEL
from app.services.study_text import body_text, clean_source_text, has_study_content, section_chunks, valid_topic_title, metadata_only
from app.services.storage import store_pdf, read_pdf, delete_pdf
from app.services.math_quality import suspect_math_transcription
from app.services import lecture_pipeline as pipeline, paddleocr
from fastapi.responses import Response

logger = logging.getLogger(__name__)
router = APIRouter()
# Serialize checkpoint requests for the same lecture in this server process.
_advance_locks = [Lock() for _ in range(128)]
Auth = Annotated[CurrentUser, Depends(get_current_user)]
DB = Annotated[Session, Depends(get_session)]


def uid(prefix: str) -> str:
    return f'{prefix}_{uuid.uuid4().hex}'


def problem(status: int, code: str, message: str):
    raise HTTPException(status_code=status, detail={'error_code': code, 'message': message})


def ai_enabled() -> bool:
    return os.getenv('AI_MODE', 'disabled').strip().lower() == 'live'


AI_RECOVERY_MESSAGE = 'We couldn’t prepare a reliable response this time. Your progress is safe. Please try again.'


def safe_ai_call(func_, *args):
    if not ai_enabled():
        problem(503, 'AI_NOT_READY', 'The study assistant is currently unavailable. Please try again later.')
    try:
        return func_(*args)
    except NotImplementedError:
        problem(503, 'AI_NOT_READY', 'The study assistant is currently unavailable. Please try again later.')
    except AIConfigurationError:
        problem(503, 'AI_NOT_CONFIGURED', 'The study assistant is temporarily unavailable. Please try again later.')
    except AIProviderError as exc:
        if exc.status == 429:
            seconds = max(1, math.ceil(exc.retry_after or 60))
            raise HTTPException(status_code=503, headers={'Retry-After': str(seconds)},
                detail={'error_code': 'AI_UNAVAILABLE', 'message':
                    f'The study assistant is busy. Please try again in about {seconds} seconds. Your progress is safe.'})
        problem(503, 'AI_UNAVAILABLE', 'The study assistant is temporarily unavailable. Your progress is safe. Please try again later.')
    except AIInvalidResponse:
        logger.warning('AI recovery exhausted: operation=%s category=invalid_response', func_.__name__)
        problem(422, 'INVALID_AI_RESPONSE', AI_RECOVERY_MESSAGE)
    except (UngroundedGeneration, ValueError):
        logger.warning('AI recovery exhausted: operation=%s category=grounding', func_.__name__)
        problem(422, 'UNGROUNDED_AI_OUTPUT', AI_RECOVERY_MESSAGE)
    except Exception as exc:
        logger.error('Unexpected AI operation failure: operation=%s type=%s', func_.__name__, type(exc).__name__)
        problem(503, 'AI_UNAVAILABLE', 'The study assistant is temporarily unavailable. Your progress is safe. Please try again later.')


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
    result = db.scalar(select(InvestigationRound).where(InvestigationRound.id == round_id, InvestigationRound.user_id == user.id,
        InvestigationRound.state != 'discarded'))
    if not result:
        problem(404, 'NOT_FOUND', 'Round not found.')
    return result


def passages_for_concept(db: Session, concept: Concept) -> list[SourcePassage]:
    ids = concept.source_passage_ids or []
    rows = db.scalars(select(SourcePassage).where(
        SourcePassage.document_id == concept.document_id,
        SourcePassage.id.in_(ids),
    ).order_by(SourcePassage.page_number, SourcePassage.id)).all()
    rows = list(rows)
    # New source-first concepts may cover an entire chapter. Investigations
    # use a bounded, stable evidence subset, not the duplicated full notebook.
    if concept.id in (concept.document.extraction_report or {}).get('_source_first_ids', []):
        selected, size = [], 0
        # Spread across the topic rather than always taking only the first page.
        order = list(range(len(rows)))
        if len(order) > 2:
            order = [0, len(rows)-1] + order[1:-1]
        for i in order:
            if not has_study_content(rows[i].text_content):
                continue
            cost = len(clean_source_text(rows[i].text_content)) + 160
            if selected and size + cost > 6500:
                continue
            selected.append(rows[i]); size += cost
        # Already-uploaded OCR concepts may have hidden native passages saved
        # on the same page. Recover those without re-uploading or calling OCR.
        risky_pages = {p.page_number for p in selected if suspect_math_transcription(p.text_content)}
        extra_size = 0
        if risky_pages:
            alternatives = db.scalars(select(SourcePassage).where(
                SourcePassage.document_id == concept.document_id,
                SourcePassage.page_number.in_(risky_pages),
                SourcePassage.id.not_in(ids),
            ).order_by(SourcePassage.page_number, SourcePassage.id)).all()
            for p in alternatives:
                if (p.text_content.lstrip().startswith('[') or suspect_math_transcription(p.text_content)
                        or not has_study_content(p.text_content)):
                    continue
                cost = len(clean_source_text(p.text_content)) + 160
                if extra_size + cost <= 2200:
                    selected.append(p)
                    extra_size += cost
        return sorted(selected, key=lambda p:(p.page_number,p.id))
    return rows


def passages_for_ai(rows: list[SourcePassage]) -> list[PassageInput]:
    return [PassageInput(passage_id=p.id, page_number=p.page_number, text_content=clean_source_text(p.text_content)) for p in rows if has_study_content(p.text_content)]


def visible_document_concepts(db: Session, document: Document) -> list[Concept]:
    """Hide old automatically published cover cards without deleting evidence,
    saved rounds, or student edits. One source query per affected document.
    """
    items = list(db.scalars(select(Concept).where(Concept.document_id == document.id)).all())
    source_first_ids = set((document.extraction_report or {}).get('_source_first_ids', []))
    candidates = [c for c in items if c.id in source_first_ids]
    ids = {pid for c in candidates for pid in (c.source_passage_ids or [])}
    if not ids:
        return items
    sources = {p.id: p.text_content for p in db.scalars(select(SourcePassage).where(
        SourcePassage.document_id == document.id, SourcePassage.id.in_(ids))).all()}
    def cover_only(c):
        evidence = c.source_passage_ids or []
        return bool(evidence) and all(pid in sources and metadata_only(sources[pid]) for pid in evidence)
    hidden = {c.id for c in candidates if cover_only(c)}
    return [c for c in items if c.id not in hidden]


def public_concept(db: Session, concept: Concept) -> ConceptItem:
    active_id = db.scalar(select(InvestigationRound.id).where(
        InvestigationRound.concept_id == concept.id, InvestigationRound.state == 'questioning'
    ).order_by(InvestigationRound.created_at.desc()).limit(1))
    report = concept.document.extraction_report or {}
    explanation = (report.get('_explanations') or {}).get(concept.id)
    if explanation and explanation.get('title') != concept.title:
        explanation = None
    return ConceptItem(concept_id=concept.id, title=concept.title, summary=clean_source_text(concept.summary) if concept.id in report.get('_source_first_ids', []) else concept.summary,
        source_first=concept.id in report.get('_source_first_ids', []),
        explanation={k:v for k,v in explanation.items() if k != 'title'} if explanation else None,
        source_passage_ids=concept.source_passage_ids or [], page_numbers=concept.page_numbers or [],
        is_approved=concept.is_approved, status=concept.status, active_round_id=active_id)


def scored_result(result: SubmitRoundResponse, selected: str | None) -> SubmitRoundResponse:
    if selected not in ('A', 'B'):
        return result
    correct = selected == result.correct_suspect
    suspect_points = 2 if correct else 0
    application_points = 2 if result.application_passed else 0
    return result.model_copy(update={
        'selected_suspect': selected, 'suspect_correct': correct,
        'suspect_points': suspect_points, 'application_points': application_points,
        'total_score': suspect_points + result.explanation_score + application_points,
        'suspect_feedback': (f'Correct: Suspect {selected} held the misconception.' if correct else
            f'You selected Suspect {selected}; the misconception was held by Suspect {result.correct_suspect}. You lost 2 diagnosis marks. Compare the claims with the source evidence.'),
    })


def stored_result(record: RoundRecord) -> SubmitRoundResponse:
    return scored_result(SubmitRoundResponse.model_validate(record.grading_feedback_json), record.student_diagnosis)


def public_round(db: Session, round_: InvestigationRound) -> InvestigationRoundResponse:
    setup = ai.neutral_suspect_names(RoundSetup.model_validate(round_.private_setup))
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
        source_passages=[SourcePassageDTO(passage_id=p.id, page=p.page_number, text=clean_source_text(p.text_content),
            math_uncertain=suspect_math_transcription(p.text_content)) for p in rows if has_study_content(p.text_content)],
        application_question=setup.application_question,
        dialogue_history=[DialogueTurnDTO.model_validate({k: v for k, v in turn.items() if k != 'idempotency_key'}) for turn in history],
        submission_result=stored_result(record) if (round_.state == 'submitted' and record and record.grading_feedback_json) else None,
        disputed_flag=bool(record.disputed_flag) if record else False,
    )


def check_pages(pages: list[int], rows: list[SourcePassage]):
    if not pages or not set(pages).issubset({p.page_number for p in rows}):
        problem(422, 'UNGROUNDED_AI_OUTPUT', AI_RECOVERY_MESSAGE)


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
    extraction_warnings = []
    ocr_pages = []
    vision_pages = []
    visual_candidates = []
    if file:
        if not filename.lower().endswith('.pdf') or file.content_type not in ('application/pdf', 'application/x-pdf', 'application/octet-stream', None):
            problem(415, 'UNSUPPORTED_TYPE', 'Only PDF files are supported.')
        data = await file.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            problem(413, 'FILE_TOO_LARGE', 'PDF exceeds the 15 MB limit.')
        try:
            report = await run_in_threadpool(extract_pdf, data)
            extracted, page_count = report.passages, report.page_count
            extraction_warnings, ocr_pages, vision_pages = report.warnings, report.ocr_pages, report.vision_pages
            visual_candidates = report.visual_candidates or []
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
    doc = Document(id=doc_id, user_id=user.id, title=clean_title, status='ready',
                   storage_path=saved_path, page_count=page_count, extraction_report={
                       "warnings": extraction_warnings, "ocr_pages": ocr_pages, "vision_pages": vision_pages,
                       "passages_extracted": len(extracted)})
    passages = []
    for index, passage in enumerate(extracted):
        row = SourcePassage(id=f"pas_{doc_id[4:]}_{index:04d}", document_id=doc_id,
                            page_number=passage.page_number, text_content=passage.text_content)
        passages.append(row)
    ai_inputs = passages_for_ai(passages)
    extraction_mode = os.getenv('CONCEPT_EXTRACTION_MODE', 'ai').strip().lower()
    if extraction_mode not in ('ai', 'manual'):
        problem(503, 'INVALID_CONFIGURATION', 'CONCEPT_EXTRACTION_MODE must be ai or manual.')
    items = []  # (concept, approved)
    review_ids = set()
    if extraction_mode == 'ai' and not ai_enabled():
        problem(503, 'AI_NOT_READY', 'AI concept extraction is selected but live AI is disabled. Enable AI_MODE=live or explicitly select manual mode.')
    smart = extraction_mode == 'ai' and os.getenv('PDF_EXTRACTION_MODE', 'hybrid').strip().lower() == 'smart'
    if smart:
        # Save the source immediately; the browser advances durable AI checkpoints.
        doc.status = 'processing'
    elif extraction_mode == 'ai':
        try:
            result = await run_in_threadpool(safe_ai_call, ai.extract_concepts, ai_inputs)
        except HTTPException as exc:
            code = exc.detail.get('error_code') if isinstance(exc.detail, dict) else None
            if code not in ('INVALID_AI_RESPONSE', 'AI_UNAVAILABLE', 'UNGROUNDED_AI_OUTPUT'):
                raise
            reason = exc.detail.get('message', 'AI generation failed.')
            extraction_warnings.append(f'Source text saved; AI concept generation failed: {reason} Retry AI from the saved lecture or review the source-based drafts.')
            review_ids.update(p.id for p in passages)
        else:
            draft_titles = set(getattr(result, 'draft_titles', []))
            review_ids.update(getattr(result, 'review_passage_ids', []))
            extraction_warnings.extend(getattr(result, 'warnings', []))
            try:
                result = ConceptMapExtraction.model_validate(result)
                validate_concept_map(result, ai_inputs)
            except (ValueError, UngroundedGeneration):
                extraction_warnings.append('Generated concepts had invalid source references. Source-based drafts saved instead.')
                review_ids.update(p.id for p in passages)
            else:
                items.extend((item, item.title not in draft_titles) for item in result.concepts)
    else:
        review_ids.update(p.id for p in passages)
    ai_count = len(items)
    ai_review_count = sum(not approved for _, approved in items)
    # Never fabricate an AI result or cut off a paragraph. A fallback is the actual
    # extracted passage, clearly labelled and unapproved, not an AI summary.
    review_rows = [p for p in passages if p.id in review_ids and not p.text_content.startswith(VISION_LABEL) and has_study_content(p.text_content)]
    if len(review_rows) > 12:
        extraction_warnings.append('Manual drafts sampled across 12 passages; all extracted source passages remain saved.')
        review_rows = [review_rows[round(i*(len(review_rows)-1)/11)] for i in range(12)]
    items.extend((ExtractedConceptItem(title=f'Manual review — page {p.page_number}',
                 summary=clean_source_text(p.text_content), source_passage_ids=[p.id], page_numbers=[p.page_number]), False)
                 for p in review_rows)
    doc.extraction_report = {**doc.extraction_report, 'warnings': extraction_warnings,
        'extraction_mode': extraction_mode, 'ai_concepts': ai_count,
        'ai_review_concepts': ai_review_count, 'manual_drafts': len(review_rows),
        'pending_passage_ids': sorted(p.id for p in passages if p.id in review_ids and not p.text_content.startswith(VISION_LABEL) and has_study_content(p.text_content))}
    if smart:
        extraction_provider = os.getenv("PDF_EXTRACTION_PROVIDER", "groq").strip().lower() if file else "groq"
        if extraction_provider not in ("groq", "paddleocr", "auto", "local"):
            problem(503, "INVALID_CONFIGURATION", "PDF_EXTRACTION_PROVIDER must be groq, paddleocr, auto or local.")
        job = pipeline.new_job(visual_candidates, extraction_provider, source_first=pipeline.source_first_enabled(), single_call=pipeline.single_call_enabled(), quality_review=pipeline.quality_review_enabled())
        if file and extraction_provider in pipeline.REMOTE_PROVIDERS:
            # Owner-scoped cache, keyed on bytes and parsing configuration.
            # Only reuse complete, nonempty remote transcriptions, never another user's data.
            job['pdf_sha256'] = hashlib.sha256(data).hexdigest()
            job['cache_version'] = 'source-first-v1:' + extraction_provider + ':' + os.getenv('PADDLEOCR_MODEL', paddleocr.DEFAULT_MODEL) + ':' + os.getenv('PADDLEOCR_CHART_RECOGNITION', 'true')
            if visual_candidates:
                candidates = db.scalars(select(Document).where(Document.user_id == user.id,
                    Document.extraction_report['_job']['pdf_sha256'].as_string() == job['pdf_sha256'],
                    Document.extraction_report['_job']['cache_version'].as_string() == job['cache_version']
                ).order_by(Document.created_at.desc())).all()
                for prior in candidates:
                    old = (prior.extraction_report or {}).get('_job', {})
                    if old.get('ocr_fallback') or old.get('visual_done') != visual_candidates or old.get('vision_empty') or old.get('phase') == 'vision':
                        continue
                    cached = list(db.scalars(select(SourcePassage).where(SourcePassage.document_id == prior.id).order_by(SourcePassage.page_number, SourcePassage.id)))
                    cached = [p for p in cached if p.text_content.startswith(paddleocr.PADDLE_LABEL)]
                    if {p.page_number for p in cached} != set(visual_candidates):
                        continue
                    rebuilt = []
                    empty_pages = []
                    for page in visual_candidates:
                        text = '\n\n'.join(body_text(p.text_content) for p in cached if p.page_number == page)
                        parts = section_chunks(text)
                        if not parts:
                            empty_pages.append(page)
                        for part in parts:
                            rebuilt.append(SourcePassage(id=f'pas_{doc_id[4:]}_cache_{len(rebuilt):04d}',
                                document_id=doc_id, page_number=page, text_content=paddleocr.PADDLE_LABEL+'\n\n'+part))
                    passages.extend(rebuilt)
                    job['vision_empty'] = empty_pages
                    job.update(visual_done=list(visual_candidates), phase='map', remote_state='done', cache_hit=True)
                    break
        doc.extraction_report = {**doc.extraction_report, '_job': job, 'processing': pipeline.public_progress(job), 'passages_extracted': len(passages)}
    ensure_user(db, user)
    db.add(doc)
    db.add_all(passages)
    # Persist the original after concept generation or review-draft recovery.
    # Clean up storage if the database transaction fails.
    if file:
        try:
            saved_path = await run_in_threadpool(store_pdf, data, f'{user.id}/{doc_id}.pdf')
            doc.storage_path = saved_path
        except Exception:
            db.rollback()
            problem(503, 'STORAGE_UNAVAILABLE', 'Private file storage is not configured or unavailable.')
    for item, approved in items:
        db.add(Concept(id=uid('con'), document_id=doc_id, title=item.title,
            summary=item.summary, source_passage_ids=item.source_passage_ids,
            page_numbers=item.page_numbers, is_approved=approved, status='not_started'))
    try:
        db.commit()
    except Exception:
        db.rollback()
        if saved_path:
            try:
                await run_in_threadpool(delete_pdf, saved_path)
            except Exception:
                pass  # storage lifecycle cleanup is a deployment responsibility
        raise
    return UploadDocumentResponse(document_id=doc_id, title=clean_title, status=doc.status,
                                   page_count=doc.page_count, concepts_extracted=sum(approved for _, approved in items),
                                   passages_extracted=len(passages), warnings=extraction_warnings,
                                   ocr_pages=ocr_pages, vision_pages=vision_pages,
                                   ai_concepts=ai_count, ai_review_concepts=ai_review_count,
                                   manual_drafts=len(review_rows), extraction_mode=extraction_mode)


def untouched_drafts(db: Session, doc_id: str, sources: dict[str, SourcePassage]):
    for c in db.scalars(select(Concept).where(Concept.document_id == doc_id, Concept.is_approved == False, Concept.status == 'not_started')).all():
        ids = c.source_passage_ids or []
        p = sources.get(ids[0]) if len(ids) == 1 else None
        if (p and c.title == f'Manual review — page {p.page_number}' and c.summary == p.text_content
                and not db.scalar(select(InvestigationRound.id).where(InvestigationRound.concept_id == c.id).limit(1))):
            yield c


@router.post('/api/documents/{document_id}/retry-concepts', response_model=DocumentConceptsResponse)
def retry_concepts(document_id: str, user: Auth, db: DB):
    doc = my_document(db, user, document_id)
    if not ai_enabled() or os.getenv('CONCEPT_EXTRACTION_MODE', 'ai').strip().lower() != 'ai':
        problem(503, 'AI_NOT_READY', 'Enable live AI concept extraction before retrying.')
    if (doc.extraction_report or {}).get('_job'):
        return advance_lecture(document_id, user, db)
    sources = {p.id: p for p in db.scalars(select(SourcePassage).where(SourcePassage.document_id == doc.id).order_by(SourcePassage.page_number, SourcePassage.id)).all() if not p.text_content.startswith(VISION_LABEL)}
    report = doc.extraction_report or {}
    pending = set(report.get('pending_passage_ids', [])) | {c.source_passage_ids[0] for c in untouched_drafts(db, doc.id, sources)}
    pending &= sources.keys()
    # Limit one retry to a manageable number of passages; another click can cover the rest.
    selected = [p for p in sources.values() if p.id in pending][:12]
    if not selected:
        return concepts(document_id, user, db)
    inputs = passages_for_ai(selected)
    result = safe_ai_call(ai.extract_concepts, inputs)
    try:
        validate_concept_map(result, inputs)
    except (UngroundedGeneration, ValueError):
        problem(422, 'UNGROUNDED_AI_OUTPUT', 'Retry returned invalid source references. Your saved lecture is unchanged.')
    # Serialize writes for concurrent retries; never remove edited or used concepts.
    db.execute(update(Document).where(Document.id == document_id, Document.user_id == user.id).values(status=Document.status))
    db.refresh(doc)
    report = doc.extraction_report or {}
    drafts = list(untouched_drafts(db, doc.id, sources))
    current_pending = (set(report.get('pending_passage_ids', [])) | {c.source_passage_ids[0] for c in drafts}) & pending
    existing = list(db.scalars(select(Concept).where(Concept.document_id == doc.id)).all())
    keys = {ai._key(c.title) for c in existing}
    covered = set()
    added = review_added = 0
    review_titles = set(getattr(result, 'draft_titles', []))
    for item in result.concepts:
        ids = set(item.source_passage_ids) & current_pending
        if not ids:
            continue
        key = ai._key(item.title)
        if key in keys:
            # Only count a duplicate as coverage if it actually cites the same sources.
            covered.update(pid for c in existing if ai._key(c.title) == key for pid in c.source_passage_ids if pid in ids)
            continue
        approved = item.title not in review_titles
        db.add(Concept(id=uid('con'), document_id=doc.id, title=item.title, summary=item.summary,
            source_passage_ids=item.source_passage_ids, page_numbers=item.page_numbers, is_approved=approved, status='not_started'))
        covered.update(ids)
        keys.add(key)
        added += 1
        review_added += int(not approved)
    # Atomic guard against an edit/approval racing the retry. SQL delete rather than ORM
    # cascade: the NOT EXISTS condition prevents deleting any concept with history.
    removed = 0
    for c in drafts:
        if c.source_passage_ids[0] in covered:
            removed += db.execute(delete(Concept).where(Concept.id == c.id, Concept.is_approved == False,
                Concept.title == c.title, Concept.summary == c.summary, Concept.status == 'not_started',
                ~exists(select(InvestigationRound.id).where(InvestigationRound.concept_id == Concept.id)))).rowcount
    remaining = (set(report.get('pending_passage_ids', [])) | current_pending) - covered
    doc.extraction_report = {**report, 'extraction_mode': 'ai', 'pending_passage_ids': sorted(remaining),
        'ai_concepts': report.get('ai_concepts', 0) + added,
        'ai_review_concepts': report.get('ai_review_concepts', 0) + review_added,
        'manual_drafts': max(0, report.get('manual_drafts', len(drafts)) - removed),
        'warnings': [*report.get('warnings', []), *getattr(result, 'warnings', []),
            f'AI retry: {added} new concepts; {len(remaining)} source passages remain pending.']}
    db.commit()
    return concepts(document_id, user, db)


@router.post('/api/documents/{document_id}/advance', response_model=DocumentConceptsResponse)
def advance_lecture(document_id: str, user: Auth, db: DB, local_topics: bool = False):
    lock = _advance_locks[hash(document_id) % len(_advance_locks)]
    if not lock.acquire(blocking=False):
        return concepts(document_id, user, db)
    try:
        return _advance_lecture_locked(document_id, user, db, local_topics)
    finally:
        lock.release()


def _advance_lecture_locked(document_id: str, user: Auth, db: DB, local_topics: bool = False):
    doc = my_document(db, user, document_id)
    if not ai_enabled():
        problem(503, 'AI_NOT_READY', 'Enable live AI before resuming the lecture.')
    report = dict(doc.extraction_report or {})
    job = report.get('_job')
    if not job:
        problem(409, 'NO_PROCESSING_JOB', 'This lecture uses the earlier pipeline.')
    if job['phase'] == 'complete':
        return concepts(document_id, user, db)
    # Old paused write jobs can publish locally immediately, even if their AI
    # cooldown has not expired. Do not modify already published concepts.
    if pipeline.source_first_enabled():
        job = {**job, 'source_first': True}
    if pipeline.single_call_enabled():
        job = {**job, 'source_first': True, 'single_call': True}
        if job['phase'] in ('vision', 'map') and not job.get('mapped_ids'):
            job['quality_review'] = pipeline.quality_review_enabled()
    local_topics = local_topics and job.get('source_first', False) and job['phase'] in ('map', 'organize', 'review')
    if job.get('retry_at') and not local_topics and not (job.get('single_call') and job['phase'] in ('map', 'organize')) and not (job['phase'] == 'write' and job.get('source_first')) and datetime.fromisoformat(job['retry_at']) > datetime.now(timezone.utc):
        return concepts(document_id, user, db)
    if job.get('poll_at') and job['phase'] == 'vision' and datetime.fromisoformat(job['poll_at']) > datetime.now(timezone.utc):
        return concepts(document_id, user, db)
    rows = list(db.scalars(select(SourcePassage).where(SourcePassage.document_id == doc.id)
                .order_by(SourcePassage.page_number, SourcePassage.id)).all())
    # Stage writes in memory. Checkpoint and data changes commit together. A concurrent
    # advance can waste an AI call but cannot overwrite or duplicate the saved unit.
    new_sources, new_concepts = [], []
    def add_passage(page, text):
        new_sources.append(SourcePassage(id=f'pas_{document_id[4:]}_v{page:03d}_{len(new_sources):03d}', document_id=document_id, page_number=page, text_content=text))
    def add_concept(title, notes, selected):
        # A valid reference is not proof of semantic correctness. Require explicit
        # review of AI notes, especially visually transcribed mathematics.
        new_concepts.append(Concept(id=uid('con'), document_id=document_id, title=title, summary=notes,
            source_passage_ids=[p.id for p in selected], page_numbers=sorted({p.page_number for p in selected}),
            is_approved=False, status='not_started'))
    try:
        next_job = pipeline.advance(job, rows, lambda: read_pdf(doc.storage_path), add_passage, add_concept, local_topics=local_topics)
    except (AIProviderError, AIConfigurationError, AIInvalidResponse, ValidationError, ValueError, RuntimeError, OSError) as exc:
        # Do not persist unvalidated provider payloads or secrets in logs/reports.
        logger.warning('Lecture processing paused: phase=%s error=%s', job['phase'], type(exc).__name__)
        new_sources.clear(); new_concepts.clear()
        next_job = dict(job)
        next_job['revision'] += 1
        next_job['error'] = ('The study assistant is busy. Your lecture is saved.'
            if isinstance(exc, AIProviderError) and exc.status == 429 else
            'We need a moment before continuing. Your lecture and finished work are saved.')
        if isinstance(exc, AIProviderError) and exc.status == 429:
            next_job['retry_at'] = (datetime.now(timezone.utc) + timedelta(seconds=exc.retry_after or 60)).isoformat()
        else:
            next_job['retry_at'] = None
    report.update({'_job': next_job, 'processing': pipeline.public_progress(next_job),
        'passages_extracted': len(rows)+len(new_sources), 'vision_pages': [p for p in next_job['visual_done'] if p not in next_job.get('vision_empty', [])],
        'ai_concepts': next_job['written'], 'ai_review_concepts': next_job['written'], 'manual_drafts': 0})
    if next_job.get('extraction_provider') in pipeline.REMOTE_PROVIDERS:
        report['paddleocr_pages'] = next_job.get('paddle_pages', [p for p in next_job['visual_done'] if p not in next_job.get('vision_empty', [])])
        report['vision_pages'] = []
        if next_job.get('ocr_fallback'):
            report['backup_ocr_pages'] = next_job.get('fallback_remote', []) + next_job.get('fallback_local', [])
            report['warnings'] = list(dict.fromkeys(report.get('warnings', []) + [
                'Some pages needed another reading method. Check equations, diagrams and tables against the original PDF.']))
            if next_job.get('fallback_unreadable'):
                report['warnings'] = list(dict.fromkeys(report.get('warnings', []) + [
                    f"Page {p}: no reliable text could be recovered; inspect the original PDF." for p in next_job['fallback_unreadable']]))
        elif next_job.get('vision_empty'):
            report['warnings'] = list(dict.fromkeys(report.get('warnings', []) + [f"Page {p} could not be read reliably. Check it in the original PDF." for p in next_job['vision_empty']]))
    if next_job.get('source_first') and new_concepts:
        report['_source_first_ids'] = list(dict.fromkeys(report.get('_source_first_ids', []) + [c.id for c in new_concepts]))
    if next_job.get('visual_skipped'):
        report['warnings'] = list(dict.fromkeys(report.get('warnings', []) + ['Visual analysis was skipped in fast mode. Check the original PDF for equations and diagrams.']))
    if next_job.get('local_grouping'):
        report['warnings'] = list(dict.fromkeys(report.get('warnings', []) + ['Some topics were prepared directly from the lecture. Review them before investigating.']))
    if next_job.get('review_result') in ('fallback', 'skipped'):
        report['warnings'] = list(dict.fromkeys(report.get('warnings', []) + [
            'Some topics still need your review. Read and approve them before investigating.']))
    if next_job.get('unmapped_ids'):
        report['warnings'] = list(dict.fromkeys(report.get('warnings', []) + [
            f"{len(next_job['unmapped_ids'])} readable source passages could not be assigned a meaningful concept. They are saved in the original document, not published as placeholder topics."]))
    if next_job['phase'] == 'complete':
        report['warnings'] = list(dict.fromkeys(report.get('warnings', []) + [
            'Extracted material and AI-generated explanations require review against the original PDF.',
            f"{len(next_job['ignored_ids'])} source passages were classified as non-teaching material; inspect the saved sources if needed."]))
    # JSON integer comparison works on SQLite and PostgreSQL. Avoid a long-running
    # write lock during external inference; optimistic revision check on commit.
    changed = db.execute(update(Document).where(Document.id == document_id, Document.user_id == user.id,
        Document.extraction_report['_job']['revision'].as_integer() == job['revision'])
        .values(extraction_report=report, status='ready' if next_job['phase']=='complete' else 'processing')
        .execution_options(synchronize_session=False)).rowcount
    if changed != 1:
        db.rollback()
        return concepts(document_id, user, db)
    db.add_all(new_sources + new_concepts)
    db.commit()
    db.expire_all()
    return concepts(document_id, user, db)


@router.get('/api/documents', response_model=list[DocumentSummary])
def list_documents(user: Auth, db: DB):
    documents = db.scalars(select(Document).where(Document.user_id == user.id)
                            .order_by(Document.created_at.desc())).all()
    result = []
    for document in documents:
        concepts = visible_document_concepts(db, document)
        active_id = db.scalar(select(InvestigationRound.id).join(Concept)
                              .where(Concept.document_id == document.id,
                                     InvestigationRound.user_id == user.id,
                                     InvestigationRound.state == 'questioning',
                                     Concept.id.in_([c.id for c in concepts]))
                              .order_by(InvestigationRound.created_at.desc()).limit(1))
        result.append(DocumentSummary(document_id=document.id, title=document.title, status=document.status,
            page_count=document.page_count, created_at=document.created_at.isoformat(),
            concepts_total=len(concepts), concepts_completed=sum(c.status in ('completed', 'applied') for c in concepts),
            concepts_applied=sum(c.status == 'applied' for c in concepts), active_round_id=active_id))
    return result


@router.delete('/api/documents/{document_id}', status_code=204, response_class=Response)
def delete_document(document_id: str, user: Auth, db: DB):
    # Check ownership before reporting a processing conflict. Never expose another user's lecture.
    my_document(db, user, document_id)
    lock = _advance_locks[hash(document_id) % len(_advance_locks)]
    if not lock.acquire(blocking=False):
        problem(409, 'LECTURE_BUSY', 'A lecture step is running. Pause it and try deleting again.')
    try:
        # Serialize with checkpoint commits; also obtains a SQLite write lock.
        changed = db.execute(update(Document).where(Document.id == document_id,
            Document.user_id == user.id).values(status=Document.status)).rowcount
        if changed != 1:
            problem(404, 'NOT_FOUND', 'Document not found.')
        doc = my_document(db, user, document_id)
        storage_path = doc.storage_path
        # ORM cascades delete passages, concepts, rounds and their records. The
        # database foreign keys also protect against concurrent inserts.
        db.delete(doc)
        db.flush()
        if storage_path:
            try:
                delete_pdf(storage_path)
            except Exception as exc:
                logger.warning('Lecture file deletion failed: type=%s', type(exc).__name__)
                problem(503, 'STORAGE_UNAVAILABLE', 'Could not delete the stored PDF. Your lecture is still saved; try again.')
        db.commit()
        return Response(status_code=204)
    except Exception:
        db.rollback()
        raise
    finally:
        lock.release()


@router.get('/api/documents/{document_id}/passages', response_model=list[SourcePassageDTO])
def get_passages(document_id: str, user: Auth, db: DB):
    my_document(db, user, document_id)
    rows = db.scalars(select(SourcePassage).where(SourcePassage.document_id == document_id)
                      .order_by(SourcePassage.page_number, SourcePassage.id)).all()
    return [SourcePassageDTO(passage_id=p.id, page=p.page_number, text=clean_source_text(p.text_content),
            math_uncertain=suspect_math_transcription(p.text_content)) for p in rows if has_study_content(p.text_content)]


@router.get('/api/documents/{document_id}/pdf')
def original_pdf(document_id: str, user: Auth, db: DB):
    doc = my_document(db, user, document_id)
    if not doc.storage_path:
        problem(404, 'NOT_FOUND', 'No original PDF is attached to this lecture.')
    try:
        data = read_pdf(doc.storage_path)
    except Exception:
        problem(503, 'STORAGE_UNAVAILABLE', 'Original PDF is temporarily unavailable.')
    return Response(data, media_type='application/pdf', headers={
        'Content-Disposition': 'attachment; filename="lecture.pdf"',
        'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff'})


@router.get('/api/documents/{document_id}/concepts', response_model=DocumentConceptsResponse)
def concepts(document_id: str, user: Auth, db: DB):
    doc = my_document(db, user, document_id)
    items = visible_document_concepts(db, doc)
    items = sorted(items, key=lambda c: (min(c.page_numbers or [1]), c.title.casefold()))
    return DocumentConceptsResponse(document_id=doc.id, title=doc.title,
                                    concepts=[public_concept(db, c) for c in items],
                                    extraction_report={k:v for k,v in (doc.extraction_report or {}).items() if not k.startswith('_')} if doc.extraction_report else None, has_pdf=bool(doc.storage_path))


@router.post('/api/concepts/{concept_id}/explain', response_model=ConceptItem)
def explain_concept(concept_id: str, user: Auth, db: DB):
    concept = my_concept(db, user, concept_id)
    document_id = concept.document_id
    lock = _advance_locks[hash(document_id) % len(_advance_locks)]
    if not lock.acquire(blocking=False):
        problem(409, 'LECTURE_BUSY', 'Another lecture operation is running; retry shortly.')
    try:
        db.expire_all()
        concept = my_concept(db, user, concept_id)
        doc = concept.document
        report = dict(doc.extraction_report or {})
        job = dict(report.get('_job') or {})
        if concept.id not in report.get('_source_first_ids', []) or job.get('phase') != 'complete':
            problem(409, 'NOT_SOURCE_FIRST', 'AI explanations are available for published source-first concepts.')
        rows = list(db.scalars(select(SourcePassage).where(SourcePassage.document_id == doc.id,
            SourcePassage.id.in_(concept.source_passage_ids)).order_by(SourcePassage.page_number, SourcePassage.id)))
        if rows and all(metadata_only(p.text_content) for p in rows):
            problem(422, 'NOT_TEACHING_MATERIAL', 'This is a lecture title or credits page, not a study topic.')
        chunks = list(pipeline.batches([p for p in rows if has_study_content(p.text_content)]))
        if not chunks:
            problem(422, 'MISSING_SOURCE', 'No saved source is available for this topic.')
        cache = dict(report.get('_explanations') or {})
        saved = cache.get(concept.id) or {}
        if saved.get('title') != concept.title:
            saved = {}
        parts = list(saved.get('parts', []))
        if len(parts) >= len(chunks):
            return public_concept(db, concept)
        selected = chunks[len(parts)]
        # One explanation part per click, with bounded invalid-output recovery.
        # An interrupted request never
        # erases the original notes or previously cached explanation parts.
        text = safe_ai_call(pipeline.explain_sources, concept.title, selected)
        parts.append({'text': text, 'pages': sorted({p.page_number for p in selected})})
        cache[concept.id] = {'title': concept.title, 'parts': parts, 'total': len(chunks)}
        report['_explanations'] = cache
        rev = job['revision']
        job['revision'] += 1
        report['_job'] = job
        changed = db.execute(update(Document).where(Document.id == doc.id, Document.user_id == user.id,
            Document.extraction_report['_job']['revision'].as_integer() == rev,
            exists(select(Concept.id).where(Concept.id == concept_id, Concept.title == concept.title)))
            .values(extraction_report=report).execution_options(synchronize_session=False)).rowcount
        if changed != 1:
            db.rollback()
            problem(409, 'LECTURE_CHANGED', 'The lecture changed; retry to load the latest explanation.')
        db.commit()
        db.expire_all()
        return public_concept(db, my_concept(db, user, concept_id))
    finally:
        lock.release()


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
    if (concept.id in (concept.document.extraction_report or {}).get('_source_first_ids', [])
            and concept.id not in {c.id for c in visible_document_concepts(db, concept.document)}):
        problem(422, 'NOT_TEACHING_MATERIAL', 'This is a lecture title or credits page, not a study topic.')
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
    if not src:
        problem(422, 'MISSING_SOURCE', 'This topic contains no readable study material. Upload the original lecture again to rebuild its topics.')
    source_first = concept.id in (concept.document.extraction_report or {}).get('_source_first_ids', [])
    if not valid_topic_title(concept.title):
        problem(422, 'INVALID_TITLE', 'This topic is a formatting artifact. Upload the original lecture again to rebuild its topics.')
    item = ExtractedConceptItem(title=concept.title, summary='Use the supplied source passages to investigate this topic.' if source_first else concept.summary,
                                source_passage_ids=[p.passage_id for p in src],
                                page_numbers=sorted({p.page_number for p in src}))
    setup = safe_ai_call(ai.generate_investigation_round, item, src)
    try:
        setup = ai.neutral_suspect_names(RoundSetup.model_validate(setup))
        validate_round_setup(setup, src)
    except (ValueError, UngroundedGeneration):
        problem(422, 'UNGROUNDED_AI_OUTPUT', AI_RECOVERY_MESSAGE)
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


@router.post('/api/rounds/{round_id}/discard', status_code=204)
def discard_round(round_id: str, user: Auth, db: DB):
    # Only unsubmitted rounds may be abandoned, with a conditional update
    # so a concurrent submission cannot silently lose completed work.
    result = db.execute(update(InvestigationRound).where(
        InvestigationRound.id == round_id, InvestigationRound.user_id == user.id,
        InvestigationRound.state == 'questioning',
    ).values(state='discarded'))
    if not result.rowcount:
        existing = db.scalar(select(InvestigationRound).where(
            InvestigationRound.id == round_id, InvestigationRound.user_id == user.id))
        if existing is None:
            problem(404, 'NOT_FOUND', 'Round not found.')
        if existing.state != 'discarded':
            problem(409, 'ROUND_ALREADY_SUBMITTED', 'Completed investigations cannot be discarded.')
    db.commit()
    return Response(status_code=204)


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
        setup = ai.neutral_suspect_names(RoundSetup.model_validate(round_.private_setup))
        replies = safe_ai_call(ai.generate_suspect_replies, setup, passages_for_ai(rows),
            [DialogueTurn(turn_number=t['turn_number'], student_question=t['question'],
                suspect_a_reply=t['suspect_a_reply'], suspect_b_reply=t['suspect_b_reply'],
                cited_pages=t['cited_pages']) for t in history], question)
        try:
            replies = SuspectDialogueResponse.model_validate(replies)
        except ValueError:
            problem(422, 'INVALID_AI_RESPONSE', AI_RECOVERY_MESSAGE)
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
            return stored_result(record)
        if round_.state != 'questioning':
            problem(409, 'ROUND_ALREADY_SUBMITTED', 'The round is no longer open.')
        rows = passages_for_concept(db, round_.concept)
        setup = ai.neutral_suspect_names(RoundSetup.model_validate(round_.private_setup))
        assessment = safe_ai_call(ai.grade_submission, setup, passages_for_ai(rows),
            body.accused_suspect, body.explanation.strip(), body.application_answer.strip())
        try:
            assessment = AssessmentResult.model_validate(assessment)
        except ValueError:
            problem(422, 'INVALID_AI_RESPONSE', AI_RECOVERY_MESSAGE)
        check_pages(assessment.source_citations, rows)
        result = SubmitRoundResponse(concept_completed=(body.accused_suspect == setup.flawed_suspect_id and assessment.explanation_score >= 1),
            application_passed=assessment.application_passed, correct_suspect=setup.flawed_suspect_id,
            explanation_score=assessment.explanation_score, answer_key=assessment.answer_key_summary,
            explanation_feedback=assessment.explanation_feedback,
            application_feedback=assessment.application_feedback, source_citations=assessment.source_citations)
        result = scored_result(result, body.accused_suspect)
        record.student_diagnosis = body.accused_suspect
        record.student_explanation = body.explanation.strip()
        record.student_app_answer = body.application_answer.strip()
        record.grading_feedback_json = result.model_dump()
        round_.state = 'submitted'
        if result.concept_completed and round_.concept.status != 'applied':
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
