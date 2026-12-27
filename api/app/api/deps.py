"""Dépendances communes aux routes."""

import uuid
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.models import User
from app.models.enums import UserRole

DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    db: DbSession,
    settings: Annotated[Settings, Depends(get_settings)],
    x_user_id: Annotated[uuid.UUID | None, Header()] = None,
) -> User:
    """PROVISOIRE : identifie l'utilisateur par l'en-tête X-User-Id, sans mot de passe.

    N'importe qui peut se faire passer pour un autre : ce mode est donc désactivé par
    défaut et réservé au développement local (DEV_AUTH_ENABLED=true). Quand la vraie
    connexion existera, seule cette fonction sera à remplacer, pas les routes.
    """
    user = None
    if settings.dev_auth_enabled and x_user_id is not None:
        user = db.scalar(
            select(User).where(
                User.id == x_user_id, User.is_active.is_(True), User.deleted_at.is_(None)
            )
        )
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Vous devez être connecté.")
    return user


def get_current_student(user: Annotated[User, Depends(get_current_user)]) -> User:
    if user.role != UserRole.STUDENT:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Action réservée aux étudiants.")
    return user


CurrentStudent = Annotated[User, Depends(get_current_student)]
