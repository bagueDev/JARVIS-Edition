"""Tool-Modus: Die Werte der Auswahl im Tab "Tools" müssen zum Server passen.

Früher sendete die Oberfläche "read", der Server kennt aber nur "read_only": Read Only blieb wirkungslos.
"""
import json
import os
import re

import pytest
from fastapi.testclient import TestClient

import backend
import chat_fakes
from conftest import ROOT

with open(os.path.join(ROOT, "static", "index.html"), encoding="utf-8") as f:
    UI_MODES = re.findall(r'name="tool-mode" value="([^"]*)"', f.read())


@pytest.fixture
def app(tmp_path, monkeypatch):
    import server
    be, _ = chat_fakes.make_backend(tmp_path, monkeypatch, [])
    monkeypatch.setattr(server, "backend", be)
    monkeypatch.setattr(server, "_CONFIG_PATH", be._config_file)
    return be, TestClient(server.app, base_url="http://localhost", client=("127.0.0.1", 50000))


def test_ui_offers_both_modes():
    assert sorted(UI_MODES) == ["edit", "read_only"]


@pytest.mark.parametrize("mode", UI_MODES)
def test_every_choice_is_accepted_and_reported_back(app, mode):
    be, client = app
    be.tool_mode = "read_only" if mode == "edit" else "edit"
    response = client.post("/api/set-mode", data={"mode": mode})
    assert response.status_code == 200 and response.json()["tool_mode"] == mode
    # beim nächsten Laden wählt die Oberfläche anhand dieses Werts den passenden Knopf aus
    assert client.get("/api/config").json()["tool_mode"] == mode


def test_read_only_from_the_ui_blocks_writing(app, tmp_path):
    be, client = app
    client.post("/api/set-mode", data={"mode": UI_MODES[0]})
    answer = be.execute_tool("write_file", {"path": "neu.txt", "content": "x"})
    assert "read-only mode" in answer
    assert not (tmp_path / "neu.txt").exists()


def _start_with(tmp_path, monkeypatch, config):
    """Neues Backend, das beim Start diese config.json liest (die echte bleibt unberührt)."""
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    real_join = os.path.join
    own = real_join(os.path.dirname(backend.__file__), "config.json")
    monkeypatch.setattr(backend.os.path, "join",
                        lambda *parts: str(path) if real_join(*parts) == own else real_join(*parts))
    be = backend.LLMBackend()
    monkeypatch.undo()
    assert be._config_file == str(path)
    return be


@pytest.mark.parametrize("value", ["off", "read", "Edit", "", None, 1, ["edit"]])
def test_unknown_mode_in_config_only_reads(tmp_path, monkeypatch, value):
    be = _start_with(tmp_path, monkeypatch, {"tool_mode": value})
    assert be.tool_mode == "read_only"
    assert "write_file" not in [t["function"]["name"] for t in be._active_tools()]


@pytest.mark.parametrize("config, expected", [
    ({}, "edit"), ({"tool_mode": "edit"}, "edit"), ({"tool_mode": "read_only"}, "read_only")])
def test_known_or_missing_mode_is_kept(tmp_path, monkeypatch, config, expected):
    assert _start_with(tmp_path, monkeypatch, config).tool_mode == expected
