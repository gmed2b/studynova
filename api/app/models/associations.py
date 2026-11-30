from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    Table,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from app.core.database import Base

assessment_documents = Table(
    "assessment_documents",
    Base.metadata,
    Column(
        "assessment_id",
        UUID(as_uuid=True),
        ForeignKey("assessments.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "document_id",
        UUID(as_uuid=True),
        ForeignKey("course_documents.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
)

question_sources = Table(
    "question_sources",
    Base.metadata,
    Column(
        "question_id",
        UUID(as_uuid=True),
        ForeignKey("questions.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "source_passage_id",
        UUID(as_uuid=True),
        ForeignKey("source_passages.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("relevance_order", SmallInteger, server_default=text("1"), nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
    UniqueConstraint("question_id", "relevance_order"),
)

attempt_answer_choices = Table(
    "attempt_answer_choices",
    Base.metadata,
    Column(
        "attempt_answer_id",
        UUID(as_uuid=True),
        ForeignKey("attempt_answers.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "choice_id",
        UUID(as_uuid=True),
        ForeignKey("question_choices.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
)

message_sources = Table(
    "message_sources",
    Base.metadata,
    Column(
        "message_id",
        UUID(as_uuid=True),
        ForeignKey("messages.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "source_passage_id",
        UUID(as_uuid=True),
        ForeignKey("source_passages.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("citation_order", SmallInteger, nullable=False),
    Column("quote_start", Integer),
    Column("quote_end", Integer),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
    UniqueConstraint("message_id", "citation_order"),
)

revision_sheet_sources = Table(
    "revision_sheet_sources",
    Base.metadata,
    Column(
        "revision_sheet_id",
        UUID(as_uuid=True),
        ForeignKey("revision_sheets.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "source_passage_id",
        UUID(as_uuid=True),
        ForeignKey("source_passages.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("citation_order", SmallInteger, nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
    UniqueConstraint("revision_sheet_id", "citation_order"),
)

Index("assessment_documents_document_idx", assessment_documents.c.document_id)
Index("question_sources_passage_idx", question_sources.c.source_passage_id)
Index("attempt_answer_choices_choice_idx", attempt_answer_choices.c.choice_id)
Index("message_sources_passage_idx", message_sources.c.source_passage_id)
Index("revision_sheet_sources_passage_idx", revision_sheet_sources.c.source_passage_id)
