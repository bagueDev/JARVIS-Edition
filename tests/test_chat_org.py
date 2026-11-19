"""Chat-Organisation: Prioritaet, Tags, Anheften, Archiv, Tag-Vorschlaege und Endpunkte."""
import json

import pytest

import chat_org


def test_clean_tags():
    assert chat_org.clean_tag("  #Jarvis Dev ") == "jarvis-dev"
    assert chat_org.clean_tag("Größe!") == "größe"
    assert chat_org.clean_tag("---") == ""
    assert chat_org.clean_tags(["Code", "code", "", "x" * 50]) == ["code", "x" * 30]
    assert len(chat_org.clean_tags([f"t{i}" for i in range(20)])) == chat_org.MAX_TAGS


def test_apply_changes():
    meta = {"title": "T", "timestamp": "2026-11-19"}
    m = chat_org.apply_changes(meta, {"priority": "high", "tags": ["Code", "Linux"], "pinned": True})
    assert m == {**meta, "priority": "high", "tags": ["code", "linux"], "pinned": True}
    m = chat_org.apply_changes(m, {"add_tags": ["recherche", "code"], "remove_tags": ["linux"],
                                   "priority": None, "pinned": False, "archived": True})
    assert m == {**meta, "tags": ["code", "recherche"], "archived": True}
    assert chat_org.apply_changes(m, {"remove_tags": ["code", "recherche"]}).get("tags") is None
    with pytest.raises(ValueError):
        chat_org.apply_changes(meta, {"priority": "urgent"})


def test_org_fields_defaults_and_garbage():
    assert chat_org.org_fields({}) == {"priority": None, "tags": [], "pinned": False, "archived": False}
    assert chat_org.org_fields({"priority": "kaputt", "tags": ["A"]})["priority"] is None


@pytest.mark.parametrize("text, tags", [
    ('["code", "Linux"]', ["code", "linux"]),
    ('<think>hmm ["nein"]</think>\nTags: ["recherche"]', ["recherche"]),
    ('Gedanken ...</think>["a","b","c","d","e"]', ["a", "b", "c", "d"]),
    ("code, linux, jarvis dev", ["code", "linux", "jarvis-dev"]),
    ("Das ist ein langer Satz ohne Tags, wirklich nichts brauchbares hier", []),
    ("", []),
])
def test_parse_suggestion(text, tags):
    assert chat_org.parse_suggestion(text) == tags


def test_suggest_prompt_contains_context():
    msgs = [{"role": "system", "content": "geheim"}, {"role": "user", "content": "Wie baue ich ein Python-Paket?"},
            {"role": "assistant", "content": [{"type": "text", "text": "Mit pyproject.toml"}]}]
    p = chat_org.suggest_prompt("Python-Paket", msgs, ["code"])
    assert "Python-Paket" in p and "pyproject" in p and "Vorhandene Tags: code" in p and "geheim" not in p


def _write(be, fn, meta=None, msgs=None):
    import backend
    data = {"meta": {"title": fn, "timestamp": "2026-11-19", **(meta or {})},
            "messages": msgs or [{"role": "user", "content": "hallo"}]}
    with open(f"{backend.CHAT_DIR}/{fn}", "w", encoding="utf-8") as f:
        json.dump(data, f)


def test_backend_update_meta_and_save_keeps_fields(be):
    import backend
    _write(be, "chat_2026-11-19_10-00-00.json")
    assert be.update_chat_meta("chat_2026-11-19_10-00-00.json", {"priority": "low", "tags": ["x"]}) == \
        {"priority": "low", "tags": ["x"], "pinned": False, "archived": False}
    assert be.update_chat_meta("../etc/passwd", {"pinned": True}) is None
    # Weiterchatten speichert neu -> Organisation muss bleiben
    be._save_chat_to_disk([{"role": "user", "content": "hallo"}, {"role": "assistant", "content": "hi"}],
                          "chat_2026-11-19_10-00-00.json", "")
    meta = json.load(open(f"{backend.CHAT_DIR}/chat_2026-11-19_10-00-00.json"))["meta"]
    assert meta["priority"] == "low" and meta["tags"] == ["x"]
    listed = be.list_chats_meta()[0]
    assert listed["priority"] == "low" and listed["tags"] == ["x"] and listed["archived"] is False


@pytest.fixture
def client(be, monkeypatch):
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    import server
    monkeypatch.setattr(server, "backend", be)
    return TestClient(server.app, base_url="http://localhost", client=("127.0.0.1", 50000))


def test_organize_endpoint(be, client):
    _write(be, "chat_2026-11-01_09-00-00.json")
    _write(be, "chat_2026-11-02_09-00-00.json", {"tags": ["alt"]})
    files = ["chat_2026-11-01_09-00-00.json", "chat_2026-11-02_09-00-00.json"]
    d = client.post("/api/chats/organize", json={"filenames": files, "priority": "high", "add_tags": ["Neu"]}).json()
    assert d["success"] and d["updated"][files[1]]["tags"] == ["alt", "neu"]
    assert d["updated"][files[0]] == {"priority": "high", "tags": ["neu"], "pinned": False, "archived": False}
    # priority weglassen = unveraendert, null = entfernen
    d = client.post("/api/chats/organize", json={"filenames": files[:1], "archived": True}).json()
    assert d["updated"][files[0]]["priority"] == "high" and d["updated"][files[0]]["archived"] is True
    d = client.post("/api/chats/organize", json={"filenames": files[:1], "priority": None}).json()
    assert d["updated"][files[0]]["priority"] is None
    assert client.post("/api/chats/organize", json={"filenames": files, "priority": "x"}).json()["success"] is False
    assert client.post("/api/chats/organize", json={"filenames": files}).json()["success"] is False


def test_search_finds_tags_and_titles(be, client):
    _write(be, "chat_2026-11-01_09-00-00.json", {"title": "Urlaub planen", "tags": ["privat"]})
    _write(be, "chat_2026-11-02_09-00-00.json", {"title": "Code"}, [{"role": "user", "content": "privatsphäre"}])
    r = client.post("/api/chats/search", data={"query": "#privat"}).json()["results"]
    assert [x["matched_in"] for x in r] == ["Tag"] and r[0]["tags"] == ["privat"]
    r = client.post("/api/chats/search", data={"query": "privat"}).json()["results"]
    assert sorted(x["matched_in"] for x in r) == ["Chat-Inhalt", "Tag"]
    assert client.post("/api/chats/search", data={"query": "urlaub"}).json()["results"][0]["matched_in"] == "Titel"


def test_suggest_tags_endpoint(be, client, monkeypatch):
    import backend
    _write(be, "chat_2026-11-01_09-00-00.json", {"tags": ["code"]})
    _write(be, "chat_2026-11-02_09-00-00.json")
    seen = {}

    class Resp:
        def raise_for_status(self): pass
        def json(self): return {"choices": [{"message": {"content": '["code", "python"]'}}]}

    def fake_post(url, json=None, timeout=None):
        seen.update(url=url, prompt=json["messages"][0]["content"])
        return Resp()

    monkeypatch.setattr(backend.requests, "post", fake_post)
    d = client.post("/api/chats/suggest-tags", data={"filename": "chat_2026-11-02_09-00-00.json"}).json()
    assert d == {"success": True, "tags": ["code", "python"], "known": ["code"]}
    assert seen["url"].endswith("/v1/chat/completions") and "Vorhandene Tags: code" in seen["prompt"]

    def down(*a, **k):
        raise backend.requests.ConnectionError("refused")
    monkeypatch.setattr(backend.requests, "post", down)
    d = client.post("/api/chats/suggest-tags", data={"filename": "chat_2026-11-02_09-00-00.json"}).json()
    assert d["success"] is False and "Modell" in d["error"]
    assert client.post("/api/chats/suggest-tags", data={"filename": "fehlt.json"}).json()["error"] == "Chat nicht gefunden"
