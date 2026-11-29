from test_data import client  # noqa: F401  (fixture)
from test_student_api import play, teach


def notes(client, guardian="g_riya"):
    return client.get(f"/api/parent/{guardian}/thread").json()["messages"]


def clock(client, value):
    client.post("/api/demo/clock", json={"clock": value})


def test_heads_up_arrives_at_four(client):
    teach(client)
    assert notes(client) == []
    clock(client, "16:00")
    [note] = notes(client)
    assert note["kind"] == "hw_heads_up" and "minute phone chahiye" in note["text"]


def test_nudge_only_if_not_started(client):
    teach(client)
    clock(client, "16:00")
    client.post("/api/session/start", json={"student_id": "riya"})
    clock(client, "20:00")
    assert [n["kind"] for n in notes(client)] == ["hw_heads_up"]
    assert [n["kind"] for n in notes(client, "g_aman")] == ["hw_heads_up", "nudge"]


def test_summary_as_soon_as_done_and_not_duplicated(client):
    teach(client)
    clock(client, "16:00")
    play(client, "riya")
    summary = [n for n in notes(client) if n["kind"] == "day_summary"]
    assert len(summary) == 1
    text = summary[0]["text"]
    for part in ("poora kiya", "aadha se zyada samjha", "Oxygen wala sawaal", "English mein jawab", "shabaash", "6 din se roz padh rahi"):
        assert part in text, (part, text)
    clock(client, "21:00")
    clock(client, "next")
    assert sum(n["kind"] == "day_summary" for n in notes(client)) == 1


def test_summary_at_nine_says_not_done(client):
    teach(client)
    clock(client, "21:00")
    summary = notes(client, "g_aman")[-1]
    assert summary["kind"] == "day_summary" and "poora nahi" in summary["text"]
    # Finishing late replaces the note with the good news.
    play(client, "aman")
    after = [n for n in notes(client, "g_aman") if n["kind"] == "day_summary"]
    assert len(after) == 1 and "poora kiya" in after[0]["text"] and "practice chahiye" in after[0]["text"]


def test_question_and_played(client):
    teach(client)
    clock(client, "16:00")
    out = client.post("/api/parent/g_riya/ask", json={"text": "Kitni der phone chahiye?"}).json()
    assert "minute" in out["answer"]
    first = notes(client)[0]
    client.post(f"/api/notification/{first['id']}/played")
    assert notes(client)[0]["played_at"]


def test_teacher_report_notification(client):
    teach(client)
    clock(client, "next")
    messages = client.get("/api/teacher/sharma/whatsapp").json()["messages"]
    assert messages[-1]["kind"] == "teacher_report"
