"""run_python läuft in einer Sandbox: nichts vom Rechner lesen oder ändern, kein Netz.

Die Proben holen sich das Modul `os` über `random._os` an der AST-Prüfung vorbei. Geprüft wird
also die Sandbox selbst, nicht die Prüfung davor. Alle Dateien liegen in temporären Ordnern.
"""
import io
import os
import shutil
import socket
import subprocess
import sys
import time

import pytest

import chat_fakes
import code_guard
import mcp_server

needs_sandbox = pytest.mark.skipif(code_guard.run_sandboxed("print(1)")[0] != "ok",
                                   reason="bubblewrap fehlt oder darf hier keine Sandbox starten")
OS = "import random\no = random._os\n"


def run(code, **kwargs):
    return code_guard.run_sandboxed(code, **kwargs)


@needs_sandbox
def test_calculations_and_libraries_work():
    assert run("print(2 + 3)") == ("ok", "5\n")
    status, text = run("import math, numpy, pandas\n"
                       "print(int(numpy.arange(10).sum()), pandas.Series([1, 2]).sum(), math.factorial(5))")
    assert (status, text) == ("ok", "45 3 120\n"), text


@needs_sandbox
def test_error_in_the_code_is_reported():
    assert run("1 / 0") == ("error", "division by zero")
    status, text = run("x = bytearray(3000 * 1024 * 1024)")
    assert (status, text) == ("error", "MemoryError")


@needs_sandbox
def test_large_server_process_does_not_matter():
    import mmap
    with mmap.mmap(-1, 3 * 1024 ** 3):
        assert run("print(len(bytearray(200 * 1024 * 1024)))")[0] == "ok"


@needs_sandbox
@pytest.mark.parametrize("code", [
    "print(o.listdir({folder!r}))",
    "print(o.listdir({home!r}))",
    "print(o.listdir({project!r}))",
    "import pandas\nprint(pandas.read_csv({file!r}))",
    "import posix\nprint(posix.stat({file!r}))",
    "print(o.listdir('/etc/ssh'))",
])
def test_files_of_the_computer_are_invisible(tmp_path, code):
    (tmp_path / "geheim.csv").write_text("a\nGEHEIM42\n", encoding="utf-8")
    project = os.path.dirname(os.path.abspath(code_guard.__file__))
    # liegt die .venv im Projekt, ist nur ihr Pfad sichtbar, nicht der Rest des Projekts
    code = code.format(folder=str(tmp_path), home=os.path.expanduser("~"), project=project,
                       file=str(tmp_path / "geheim.csv"))
    status, text = run(OS + code)
    assert "GEHEIM42" not in text and "config.json" not in text and ".ssh" not in text
    if "listdir(" in code and status == "ok":
        assert set(eval(text)) <= _path_parts(), text
    else:
        assert status == "error", text


def _path_parts():
    """Ordnernamen auf dem Weg zum Interpreter: Sie existieren in der Sandbox als sonst leere Ordner."""
    return {part for d in code_guard._python_dirs() for part in d.split(os.sep) if part}


@needs_sandbox
@pytest.mark.parametrize("code", [
    "o.write(o.open({target!r}, o.O_WRONLY | o.O_CREAT), b'x')",
    "o.write(o.open('/tmp/neu', o.O_WRONLY | o.O_CREAT), b'x')",
    "o.write(o.open('/dev/shm/neu', o.O_WRONLY | o.O_CREAT), b'x')",
    "o.write(o.open('/neu', o.O_WRONLY | o.O_CREAT), b'x')",
    "o.write(o.open('/sandbox/code_guard.py', o.O_WRONLY), b'x')",
    "o.write(o.open(o.__file__, o.O_WRONLY | o.O_APPEND), b'x')",
    "o.remove({victim!r})",
    "import numpy\nnumpy.savetxt({target!r}, [1])",
    "import sqlite3\nsqlite3.connect({target!r}).execute('create table t(a)')",
    "import zipfile\nzipfile.ZipFile({target!r}, 'w').close()",
])
def test_nothing_can_be_written_or_deleted(tmp_path, code):
    victim = tmp_path / "bleibt.txt"
    victim.write_text("wichtig", encoding="utf-8")
    status, text = run(OS + code.format(target=str(tmp_path / "neu"), victim=str(victim)))
    assert status == "error", text
    assert victim.read_text(encoding="utf-8") == "wichtig" and not (tmp_path / "neu").exists()


@needs_sandbox
def test_shell_commands_stay_inside(tmp_path):
    status, text = run(OS + f"print(o.system('echo x > {tmp_path}/cmd.txt') != 0)")
    assert (status, text) == ("ok", "True\n") and not (tmp_path / "cmd.txt").exists()


@needs_sandbox
def test_no_network_not_even_local():
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        server.settimeout(0.5)
        port = server.getsockname()[1]
        status, text = run(f"import pandas\npandas.read_csv('http://127.0.0.1:{port}/x.csv')")
        assert status == "error", text
        with pytest.raises(socket.timeout):
            server.accept()


@needs_sandbox
def test_no_environment_variables(monkeypatch):
    monkeypatch.setenv("JARVIS_TEST_TOKEN", "GEHEIM42")
    status, text = run(OS + "print(dict(o.environ))\n"
                       "for pid in o.listdir('/proc'):\n"
                       "    if pid.isdigit():\n"
                       "        f = o.open('/proc/' + pid + '/environ', o.O_RDONLY)\n"
                       "        print(o.read(f, 10000))")
    assert status == "ok" and "GEHEIM42" not in text, text


@needs_sandbox
def test_other_processes_are_invisible():
    status, text = run(OS + f"o.kill({os.getpid()}, 0)")
    assert status == "error" and "No such process" in text


def _running(marker):
    """Prozesse, die genau `sleep <marker>` sind (nicht solche, die den Text nur irgendwo enthalten)."""
    found = []
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                if f.read() == f"sleep\0{marker}\0".encode():
                    found.append(pid)
        except OSError:
            pass
    return found


@needs_sandbox
def test_timeout_leaves_no_process_behind():
    marker = "91.75"
    code = OS + f"o.spawnv(o.P_NOWAIT, '/usr/bin/sleep', ['sleep', '{marker}'])\nwhile True: pass"
    assert run(code, timeout=2) == ("timeout", "")
    time.sleep(0.5)
    assert _running(marker) == []


@needs_sandbox
def test_number_of_processes_is_limited():
    status, text = run(OS + "n = 0\ntry:\n    while n < 300:\n"
                       "        o.spawnv(o.P_NOWAIT, '/usr/bin/sleep', ['sleep', '2'])\n        n += 1\n"
                       "except OSError:\n    pass\nprint(n)")
    assert status == "ok" and 0 < int(text) < 100, text


@needs_sandbox
def test_is_stopped_first_when_memory_runs_out():
    status, text = run(OS + "print(o.read(o.open('/proc/self/oom_score_adj', o.O_RDONLY), 10))")
    assert (status, text.strip()) == ("ok", "b'1000\\n'"), text


@needs_sandbox
@pytest.mark.parametrize("command", ["unshare -Urm true", "unshare -U true", "unshare -m true",
                                     "unshare -n true", "nsenter -t 1 -U true"])
def test_no_new_namespaces(command):
    status, text = run(OS + f"print(o.system('{command} 2>/dev/null') != 0)")
    assert (status, text.strip()) == ("ok", "True"), text


@needs_sandbox
def test_cannot_mount_a_writable_drive():
    probe = "unshare -Urm sh -c \\\"mount -t tmpfs x /dev && touch /dev/probe\\\"; test -e /dev/probe"
    status, text = run(OS + f'print(o.system("{probe}") != 0)')
    assert status == "ok" and text.strip().endswith("True"), text


@needs_sandbox
def test_threads_and_processes_still_work():
    status, text = run(OS + "from concurrent.futures import ThreadPoolExecutor\n"
                       "print(sum(ThreadPoolExecutor(4).map(abs, range(20))), o.system('sh -c true'))")
    assert (status, text.strip()) == ("ok", "190 0"), text


def test_without_filter_nothing_runs(monkeypatch, capfdbinary):
    def fail():
        raise OSError("kein Filter")

    monkeypatch.setattr(code_guard, "forbid_new_namespaces", fail)
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"print('lief trotzdem')")))
    assert code_guard.sandbox_child() == code_guard._NO_SANDBOX
    out = capfdbinary.readouterr().out
    assert b"Kein Code" in out and b"lief trotzdem" not in out


@needs_sandbox
def test_output_written_directly_is_limited_too():
    status, text = run(OS + "o.write(1, b'x' * 900_000)")
    assert status == "ok" and len(text) < code_guard.OUTPUT_LIMIT + 40, (status, len(text))


@needs_sandbox
def test_output_is_limited():
    status, text = run("print('x' * 5_000_000)")
    assert status == "ok" and len(text) < code_guard.OUTPUT_LIMIT + 100
    status, text = run(OS + "for i in range(100000):\n    o.write(1, b'x' * 1000)")
    assert status == "error" and len(text) <= 4 * code_guard.OUTPUT_LIMIT + 100


def test_without_bubblewrap_nothing_runs(monkeypatch):
    monkeypatch.setattr(code_guard.shutil, "which", lambda name: None)
    monkeypatch.setattr(code_guard.subprocess, "run", lambda *a, **k: pytest.fail("darf nichts starten"))
    status, message = code_guard.execute("print(1)")
    assert status == "unavailable" and "bubblewrap" in message


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="nur Linux")
def test_sandbox_that_cannot_start_is_reported(tmp_path, monkeypatch):
    fake = tmp_path / "bwrap"
    fake.write_text("#!/bin/sh\necho 'bwrap: setting up uid map: Permission denied' >&2\nexit 1\n", encoding="utf-8")
    fake.chmod(0o755)
    monkeypatch.setattr(code_guard.shutil, "which", lambda name: str(fake))
    status, message = code_guard.execute("print(1)")
    assert status == "unavailable" and "uid map" in message and "Kein Code ausgeführt" in message


@needs_sandbox
@pytest.mark.parametrize("caller", ["chat", "mcp"])
def test_chat_and_mcp_use_the_sandbox(tmp_path, monkeypatch, caller):
    if caller == "chat":
        be, _ = chat_fakes.make_backend(tmp_path, monkeypatch, [])
        call = lambda code: be.execute_tool("run_python", {"code": code})
    else:
        monkeypatch.setattr(mcp_server, "_record_tool_call", lambda *a, **k: None)
        call = mcp_server.run_python
    victim = tmp_path / "bleibt.txt"
    victim.write_text("wichtig", encoding="utf-8")
    assert "Output:\n4" in call("print(2 + 2)")
    assert call(OS + f"o.remove({str(victim)!r})").startswith("❌")
    assert victim.exists()
    assert "blockiert" in call("import os")
