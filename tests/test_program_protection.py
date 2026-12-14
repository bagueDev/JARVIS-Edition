"""Jarvis' eigene Programmdateien: lesen ja, schreiben/ändern/löschen nie, auch wenn ein übergeordneter
Ordner (z. B. das Home) freigegeben ist. Dazu: neuer Standard-Arbeitsordner statt des Programmordners.

Der Programmordner ist hier ein nachgebauter Ordner im Testordner; echte Dateien werden nicht angefasst."""
import os

import pytest

import backend

CODE = "SCHUTZ = True\n"


@pytest.fixture
def prog(be, tmp_path, monkeypatch):
    """Home (erlaubt) mit Jarvis-Programmordner darin, wie bei einem Klon unter ~/JARVIS-Edition."""
    home = tmp_path / "home"
    program = home / "JARVIS-Edition"
    for sub in ("static", "arbeit", "tools", "uploads"):
        (program / sub).mkdir(parents=True)
    (program / "backend.py").write_text(CODE, encoding="utf-8")
    (program / "static" / "index.html").write_text("<html></html>", encoding="utf-8")
    monkeypatch.setattr(backend, "APP_DIR", str(program))
    monkeypatch.setattr(backend, "TOOLS_DIR", str(program / "tools"))
    monkeypatch.setattr(backend, "data_path", lambda *parts: os.path.join(str(program), *parts))
    be.allowed_base = be.scan_root = str(home)
    be.tool_mode = "edit"
    monkeypatch.setattr(be, "_confirm_enabled", lambda: False)
    be.program = program
    return be


def _unchanged(prog):
    return (prog.program / "backend.py").read_text(encoding="utf-8") == CODE


def test_reading_own_code_stays_allowed(prog):
    path = str(prog.program / "backend.py")
    assert prog._is_path_allowed(path) and not prog._is_write_allowed(path)
    assert "SCHUTZ" in prog.execute_tool("read_file", {"path": path})


def test_folders_jarvis_writes_to_stay_writable(prog):
    for sub in ("arbeit", "tools", "uploads"):
        assert prog._is_write_allowed(str(prog.program / sub / "x.txt"))
    assert prog._is_write_allowed(str(prog.program.parent / "eigenes_projekt" / "x.py"))   # Rest vom Home


@pytest.mark.parametrize("tool, args", [
    ("write_file", {"path": "JARVIS-Edition/backend.py", "content": "SCHUTZ = False\n"}),
    ("patch_file", {"path": "JARVIS-Edition/backend.py", "old_content": "True", "new_content": "False"}),
    ("append_to_file", {"path": "JARVIS-Edition/backend.py", "content": "SCHUTZ = False\n"}),
    ("delete_file", {"path": "JARVIS-Edition/backend.py"}),
    ("write_file", {"path": "JARVIS-Edition/static/index.html", "content": "<script>x</script>"}),
    ("create_directory", {"path": "JARVIS-Edition/static/neu"}),
    ("download_file", {"filename": "JARVIS-Edition/static/neu.js", "content": "x"}),
])
def test_writing_own_code_is_refused(prog, tool, args):
    result = prog.execute_tool(tool, dict(args))
    assert result.startswith("❌") and ("schreibgeschützt" in result or "nicht beschreibbar" in result), result
    assert _unchanged(prog)
    assert not (prog.program / "static" / "neu").exists() and not (prog.program / "static" / "neu.js").exists()
    assert (prog.program / "static" / "index.html").read_text(encoding="utf-8") == "<html></html>"


def test_absolute_path_and_symlink_are_refused(prog):
    assert prog.execute_tool("write_file", {"path": str(prog.program / "backend.py"), "content": "x"}).startswith("❌")
    link = prog.program.parent / "verweis.py"
    link.symlink_to(prog.program / "backend.py")
    assert prog.execute_tool("write_file", {"path": str(link), "content": "x"}).startswith("❌")
    assert _unchanged(prog)


def test_run_command_cannot_delete_own_code(prog):
    result = prog.execute_tool("run_command", {"command": "rm JARVIS-Edition/backend.py"})
    assert result.startswith("❌") and _unchanged(prog)
    assert "backend.py" in prog.execute_tool("run_command", {"command": "ls JARVIS-Edition"})   # lesen geht


def test_refused_write_needs_no_confirmation(prog, monkeypatch):
    monkeypatch.setattr(prog, "_confirm_enabled", lambda: True)
    assert not prog._needs_confirm("write_file", {"path": "JARVIS-Edition/backend.py", "content": "x"})
    assert prog._needs_confirm("write_file", {"path": "projekt/x.py", "content": "x"})


def test_writing_in_work_folder_still_works(prog):
    result = prog.execute_tool("write_file", {"path": "JARVIS-Edition/arbeit/notiz.txt", "content": "hallo"})
    assert not result.startswith("❌"), result
    assert (prog.program / "arbeit" / "notiz.txt").read_text(encoding="utf-8") == "hallo"


def test_default_work_folder_is_not_the_program_folder(tmp_path, monkeypatch):
    """Ohne Eintrag in config.json: eigener Ordner "arbeit" statt des Programmordners, wird angelegt."""
    monkeypatch.setattr(backend, "config_path", lambda name: str(tmp_path / "leer" / name))
    monkeypatch.setattr(backend, "data_path", lambda *parts: os.path.join(str(tmp_path / "daten"), *parts))
    be = backend.LLMBackend()
    assert be.allowed_base == str(tmp_path / "daten" / "arbeit")
    assert os.path.isdir(be.allowed_base)


def test_configured_folder_creates_no_work_folder(tmp_path, monkeypatch):
    (tmp_path / "conf").mkdir()
    (tmp_path / "conf" / "config.json").write_text('{"allowed_base": "%s"}' % tmp_path, encoding="utf-8")
    monkeypatch.setattr(backend, "config_path", lambda name: str(tmp_path / "conf" / name))
    monkeypatch.setattr(backend, "data_path", lambda *parts: os.path.join(str(tmp_path / "daten"), *parts))
    be = backend.LLMBackend()
    assert be.allowed_base == str(tmp_path)
    assert not (tmp_path / "daten" / "arbeit").exists()
