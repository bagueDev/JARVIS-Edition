"""RAG-Suche: backend.search_rag.
Echte Datenbanken werden nicht berührt (temporäre Chroma)."""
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


def test_search_rag_hits(be, monkeypatch):
    seen = _fill(be, monkeypatch)
    be.collection, be._chroma_initialized = None, False   # wie nach dem Start: Suche öffnet die DB selbst
    hits = be.search_rag("three.js?")
    assert [h["source"] for h in hits] == ["doku.pdf", "chat:three.js"] and seen == ["query"]
    assert [h["text"] for h in hits] == ["three.js Kirche", "three.js Pferd"]
    assert hits[1]["type"] == "chat_import" and hits[0]["distance"] < hits[1]["distance"]

    def down(q, kind="document"):
        raise RuntimeError("Embedding nicht verfügbar")
    monkeypatch.setattr(be, "_get_embedding_strict", down)
    with pytest.raises(RuntimeError, match="Embedding nicht verfügbar"):
        be.search_rag("x")


def test_search_rag_empty_db(be):
    assert be.search_rag("irgendwas") == []
