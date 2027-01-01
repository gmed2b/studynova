import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import SESSION_COOKIE
from app.core.config import Settings
from app.core.security import AttemptLimiter
from app.models import User

URL = "/api/v1/auth"
EMAIL = "lina@example.com"
PASSWORD = "un mot de passe de test"
ACCOUNT = {"email": EMAIL, "password": PASSWORD}
MakeUser = Callable[..., User]
ClientFor = Callable[[User | None], TestClient]


@pytest.fixture
def client(client_for: ClientFor) -> TestClient:
    return client_for(None)


@pytest.fixture
def lina(client: TestClient, db: Session) -> User:
    """Inscrit Lina : « client » est ensuite connecté avec son compte."""
    assert client.post(f"{URL}/register", json=ACCOUNT).status_code == 201
    return db.scalars(select(User).where(User.email == EMAIL)).one()


def login(client: TestClient, password: str = PASSWORD, email: str = EMAIL) -> int:
    response = client.post(f"{URL}/login", json={"email": email, "password": password})
    return response.status_code


def test_register_login_logout(client: TestClient, db: Session) -> None:
    body = ACCOUNT | {"email": "Lina@Example.com", "first_name": " Lina "}
    created = client.post(f"{URL}/register", json=body)
    assert created.status_code == 201
    assert (created.json()["email"], created.json()["role"]) == (EMAIL, "student")
    assert created.json()["first_name"] == "Lina"
    assert "password" not in created.text

    user = db.scalars(select(User).where(User.email == EMAIL)).one()
    assert user.password_hash.startswith("$argon2id$")

    assert client.get("/api/v1/subjects").status_code == 200
    assert client.post(f"{URL}/logout").status_code == 204
    assert client.get("/api/v1/subjects").status_code == 401

    assert login(client, email="LINA@example.com") == 200
    assert client.get(f"{URL}/me").json() == created.json()
    db.refresh(user)
    assert user.last_login_at is not None


def test_session_cookie_is_protected(client: TestClient) -> None:
    cookie = client.post(f"{URL}/register", json=ACCOUNT).headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert Settings.model_fields["cookie_secure"].default is True


def test_email_can_only_be_used_once(client: TestClient, lina: User) -> None:
    body = ACCOUNT | {"email": "LINA@example.com"}
    assert client.post(f"{URL}/register", json=body).status_code == 409


@pytest.mark.parametrize(
    "change",
    [
        {"email": "pas-une-adresse"},
        {"email": "a\x00b@example.com"},
        {"password": "court"},
        {"password": "a" * 129},
        {"first_name": "a\x00b"},
        {"role": "admin"},
        {"is_active": True},
    ],
)
def test_invalid_registration_is_refused(client: TestClient, change: dict[str, object]) -> None:
    assert client.post(f"{URL}/register", json=ACCOUNT | change).status_code == 422


def test_wrong_password_and_unknown_email_look_the_same(client: TestClient, lina: User) -> None:
    wrong = client.post(f"{URL}/login", json={"email": EMAIL, "password": "faux"})
    unknown = client.post(f"{URL}/login", json={"email": "x@example.com", "password": "faux"})
    assert (wrong.status_code, unknown.status_code) == (401, 401)
    assert wrong.json() == unknown.json()


def test_login_is_blocked_after_five_failures(client: TestClient, lina: User) -> None:
    assert [login(client, "faux") for _ in range(5)] == [401] * 5
    # Même le bon mot de passe est refusé, sinon le blocage ne servirait à rien.
    assert login(client) == 429


def test_successful_login_resets_the_counter(client: TestClient, lina: User) -> None:
    for _ in range(2):
        assert [login(client, "faux") for _ in range(4)] == [401] * 4
        assert login(client) == 200


def test_limiter_counts_simultaneous_attempts() -> None:
    limiter = AttemptLimiter(max_attempts=5, window_seconds=60)
    with ThreadPoolExecutor(20) as pool:
        results = list(pool.map(lambda _: limiter.try_acquire("lina"), range(100)))
    assert sum(results) == 5
    assert limiter.try_acquire("yanis")


def test_limiter_forgets_old_attempts() -> None:
    limiter = AttemptLimiter(max_attempts=1, window_seconds=0)
    assert limiter.try_acquire("lina")
    assert limiter.try_acquire("lina")


def test_disabled_account_is_disconnected(client: TestClient, db: Session, lina: User) -> None:
    lina.is_active = False
    db.commit()
    assert client.get(f"{URL}/me").status_code == 401
    assert login(client) == 403
    assert login(client, "faux") == 401


def test_changing_password_disconnects_other_devices(
    client: TestClient, client_for: ClientFor, lina: User
) -> None:
    other_device = client_for(lina)
    body = {"current_password": PASSWORD, "new_password": "nouveau mot de passe"}
    wrong = body | {"current_password": "faux"}
    assert client.post(f"{URL}/password", json=wrong).status_code == 400
    assert other_device.get(f"{URL}/me").status_code == 200

    assert client.post(f"{URL}/password", json=body).status_code == 204
    assert client.get(f"{URL}/me").status_code == 200
    assert other_device.get(f"{URL}/me").status_code == 401
    assert login(client) == 401
    assert login(client, "nouveau mot de passe") == 200


def test_update_profile(client: TestClient, lina: User) -> None:
    client.patch(f"{URL}/me", json={"first_name": "Lina", "study_level": "L3"})
    updated = client.patch(f"{URL}/me", json={"study_level": None}).json()
    assert (updated["first_name"], updated["study_level"]) == ("Lina", None)
    for forbidden in ({"role": "admin"}, {"email": "x@example.com"}, {"id": str(uuid.uuid4())}):
        assert client.patch(f"{URL}/me", json=forbidden).status_code == 422


def forge(user: User, token: str, key: str, algorithm: str = "HS256", **changes: object) -> str:
    payload = jwt.decode(token, options={"verify_signature": False})
    return jwt.encode(payload | changes, key, algorithm=algorithm)


def test_forged_sessions_are_refused(
    client: TestClient, client_for: ClientFor, lina: User, make_user: MakeUser
) -> None:
    token = client.cookies[SESSION_COOKIE]
    good_key = "t" * 32
    past = datetime.now(UTC) - timedelta(minutes=1)
    forged = {
        "n'importe quoi": "abc",
        "mauvaise clé": forge(lina, token, "x" * 32),
        "sans signature": forge(lina, token, "", "none"),
        "expirée": forge(lina, token, good_key, exp=past),
        "autre utilisateur": forge(lina, token, good_key, sub=str(make_user("yanis").id)),
        "utilisateur inconnu": forge(lina, token, good_key, sub=str(uuid.uuid4())),
        "identifiant invalide": forge(lina, token, good_key, sub="1"),
    }
    for name, value in forged.items():
        browser = client_for(None)
        browser.cookies.set(SESSION_COOKIE, value)
        assert browser.get(f"{URL}/me").status_code == 401, name


def test_old_provisional_header_no_longer_works(client_for: ClientFor, lina: User) -> None:
    browser = client_for(None)
    headers = {"X-User-Id": str(lina.id)}
    assert browser.get("/api/v1/subjects", headers=headers).status_code == 401


def test_account_without_usable_password_cannot_log_in(client: TestClient, db: Session) -> None:
    db.add(User(email="ancien@example.com", password_hash="!"))
    db.commit()
    assert login(client, "!", "ancien@example.com") == 401


def test_secret_key_is_random_by_default_and_never_short() -> None:
    assert Settings().secret_key != Settings().secret_key
    with pytest.raises(ValidationError):
        Settings(secret_key="court")
