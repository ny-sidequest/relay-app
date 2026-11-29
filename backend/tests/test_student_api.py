from test_data import client  # noqa: F401  (fixture)

from relay.world import SAMPLE_LOGS, SAMPLE_OWN_QUESTION

Q = "sci7.ch10.luol.q"


def teach(client, transcript=SAMPLE_LOGS["7B"], questions=("4", "2"), own=(SAMPLE_OWN_QUESTION,), none=False):
    log_id = client.post("/api/log/parse", json={"teacher_id": "sharma", "section": "7B", "transcript": transcript}).json()["log_id"]
    client.post(f"/api/log/{log_id}/confirm", json={})
    client.post("/api/homework", json={"log_id": log_id, "question_ids": [Q + n for n in questions], "own": list(own),
                                       "none": none, "send": True})
    return log_id


def play(client, student):
    """Finish every leg using only the sample answers. Returns the final view and a trace."""
    day = client.post("/api/session/start", json={"student_id": student}).json()["day_id"]
    trace = []
    for _ in range(80):
        view = client.get(f"/api/student/{student}/session").json()
        state = view["state"]
        trace.append(state)
        if state == "done":
            return view, trace
        if state == "leg1" and view["call"]["done"]:
            res = client.post(f"/api/session/{day}/next")
        elif state == "leg1":
            res = client.post(f"/api/call/{day}/turn", json={"answer": view["call"]["sample"]})
        elif state == "leg2" and view["homework"]["item"]["status"] == "done":
            res = client.post(f"/api/session/{day}/next")
        elif state == "leg2":
            res = client.post(f"/api/homework/{day}/answer", json={"answer": view["homework"]["sample"]})
        else:
            res = client.post(f"/api/run/{day}/answer", json={"answer": view["run"]["sample"]})
        assert res.status_code == 200, res.text
    raise AssertionError("session did not finish")


def test_waiting_until_teacher_sends(client):
    assert client.get("/api/student/riya/today").json()["science"]["mode"] == "waiting"
    assert client.post("/api/session/start", json={"student_id": "riya"}).status_code == 409


def test_riya_full_evening(client):
    teach(client)
    view, trace = play(client, "riya")
    assert {"leg1", "leg2", "leg3", "done"} <= set(trace)
    assert view["call"]["pct"] == 64
    assert view["result"]["streak"] == 6 and view["result"]["batons"] >= 8
    today = client.get("/api/student/riya/today").json()
    assert today["streak"] == 6 and today["science"]["state"] == "done"


def test_every_hero_and_a_classmate_can_finish(client):
    teach(client)
    for student in ("aman", "pooja", "s7b_09", "ravi"):
        view, _ = play(client, student)
        assert view["state"] == "done", student
    assert play(client, "s7a_03")[0]["state"] == "done"


def test_no_homework_means_run_only(client):
    teach(client, questions=(), own=(), none=True)
    view, trace = play(client, "riya")
    assert set(trace) == {"leg3", "done"} and view["call"] is None


def test_gap_day_still_finishes(client):
    teach(client, transcript=SAMPLE_LOGS["7B_skipped"])
    assert play(client, "riya")[0]["state"] == "done"


def test_pause_keeps_progress(client):
    teach(client)
    day = client.post("/api/session/start", json={"student_id": "riya"}).json()["day_id"]
    client.post(f"/api/call/{day}/turn", json={"answer": "Paudhe patton mein khana banate hain"})
    client.post(f"/api/session/{day}/pause")
    assert client.get("/api/student/riya/today").json()["science"]["paused"]
    client.post("/api/session/start", json={"student_id": "riya"})
    view = client.get("/api/student/riya/session").json()
    assert len(view["call"]["turns"]) == 1 and not view["paused"]


def test_steps_cannot_be_skipped(client):
    teach(client)
    day = client.post("/api/session/start", json={"student_id": "riya"}).json()["day_id"]
    assert client.post(f"/api/run/{day}/answer", json={"answer": "x"}).status_code == 409
    assert client.post(f"/api/session/{day}/next").status_code == 409


def test_simulated_class_report(client):
    teach(client)
    play(client, "riya")
    client.post("/api/demo/clock", json={"clock": "next"})
    report = client.get("/api/teacher/sharma/report/7B").json()
    assert report["finished"] == 26 and report["total"] == 30
    assert set(report["unfinished"]) == {"Aman", "Ravi", "Sana", "Imran"}
    assert report["bars"][-1]["concept_id"].endswith("c5") and report["suggestion"]["kind"] == "reteach"
    assert 60 <= report["average"] <= 80
    print(report["average"], report["on_streak"], report["bars"], report["misconceptions"])
