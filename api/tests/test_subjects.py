import uuid
from collections.abc import Callable
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.main import app
from app.models import CourseDocument, Subject, User

URL = "/api/v1/subjects"
MakeUser = Callable[..., User]
ClientFor = Callable[[User | None], TestClient]


@pytest.fixture
def lina(make_user: MakeUser) -> User:
    return make_user("lina")


@pytest.fixture
def client(client_for: ClientFor, lina: User) -> TestClient:
    return client_for(lina)


def test_full_crud(client: TestClient) -> None:
    created = client.post(URL, json={"name": "  Bases  de données ", "color": "#2563EB"})
    assert created.status_code == 201
    subject = created.json()
    assert subject["name"] == "Bases de données"
    assert "user_id" not in subject

    url = f"{URL}/{subject['id']}"
    assert client.get(url).json() == subject
    assert client.get(URL).json() == [subject]

    updated = client.patch(url, json={"name": "SQL"})
    assert updated.status_code == 200
    assert (updated.json()["name"], updated.json()["color"]) == ("SQL", "#2563EB")

    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    assert client.get(URL).json() == []


def test_student_cannot_touch_subjects_of_another(
    client: TestClient, client_for: ClientFor, make_user: MakeUser
) -> None:
    subject = client.post(URL, json={"name": "Réseaux"}).json()
    url = f"{URL}/{subject['id']}"
    other = client_for(make_user("yanis"))

    assert other.get(URL).json() == []
    assert other.get(url).status_code == 404
    assert other.patch(url, json={"name": "Piraté"}).status_code == 404
    assert other.delete(url).status_code == 404
    assert client.get(url).json() == subject


def test_duplicate_name_is_refused_per_student(
    client: TestClient, client_for: ClientFor, make_user: MakeUser
) -> None:
    assert client.post(URL, json={"name": "Bases de données"}).status_code == 201
    assert client.post(URL, json={"name": " BASES  de Données"}).status_code == 409

    second = client.post(URL, json={"name": "Réseaux"}).json()
    conflict = client.patch(f"{URL}/{second['id']}", json={"name": "bases de données"})
    assert conflict.status_code == 409
    assert client.get(f"{URL}/{second['id']}").json()["name"] == "Réseaux"

    # Un autre étudiant peut utiliser le même nom.
    other = client_for(make_user("yanis"))
    assert other.post(URL, json={"name": "Bases de données"}).status_code == 201


def test_update_only_changes_sent_fields(client: TestClient) -> None:
    body = {"name": "SQL", "description": "Semestre 1", "color": "#2563EB"}
    url = f"{URL}/{client.post(URL, json=body).json()['id']}"

    result = client.patch(url, json={"description": None}).json()
    assert (result["name"], result["description"], result["color"]) == ("SQL", None, "#2563EB")
    # Changer seulement la casse de sa propre matière n'est pas un doublon.
    assert client.patch(url, json={"name": "sql"}).status_code == 200


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"name": None},
        {"name": "   "},
        {"name": "a" * 151},
        {"name": "ß" * 100},
        {"name": "a\x00b"},
        {"name": "SQL", "color": "bleu"},
        {"name": "SQL", "description": "a\x00b"},
        {"name": "SQL", "user_id": str(uuid.uuid4())},
    ],
)
def test_invalid_creation_is_refused(client: TestClient, body: dict[str, object]) -> None:
    assert client.post(URL, json=body).status_code == 422


def test_name_cannot_be_set_to_null(client: TestClient) -> None:
    url = f"{URL}/{client.post(URL, json={'name': 'SQL'}).json()['id']}"
    assert client.patch(url, json={"name": None}).status_code == 422


def test_delete_also_removes_documents(client: TestClient, db: Session, lina: User) -> None:
    subject_id = uuid.UUID(client.post(URL, json={"name": "SQL"}).json()["id"])
    db.add(
        CourseDocument(
            subject_id=subject_id,
            uploaded_by=lina.id,
            title="Cours",
            original_filename="cours.pdf",
            storage_key=str(uuid.uuid4()),
            mime_type="application/pdf",
            size_bytes=10,
            sha256="0" * 64,
        )
    )
    db.commit()

    assert client.delete(f"{URL}/{subject_id}").status_code == 204
    count = select(func.count()).select_from(CourseDocument)
    assert db.scalar(count.where(CourseDocument.subject_id == subject_id)) == 0


def test_soft_deleted_subject_is_hidden(client: TestClient, db: Session, lina: User) -> None:
    subject = Subject(
        user_id=lina.id, name="SQL", normalized_name="sql", deleted_at=datetime.now(UTC)
    )
    db.add(subject)
    db.commit()

    assert client.get(URL).json() == []
    assert client.get(f"{URL}/{subject.id}").status_code == 404


def test_login_is_required(client_for: ClientFor, make_user: MakeUser) -> None:
    assert client_for(None).get(URL).status_code == 401
    assert client_for(make_user("inactif", is_active=False)).get(URL).status_code == 401
    assert client_for(make_user("admin", role="admin")).get(URL).status_code == 403


def test_provisional_login_is_off_by_default(client: TestClient) -> None:
    assert Settings.model_fields["dev_auth_enabled"].default is False
    app.dependency_overrides[get_settings] = lambda: Settings(dev_auth_enabled=False)
    assert client.get(URL).status_code == 401
