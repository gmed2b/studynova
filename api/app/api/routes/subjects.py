"""CRUD des matières. Un étudiant n'accède jamais qu'à ses propres matières."""

import uuid
from collections.abc import Sequence

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.deps import CurrentStudent, DbSession
from app.api.persistence import commit_or_conflict
from app.models import Subject, User
from app.schemas.common import normalize_name
from app.schemas.subject import SubjectCreate, SubjectRead, SubjectUpdate

router = APIRouter(prefix="/subjects")

UNIQUE_NAME_INDEX = "subjects_user_name_unique_active"
DUPLICATE_MESSAGE = "Vous avez déjà une matière avec ce nom."


def get_own_subject(db: Session, user: User, subject_id: uuid.UUID) -> Subject:
    subject = db.scalar(
        select(Subject).where(
            Subject.id == subject_id,
            Subject.user_id == user.id,
            Subject.deleted_at.is_(None),
        )
    )
    if subject is None:
        # Même réponse si la matière appartient à un autre : on ne révèle pas son existence.
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Matière introuvable.")
    return subject


@router.post("", status_code=status.HTTP_201_CREATED, summary="Créer une matière")
def create_subject(data: SubjectCreate, db: DbSession, user: CurrentStudent) -> SubjectRead:
    subject = Subject(
        user_id=user.id,
        normalized_name=normalize_name(data.name),
        **data.model_dump(),
    )
    db.add(subject)
    commit_or_conflict(db, UNIQUE_NAME_INDEX, DUPLICATE_MESSAGE)
    db.refresh(subject)
    return SubjectRead.model_validate(subject)


@router.get("", summary="Lister mes matières", response_model=list[SubjectRead])
def list_subjects(db: DbSession, user: CurrentStudent) -> Sequence[Subject]:
    return db.scalars(
        select(Subject)
        .where(Subject.user_id == user.id, Subject.deleted_at.is_(None))
        .order_by(Subject.normalized_name)
    ).all()


@router.get("/{subject_id}", summary="Consulter une matière")
def get_subject(subject_id: uuid.UUID, db: DbSession, user: CurrentStudent) -> SubjectRead:
    return SubjectRead.model_validate(get_own_subject(db, user, subject_id))


@router.patch("/{subject_id}", summary="Modifier une matière")
def update_subject(
    subject_id: uuid.UUID, data: SubjectUpdate, db: DbSession, user: CurrentStudent
) -> SubjectRead:
    subject = get_own_subject(db, user, subject_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(subject, field, value)
    subject.normalized_name = normalize_name(subject.name)
    commit_or_conflict(db, UNIQUE_NAME_INDEX, DUPLICATE_MESSAGE)
    db.refresh(subject)
    return SubjectRead.model_validate(subject)


@router.delete(
    "/{subject_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Supprimer une matière"
)
def delete_subject(subject_id: uuid.UUID, db: DbSession, user: CurrentStudent) -> None:
    """Suppression définitive : la base efface aussi les documents, quiz et résultats liés."""
    subject = get_own_subject(db, user, subject_id)
    # Requête directe : db.delete() tenterait d'abord de détacher les documents liés.
    db.execute(delete(Subject).where(Subject.id == subject.id))
    db.commit()
