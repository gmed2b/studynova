import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Availability, Exam, RevisionSession, User

URL = "/api/v1/exams"
MakeUser = Callable[..., User]
ClientFor = Callable[[User | None], TestClient]


def in_days(days: int) -> datetime:
    return datetime.now(UTC).replace(minute=0, second=0, microsecond=0) + timedelta(days=days)


def new_subject(client: TestClient, name: str = "SQL") -> str:
    subject_id: str = client.post("/api/v1/subjects", json={"name": name}).json()["id"]
    return subject_id


def new_exam(client: TestClient, subject_id: str, days: int = 20) -> dict[str, object]:
    body = {"subject_id": subject_id, "title": "Partiel", "exam_at": in_days(days).isoformat()}
    response = client.post(URL, json=body)
    assert response.status_code == 201
    exam: dict[str, object] = response.json()
    return exam


@pytest.fixture
def lina(make_user: MakeUser) -> User:
    return make_user("lina")


@pytest.fixture
def client(client_for: ClientFor, lina: User) -> TestClient:
    return client_for(lina)


def test_full_crud(client: TestClient) -> None:
    exam = new_exam(client, new_subject(client))
    assert exam["coefficient"] == 1
    assert "user_id" not in exam

    url = f"{URL}/{exam['id']}"
    assert client.get(url).json() == exam
    assert client.get(URL).json() == [exam]

    updated = client.patch(url, json={"title": " Examen  final ", "coefficient": 2.5})
    assert updated.status_code == 200
    assert updated.json()["title"] == "Examen final"
    assert updated.json()["coefficient"] == 2.5
    assert updated.json()["exam_at"] == exam["exam_at"]

    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    assert client.delete(url).status_code == 404
    assert client.get(URL).json() == []


def test_list_is_sorted_by_date_and_filtered_by_subject(client: TestClient) -> None:
    sql, reseaux = new_subject(client), new_subject(client, "Réseaux")
    late, soon = new_exam(client, sql, 30), new_exam(client, reseaux, 10)

    assert [e["id"] for e in client.get(URL).json()] == [soon["id"], late["id"]]
    filtered = client.get(URL, params={"subject_id": sql}).json()
    assert [e["id"] for e in filtered] == [late["id"]]


def test_student_cannot_touch_exams_of_another(
    client: TestClient, client_for: ClientFor, make_user: MakeUser
) -> None:
    subject_id = new_subject(client)
    exam = new_exam(client, subject_id)
    url = f"{URL}/{exam['id']}"
    other = client_for(make_user("yanis"))

    assert other.get(URL).json() == []
    assert other.get(URL, params={"subject_id": subject_id}).json() == []
    assert other.get(url).status_code == 404
    assert other.patch(url, json={"title": "Piraté"}).status_code == 404
    assert other.delete(url).status_code == 404
    body = {"subject_id": subject_id, "title": "X", "exam_at": in_days(5).isoformat()}
    assert other.post(URL, json=body).status_code == 404
    assert client.get(url).json() == exam


@pytest.mark.parametrize(
    "change",
    [
        {"title": " "},
        {"title": "a\x00b"},
        {"title": None},
        {"exam_at": None},
        {"exam_at": "2020-01-01T09:00:00+01:00"},
        {"exam_at": "9999-12-31T23:59:00-12:00"},
        {"exam_at": in_days(5).replace(tzinfo=None).isoformat()},
        {"coefficient": 0},
        {"coefficient": None},
        {"coefficient": 1.234},
        {"estimated_study_minutes": 0},
        {"user_id": str(uuid.uuid4())},
    ],
)
def test_invalid_data_is_refused(client: TestClient, change: dict[str, object]) -> None:
    subject_id = new_subject(client)
    body = {"subject_id": subject_id, "title": "Partiel", "exam_at": in_days(20).isoformat()}
    assert client.post(URL, json=body | change).status_code == 422

    url = f"{URL}/{new_exam(client, subject_id)['id']}"
    assert client.patch(url, json=change).status_code == 422


def test_subject_of_an_exam_cannot_change(client: TestClient) -> None:
    exam = new_exam(client, new_subject(client))
    body = {"subject_id": new_subject(client, "Réseaux")}
    assert client.patch(f"{URL}/{exam['id']}", json=body).status_code == 422


def test_login_is_required(client_for: ClientFor) -> None:
    assert client_for(None).get(URL).status_code == 401


@pytest.fixture
def exam_with_sessions(
    client: TestClient, db: Session, lina: User
) -> tuple[str, dict[str, RevisionSession]]:
    """Un examen dans 20 jours : une séance faite, une prévue dans 5 jours, une dans 15."""
    exam_id = str(new_exam(client, new_subject(client))["id"])
    db.add(
        Availability(user_id=lina.id, type="one_time", starts_at=in_days(-9), ends_at=in_days(19))
    )
    db.flush()

    def session(days: int, status: str) -> RevisionSession:
        start = in_days(days)
        return RevisionSession(
            user_id=lina.id,
            exam_id=uuid.UUID(exam_id),
            status=status,
            starts_at=start,
            ends_at=start + timedelta(hours=1),
            duration_minutes=60,
            priority_score=0,
            priority_error=0,
            priority_urgency=0,
            priority_recency=0,
            completed_at=start if status == "completed" else None,
        )

    sessions = {
        "done": session(-5, "completed"),
        "soon": session(5, "planned"),
        "late": session(15, "planned"),
    }
    db.add_all(sessions.values())
    db.commit()
    return exam_id, sessions


def statuses(db: Session, sessions: dict[str, RevisionSession]) -> dict[str, str]:
    db.expire_all()
    return {name: session.status for name, session in sessions.items()}


def test_moving_exam_earlier_cancels_sessions_after_it(
    client: TestClient, db: Session, exam_with_sessions: tuple[str, dict[str, RevisionSession]]
) -> None:
    exam_id, sessions = exam_with_sessions
    response = client.patch(f"{URL}/{exam_id}", json={"exam_at": in_days(10).isoformat()})
    assert response.status_code == 200
    expected = {"done": "completed", "soon": "planned", "late": "cancelled"}
    assert statuses(db, sessions) == expected


def test_deleting_exam_keeps_history_and_cancels_future_sessions(
    client: TestClient, db: Session, exam_with_sessions: tuple[str, dict[str, RevisionSession]]
) -> None:
    exam_id, sessions = exam_with_sessions
    assert client.delete(f"{URL}/{exam_id}").status_code == 204
    expected = {"done": "completed", "soon": "cancelled", "late": "cancelled"}
    assert statuses(db, sessions) == expected
    exam = db.get(Exam, uuid.UUID(exam_id))
    assert exam is not None and exam.deleted_at is not None
