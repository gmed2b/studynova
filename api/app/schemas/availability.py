"""Schémas des disponibilités : un créneau ponctuel, ou un créneau répété chaque semaine."""

import uuid
from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated, Literal, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from app.schemas.common import MAX_ADVANCE

# Une séance de révision dure 30 ou 60 minutes : un créneau plus court serait inutilisable.
MIN_DURATION = timedelta(minutes=30)


class OneTimeAvailability(BaseModel):
    """Exemple : le 5 janvier de 18 h à 20 h."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["one_time"]
    starts_at: AwareDatetime
    ends_at: AwareDatetime

    @model_validator(mode="after")
    def check_period(self) -> Self:
        now = datetime.now(UTC)
        if not (now - MAX_ADVANCE < self.starts_at and now < self.ends_at < now + MAX_ADVANCE):
            raise ValueError("Le créneau doit se terminer dans le futur, dans moins de 5 ans.")
        if self.ends_at - self.starts_at < MIN_DURATION:
            raise ValueError("Le créneau doit durer au moins 30 minutes.")
        return self


class WeeklyAvailability(BaseModel):
    """Exemple : tous les lundis de 18 h à 20 h, à l'heure locale de l'étudiant."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["weekly"]
    day_of_week: Annotated[int, Field(ge=1, le=7, description="1 = lundi, 7 = dimanche")]
    local_start_time: time
    local_end_time: time
    valid_from: date | None = None
    valid_until: date | None = None

    @model_validator(mode="after")
    def check_period(self) -> Self:
        start, end = self.local_start_time, self.local_end_time
        if start.tzinfo is not None or end.tzinfo is not None:
            raise ValueError("Les heures s'écrivent sans fuseau horaire, par exemple 18:00.")
        if datetime.combine(date.min, end) - datetime.combine(date.min, start) < MIN_DURATION:
            raise ValueError("Le créneau doit durer au moins 30 minutes, le même jour.")
        if self.valid_from and self.valid_until and self.valid_until < self.valid_from:
            raise ValueError("La fin de validité doit suivre le début.")
        return self


AvailabilityCreate = Annotated[
    OneTimeAvailability | WeeklyAvailability, Field(discriminator="type")
]


class AvailabilityUpdate(BaseModel):
    """Seuls les champs envoyés sont modifiés. Le type ne change pas.

    Le créneau complet est revérifié ensuite, avec les règles de la création.
    """

    model_config = ConfigDict(extra="forbid")

    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    day_of_week: int | None = None
    local_start_time: time | None = None
    local_end_time: time | None = None
    valid_from: date | None = None
    valid_until: date | None = None


class AvailabilityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    type: Literal["one_time", "weekly"]
    starts_at: datetime | None
    ends_at: datetime | None
    day_of_week: int | None
    local_start_time: time | None
    local_end_time: time | None
    valid_from: date | None
    valid_until: date | None
    created_at: datetime
    updated_at: datetime
