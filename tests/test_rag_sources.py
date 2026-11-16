import pytest


@pytest.fixture
def rag(be):
    col = be._init_chroma()
    assert col is not None
    emb = [0.1, 0.2, 0.3]
    col.upsert(ids=["a1", "a2", "b1", "c1"], embeddings=[emb] * 4,
               documents=["x", "y", "z", "w"],
               metadatas=[{"source": "doc.pdf"}, {"source": "doc.pdf"},
                          {"source": "notiz.txt"},
                          {"source": "ChatGPT: Reis", "type": "chat_import", "date": "2025-01-01"}])
    return be


def test_list_sources_groups_and_sorts_imports_last(rag):
    src = rag.list_rag_sources()
    assert [s["source"] for s in src] == ["doc.pdf", "notiz.txt", "ChatGPT: Reis"]
    assert src[0]["chunks"] == 2 and src[2]["type"] == "chat_import"


def test_delete_source_only_that_source(rag):
    assert rag.delete_rag_source("doc.pdf") == 2
    assert {s["source"] for s in rag.list_rag_sources()} == {"notiz.txt", "ChatGPT: Reis"}
    assert rag.delete_rag_source("gibts-nicht") == 0


def test_delete_source_requires_name(rag):
    with pytest.raises(ValueError):
        rag.delete_rag_source("")


def test_delete_chat_imports_keeps_documents(rag):
    assert rag.delete_rag_chat_imports() == 1
    assert {s["source"] for s in rag.list_rag_sources()} == {"doc.pdf", "notiz.txt"}


def test_delete_chat_imports_blocked_while_running(rag):
    rag._chat_import_status = {"running": True}
    with pytest.raises(RuntimeError):
        rag.delete_rag_chat_imports()
