import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Assessment, Availability, Exam, Question, RevisionSession, User

URL = "/api/v1/concepts"
MakeUser = Callable[..., User]
ClientFor = Callable[[User | None], TestClient]


def new_subject(client: TestClient, name: str = "SQL") -> str:
    subject_id: str = client.post("/api/v1/subjects", json={"name": name}).json()["id"]
    return subject_id


@pytest.fixture
def lina(make_user: MakeUser) -> User:
    return make_user("lina")


@pytest.fixture
def client(client_for: ClientFor, lina: User) -> TestClient:
    return client_for(lina)


def test_full_crud(client: TestClient) -> None:
    subject_id = new_subject(client)
    created = client.post(URL, json={"subject_id": subject_id, "label": " Jointures  SQL "})
    assert created.status_code == 201
    concept = created.json()
    assert (concept["label"], concept["created_by_ai"]) == ("Jointures SQL", False)

    url = f"{URL}/{concept['id']}"
    assert client.get(url).json() == concept
    assert client.get(URL).json() == [concept]

    updated = client.patch(url, json={"description": "INNER, LEFT, RIGHT"})
    assert updated.status_code == 200
    assert updated.json()["label"] == "Jointures SQL"
    assert updated.json()["description"] == "INNER, LEFT, RIGHT"

    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    assert client.get(URL).json() == []


def test_duplicate_label_is_refused_per_subject(client: TestClient) -> None:
    sql, reseaux = new_subject(client), new_subject(client, "Réseaux")
    assert client.post(URL, json={"subject_id": sql, "label": "Index"}).status_code == 201
    assert client.post(URL, json={"subject_id": sql, "label": " INDEX"}).status_code == 409
    assert client.post(URL, json={"subject_id": reseaux, "label": "Index"}).status_code == 201

    other = client.post(URL, json={"subject_id": sql, "label": "Vues"}).json()
    assert client.patch(f"{URL}/{other['id']}", json={"label": "index"}).status_code == 409

    labels = [c["label"] for c in client.get(URL, params={"subject_id": sql}).json()]
    assert labels == ["Index", "Vues"]


def test_student_cannot_touch_concepts_of_another(
    client: TestClient, client_for: ClientFor, make_user: MakeUser
) -> None:
    subject_id = new_subject(client)
    concept = client.post(URL, json={"subject_id": subject_id, "label": "Index"}).json()
    url = f"{URL}/{concept['id']}"
    other = client_for(make_user("yanis"))

    assert other.get(URL).json() == []
    assert other.get(URL, params={"subject_id": subject_id}).json() == []
    assert other.get(url).status_code == 404
    assert other.patch(url, json={"label": "Piraté"}).status_code == 404
    assert other.delete(url).status_code == 404
    assert other.post(URL, json={"subject_id": subject_id, "label": "X"}).status_code == 404
    assert client.get(url).json() == concept


@pytest.mark.parametrize(
    "change",
    [
        {"label": None},
        {"label": " "},
        {"label": "a" * 181},
        {"label": "a\x00b"},
        {"description": "a\x00b"},
        {"created_by_ai": True},
    ],
)
def test_invalid_data_is_refused(client: TestClient, change: dict[str, object]) -> None:
    body = {"subject_id": new_subject(client), "label": "Index"}
    assert client.post(URL, json=body | change).status_code == 422
    concept_id = client.post(URL, json=body).json()["id"]
    assert client.patch(f"{URL}/{concept_id}", json=change).status_code == 422


def test_login_is_required(client_for: ClientFor) -> None:
    assert client_for(None).get(URL).status_code == 401


def test_delete_keeps_questions_and_sessions(client: TestClient, db: Session, lina: User) -> None:
    subject_id = uuid.UUID(new_subject(client))
    body = {"subject_id": str(subject_id), "label": "Index"}
    concept_id = uuid.UUID(client.post(URL, json=body).json()["id"])
    start = datetime.now(UTC) + timedelta(days=2)
    quiz = Assessment(subject_id=subject_id, type="quiz", title="Quiz", created_by=lina.id)
    exam = Exam(
        user_id=lina.id, subject_id=subject_id, title="Partiel", exam_at=start + timedelta(days=9)
    )
    slot = Availability(
        user_id=lina.id, type="one_time", starts_at=start, ends_at=start + timedelta(hours=1)
    )
    db.add_all([quiz, exam, slot])
    db.flush()
    question = Question(
        assessment_id=quiz.id, concept_id=concept_id, position=1, prompt="Un index ?"
    )
    session = RevisionSession(
        user_id=lina.id,
        exam_id=exam.id,
        concept_id=concept_id,
        starts_at=start,
        ends_at=start + timedelta(hours=1),
        duration_minutes=60,
        priority_score=0,
        priority_error=0,
        priority_urgency=0,
        priority_recency=0,
    )
    db.add_all([question, session])
    db.commit()

    assert client.delete(f"{URL}/{concept_id}").status_code == 204
    db.expire_all()
    assert question.concept_id is None
    assert (session.concept_id, session.status) == (None, "planned")
