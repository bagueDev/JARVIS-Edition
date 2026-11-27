"""Tool-Modus: Die Werte der Auswahl im Tab "Tools" müssen zum Server passen.

Früher sendete die Oberfläche "read", der Server kennt aber nur "read_only": Read Only blieb wirkungslos.
"""
import os
import re

import pytest
from fastapi.testclient import TestClient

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
