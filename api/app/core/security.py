"""Mots de passe, jetons de session et limitation des essais de connexion."""

import hashlib
import hmac
import time
import uuid
from collections import deque
from datetime import UTC, datetime, timedelta
from threading import Lock

import jwt
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError

from app.core.config import Settings
from app.models import User

ALGORITHM = "HS256"
_password_hash = PasswordHash.recommended()  # Argon2id
# Vérifiée quand le compte n'existe pas : la réponse prend alors le même temps, et la
# durée ne révèle pas quelles adresses sont inscrites.
_DUMMY_HASH = _password_hash.hash("aucun compte")


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, user: User | None) -> bool:
    try:
        valid = _password_hash.verify(password, user.password_hash if user else _DUMMY_HASH)
    except UnknownHashError:
        return False
    return valid and user is not None


def _password_fingerprint(user: User, settings: Settings) -> str:
    """Change avec le mot de passe : les anciennes sessions deviennent alors invalides."""
    key = settings.secret_key.get_secret_value().encode()
    return hmac.new(key, user.password_hash.encode(), hashlib.sha256).hexdigest()


def create_session_token(user: User, settings: Settings) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user.id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.session_minutes),
        "pwd": _password_fingerprint(user, settings),
    }
    return jwt.encode(payload, settings.secret_key.get_secret_value(), algorithm=ALGORITHM)


def read_session_token(token: str, settings: Settings) -> tuple[uuid.UUID, str] | None:
    """Renvoie l'utilisateur et l'empreinte du jeton, ou None s'il est faux ou expiré."""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key.get_secret_value(),
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp", "pwd"]},
        )
        return uuid.UUID(payload["sub"]), str(payload["pwd"])
    except (jwt.InvalidTokenError, ValueError):
        return None


def is_session_current(user: User, fingerprint: str, settings: Settings) -> bool:
    return hmac.compare_digest(fingerprint.encode(), _password_fingerprint(user, settings).encode())


class AttemptLimiter:
    """Compte les essais récents par clé, en mémoire.

    Le compteur est propre à chaque processus et repart de zéro au redémarrage. Avec
    plusieurs instances de l'API, il faudra un compteur partagé.
    """

    def __init__(self, max_attempts: int, window_seconds: int) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = {}
        self._lock = Lock()

    def try_acquire(self, key: str) -> bool:
        """Réserve un essai avant la vérification : des requêtes simultanées comptent aussi."""
        now = time.monotonic()
        with self._lock:
            self._forget_old(now)
            attempts = self._attempts.setdefault(key, deque())
            if len(attempts) >= self.max_attempts:
                return False
            attempts.append(now)
            return True

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._attempts.clear()

    def _forget_old(self, now: float) -> None:
        limit = now - self.window_seconds
        for key in list(self._attempts):
            attempts = self._attempts[key]
            while attempts and attempts[0] <= limit:
                attempts.popleft()
            if not attempts:
                del self._attempts[key]
