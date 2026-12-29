"""Les tests des routes utilisent une vraie base PostgreSQL, indiquée par TEST_DATABASE_URL.

Chaque test s'exécute dans une transaction annulée à la fin : rien n'y reste.
"""

import os
from collections.abc import Callable, Generator
from pathlib import Path

import pytest

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
if TEST_DATABASE_URL:
    # À faire avant d'importer l'application, qui lit sa configuration à l'import.
    os.environ["DATABASE_URL"] = TEST_DATABASE_URL

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.config import Settings, get_settings  # noqa: E402
from app.core.database import engine, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402

API_DIRECTORY = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def migrated_database() -> None:
    if not TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL n'est pas défini")
    config = Config(str(API_DIRECTORY / "alembic.ini"))
    config.set_main_option("script_location", str(API_DIRECTORY / "migrations"))
    command.upgrade(config, "head")


@pytest.fixture
def db(migrated_database: None) -> Generator[Session, None, None]:
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(
            connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
        ) as session:
            yield session
        transaction.rollback()


@pytest.fixture
def make_user(db: Session) -> Callable[..., User]:
    def _make(name: str, **fields: object) -> User:
        user = User(email=f"{name}@example.test", password_hash="!", **fields)
        db.add(user)
        db.commit()
        return user

    return _make


@pytest.fixture
def client_for(db: Session) -> Generator[Callable[[User | None], TestClient], None, None]:
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_settings] = lambda: Settings(dev_auth_enabled=True)

    def _client(user: User | None) -> TestClient:
        return TestClient(app, headers={"X-User-Id": str(user.id)} if user else {})

    yield _client
    app.dependency_overrides.clear()
