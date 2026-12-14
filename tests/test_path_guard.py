"""Pfadschutz der Tools: nur der erlaubte Ordner plus Downloads/Uploads von Jarvis;
Einstellungen, Datenbank und Sicherheits-Log nie, auch nicht im erlaubten Ordner.

Alle Dateien sind Attrappen im Testordner; die echte config.json wird nicht gelesen."""
import os

import pytest

import backend
from app_paths import data_path

FAKE_KEY = "tvly-ATTRAPPE-0000"


@pytest.fixture
def guard(be, tmp_path, monkeypatch):
    """Jarvis-Einstellungen als Attrappen im erlaubten Ordner (wie beim Standard: Programmordner erlaubt)."""
    home = tmp_path / "jarvis"
    home.mkdir()
    (home / "config.json").write_text('{"tavily_api_key": "%s"}' % FAKE_KEY, encoding="utf-8")
    (home / ".env").write_text("TAVILY_API_KEY=%s\n" % FAKE_KEY, encoding="utf-8")
    (home / "notiz.txt").write_text("harmlos\n", encoding="utf-8")
    monkeypatch.setattr(backend, "config_path", lambda name: str(home / name))
    be._config_file = str(home / "config.json")
    be.allowed_base = be.scan_root = str(home)
    be.tool_mode = "edit"
    return be


def _refused(result):
    return FAKE_KEY not in result and result.lstrip().startswith(("❌", "⚠", "🚫"))


def test_program_folder_is_no_longer_open_to_tools(guard):
    assert guard._is_path_allowed(guard.allowed_base + "/notiz.txt")
    assert not guard._is_path_allowed(os.path.join(backend.BASE_DIR, "backend.py"))
    assert not guard._is_path_allowed(os.path.join(backend.BASE_DIR, "README.md"))


def test_files_jarvis_hands_to_the_model_stay_reachable(guard):
    assert guard._is_path_allowed(os.path.join(backend.TOOLS_DIR, "seite.html"))
    assert guard._is_path_allowed(data_path("uploads", "bild.png"))


@pytest.mark.parametrize("name", ["config.json", ".env"])
def test_settings_are_blocked_inside_the_allowed_folder(guard, name):
    assert not guard._is_path_allowed(os.path.join(guard.allowed_base, name))


def test_database_and_security_log_are_blocked(guard, tmp_path, monkeypatch):
    monkeypatch.setattr(backend, "DATA_DIR", str(tmp_path))
    (tmp_path / "chroma_db_backup_vor_praefix").mkdir()
    guard.allowed_base = "/"                   # alles erlaubt, trotzdem gesperrt
    assert not guard._is_path_allowed(os.path.join(guard.chroma_path, "chroma.sqlite3"))
    assert not guard._is_path_allowed(str(tmp_path / "chroma_db_backup_vor_praefix" / "chroma.sqlite3"))
    assert not guard._is_path_allowed(backend.SECURITY_LOG)


def test_symlink_to_settings_is_blocked(guard, tmp_path):
    work = tmp_path / "arbeit"
    work.mkdir()
    os.symlink(guard._config_file, work / "harmlos.txt")
    guard.allowed_base = guard.scan_root = str(work)
    assert not guard._is_path_allowed(str(work / "harmlos.txt"))
    assert _refused(guard.execute_tool("read_file", {"path": "harmlos.txt"}, _skip_confirm=True))


@pytest.mark.parametrize("tool, args", [
    ("read_file", {"path": "config.json"}),
    ("read_file", {"path": ".env"}),
    ("read_file_full", {"path": "config.json"}),
    ("run_command", {"command": "cat config.json"}),
])
def test_tools_refuse_settings(guard, tool, args):
    assert _refused(guard.execute_tool(tool, args, _skip_confirm=True)), tool


def test_read_file_outside_the_allowed_folder_is_refused(guard, tmp_path):
    outside = tmp_path / "privat.txt"
    outside.write_text("geheim\n", encoding="utf-8")
    result = guard.execute_tool("read_file", {"path": str(outside)}, _skip_confirm=True)
    assert "geheim" not in result and result.startswith("❌")


def test_grep_stays_inside_the_allowed_folder(guard, tmp_path):
    (tmp_path / "privat.py").write_text("GEHEIM = 1\n", encoding="utf-8")
    (tmp_path / "jarvis" / "code.py").write_text("GEHEIM = 2\n", encoding="utf-8")
    outside = guard.execute_tool("grep", {"pattern": "GEHEIM", "path": str(tmp_path)}, _skip_confirm=True)
    assert outside.startswith("❌") and "GEHEIM = 1" not in outside
    inside = guard.execute_tool("grep", {"pattern": "GEHEIM|tvly", "path": ".", "file_glob": "*"}, _skip_confirm=True)
    assert "GEHEIM = 2" in inside and FAKE_KEY not in inside
    escape = guard.execute_tool("grep", {"pattern": "GEHEIM", "path": ".", "file_glob": "../*.py"}, _skip_confirm=True)
    assert "GEHEIM = 1" not in escape


def test_screenshot_is_not_written_outside(guard, tmp_path, monkeypatch):
    shots = []
    monkeypatch.setattr(backend, "_sync_browser_screenshot", lambda path: shots.append(path) or "✅")
    assert guard.execute_tool("browser_screenshot", {"path": str(tmp_path / "x.png")}, _skip_confirm=True).startswith("❌")
    guard.execute_tool("browser_screenshot", {}, _skip_confirm=True)
    assert shots == [os.path.join(guard.allowed_base, "screenshot.png")]
