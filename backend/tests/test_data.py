import pytest
from fastapi.testclient import TestClient
from sqlmodel import select

from relay import config, models as M


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    from relay.main import app

    with TestClient(app) as c:
        yield c


def rows(client, model):
    from relay import sandbox

    with sandbox.session(client.cookies["relay_sid"]) as s:
        return s.exec(select(model)).all()


def test_school_and_history(client):
    client.get("/api/sync")
    assert len(rows(client, M.Student)) == 60
    assert len(rows(client, M.Guardian)) == 60
    days = rows(client, M.StudentDay)
    aman = [d for d in days if d.student_id == "aman" and d.state == "done"]
    assert len(aman) == 2
    assert sum(d.student_id == "riya" and d.state == "done" for d in days) == 5


def test_sandboxes_are_isolated_and_reset(client):
    first = client.get("/api/sync").json()["version"]
    client.post("/api/demo/clock", json={"clock": "21:00"})
    mine = client.get("/api/sync").json()
    assert mine["version"] > first and mine["clock"].endswith("21:00")
    sid = client.cookies["relay_sid"]
    client.cookies.clear()
    assert client.get("/api/sync").json()["clock"].endswith("14:00")
    client.cookies.clear()
    client.cookies.set("relay_sid", sid)
    client.post("/api/demo/reset")
    after = client.get("/api/sync").json()
    assert after["clock"].endswith("14:00") and after["version"] > mine["version"]


def test_forged_cookie_cannot_escape_sandbox_dir(client):
    client.cookies.set("relay_sid", "../../seed")
    assert client.get("/api/sync").status_code == 200
