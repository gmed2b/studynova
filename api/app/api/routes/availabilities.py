"""CRUD des disponibilités. Un étudiant n'accède jamais qu'à ses propres créneaux."""

import uuid
from collections.abc import Sequence

from fastapi import APIRouter, HTTPException, status
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy import Date, Time, and_, case, cast, delete, exists, func, or_, select, update
from sqlalchemy.orm import Session

from app.api.deps import CurrentStudent, DbSession
from app.models import Availability, RevisionSession, User
from app.models.enums import AvailabilityType, RevisionSessionStatus
from app.schemas.availability import (
    AvailabilityCreate,
    AvailabilityRead,
    AvailabilityUpdate,
    OneTimeAvailability,
    WeeklyAvailability,
)

router = APIRouter(prefix="/availabilities")


def get_own_availability(db: Session, user: User, availability_id: uuid.UUID) -> Availability:
    availability = db.scalar(
        select(Availability).where(
            Availability.id == availability_id, Availability.user_id == user.id
        )
    )
    if availability is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Disponibilité introuvable.")
    return availability


def _release_uncovered_sessions(db: Session, user: User) -> None:
    """Retire du planning les séances prévues qui ne sont plus dans aucun créneau.

    À venir : annulées. Déjà passées sans avoir été faites : manquées. Les règles sont
    celles du trigger enforce_revision_session_rules de la base.
    """
    local_start = func.timezone(user.timezone, RevisionSession.starts_at)
    local_end = func.timezone(user.timezone, RevisionSession.ends_at)
    covered = exists().where(
        Availability.user_id == user.id,
        or_(
            and_(
                Availability.type == AvailabilityType.ONE_TIME,
                Availability.starts_at <= RevisionSession.starts_at,
                Availability.ends_at >= RevisionSession.ends_at,
            ),
            and_(
                Availability.type == AvailabilityType.WEEKLY,
                Availability.day_of_week == func.extract("isodow", local_start),
                Availability.local_start_time <= cast(local_start, Time),
                Availability.local_end_time >= cast(local_end, Time),
                func.coalesce(Availability.valid_from <= cast(local_start, Date), True),
                func.coalesce(Availability.valid_until >= cast(local_end, Date), True),
            ),
        ),
    )
    db.execute(
        update(RevisionSession)
        .where(
            RevisionSession.user_id == user.id,
            RevisionSession.status == RevisionSessionStatus.PLANNED,
            ~covered,
        )
        .values(
            status=case(
                (RevisionSession.ends_at > func.now(), RevisionSessionStatus.CANCELLED),
                else_=RevisionSessionStatus.MISSED,
            )
        )
        .execution_options(synchronize_session=False)
    )


@router.post("", status_code=status.HTTP_201_CREATED, summary="Ajouter une disponibilité")
def create_availability(
    data: AvailabilityCreate, db: DbSession, user: CurrentStudent
) -> AvailabilityRead:
    availability = Availability(user_id=user.id, **data.model_dump())
    db.add(availability)
    db.commit()
    db.refresh(availability)
    return AvailabilityRead.model_validate(availability)


@router.get("", summary="Lister mes disponibilités", response_model=list[AvailabilityRead])
def list_availabilities(db: DbSession, user: CurrentStudent) -> Sequence[Availability]:
    """Les créneaux ponctuels par date, puis les créneaux de la semaine par jour et heure."""
    return db.scalars(
        select(Availability)
        .where(Availability.user_id == user.id)
        .order_by(
            Availability.type,
            Availability.starts_at,
            Availability.day_of_week,
            Availability.local_start_time,
            Availability.id,
        )
    ).all()


@router.get("/{availability_id}", summary="Consulter une disponibilité")
def get_availability(
    availability_id: uuid.UUID, db: DbSession, user: CurrentStudent
) -> AvailabilityRead:
    return AvailabilityRead.model_validate(get_own_availability(db, user, availability_id))


@router.patch("/{availability_id}", summary="Modifier une disponibilité")
def update_availability(
    availability_id: uuid.UUID, data: AvailabilityUpdate, db: DbSession, user: CurrentStudent
) -> AvailabilityRead:
    """Les séances prévues qui ne tiennent plus dans aucun créneau sont annulées."""
    availability = get_own_availability(db, user, availability_id)
    is_weekly = availability.type == AvailabilityType.WEEKLY
    schema = WeeklyAvailability if is_weekly else OneTimeAvailability
    current = {field: getattr(availability, field) for field in schema.model_fields}
    try:
        merged = schema.model_validate(current | data.model_dump(exclude_unset=True))
    except ValidationError as error:
        raise RequestValidationError(error.errors()) from error

    for field, value in merged.model_dump().items():
        setattr(availability, field, value)
    db.flush()
    _release_uncovered_sessions(db, user)
    db.commit()
    db.refresh(availability)
    return AvailabilityRead.model_validate(availability)


@router.delete(
    "/{availability_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Supprimer une disponibilité",
)
def delete_availability(availability_id: uuid.UUID, db: DbSession, user: CurrentStudent) -> None:
    """Les séances prévues qui ne tiennent plus dans aucun créneau sont annulées."""
    availability = get_own_availability(db, user, availability_id)
    db.execute(delete(Availability).where(Availability.id == availability.id))
    _release_uncovered_sessions(db, user)
    db.commit()
