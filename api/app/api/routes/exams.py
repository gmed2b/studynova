"""CRUD des examens. Un étudiant n'accède jamais qu'à ses propres examens."""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import ColumnElement, select, update
from sqlalchemy.orm import Session

from app.api.deps import CurrentStudent, DbSession
from app.api.routes.subjects import get_own_subject
from app.models import Exam, RevisionSession, User
from app.models.enums import RevisionSessionStatus
from app.schemas.exam import ExamCreate, ExamRead, ExamUpdate

router = APIRouter(prefix="/exams")


def get_own_exam(db: Session, user: User, exam_id: uuid.UUID) -> Exam:
    exam = db.scalar(
        select(Exam).where(Exam.id == exam_id, Exam.user_id == user.id, Exam.deleted_at.is_(None))
    )
    if exam is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Examen introuvable.")
    return exam


def _cancel_planned_sessions(db: Session, exam: Exam, condition: ColumnElement[bool]) -> None:
    """Annule des séances prévues. Les séances terminées restent dans l'historique."""
    db.execute(
        update(RevisionSession)
        .where(
            RevisionSession.exam_id == exam.id,
            RevisionSession.status == RevisionSessionStatus.PLANNED,
            condition,
        )
        .values(status=RevisionSessionStatus.CANCELLED)
    )


@router.post("", status_code=status.HTTP_201_CREATED, summary="Créer un examen")
def create_exam(data: ExamCreate, db: DbSession, user: CurrentStudent) -> ExamRead:
    get_own_subject(db, user, data.subject_id)
    exam = Exam(user_id=user.id, **data.model_dump())
    db.add(exam)
    db.commit()
    db.refresh(exam)
    return ExamRead.model_validate(exam)


@router.get("", summary="Lister mes examens", response_model=list[ExamRead])
def list_exams(
    db: DbSession, user: CurrentStudent, subject_id: uuid.UUID | None = None
) -> Sequence[Exam]:
    """Du plus proche au plus lointain, avec un filtre facultatif par matière."""
    query = select(Exam).where(Exam.user_id == user.id, Exam.deleted_at.is_(None))
    if subject_id is not None:
        query = query.where(Exam.subject_id == subject_id)
    return db.scalars(query.order_by(Exam.exam_at, Exam.id)).all()


@router.get("/{exam_id}", summary="Consulter un examen")
def get_exam(exam_id: uuid.UUID, db: DbSession, user: CurrentStudent) -> ExamRead:
    return ExamRead.model_validate(get_own_exam(db, user, exam_id))


@router.patch("/{exam_id}", summary="Modifier un examen")
def update_exam(
    exam_id: uuid.UUID, data: ExamUpdate, db: DbSession, user: CurrentStudent
) -> ExamRead:
    """Si l'examen est avancé, les séances prévues après la nouvelle date sont annulées."""
    exam = get_own_exam(db, user, exam_id)
    if data.exam_at is not None:
        # À faire avant de changer la date : la base refuse une séance placée après l'examen.
        _cancel_planned_sessions(db, exam, RevisionSession.ends_at > data.exam_at)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(exam, field, value)
    db.commit()
    db.refresh(exam)
    return ExamRead.model_validate(exam)


@router.delete("/{exam_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Supprimer un examen")
def delete_exam(exam_id: uuid.UUID, db: DbSession, user: CurrentStudent) -> None:
    """L'examen est masqué, pas effacé : l'historique des séances effectuées est conservé."""
    exam = get_own_exam(db, user, exam_id)
    now = datetime.now(UTC)
    _cancel_planned_sessions(db, exam, RevisionSession.starts_at > now)
    exam.deleted_at = now
    db.commit()
