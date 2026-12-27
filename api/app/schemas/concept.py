"""Schémas des notions."""

import uuid
from datetime import datetime
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    model_validator,
)

from app.schemas.common import collapse_spaces, normalized_length, reject_nul

LABEL_MAX_LENGTH = 180

ConceptLabel = Annotated[
    str,
    BeforeValidator(collapse_spaces),
    Field(min_length=1, max_length=LABEL_MAX_LENGTH, examples=["Jointures"]),
    AfterValidator(reject_nul),
    AfterValidator(normalized_length(LABEL_MAX_LENGTH)),
]
Description = Annotated[str, Field(max_length=2000), AfterValidator(reject_nul)]


class ConceptCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject_id: uuid.UUID
    label: ConceptLabel
    description: Description | None = None


class ConceptUpdate(BaseModel):
    """Seuls les champs envoyés sont modifiés. Une notion ne change pas de matière."""

    model_config = ConfigDict(extra="forbid")

    label: ConceptLabel | None = None
    description: Description | None = None

    @model_validator(mode="after")
    def label_cannot_be_null(self) -> Self:
        if "label" in self.model_fields_set and self.label is None:
            raise ValueError("Le nom de la notion ne peut pas être vide.")
        return self


class ConceptRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    subject_id: uuid.UUID
    label: str
    description: str | None
    created_by_ai: bool
    created_at: datetime
    updated_at: datetime
