"""AI mode against a stand-in for the API: real SDK, local server, no network."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from test_data import client  # noqa: F401  (fixture)
from test_student_api import play, teach

from relay.providers import llm, speech
from relay.world import SAMPLE_LOGS


class FakeAPI(BaseHTTPRequestHandler):
    reply: dict = {}
    status = 200
    stop_reason = "end_turn"
    seen: list = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        FakeAPI.seen.append({"body": body, "headers": {k.lower(): v for k, v in self.headers.items()}})
        out = {"id": "msg_1", "type": "message", "role": "assistant", "model": body["model"],
               "content": [{"type": "text", "text": json.dumps(FakeAPI.reply)}], "stop_reason": FakeAPI.stop_reason,
               "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}
        if FakeAPI.status != 200:
            out = {"type": "error", "error": {"type": "api_error", "message": "boom"}}
        data = json.dumps(out).encode()
        self.send_response(FakeAPI.status)
        self.send_header("content-type", "application/json")
        self.send_header("x-should-retry", "false")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


@pytest.fixture
def api(monkeypatch):
    server = ThreadingHTTPServer(("127.0.0.1", 0), FakeAPI)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    FakeAPI.reply, FakeAPI.status, FakeAPI.stop_reason, FakeAPI.seen = {}, 200, "end_turn", []
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.delenv("RELAY_CLAUDE_MODEL", raising=False)
    llm._client.cache_clear()
    yield FakeAPI
    server.shutdown()
    llm._client.cache_clear()


def parse(client):
    client.post("/api/log/parse", json={"teacher_id": "sharma", "section": "7B", "transcript": SAMPLE_LOGS["7B"]})
    return client.get("/api/teacher/sharma/log/7B").json()["card"]


def test_claude_parses_the_log(client, api):
    api.reply = {"intent": "lesson_report", "clarifying_question": None, "cards": [{
        "section": "7B", "pages": "146-147", "sections_covered": ["sci7.ch10.s10_2_4", "made.up"],
        "activities_done": ["sci7.ch10.act10_6"], "teacher_examples": ["khidki"], "confidence": 0.9}]}
    card = parse(client)
    assert [s["number"] for s in card["sections"]] == ["10.2.4"] and card["examples"] == ["khidki"]
    sent = api.seen[0]
    assert sent["body"]["model"] == "claude-opus-5-5" and sent["body"]["fallbacks"] == "default"
    assert "server-side-fallback-2026-07-01" in sent["headers"]["anthropic-beta"]
    assert "{{" not in sent["body"]["system"] and "Lesson Card" in sent["body"]["system"]
    assert client.get("/api/meta").json()["ai_mode"]


@pytest.mark.parametrize("status,stop", [(500, "end_turn"), (200, "refusal"), (200, "end_turn")])
def test_any_failure_falls_back_to_keyless(client, api, status, stop):
    api.status, api.stop_reason, api.reply = status, stop, {"nonsense": True}
    assert [s["number"] for s in parse(client)["sections"]] == ["10.2.2", "10.2.3"]
    assert api.seen


def test_session_completes_when_the_api_is_down(client, api):
    api.status = 500
    teach(client)
    view, _ = play(client, "riya")
    assert view["state"] == "done" and view["call"]["pct"] == 64


def test_guided_demo_never_calls_the_api(client, api):
    client.post("/api/demo/scene", json={"scene": 8})
    assert api.seen == []


def test_placeholder_key_is_ignored(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "your-anthropic-api-key-here")
    assert not llm.ai_mode()


def test_tts_without_key_defers_to_browser(client, monkeypatch):
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    assert speech.provider() == "browser"
    assert client.post("/api/tts", json={"text": "Namaste"}).status_code == 404
