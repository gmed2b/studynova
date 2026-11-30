import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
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
    from app.models.learning import Subject


class Assessment(UuidPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "assessments"

    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="draft", nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    instructions: Mapped[str | None] = mapped_column(Text)
    duration_minutes: Mapped[int | None] = mapped_column(SmallInteger)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    parent_assessment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("assessments.id", ondelete="CASCADE")
    )
    question_count: Mapped[int] = mapped_column(SmallInteger, default=0, nullable=False)
    ai_generation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ai_generations.id", ondelete="SET NULL")
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        Index(
            "assessments_parent_version_unique",
            parent_assessment_id,
            version,
            unique=True,
            postgresql_where=text("parent_assessment_id IS NOT NULL"),
        ),
        Index(
            "assessments_subject_status_idx",
            subject_id,
            status,
            text("created_at DESC"),
        ),
    )

    subject: Mapped["Subject"] = relationship(back_populates="assessments")
    questions: Mapped[list["Question"]] = relationship(
        back_populates="assessment", order_by="Question.position"
    )
    attempts: Mapped[list["Attempt"]] = relationship(back_populates="assessment")


class Question(UuidPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "questions"

    assessment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False
    )
    concept_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("concepts.id", ondelete="SET NULL")
    )
    type: Mapped[str] = mapped_column(String(20), default="single_choice", nullable=False)
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text)
    points: Mapped[Decimal] = mapped_column(Numeric(6, 2), default=1, nullable=False)

    __table_args__ = (
        UniqueConstraint("assessment_id", "position"),
        Index("questions_assessment_idx", "assessment_id"),
        Index(
            "questions_concept_idx",
            "concept_id",
            postgresql_where=text("concept_id IS NOT NULL"),
        ),
    )

    assessment: Mapped[Assessment] = relationship(back_populates="questions")
    choices: Mapped[list["QuestionChoice"]] = relationship(
        back_populates="question", order_by="QuestionChoice.position"
    )


class QuestionChoice(UuidPrimaryKeyMixin, Base):
    __tablename__ = "question_choices"

    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("question_id", "position"),
        Index("question_choices_question_idx", "question_id"),
    )

    question: Mapped[Question] = relationship(back_populates="choices")


class Attempt(UuidPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "attempts"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    assessment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default="in_progress", nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    score_points: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    max_points: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    score_percent: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    correct_count: Mapped[int | None] = mapped_column(Integer)
    question_count: Mapped[int] = mapped_column(Integer, nullable=False)

    __table_args__ = (
        Index("attempts_user_started_idx", user_id, started_at.desc()),
        Index("attempts_assessment_status_idx", assessment_id, status),
        Index(
            "attempts_one_active_per_assessment",
            user_id,
            assessment_id,
            unique=True,
            postgresql_where=text("status = 'in_progress'"),
        ),
    )

    user: Mapped["User"] = relationship(back_populates="attempts")
    assessment: Mapped[Assessment] = relationship(back_populates="attempts")
    answers: Mapped[list["AttemptAnswer"]] = relationship(back_populates="attempt")


class AttemptAnswer(UuidPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "attempt_answers"

    attempt_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("attempts.id", ondelete="CASCADE"), nullable=False
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False
    )
    is_correct: Mapped[bool | None]
    points_awarded: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    response_time_ms: Mapped[int | None] = mapped_column(Integer)

    __table_args__ = (
        UniqueConstraint("attempt_id", "question_id"),
        Index("attempt_answers_question_idx", "question_id"),
    )

    attempt: Mapped[Attempt] = relationship(back_populates="answers")
