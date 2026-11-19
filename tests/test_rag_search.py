"""RAG-Suche für den MCP-Server: Endpunkt /api/rag/search und MCP-Tools über die Jarvis-API.
Echte Datenbanken werden nicht berührt (temporäre Chroma, gefälschte API, kein Tool-Protokoll)."""
import pytest


def _fill(be, monkeypatch):
    be._init_chroma()
    vecs = {"doku.pdf": [1.0, 0.0, 0.0], "chat:three.js": [0.99, 0.14, 0.0], "wetter.txt": [0.0, 1.0, 0.0]}
    be.collection.add(ids=list(vecs), embeddings=list(vecs.values()),
                      documents=["three.js Kirche", "three.js Pferd", "Wetter morgen"],
                      metadatas=[{"source": k, "type": "chat_import" if "chat" in k else ""} for k in vecs])
    seen = []
    monkeypatch.setattr(be, "_get_embedding_strict", lambda q, kind="document": seen.append(kind) or [1.0, 0.0, 0.0])
    return seen


def test_search_rag_hits_and_endpoint(be, monkeypatch):
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    import server
    seen = _fill(be, monkeypatch)
    be.collection, be._chroma_initialized = None, False   # wie nach dem Start: Suche öffnet die DB selbst
    hits = be.search_rag("three.js?")
    assert [h["source"] for h in hits] == ["doku.pdf", "chat:three.js"] and seen == ["query"]
    assert hits[1]["type"] == "chat_import" and hits[0]["distance"] < hits[1]["distance"]
    monkeypatch.setattr(server, "backend", be)
    client = TestClient(server.app, base_url="http://localhost", client=("127.0.0.1", 50000))
    d = client.post("/api/rag/search", data={"query": "three.js?", "limit": 5}).json()
    assert d["success"] and [h["text"] for h in d["hits"]] == ["three.js Kirche", "three.js Pferd"]
    assert client.post("/api/rag/search", data={"query": "  "}).json()["success"] is False

    def down(q, kind="document"):
        raise RuntimeError("Embedding nicht verfügbar")
    monkeypatch.setattr(be, "_get_embedding_strict", down)
    d = client.post("/api/rag/search", data={"query": "x"}).json()
    assert d == {"success": False, "error": "Embedding nicht verfügbar"}


def test_search_rag_empty_db(be):
    assert be.search_rag("irgendwas") == []


@pytest.fixture
def mcp(monkeypatch, tmp_path):
    import mcp_server
    calls = []
    monkeypatch.setattr(mcp_server, "_record_tool_call", lambda *a, **k: None)
    monkeypatch.setattr(mcp_server, "is_path_allowed", lambda p: str(p).startswith(str(tmp_path)))
    replies = {}

    def fake_api(method, path, data=None, params=None, timeout=60):
        calls.append((method, path, data, timeout))
        return replies[path]
    monkeypatch.setattr(mcp_server, "_jarvis_api", fake_api)
    return mcp_server, calls, replies


def test_mcp_search_rag(mcp):
    m, calls, replies = mcp
    replies["/api/rag/search"] = {"success": True, "hits": [
        {"source": "doku.pdf", "type": "", "text": "three.js Kirche", "distance": 0.27}]}
    out = m.search_rag("three.js?", limit=3)
    assert calls[0][:3] == ("POST", "/api/rag/search", {"query": "three.js?", "limit": 3})
    assert "doku.pdf" in out and "three.js Kirche" in out and "0.27" in out and out.startswith("[STORED MEMORY")
    replies["/api/rag/search"] = {"success": True, "hits": []}
    assert m.search_rag("nichts").startswith("📭")
    replies["/api/rag/search"] = {"success": False, "error": "Embedding nicht verfügbar"}
    assert "Embedding nicht verfügbar" in m.search_rag("x")


def test_mcp_project_rag_goes_through_jarvis(mcp, tmp_path):
    m, calls, replies = mcp
    replies["/api/project/load-rag"] = {"success": True, "result": "✅ Projekt erfolgreich in RAG geladen!"}
    replies["/api/project/clear-rag"] = {"success": True, "result": "✅ Projekt-RAG gelöscht."}
    assert m.add_project_to_rag(root_path=str(tmp_path), max_files=7, force_reload=True).startswith("✅")
    method, path, data, timeout = calls[-1]
    assert (method, path) == ("POST", "/api/project/load-rag") and timeout >= 600
    assert data == {"path": str(tmp_path), "max_files": 7, "force": "true"}
    assert m.add_project_to_rag(path="/etc") == "❌ Zugriff verweigert." and len(calls) == 1
    assert m.add_project_to_rag(path=str(tmp_path / "fehlt")).startswith("❌") and len(calls) == 1
    assert m.clear_project_rag() == "✅ Projekt-RAG gelöscht." and calls[-1][1] == "/api/project/clear-rag"
