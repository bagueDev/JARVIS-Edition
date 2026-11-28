"""Tool-Übersicht, gemerkte Max Tokens und die internen Links der Doku."""
import json
import re
import unicodedata
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import server
from chat_fakes import make_backend

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def client(tmp_path, monkeypatch):
    backend, _ = make_backend(tmp_path, monkeypatch, [])
    monkeypatch.setattr(server, "backend", backend)
    monkeypatch.setattr(server, "_CONFIG_PATH", backend._config_file)
    return TestClient(server.app, base_url="http://localhost", client=("127.0.0.1", 50000))


def test_every_tool_has_a_summary(client):
    tools = client.get("/api/tools").json()
    names = {t["function"]["name"] for t in tools}
    assert [t["function"]["name"] for t in tools if not t["summary"]] == []
    assert set(server._TOOL_SUMMARIES) - names == set()


def test_every_category_has_a_heading_in_the_ui(client):
    page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    headings = set(re.findall(r"'(\w+)': \{ name: '[^']+', icon: '[^']+', tools: \[\] \}", page))
    used = {t["function"]["category"] for t in client.get("/api/tools").json()}
    assert used - headings == set()


def test_max_tokens_are_saved(client):
    config = Path(server._CONFIG_PATH)
    config.write_text(json.dumps({"context": 4096}), encoding="utf-8")
    assert client.get("/api/config").json()["max_tokens"] == 4096
    answer = client.post("/api/set-max-tokens", data={"value": "16384"}).json()
    assert answer == {"success": True, "max_tokens": 16384}
    assert client.get("/api/config").json()["max_tokens"] == 16384
    assert json.loads(config.read_text(encoding="utf-8")) == {"context": 4096, "max_tokens": 16384}


@pytest.mark.parametrize("value", ["0", "999999999"])
def test_invalid_max_tokens_keep_the_old_value(client, value):
    client.post("/api/set-max-tokens", data={"value": "8192"})
    assert client.post("/api/set-max-tokens", data={"value": value}).json() == {"success": False, "max_tokens": 8192}


def test_example_config_has_a_known_tool_mode():
    example = json.loads((ROOT / "config.example.json").read_text(encoding="utf-8"))
    assert example["tool_mode"] in ("edit", "read_only")


def _anchors(text):
    """Anker, wie GitHub sie aus Überschriften bildet."""
    seen, anchors, in_code = {}, set(), False
    for line in text.splitlines():
        if line.startswith("```"):
            in_code = not in_code
        heading = None if in_code else re.match(r"#{1,6}\s+(.*)", line)
        if heading:
            title = re.sub(r"[`*]", "", heading.group(1)).strip().lower()
            slug = "".join(c for c in title if c in " -_" or unicodedata.category(c)[0] in "LNM").replace(" ", "-")
            number = seen.get(slug, 0)
            seen[slug] = number + 1
            anchors.add(f"{slug}-{number}" if number else slug)
    return anchors


@pytest.mark.parametrize("name", ["Handbuch.md", "README.md"])
def test_document_links_point_to_headings(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    links = re.findall(r"\]\(#([^)]*)\)", text)
    assert links
    assert [link for link in links if link not in _anchors(text)] == []
