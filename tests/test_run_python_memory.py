"""Das Speicherlimit von run_python gilt zusätzlich zu dem, was der Server schon belegt."""
import mmap
import sys

import pytest

import chat_fakes
import mcp_server

pytestmark = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Speicherlimit nur unter Linux")

NORMAL = "x = bytearray(200 * 1024 * 1024)\nprint(len(x))"
TOO_BIG = "x = bytearray(3000 * 1024 * 1024)\nprint(len(x))"


@pytest.fixture
def big_server():
    """Belegt Adressraum wie ein Server mit geladenen Bibliotheken (ohne echten Speicher zu füllen)."""
    reserved = mmap.mmap(-1, 3 * 1024 ** 3)
    yield
    reserved.close()


@pytest.fixture(params=["chat", "mcp"])
def run_python(request, tmp_path, monkeypatch):
    if request.param == "chat":
        be, _ = chat_fakes.make_backend(tmp_path, monkeypatch, [])
        return lambda code: be.execute_tool("run_python", {"code": code})
    monkeypatch.setattr(mcp_server, "_record_tool_call", lambda *a, **k: None)
    return mcp_server.run_python


def test_normal_calculation_works_in_a_big_server(big_server, run_python):
    assert str(200 * 1024 * 1024) in run_python(NORMAL)


def test_limit_still_applies_and_is_named(big_server, run_python):
    assert "MemoryError" in run_python(TOO_BIG)
