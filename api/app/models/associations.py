from sqlalchemy import Column, DateTime, ForeignKey, SmallInteger, Table
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from app.core.database import Base

assessment_documents = Table(
    "assessment_documents",
    Base.metadata,
    Column("assessment_id", UUID(as_uuid=True), ForeignKey("assessments.id"), primary_key=True),
    Column("document_id", UUID(as_uuid=True), ForeignKey("course_documents.id"), primary_key=True),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
)

question_sources = Table(
    "question_sources",
    Base.metadata,
    Column("question_id", UUID(as_uuid=True), ForeignKey("questions.id"), primary_key=True),
    Column(
        "source_passage_id",
        UUID(as_uuid=True),
        ForeignKey("source_passages.id"),
        primary_key=True,
    ),
    Column("relevance_order", SmallInteger, nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
)

attempt_answer_choices = Table(
    "attempt_answer_choices",
    Base.metadata,
    Column(
        "attempt_answer_id",
        UUID(as_uuid=True),
        ForeignKey("attempt_answers.id"),
        primary_key=True,
    ),
    Column("choice_id", UUID(as_uuid=True), ForeignKey("question_choices.id"), primary_key=True),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
)

message_sources = Table(
    "message_sources",
    Base.metadata,
    Column("message_id", UUID(as_uuid=True), ForeignKey("messages.id"), primary_key=True),
    Column(
        "source_passage_id",
        UUID(as_uuid=True),
        ForeignKey("source_passages.id"),
        primary_key=True,
    ),
    Column("citation_order", SmallInteger, nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
)

revision_sheet_sources = Table(
    "revision_sheet_sources",
    Base.metadata,
    Column(
        "revision_sheet_id",
        UUID(as_uuid=True),
        ForeignKey("revision_sheets.id"),
        primary_key=True,
    ),
    Column(
        "source_passage_id",
        UUID(as_uuid=True),
        ForeignKey("source_passages.id"),
        primary_key=True,
    ),
    Column("citation_order", SmallInteger, nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
)
