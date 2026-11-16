import pytest

import backend


class FakeResp:
    def __init__(self, status=200, payload=None):
        self.status_code = status
        self._p = payload or {}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self._p


def _be():
    b = backend.LLMBackend.__new__(backend.LLMBackend)
    b.embed_model = "nomic-embed-text"
    return b


def test_batches_split_by_batch_size(monkeypatch):
    calls = []

    def post(url, json=None, timeout=None):
        calls.append(json["input"])
        return FakeResp(payload={"embeddings": [[1.0, 0.0]] * len(json["input"])})

    monkeypatch.setattr(backend.requests, "post", post)
    out = _be()._get_embeddings_strict([f"t{i}" for i in range(35)], batch_size=16)
    assert len(out) == 35
    assert [len(c) for c in calls] == [16, 16, 3]


def test_empty_input_makes_no_request(monkeypatch):
    monkeypatch.setattr(backend.requests, "post", lambda *a, **k: pytest.fail("kein Request erwartet"))
    assert _be()._get_embeddings_strict([]) == []


def test_old_ollama_404_falls_back_to_single(monkeypatch):
    def post(url, json=None, timeout=None):
        if url.endswith("/api/embed"):
            return FakeResp(404)
        return FakeResp(payload={"embedding": [0.5, 0.5]})

    monkeypatch.setattr(backend.requests, "post", post)
    assert _be()._get_embeddings_strict(["a", "b"]) == [[0.5, 0.5], [0.5, 0.5]]


@pytest.mark.parametrize("payload", [{"embeddings": []}, {"embeddings": [[1.0]]}, {"embeddings": [[0.0, 0.0], [1.0, 1.0]]}])
def test_wrong_count_or_zero_vector_raises(monkeypatch, payload):
    monkeypatch.setattr(backend.requests, "post", lambda *a, **k: FakeResp(payload=payload))
    with pytest.raises(RuntimeError):
        _be()._get_embeddings_strict(["a", "b"])


def test_connection_error_raises_not_zero_vector(monkeypatch):
    def post(*a, **k):
        raise ConnectionError("down")

    monkeypatch.setattr(backend.requests, "post", post)
    with pytest.raises(RuntimeError, match="Embedding nicht verfügbar"):
        _be()._get_embeddings_strict(["a"])


def test_import_uses_one_batch_per_conversation(be, monkeypatch):
    seen = []
    monkeypatch.setattr(be, "_get_embeddings_strict", lambda texts, **k: (seen.append(len(texts)), [[1.0, 0.5, 0.2]] * len(texts))[1])
    convs = [{"id": "c1", "title": "T", "date": "2025-01-01", "text": "User: " + "Wort " * 2000}]
    be._chat_import_status = {"running": True, "provider": "ChatGPT", "total": 1, "done": 0, "chunks": 0, "skipped": 0, "error": "", "finished": False}
    be._run_chat_import("ChatGPT", convs)
    st = be.chat_import_status()
    assert st["error"] == "" and st["done"] == 1 and st["chunks"] == seen[0] > 1
    assert be.list_rag_sources()[0]["chunks"] == seen[0]
