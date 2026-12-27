"""Schémas des examens."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    model_validator,
)

from app.schemas.common import MAX_ADVANCE, collapse_spaces, reject_nul


def _check_exam_date(value: datetime) -> datetime:
    now = datetime.now(UTC)
    if not now < value < now + MAX_ADVANCE:
        raise ValueError("La date de l'examen doit être dans le futur, et dans moins de 5 ans.")
    return value


ExamTitle = Annotated[
    str,
    BeforeValidator(collapse_spaces),
    Field(min_length=1, max_length=255, examples=["Partiel de SQL"]),
    AfterValidator(reject_nul),
]
# Le fuseau horaire est obligatoire, sinon l'heure de l'examen serait ambiguë.
ExamDate = Annotated[
    AwareDatetime,
    AfterValidator(_check_exam_date),
    Field(examples=["2027-01-20T09:00:00+01:00"]),
]
Coefficient = Annotated[Decimal, Field(gt=0, le=100, decimal_places=2, examples=[2])]
StudyMinutes = Annotated[int, Field(gt=0, le=60_000, examples=[600])]


class ExamCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject_id: uuid.UUID
    title: ExamTitle
    exam_at: ExamDate
    coefficient: Coefficient = Decimal(1)
    estimated_study_minutes: StudyMinutes | None = None


class ExamUpdate(BaseModel):
    """Seuls les champs envoyés sont modifiés. La matière d'un examen ne change pas."""

    model_config = ConfigDict(extra="forbid")

    title: ExamTitle | None = None
    exam_at: ExamDate | None = None
    coefficient: Coefficient | None = None
    estimated_study_minutes: StudyMinutes | None = None

    @model_validator(mode="after")
    def required_fields_cannot_be_null(self) -> Self:
        for field in ("title", "exam_at", "coefficient"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Le champ {field} ne peut pas être vide.")
        return self


class ExamRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    subject_id: uuid.UUID
    title: str
    exam_at: datetime
    coefficient: float
    estimated_study_minutes: int | None
    created_at: datetime
    updated_at: datetime
