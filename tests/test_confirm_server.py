"""Rückfrage über den Chat-Websocket und die Einstellung "Vor Aktionen nachfragen"."""
import json
import time

import pytest
from fastapi.testclient import TestClient

import chat_fakes

PATCH = ("patch_file", {"path": "a.py", "search_text": "eins", "new_content": "1"})


@pytest.fixture
def app(tmp_path, monkeypatch):
    import server
    be, llm = chat_fakes.make_backend(tmp_path, monkeypatch, [[PATCH]], confirm=True)
    (tmp_path / "a.py").write_text("eins\n", encoding="utf-8")
    monkeypatch.setattr(server, "backend", be)
    monkeypatch.setattr(server, "_CONFIG_PATH", be._config_file)
    client = TestClient(server.app, base_url="http://localhost", client=("127.0.0.1", 50000))
    return server, be, llm, client


def receive_until(ws, kind):
    seen = []
    while True:
        message = ws.receive_json()
        seen.append(message)
        if message["type"] == kind:
            return message, seen
        assert message["type"] not in ("done", "error"), seen


def start(ws):
    ws.send_json({"system_prompt": "S", "temperature": 0.7})
    ws.send_json({"message": "mach das"})
    return receive_until(ws, "confirm_request")[0]


@pytest.mark.parametrize("approved,expected", [(True, "1\n"), (False, "eins\n")])
def test_answer_decides_and_chat_continues(app, tmp_path, approved, expected):
    _, _, llm, client = app
    with client.websocket_connect("ws://localhost/ws/chat") as ws:
        request = start(ws)
        assert request["tool"] == "patch_file" and "-eins" in request["detail"] and "decision" not in request
        assert (tmp_path / "a.py").read_text(encoding="utf-8") == "eins\n"
        # Unsinn und fremde IDs werden ignoriert
        ws.send_text("kein json")
        ws.send_json([1])
        ws.send_json({"type": "confirm_response", "id": "falsch", "approved": True})
        ws.send_json({"type": "confirm_response", "id": request["id"], "approved": approved})
        receive_until(ws, "done")
    assert (tmp_path / "a.py").read_text(encoding="utf-8") == expected
    assert len(llm.requests) == 2


def test_no_answer_counts_as_no(app, tmp_path):
    _, be, llm, client = app
    be.CONFIRM_TTL_SECONDS = 0.3
    with client.websocket_connect("ws://localhost/ws/chat") as ws:
        start(ws)
        receive_until(ws, "done")
    assert (tmp_path / "a.py").read_text(encoding="utf-8") == "eins\n"
    assert "abgelehnt" in [m for m in llm.requests[1]["messages"] if m.get("role") == "tool"][0]["content"]


def test_disconnect_while_waiting_executes_nothing_and_keeps_the_chat(app, tmp_path):
    server, _, llm, client = app
    before = len(server.manager.active_connections)
    chats = tmp_path / "saved_chats"
    with client.websocket_connect("ws://localhost/ws/chat") as ws:
        start(ws)
        ws.close()
        # innerhalb des Blocks warten: beim Verlassen bricht der TestClient die Server-Aufgabe ab
        for _ in range(100):
            saved = list(chats.glob("*.json"))
            if saved and len(server.manager.active_connections) == before:
                break
            time.sleep(0.05)
    assert (tmp_path / "a.py").read_text(encoding="utf-8") == "eins\n"
    assert len(llm.requests) == 1
    assert len(server.manager.active_connections) == before
    assert any("Abgebrochen" in p.read_text(encoding="utf-8") for p in saved)


def test_switch_is_saved_and_applies_at_once(app, tmp_path):
    _, be, _, client = app
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"confirm_tools": True, "context": 4096}), encoding="utf-8")
    assert client.get("/api/config").json()["confirm_tools"] is True
    answer = client.post("/api/set-confirm", data={"enabled": "false"}).json()
    assert answer == {"success": True, "confirm_tools": False}
    assert be._needs_confirm(*PATCH) is False
    assert json.loads(config.read_text(encoding="utf-8")) == {"confirm_tools": False, "context": 4096}
    assert client.post("/api/set-confirm", data={"enabled": "true"}).json()["confirm_tools"] is True


def test_foreign_website_cannot_switch_it_off(app):
    _, be, _, client = app
    answer = client.post("/api/set-confirm", data={"enabled": "false"},
                         headers={"origin": "https://boese.example"})
    assert answer.status_code == 403 and be._confirm_enabled()
