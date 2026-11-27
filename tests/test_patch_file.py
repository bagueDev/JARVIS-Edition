"""patch_file: Suchen/Ersetzen (auch mehrzeilig), Zeilenbereiche und keine stillen Datenverluste."""
import os

import pytest

import backend


@pytest.fixture
def be(tmp_path):
    obj = backend.LLMBackend.__new__(backend.LLMBackend)
    obj.tool_mode = "edit"
    obj.allowed_base = str(tmp_path)
    obj.scan_root = str(tmp_path)
    obj._pending_confirms = {}
    obj._config_file = str(tmp_path / "config.json")
    return obj


def run(be, tmp_path, before, **args):
    path = tmp_path / "a.js"
    path.write_bytes(before.encode())
    result = be.execute_tool("patch_file", {"path": str(path), **args})
    return result, path.read_bytes().decode()


@pytest.mark.parametrize("line", [
    "import x from '../utils.js'", "a = 1; delete obj.key", "// the format is", "x | del(y)",
])
def test_code_is_accepted_as_search_text(be, tmp_path, line):
    result, after = run(be, tmp_path, line + "\n", search_text=line, new_content="ok")
    assert result.startswith("✅") and after == "ok\n", result


def test_multiline_search(be, tmp_path):
    result, after = run(be, tmp_path, "a\nif (x) {\n  y();\n}\nb\n",
                        search_text="if (x) {\n  y();\n}", new_content="z();")
    assert result.startswith("✅ Zeile 2") and after == "a\nz();\nb\n", result
    _, after = run(be, tmp_path, "a\nb\nc\n", search_text="b\n", new_content="")
    assert after == "a\nc\n"


def test_first_or_all(be, tmp_path):
    result, after = run(be, tmp_path, "x x\nx\n", search_text="x", new_content="y")
    assert after == "y x\nx\n" and "2 weitere" in result
    _, after = run(be, tmp_path, "x x\nx\n", search_text="x", new_content="y", replace_all=True)
    assert after == "y y\ny\n"
    _, after = run(be, tmp_path, "x x\nx\n", search_text="x", new_content="y", replace_all="false")
    assert after == "y x\nx\n"


def test_delete_lines(be, tmp_path):
    result, after = run(be, tmp_path, "}\nlog(1)\n}\nlog(2)\n", search_text="log", new_content="")
    assert after == "}\n}\nlog(2)\n" and "1 weitere" in result
    _, after = run(be, tmp_path, "log(1)\n}\nlog(2)\n", search_text="log", new_content="", replace_all=True)
    assert after == "}\n"


def test_line_ranges(be, tmp_path):
    _, after = run(be, tmp_path, "1\n2\n3\n", start_line=2, end_line=2, new_content="zwei")
    assert after == "1\nzwei\n3\n"
    _, after = run(be, tmp_path, "1\n2\n3\n", start_line="2", end_line="3", new_content="")
    assert after == "1\n"
    _, after = run(be, tmp_path, "1", start_line=2, end_line=2, new_content="2")
    assert after == "1\n2\n"


@pytest.mark.parametrize("args", [
    {"search_text": "1"},                                   # new_content vergessen
    {"start_line": 2, "new_content": "x"},                  # end_line vergessen
    {"start_line": 3, "end_line": 2, "new_content": "x"},
    {"start_line": 9, "end_line": 9, "new_content": "x"},
    {"search_text": "fehlt", "new_content": "x"},
    {"new_content": ""},
    {"search_text": "1", "new_content": "rm -rf /"},        # Inhaltsfilter gilt weiter
])
def test_bad_calls_change_nothing(be, tmp_path, args):
    result, after = run(be, tmp_path, "1\n2\n3\n", **args)
    assert result.startswith("❌") and after == "1\n2\n3\n", result
    assert not os.path.exists(tmp_path / ".backups")


def test_windows_line_endings_and_backup(be, tmp_path):
    result, after = run(be, tmp_path, "a\r\nb\r\nc\r\n", search_text="a\nb", new_content="A\nB")
    assert result.startswith("✅") and after == "A\r\nB\r\nc\r\n", result
    backups = os.listdir(tmp_path / ".backups")
    assert len(backups) == 1
    assert (tmp_path / ".backups" / backups[0]).read_bytes() == b"a\r\nb\r\nc\r\n"


# ---------- MCP-Server (nur Zeilenbereiche) ----------

@pytest.fixture
def mcp_patch(tmp_path, monkeypatch):
    import mcp_server
    monkeypatch.setattr(mcp_server, "is_path_allowed", lambda p: str(p).startswith(str(tmp_path)))
    monkeypatch.setattr(mcp_server, "_record_tool_call", lambda *a, **k: None)

    def call(before, **args):
        path = tmp_path / "a.txt"
        path.write_bytes(before.encode())
        result = mcp_server.patch_file(path=str(path), **args)
        return result, path.read_bytes().decode()
    return call


@pytest.mark.parametrize("args", [
    {},
    {"new_content": "x"},
    {"start_line": 2, "new_content": "x"},
    {"end_line": 2, "new_content": "x"},
    {"start_line": 2, "end_line": 2},
    {"start_line": 3, "end_line": 2, "new_content": "x"},
    {"start_line": 0, "end_line": 1, "new_content": "x"},
    {"start_line": 9, "end_line": 9, "new_content": "x"},
])
def test_mcp_incomplete_calls_change_nothing(mcp_patch, tmp_path, args):
    result, after = mcp_patch("1\n2\n3\n", **args)
    assert result.startswith("❌") and after == "1\n2\n3\n", result
    assert os.listdir(tmp_path) == ["a.txt"]


def test_mcp_replace_delete_append(mcp_patch):
    assert mcp_patch("1\n2\n3\n", start_line=2, end_line=2, new_content="zwei")[1] == "1\nzwei\n3\n"
    assert mcp_patch("1\n2\n3\n", start_line=1, end_line=2, new_content="")[1] == "3\n"
    assert mcp_patch("1", start_line=2, end_line=2, new_content="2")[1] == "1\n2\n"
    assert mcp_patch("1\n2\n", start_line=1, end_line=1, base64_content="eAo=")[1] == "x\n2\n"
    assert mcp_patch("a\r\nb\r\n", start_line=2, end_line=2, new_content="B")[1] == "a\r\nB\r\n"


def test_mcp_keeps_every_backup(mcp_patch, tmp_path):
    for text in ("x", "y"):
        mcp_patch("1\n", start_line=1, end_line=1, new_content=text)
    assert len([f for f in os.listdir(tmp_path) if ".bak_" in f]) == 2
