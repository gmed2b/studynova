"""Dépendances communes aux routes."""

from typing import Annotated

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import APIKeyCookie
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import is_session_current, read_session_token
from app.models import User
from app.models.enums import UserRole

SESSION_COOKIE = "studynova_session"

DbSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]
session_cookie = APIKeyCookie(name=SESSION_COOKIE, auto_error=False)


def get_current_user(
    db: DbSession,
    settings: AppSettings,
    token: Annotated[str | None, Security(session_cookie)],
) -> User:
    """Identifie l'utilisateur par son cookie de session.

    Le compte est relu à chaque requête : une désactivation prend effet immédiatement.
    """
    session = read_session_token(token, settings) if token else None
    if session is not None:
        user_id, fingerprint = session
        user = db.get(User, user_id)
        if (
            user is not None
            and user.is_active
            and user.deleted_at is None
            and is_session_current(user, fingerprint, settings)
        ):
            return user
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Vous devez être connecté.")


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_current_student(user: CurrentUser) -> User:
    if user.role != UserRole.STUDENT:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Action réservée aux étudiants.")
    return user


CurrentStudent = Annotated[User, Depends(get_current_student)]
