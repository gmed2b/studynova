"""Crée deux étudiants de démonstration : python -m app.seed_dev (développement local)."""

import uuid

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models import User

DEMO_STUDENTS = {
    "lina": uuid.UUID("00000000-0000-4000-8000-000000000001"),
    "yanis": uuid.UUID("00000000-0000-4000-8000-000000000002"),
}


def main() -> None:
    if not get_settings().dev_auth_enabled:
        raise SystemExit("Réservé au développement local : DEV_AUTH_ENABLED doit valoir true.")
    with SessionLocal() as db:
        for name, user_id in DEMO_STUDENTS.items():
            if db.get(User, user_id) is None:
                # « ! » n'est l'empreinte d'aucun mot de passe : connexion impossible.
                db.add(User(id=user_id, email=f"{name}@example.test", password_hash="!"))
            print(f"{name} : X-User-Id = {user_id}")
        db.commit()


if __name__ == "__main__":
    main()
