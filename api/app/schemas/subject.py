"""Schémas des matières."""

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

NAME_MAX_LENGTH = 150


SubjectName = Annotated[
    str,
    BeforeValidator(collapse_spaces),
    Field(min_length=1, max_length=NAME_MAX_LENGTH, examples=["Bases de données"]),
    AfterValidator(reject_nul),
    AfterValidator(normalized_length(NAME_MAX_LENGTH)),
]
Description = Annotated[str, Field(max_length=2000), AfterValidator(reject_nul)]
Color = Annotated[str, Field(pattern=r"^#[0-9A-Fa-f]{6}$", examples=["#2563EB"])]


class SubjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: SubjectName
    description: Description | None = None
    color: Color | None = None


class SubjectUpdate(BaseModel):
    """Seuls les champs envoyés sont modifiés."""

    model_config = ConfigDict(extra="forbid")

    name: SubjectName | None = None
    description: Description | None = None
    color: Color | None = None

    @model_validator(mode="after")
    def name_cannot_be_null(self) -> Self:
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Le nom ne peut pas être vide.")
        return self


class SubjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    color: str | None
    created_at: datetime
    updated_at: datetime
