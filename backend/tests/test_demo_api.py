import pytest
from test_data import client  # noqa: F401  (fixture)

from relay.services.demo import LAST, SCENARIOS


def state(client):
    return client.get("/api/demo/state").json()


def walk(client):
    """Click through the demo exactly as the UI does: play each scene, then Next."""
    seen = []
    for scene in range(LAST + 1):
        res = client.post("/api/demo/scene", json={"scene": scene})
        assert res.status_code == 200, res.text
        if not state(client)["done"]:
            res = client.post("/api/demo/play")
            assert res.status_code == 200, res.text
        now = state(client)
        assert now["done"], (scene, now)
        seen.append(now)
    return seen


def texts(client, guardian):
    return {m["kind"]: m["text"] for m in client.get(f"/api/parent/{guardian}/thread").json()["messages"]}


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_every_scenario_runs_start_to_finish(client, scenario):
    assert client.post("/api/demo/scenario", json={"scenario": scenario}).status_code == 200
    seen = walk(client)
    who = "aman" if scenario == "struggling" else "riya"
    assert client.get(f"/api/student/{who}/today").json()["science"]["state"] == "done"
    notes = texts(client, f"g_{who}")
    assert "poora kiya" in notes["day_summary"]
    assert ("nudge" in notes) == (scenario == "no_response")
    report = client.get("/api/teacher/sharma/report/7B").json()
    assert report["ready"] and report["finished"] >= 25
    assert seen[7]["headline"] == "Sharma ji sees the whole class"


def test_normal_day_numbers(client):
    walk(client)
    view = client.get("/api/student/riya/session").json()
    assert view["call"]["pct"] == 64


def test_untaught_warning_visible_at_scene_two(client):
    client.post("/api/demo/scenario", json={"scenario": "untaught"})
    client.post("/api/demo/scene", json={"scene": 2})
    client.post("/api/demo/play")
    log_id = client.get("/api/teacher/sharma/log/7B").json()["card"]["id"]
    view = client.get(f"/api/log/{log_id}/suggestions").json()
    assert view["status"] == "draft" and any(q["warning"] and q["selected"] for q in view["questions"])


def test_skipped_scenario_flags_gap(client):
    client.post("/api/demo/scenario", json={"scenario": "skipped"})
    client.post("/api/demo/scene", json={"scene": 1})
    client.post("/api/demo/play")
    assert client.get("/api/teacher/sharma/log/7B").json()["card"]["continuity"] == "gap"


def test_jumping_ahead_completes_earlier_scenes(client):
    client.post("/api/demo/scene", json={"scene": 6})
    assert client.get("/api/student/riya/today").json()["science"]["state"] == "done"


def test_demo_respects_what_the_judge_did(client):
    client.post("/api/demo/scene", json={"scene": 1})
    client.post("/api/log/parse", json={"teacher_id": "sharma", "section": "7B", "transcript": "7B mein stomata padhaya"})
    client.post("/api/demo/scene", json={"scene": 4})
    assert client.get("/api/teacher/sharma/log/7B").json()["card"]["sections"][0]["number"] == "10.2.4"
