"""Enregistrement en base."""

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def commit_or_conflict(db: Session, constraint: str, message: str) -> None:
    """Enregistre, ou répond 409 si la contrainte d'unicité indiquée est violée.

    C'est la base qui garantit l'unicité, même si deux requêtes arrivent en même temps.
    """
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if constraint in str(error.orig):
            raise HTTPException(status.HTTP_409_CONFLICT, message) from error
        raise
