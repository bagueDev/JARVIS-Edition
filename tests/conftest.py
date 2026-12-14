"""Gemeinsame Fixtures. Alle Tests laufen mit temporären Ordnern - echte Chats, RAG und config.json
werden weder gelesen noch verändert."""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


@pytest.fixture(autouse=True)
def _keine_echten_logs(tmp_path, monkeypatch):
    """Sicherheits-Log und llama-server-Log der echten Installation bleiben unberührt."""
    import backend
    monkeypatch.setattr(backend, "SECURITY_LOG", str(tmp_path / "security.log"))
    if "server" in sys.modules:
        monkeypatch.setattr(sys.modules["server"], "LLAMA_LOG", str(tmp_path / "llama_server.log"))


@pytest.fixture
def be(tmp_path, monkeypatch):
    """LLMBackend mit temporärem Chat- und Chroma-Ordner."""
    import backend
    chats = tmp_path / "saved_chats"
    chats.mkdir()
    monkeypatch.setattr(backend, "CHAT_DIR", str(chats))
    monkeypatch.setattr(backend, "TOOLS_DIR", str(chats / "downloads"))
    b = backend.LLMBackend()
    b.chroma_path = str(tmp_path / "chroma_db")
    b._chroma_initialized = False
    b.collection = None
    return b
