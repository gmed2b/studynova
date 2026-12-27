"""CRUD des notions. Une notion appartient à l'étudiant propriétaire de sa matière."""

import uuid
from collections.abc import Sequence

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import Select, delete, select
from sqlalchemy.orm import Session

from app.api.deps import CurrentStudent, DbSession
from app.api.persistence import commit_or_conflict
from app.api.routes.subjects import get_own_subject
from app.models import Concept, Subject, User
from app.schemas.common import normalize_name
from app.schemas.concept import ConceptCreate, ConceptRead, ConceptUpdate

router = APIRouter(prefix="/concepts")

UNIQUE_LABEL = "concepts_subject_id_normalized_label_key"
DUPLICATE_MESSAGE = "Cette matière contient déjà une notion avec ce nom."


def _own_concepts(user: User) -> Select[Concept]:
    return (
        select(Concept)
        .join(Subject, Subject.id == Concept.subject_id)
        .where(Subject.user_id == user.id, Subject.deleted_at.is_(None))
    )


def get_own_concept(db: Session, user: User, concept_id: uuid.UUID) -> Concept:
    concept = db.scalar(_own_concepts(user).where(Concept.id == concept_id))
    if concept is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notion introuvable.")
    return concept


@router.post("", status_code=status.HTTP_201_CREATED, summary="Créer une notion")
def create_concept(data: ConceptCreate, db: DbSession, user: CurrentStudent) -> ConceptRead:
    get_own_subject(db, user, data.subject_id)
    concept = Concept(normalized_label=normalize_name(data.label), **data.model_dump())
    db.add(concept)
    commit_or_conflict(db, UNIQUE_LABEL, DUPLICATE_MESSAGE)
    db.refresh(concept)
    return ConceptRead.model_validate(concept)


@router.get("", summary="Lister mes notions", response_model=list[ConceptRead])
def list_concepts(
    db: DbSession, user: CurrentStudent, subject_id: uuid.UUID | None = None
) -> Sequence[Concept]:
    """Par ordre alphabétique, avec un filtre facultatif par matière."""
    query = _own_concepts(user)
    if subject_id is not None:
        query = query.where(Concept.subject_id == subject_id)
    return db.scalars(query.order_by(Concept.normalized_label, Concept.id)).all()


@router.get("/{concept_id}", summary="Consulter une notion")
def get_concept(concept_id: uuid.UUID, db: DbSession, user: CurrentStudent) -> ConceptRead:
    return ConceptRead.model_validate(get_own_concept(db, user, concept_id))


@router.patch("/{concept_id}", summary="Modifier une notion")
def update_concept(
    concept_id: uuid.UUID, data: ConceptUpdate, db: DbSession, user: CurrentStudent
) -> ConceptRead:
    concept = get_own_concept(db, user, concept_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(concept, field, value)
    concept.normalized_label = normalize_name(concept.label)
    commit_or_conflict(db, UNIQUE_LABEL, DUPLICATE_MESSAGE)
    db.refresh(concept)
    return ConceptRead.model_validate(concept)


@router.delete(
    "/{concept_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Supprimer une notion"
)
def delete_concept(concept_id: uuid.UUID, db: DbSession, user: CurrentStudent) -> None:
    """Efface la notion et sa maîtrise. Les questions et séances liées restent, sans notion."""
    concept = get_own_concept(db, user, concept_id)
    db.execute(delete(Concept).where(Concept.id == concept.id))
    db.commit()
