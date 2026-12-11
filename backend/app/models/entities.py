"""Private database entities; never serialize raw ORM rows to API responses."""
from datetime import datetime, timezone
from sqlalchemy import String, Text, Integer, DateTime, ForeignKey, Boolean, JSON, UniqueConstraint, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = 'users'
    id: Mapped[str] = mapped_column(String(100), primary_key=True)  # verified Supabase subject
    email: Mapped[str | None] = mapped_column(String(320))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Document(Base):
    __tablename__ = 'documents'
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    title: Mapped[str] = mapped_column(String(250))
    storage_path: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default='ready')
    page_count: Mapped[int] = mapped_column(Integer, default=0)
    extraction_report: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    passages: Mapped[list['SourcePassage']] = relationship(back_populates='document', cascade='all, delete-orphan')
    concepts: Mapped[list['Concept']] = relationship(back_populates='document', cascade='all, delete-orphan')


class SourcePassage(Base):
    __tablename__ = 'source_passages'
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey('documents.id', ondelete='CASCADE'), index=True)
    page_number: Mapped[int] = mapped_column(Integer)
    text_content: Mapped[str] = mapped_column(Text)
    document: Mapped['Document'] = relationship(back_populates='passages')
    __table_args__ = (Index('ix_passage_document_page', 'document_id', 'page_number'),)


class Concept(Base):
    __tablename__ = 'concepts'
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey('documents.id', ondelete='CASCADE'), index=True)
    title: Mapped[str] = mapped_column(String(250))
    summary: Mapped[str] = mapped_column(Text, default='')
    source_passage_ids: Mapped[list] = mapped_column(JSON, default=list)
    page_numbers: Mapped[list] = mapped_column(JSON, default=list)
    is_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(30), default='not_started')
    document: Mapped[Document] = relationship(back_populates='concepts')
    rounds: Mapped[list['InvestigationRound']] = relationship(back_populates='concept', cascade='all, delete-orphan')


class InvestigationRound(Base):
    __tablename__ = 'investigation_rounds'
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    concept_id: Mapped[str] = mapped_column(ForeignKey('concepts.id', ondelete='CASCADE'), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    private_setup: Mapped[dict] = mapped_column(JSON)   # Student 3 RoundSetup, NEVER returned directly
    questions_asked_count: Mapped[int] = mapped_column(Integer, default=0)
    state: Mapped[str] = mapped_column(String(20), default='questioning')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    concept: Mapped[Concept] = relationship(back_populates='rounds')
    record: Mapped['RoundRecord'] = relationship(back_populates='round', uselist=False, cascade='all, delete-orphan')
    __table_args__ = (
        Index('ix_round_user_concept', 'user_id', 'concept_id'),
        # Guard against two simultaneous /start calls creating two active rounds.
        Index('uq_active_round_per_concept', 'user_id', 'concept_id', unique=True,
              postgresql_where=text("state = 'questioning'"), sqlite_where=text("state = 'questioning'")),
    )


class RoundRecord(Base):
    __tablename__ = 'messages_and_submissions'
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    round_id: Mapped[str] = mapped_column(ForeignKey('investigation_rounds.id', ondelete='CASCADE'), unique=True)
    dialogue_history_json: Mapped[list] = mapped_column(JSON, default=list)
    student_diagnosis: Mapped[str | None] = mapped_column(String(1))
    student_explanation: Mapped[str | None] = mapped_column(Text)
    student_app_answer: Mapped[str | None] = mapped_column(Text)
    grading_feedback_json: Mapped[dict | None] = mapped_column(JSON)
    disputed_flag: Mapped[bool] = mapped_column(Boolean, default=False)
    dispute_reason: Mapped[str | None] = mapped_column(String(80))
    dispute_comment: Mapped[str | None] = mapped_column(Text)
    round: Mapped[InvestigationRound] = relationship(back_populates='record')
