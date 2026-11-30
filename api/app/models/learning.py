import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CHAR,
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin, UuidPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.accounts import User
    from app.models.assessments import Assessment


class Subject(UuidPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "subjects"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    color: Mapped[str | None] = mapped_column(String(7))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        Index(
            "subjects_user_name_unique_active",
            user_id,
            normalized_name,
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
        Index("subjects_user_created_idx", user_id, text("created_at DESC")),
    )

    user: Mapped["User"] = relationship(back_populates="subjects")
    documents: Mapped[list["CourseDocument"]] = relationship(back_populates="subject")
    concepts: Mapped[list["Concept"]] = relationship(back_populates="subject")
    assessments: Mapped[list["Assessment"]] = relationship(back_populates="subject")


class CourseDocument(UuidPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "course_documents"

    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), unique=True, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="uploaded", nullable=False)
    page_count: Mapped[int | None] = mapped_column(Integer)
    extracted_text_length: Mapped[int | None] = mapped_column(Integer)
    extraction_error: Mapped[str | None] = mapped_column(Text)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        Index(
            "course_documents_subject_hash_unique_active",
            subject_id,
            sha256,
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
        Index("course_documents_subject_status_idx", subject_id, status),
    )

    subject: Mapped[Subject] = relationship(back_populates="documents")
    passages: Mapped[list["SourcePassage"]] = relationship(back_populates="document")


class SourcePassage(UuidPrimaryKeyMixin, Base):
    __tablename__ = "source_passages"

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("course_documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    page_start: Mapped[int] = mapped_column(Integer, nullable=False)
    page_end: Mapped[int] = mapped_column(Integer, nullable=False)
    char_start: Mapped[int | None] = mapped_column(Integer)
    char_end: Mapped[int | None] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int | None] = mapped_column(Integer)
    content_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("document_id", "chunk_index"),
        Index(
            "source_passages_document_position_idx",
            document_id,
            page_start,
            chunk_index,
        ),
        Index(
            "source_passages_search_idx",
            text("to_tsvector('simple', content)"),
            postgresql_using="gin",
        ),
    )

    document: Mapped[CourseDocument] = relationship(back_populates="passages")


class Concept(UuidPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "concepts"

    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    label: Mapped[str] = mapped_column(String(180), nullable=False)
    normalized_label: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    created_by_ai: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    __table_args__ = (
        UniqueConstraint("subject_id", "normalized_label"),
        Index("concepts_subject_idx", "subject_id"),
    )

    subject: Mapped[Subject] = relationship(back_populates="concepts")
    aliases: Mapped[list["ConceptAlias"]] = relationship(back_populates="concept")


class ConceptAlias(UuidPrimaryKeyMixin, Base):
    __tablename__ = "concept_aliases"

    concept_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False
    )
    alias: Mapped[str] = mapped_column(String(180), nullable=False)
    normalized_alias: Mapped[str] = mapped_column(String(180), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("concept_id", "normalized_alias"),
        Index("concept_aliases_normalized_idx", "normalized_alias"),
    )

    concept: Mapped[Concept] = relationship(back_populates="aliases")
