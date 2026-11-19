"""Import aus der llama.cpp-Web-UI: Lesen (ZIP/.jsonl/.json), Umwandeln, Backend-Import und Endpunkt.

Alle Daten sind nachgebaut; echte Chats werden nicht angefasst (CHAT_DIR zeigt per Fixture auf tmp).
"""
import io
import json
import os
import zipfile

import pytest

import llama_import

T0 = 1794231455742          # ms


def _m(mid, parent, role, content="", children=(), **kw):
    return {"id": mid, "parent": parent, "children": list(children), "role": role, "content": content,
            "convId": "c1", "timestamp": T0 + int(mid.strip("m") or 0) * 1000, "type": kw.pop("type", "text"), **kw}


def conversation(conv_id="c1", curr="m6", last=T0 + 9000, name="Kirche bauen"):
    """root -> user -> assistant(tool call) -> tool -> assistant ; Zweig: alternative Antwort m7 auf m1."""
    msgs = [
        _m("m0", None, "system", type="root", children=["m1"]),
        _m("m1", "m0", "user", "Bau eine Kirche", ["m2", "m7"],
           extra=[{"type": "TEXT", "name": "plan.txt", "size": 9, "content": "```code```"}]),
        _m("m2", "m1", "assistant", "", ["m3"], model="qwen", reasoningContent="erst planen",
           toolCalls=[{"id": "t1", "type": "function", "function": {"name": "write_file", "arguments": '{"path": "a.html"}'}},
                      {"id": "t2", "type": "function", "function": {"name": "read_file", "arguments": "{}"}}]),
        _m("m3", "m2", "tool", "OK geschrieben", ["m4"], toolCallId="t1"),
        _m("m4", "m3", "assistant", "Fertig!", ["m5"], model="qwen", reasoningContent="prüfen"),
        _m("m5", "m4", "user", "Danke", ["m6"]),
        _m("m6", "m5", "user", "Zusammenfassung des Verlaufs", [], type="compaction", isSynthetic=True, kept=2),
        _m("m7", "m1", "assistant", "Andere Antwort", [], model="qwen"),
    ]
    session = {"type": "session", "id": conv_id, "name": name, "currNode": curr, "lastModified": last,
               "harness": "llama.app"}
    return session, msgs


def jsonl(session, msgs):
    lines = [json.dumps(session)] + [json.dumps({"type": "message", "message": m}) for m in msgs]
    return ("\n".join(lines) + "\n").encode()


def zipped(**files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


def test_active_path_follows_curr_node_and_falls_back():
    s, msgs = conversation()
    assert [m["id"] for m in llama_import.active_path(s, msgs)] == ["m0", "m1", "m2", "m3", "m4", "m5", "m6"]
    s["currNode"] = "fehlt"                       # jüngstes Blatt = m7 (alternative Antwort)
    assert [m["id"] for m in llama_import.active_path(s, msgs)] == ["m0", "m1", "m7"]


def test_convert_builds_jarvis_messages():
    s, msgs = conversation()
    chat, created = llama_import.convert(s, msgs)
    roles = [m["role"] for m in chat["messages"]]
    assert roles == ["user", "assistant", "user", "assistant"]
    user, answer = chat["messages"][0]["content"], chat["messages"][1]["content"]
    assert user.startswith("Bau eine Kirche") and "📎 **plan.txt**" in user and "````\n```code```\n````" in user
    assert "<summary>🔧 **write_file** ✅ (14 Zeichen)</summary>" in answer and '"path": "a.html"' in answer
    assert "🔧 **read_file** ⚠️ (ohne Ergebnis)" in answer             # Aufruf ohne Ergebnis im Export
    assert answer.index("write_file") < answer.index("Fertig!") < answer.index("🧠 Denkprozess")
    assert "erst planen" in answer and "prüfen" in answer
    assert chat["messages"][3]["content"] == "✂️ [ZUSAMMENFASSUNG]\nZusammenfassung des Verlaufs"
    meta = chat["meta"]
    assert meta["title"] == "Kirche bauen" and meta["model"] == "qwen"
    assert meta["source"] == {"app": "llama-ui", "conv_id": "c1", "last_modified": T0 + 9000, "count": 4}
    assert llama_import.filename_for(created) == created.strftime("chat_%Y-%m-%d_%H-%M-%S.json")


def test_read_zip_jsonl_and_old_json_format():
    s, msgs = conversation()
    old = json.dumps([{"conv": {"id": "alt", "name": "Alt", "currNode": "m4", "lastModified": T0},
                       "messages": msgs[:5]}]).encode()
    out = llama_import.read_conversations("export.zip", zipped(**{
        "a.jsonl": jsonl(s, msgs), "dir/b.json": old, "readme.txt": b"x", "kaputt.jsonl": b"{nicht json"}))
    ok = {name: sess["id"] for name, sess, _ in out if sess}
    assert ok == {"a.jsonl": "c1", "b.json": "alt"}
    assert [(n, e) for n, sess, e in out if sess is None] == [("kaputt.jsonl", "Ungültige JSON-Zeile")]
    assert llama_import.read_conversations("x.zip", b"PK\x03\x04kaputt")[0][2] == "Kein gültiges ZIP-Archiv"
    assert llama_import.read_conversations("a.json", b'{"foo": 1}')[0][1] is None


def test_backend_import_dedup_update_and_jarvis_edits(be):
    import backend
    s, msgs = conversation()
    r = be.import_llama_chats([("export.zip", zipped(**{"a.jsonl": jsonl(s, msgs)}))])
    assert (r["imported"], r["skipped"], r["failed"]) == (1, 0, 0)
    fn = r["items"][0]["filename"]
    path = os.path.join(backend.CHAT_DIR, fn)
    data = json.load(open(path))
    assert data["meta"]["tags"] == ["llama-ui"] and len(data["messages"]) == 4
    assert abs(os.path.getmtime(path) - (T0 + 9000) / 1000) < 1           # sortiert nach letzter Änderung
    listed = be.list_chats_meta()[0]
    assert listed["title"] == "Kirche bauen" and listed["tags"] == ["llama-ui"]

    # erneut: übersprungen
    assert be.import_llama_chats([("a.jsonl", jsonl(s, msgs))])["skipped"] == 1

    # in der llama.cpp-UI weitergeführt -> aktualisiert, Titel und Organisation bleiben
    be.update_chat_meta(fn, {"priority": "high", "add_tags": ["kirche"]})
    s2, msgs2 = conversation(curr="m7", last=T0 + 20000, name="Neuer Name")
    r = be.import_llama_chats([("a.jsonl", jsonl(s2, msgs2))])
    assert r["updated"] == 1 and r["items"][0]["filename"] == fn
    data = json.load(open(path))
    assert data["meta"]["title"] == "Kirche bauen" and data["meta"]["priority"] == "high"
    assert data["meta"]["tags"] == ["llama-ui", "kirche"] and data["messages"][-1]["content"] == "Andere Antwort"

    # in Jarvis weitergeführt -> nicht überschreiben; Herkunft bleibt beim Speichern erhalten
    be._save_chat_to_disk(data["messages"] + [{"role": "user", "content": "weiter"}], fn, "")
    assert json.load(open(path))["meta"]["source"]["conv_id"] == "c1"
    s3, msgs3 = conversation(last=T0 + 30000)
    r = be.import_llama_chats([("a.jsonl", jsonl(s3, msgs3))])
    assert r["skipped"] == 1 and "Jarvis weitergeführt" in r["items"][0]["message"]
    assert json.load(open(path))["messages"][-1]["content"] == "weiter"


def test_backend_import_same_second_gets_new_filename(be):
    a, b = conversation("c1"), conversation("c2")
    r = be.import_llama_chats([("a.jsonl", jsonl(*a)), ("b.jsonl", jsonl(*b))])
    assert r["imported"] == 2 and len({i["filename"] for i in r["items"]}) == 2


def test_endpoint(be, monkeypatch):
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    import server
    monkeypatch.setattr(server, "backend", be)
    client = TestClient(server.app, base_url="http://localhost", client=("127.0.0.1", 50000))
    s, msgs = conversation()
    d = client.post("/api/chats/import-llama", files=[("files", ("export.zip", zipped(**{"a.jsonl": jsonl(s, msgs)})))]).json()
    assert d["success"] and d["imported"] == 1 and d["items"][0]["title"] == "Kirche bauen"
    d = client.post("/api/chats/import-llama", files=[("files", ("bild.png", b"x"))]).json()
    assert d["success"] is False and "ZIP" in d["error"]


def test_rag_conversations_text_only():
    s, msgs = conversation()
    convs, failed = llama_import.rag_conversations("a.jsonl", jsonl(s, msgs))
    assert failed == 0 and convs[0]["id"] == "c1" and convs[0]["title"] == "Kirche bauen"
    assert convs[0]["text"] == "User: Bau eine Kirche\n\nAssistant: Fertig!\n\nUser: Danke"   # ohne Tools/Denkprozess
    assert len(convs[0]["date"]) == 10


@pytest.mark.parametrize("kind", ["zip", "jsonl", "old_json"])
def test_rag_import_detects_llama_export(be, tmp_path, monkeypatch, kind):
    s, msgs = conversation()
    if kind == "zip":
        p = tmp_path / "export.zip"
        p.write_bytes(zipped(**{"a.jsonl": jsonl(s, msgs), "kaputt.jsonl": b"{x"}))
    elif kind == "jsonl":
        p = tmp_path / "a.jsonl"
        p.write_bytes(jsonl(s, msgs))
    else:
        p = tmp_path / "alt.json"
        p.write_text(json.dumps([{"conv": {**s, "currNode": "m4"}, "messages": msgs[:5]}]))
    runs = []
    monkeypatch.setattr(be, "_run_chat_import", lambda provider, convs: runs.append((provider, convs)))
    msg = be.start_chat_import(str(p))
    assert msg.startswith("✅ llama.cpp-Import gestartet: 1 Gespräche"), msg
    assert ("1 Datei(en) nicht lesbar" in msg) == (kind == "zip")
    be._chat_import_status["running"] = False
    import threading
    for t in threading.enumerate():
        if t is not threading.current_thread() and t.daemon:
            t.join(timeout=1)
    assert runs and runs[0][0] == "llama.cpp" and runs[0][1][0]["text"].startswith("User: Bau eine Kirche")


def test_rag_import_still_reads_chatgpt_zip(be, tmp_path, monkeypatch):
    p = tmp_path / "export.zip"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("conversations.json", json.dumps([{"title": "R", "conversation_id": "x", "current_node": "n2", "mapping": {
            "n1": {"parent": None, "message": {"author": {"role": "user"}, "content": {"parts": ["Wie koche ich Reis richtig?"]}}},
            "n2": {"parent": "n1", "message": {"author": {"role": "assistant"}, "content": {"parts": ["Mit Wasser und Salz."]}}}}}]))
        z.writestr("extra.jsonl", "{}")
    monkeypatch.setattr(be, "_run_chat_import", lambda *a: None)
    assert be.start_chat_import(str(p)).startswith("✅ ChatGPT-Import")


def test_embed_error_names_context_length(be, monkeypatch):
    import backend

    class Resp:
        status_code, text = 400, '{"error":"the input length exceeds the context length"}'
    monkeypatch.setattr(backend.requests, "post", lambda *a, **k: Resp())
    with pytest.raises(RuntimeError, match="Textstück zu lang.*exceeds the context length"):
        be._get_embeddings_strict(["x"])


def test_rag_enabled_after_restart_when_collection_has_data(be):
    assert be._init_chroma() is not None and be.use_rag is False            # leeres RAG: aus
    be.collection.add(ids=["x"], embeddings=[[0.1, 0.2, 0.3]], documents=["d"], metadatas=[{"source": "s"}])
    be._chroma_initialized, be.use_rag = False, False                       # "Neustart"
    be._init_chroma()
    assert be.use_rag is True
