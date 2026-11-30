import uuid
from datetime import date, datetime, time
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Time,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID, ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin, UuidPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.accounts import User
    from app.models.learning import Concept, Subject


class ConceptMastery(UuidPrimaryKeyMixin, Base):
    __tablename__ = "concept_masteries"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    concept_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False
    )
    success_rate: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    weighted_error_rate: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    answer_count: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    last_assessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_revised_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    calculation_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("user_id", "concept_id"),
        Index(
            "concept_masteries_user_priority_idx",
            user_id,
            weighted_error_rate.desc(),
            confidence.desc(),
        ),
    )

    user: Mapped["User"] = relationship()
    concept: Mapped["Concept"] = relationship()


class Exam(UuidPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "exams"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    exam_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    coefficient: Mapped[Decimal] = mapped_column(Numeric(6, 2), default=1, nullable=False)
    estimated_study_minutes: Mapped[int | None] = mapped_column(Integer)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        Index(
            "exams_user_date_idx",
            user_id,
            exam_at,
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    user: Mapped["User"] = relationship(back_populates="exams")
    subject: Mapped["Subject"] = relationship()
    revision_sessions: Mapped[list["RevisionSession"]] = relationship(back_populates="exam")


class Availability(UuidPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "availabilities"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    day_of_week: Mapped[int | None] = mapped_column(SmallInteger)
    local_start_time: Mapped[time | None] = mapped_column(Time)
    local_end_time: Mapped[time | None] = mapped_column(Time)
    valid_from: Mapped[date | None] = mapped_column(Date)
    valid_until: Mapped[date | None] = mapped_column(Date)

    __table_args__ = (Index("availabilities_user_type_idx", user_id, type),)

    user: Mapped["User"] = relationship()


class RevisionSession(UuidPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "revision_sessions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    exam_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("exams.id", ondelete="CASCADE"), nullable=False
    )
    concept_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("concepts.id", ondelete="SET NULL")
    )
    status: Mapped[str] = mapped_column(String(20), default="planned", nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    priority_score: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    priority_error: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    priority_urgency: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    priority_recency: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    rescheduled_from_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("revision_sessions.id", ondelete="SET NULL")
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        ExcludeConstraint(
            (user_id, "="),
            (text("tstzrange(starts_at, ends_at, '[)')"), "&&"),
            where=text("status = 'planned'"),
            using="gist",
        ),
        Index("revision_sessions_user_date_idx", user_id, starts_at),
        Index("revision_sessions_exam_status_idx", exam_id, status),
    )

    user: Mapped["User"] = relationship()
    exam: Mapped[Exam] = relationship(back_populates="revision_sessions")
    concept: Mapped["Concept | None"] = relationship()
    rescheduled_from: Mapped["RevisionSession | None"] = relationship(
        remote_side="RevisionSession.id"
    )
