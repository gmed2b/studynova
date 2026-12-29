import uuid
from collections.abc import Callable
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Availability, Exam, RevisionSession, Subject, User

URL = "/api/v1/availabilities"
PARIS = ZoneInfo("Europe/Paris")
WEEKLY = {
    "type": "weekly",
    "day_of_week": 1,
    "local_start_time": "18:00:00",
    "local_end_time": "20:00:00",
}
MakeUser = Callable[..., User]
ClientFor = Callable[[User | None], TestClient]


def in_days(days: float) -> datetime:
    return datetime.now(UTC).replace(microsecond=0) + timedelta(days=days)


def one_time(days: float = 3, hours: float = 2) -> dict[str, object]:
    start = in_days(days)
    end = start + timedelta(hours=hours)
    return {"type": "one_time", "starts_at": start.isoformat(), "ends_at": end.isoformat()}


@pytest.fixture
def lina(make_user: MakeUser) -> User:
    return make_user("lina")


@pytest.fixture
def client(client_for: ClientFor, lina: User) -> TestClient:
    return client_for(lina)


def test_full_crud_weekly(client: TestClient) -> None:
    created = client.post(URL, json=WEEKLY)
    assert created.status_code == 201
    slot = created.json()
    assert WEEKLY.items() <= slot.items()
    assert "user_id" not in slot

    url = f"{URL}/{slot['id']}"
    assert client.get(url).json() == slot
    updated = client.patch(url, json={"day_of_week": 3, "valid_until": "2027-06-30"})
    assert updated.status_code == 200
    assert updated.json()["day_of_week"] == 3
    assert updated.json()["valid_until"] == "2027-06-30"
    assert updated.json()["local_start_time"] == "18:00:00"
    assert client.patch(url, json={"valid_until": None}).json()["valid_until"] is None

    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


def test_full_crud_one_time(client: TestClient) -> None:
    body = one_time()
    slot = client.post(URL, json=body).json()
    assert datetime.fromisoformat(slot["starts_at"]) == datetime.fromisoformat(
        str(body["starts_at"])
    )
    url = f"{URL}/{slot['id']}"
    later = in_days(4)
    updated = client.patch(url, json={"ends_at": later.isoformat()})
    assert updated.status_code == 200
    assert datetime.fromisoformat(updated.json()["ends_at"]) == later

    weekly = client.post(URL, json=WEEKLY).json()
    assert [s["id"] for s in client.get(URL).json()] == [slot["id"], weekly["id"]]


def test_student_cannot_touch_slots_of_another(
    client: TestClient, client_for: ClientFor, make_user: MakeUser
) -> None:
    slot = client.post(URL, json=WEEKLY).json()
    url = f"{URL}/{slot['id']}"
    other = client_for(make_user("yanis"))

    assert other.get(URL).json() == []
    assert other.get(url).status_code == 404
    assert other.patch(url, json={"day_of_week": 2}).status_code == 404
    assert other.delete(url).status_code == 404
    assert client.get(url).json() == slot


@pytest.mark.parametrize(
    "change",
    [
        {"day_of_week": 0},
        {"day_of_week": 8},
        {"day_of_week": None},
        {"local_end_time": "18:29:00"},
        {"local_end_time": "02:00:00"},
        {"local_start_time": "18:00:00+01:00"},
        {"valid_from": "2027-02-01", "valid_until": "2027-01-01"},
        {"starts_at": "2027-01-05T18:00:00+01:00"},
    ],
)
def test_invalid_weekly_slot_is_refused(client: TestClient, change: dict[str, object]) -> None:
    assert client.post(URL, json=WEEKLY | change).status_code == 422
    url = f"{URL}/{client.post(URL, json=WEEKLY).json()['id']}"
    before = client.get(url).json()
    assert client.patch(url, json=change).status_code == 422
    assert client.get(url).json() == before


@pytest.mark.parametrize(
    "body",
    [
        one_time(days=-3),
        one_time(hours=0.25),
        one_time(hours=-1),
        one_time() | {"ends_at": "9999-12-31T23:59:00-12:00"},
        one_time() | {"starts_at": "0001-01-01T00:00:00+12:00"},
        one_time() | {"starts_at": "2027-01-05T18:00:00"},
        one_time() | {"day_of_week": 1},
        {"type": "monthly"},
        {},
    ],
)
def test_invalid_one_time_slot_is_refused(client: TestClient, body: dict[str, object]) -> None:
    assert client.post(URL, json=body).status_code == 422


def test_login_is_required(client_for: ClientFor) -> None:
    assert client_for(None).get(URL).status_code == 401


@pytest.fixture
def plan_session(db: Session, lina: User) -> Callable[[datetime], RevisionSession]:
    subject = Subject(user_id=lina.id, name="SQL", normalized_name="sql")
    db.add(subject)
    db.flush()
    exam = Exam(user_id=lina.id, subject_id=subject.id, title="Partiel", exam_at=in_days(60))
    db.add(exam)
    db.flush()

    def _plan(start: datetime) -> RevisionSession:
        session = RevisionSession(
            user_id=lina.id,
            exam_id=exam.id,
            starts_at=start,
            ends_at=start + timedelta(hours=1),
            duration_minutes=60,
            priority_score=0,
            priority_error=0,
            priority_urgency=0,
            priority_recency=0,
        )
        db.add(session)
        db.commit()
        return session

    return _plan


def next_monday_at(hour: int) -> datetime:
    today = datetime.now(PARIS).date()
    return datetime.combine(today + timedelta(days=7 - today.weekday()), time(hour), PARIS)


def test_changing_weekly_slot_cancels_only_uncovered_sessions(
    client: TestClient, db: Session, plan_session: Callable[[datetime], RevisionSession]
) -> None:
    url = f"{URL}/{client.post(URL, json=WEEKLY).json()['id']}"
    first, second = plan_session(next_monday_at(18)), plan_session(next_monday_at(19))

    # Sans effet sur les séances : le créneau couvre toujours les deux.
    assert client.patch(url, json={"local_start_time": "17:00:00"}).status_code == 200
    db.expire_all()
    assert (first.status, second.status) == ("planned", "planned")

    assert client.patch(url, json={"local_start_time": "19:00:00"}).status_code == 200
    db.expire_all()
    assert (first.status, second.status) == ("cancelled", "planned")

    end = (next_monday_at(18) - timedelta(days=1)).date().isoformat()
    assert client.patch(url, json={"valid_until": end}).status_code == 200
    db.expire_all()
    assert second.status == "cancelled"


def test_deleting_slot_keeps_sessions_covered_by_another(
    client: TestClient, db: Session, plan_session: Callable[[datetime], RevisionSession]
) -> None:
    first = client.post(URL, json=WEEKLY).json()["id"]
    second = client.post(URL, json=WEEKLY).json()["id"]
    session = plan_session(next_monday_at(18))

    assert client.delete(f"{URL}/{first}").status_code == 204
    db.expire_all()
    assert session.status == "planned"
    assert client.delete(f"{URL}/{second}").status_code == 204
    db.expire_all()
    assert session.status == "cancelled"


def test_past_session_never_done_becomes_missed(
    client: TestClient,
    db: Session,
    lina: User,
    plan_session: Callable[[datetime], RevisionSession],
) -> None:
    slot = Availability(
        user_id=lina.id, type="one_time", starts_at=in_days(-3), ends_at=in_days(-2)
    )
    db.add(slot)
    db.flush()
    session = plan_session(in_days(-2.5))
    slot_id: uuid.UUID = slot.id

    assert client.delete(f"{URL}/{slot_id}").status_code == 204
    db.expire_all()
    assert session.status == "missed"
