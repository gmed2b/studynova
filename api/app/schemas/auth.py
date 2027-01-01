"""Schémas de l'inscription, de la connexion et du profil."""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
)

from app.schemas.common import collapse_spaces, reject_nul

Email = Annotated[EmailStr, AfterValidator(str.lower), Field(max_length=320)]
# Le maximum évite de faire hacher des textes énormes.
NewPassword = Annotated[str, Field(min_length=8, max_length=128)]
AnyPassword = Annotated[str, Field(min_length=1, max_length=128)]
ProfileText = Annotated[
    str,
    BeforeValidator(collapse_spaces),
    Field(min_length=1, max_length=100),
    AfterValidator(reject_nul),
]


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Email
    password: NewPassword
    first_name: ProfileText | None = None
    last_name: ProfileText | None = None
    study_level: ProfileText | None = None


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Email
    password: AnyPassword


class PasswordChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: AnyPassword
    new_password: NewPassword


class ProfileUpdate(BaseModel):
    """Seuls les champs envoyés sont modifiés."""

    model_config = ConfigDict(extra="forbid")

    first_name: ProfileText | None = None
    last_name: ProfileText | None = None
    study_level: ProfileText | None = None


class UserRead(BaseModel):
    """Jamais de mot de passe ici, même haché."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    role: Literal["student", "admin"]
    first_name: str | None
    last_name: str | None
    study_level: str | None
    created_at: datetime
