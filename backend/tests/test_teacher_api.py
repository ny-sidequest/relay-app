from test_data import client  # noqa: F401  (fixture)

from relay.world import SAMPLE_LOGS

Q = "sci7.ch10.luol.q"


def log_7b(client, transcript=SAMPLE_LOGS["7B"]):
    return client.post("/api/log/parse", json={"teacher_id": "sharma", "section": "7B", "transcript": transcript}).json()


def test_today_shows_one_task_left(client):
    data = client.get("/api/teacher/sharma/today").json()
    assert data["left"] == 1 and [t["section"] for t in data["tasks"]] == ["7A", "7B"]
    assert {r["section"]: r["done"] for r in data["results"]} == {"7A": 27, "7B": 27}


def test_log_confirm_homework_send(client):
    log_id = log_7b(client)["log_id"]
    card = client.get("/api/teacher/sharma/log/7B").json()["card"]
    assert card["continuity"] == "continues" and [x["number"] for x in card["sections"]] == ["10.2.2", "10.2.3"]
    client.post(f"/api/log/{log_id}/confirm", json={})
    view = client.get(f"/api/log/{log_id}/suggestions").json()
    assert sorted(q["number"] for q in view["questions"]) == [2, 4, 6, 7] and view["hidden"] == [1, 3, 5, 8, 9, 10]
    sent = client.post("/api/homework", json={"log_id": log_id, "question_ids": [Q + "4", Q + "2"],
                                              "own": ["Ghar ke paudhe ka ek patta dekho, kaisa hai?"], "send": True})
    assert sent.json()["status"] == "assigned"
    assert log_and_status(client) == 409


def log_and_status(client):
    return client.post("/api/log/parse", json={"teacher_id": "sharma", "section": "7B", "transcript": "10.4"}).status_code


def test_untaught_question_warns(client):
    log_id = log_7b(client)["log_id"]
    client.post(f"/api/log/{log_id}/confirm", json={})
    client.post(f"/api/log/{log_id}/homework/voice", json={"text": "Q5 bhi de do"})
    q5 = next(q for q in client.get(f"/api/log/{log_id}/suggestions").json()["questions"] if q["number"] == 5)
    assert q5["selected"] and "abhi padhaya nahi" in q5["warning"]


def test_skipped_section_flags_gap(client):
    log_7b(client, SAMPLE_LOGS["7B_skipped"])
    card = client.get("/api/teacher/sharma/log/7B").json()["card"]
    assert card["continuity"] == "gap" and card["gap_sections"][0]["number"] == "10.2.2"


def test_maths_is_log_only(client):
    out = client.post("/api/log/parse", json={"teacher_id": "verma", "section": "7B",
                                              "transcript": "Aaj fraction ka guna karaya"}).json()
    client.post(f"/api/log/{out['log_id']}/confirm", json={})
    tasks = client.get("/api/teacher/verma/today").json()["tasks"]
    assert next(t for t in tasks if t["section"] == "7B")["homework"] == "log_only"
    assert client.get(f"/api/log/{out['log_id']}/suggestions").status_code == 409


def test_class_page_and_whatsapp(client):
    page = client.get("/api/teacher/sharma/class/7B").json()
    assert page["needs_word"][0]["name"] == "Aman" and len(page["recent"]) == 5
    assert len(client.get("/api/teacher/sharma/whatsapp").json()["messages"]) == 2
