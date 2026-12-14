"""llama-server-Pfad: Suche in üblichen Ordnern, Prüfung eines eingetragenen Pfads und Endpunkte im Setup.

Alles mit Attrappen im tmp-Ordner; die echte config.json und der echte llama.cpp-Build bleiben unberührt.
"""
import os

import pytest

import server

VERSION_SCRIPT = "#!/bin/sh\necho 'version: 9999 (abc1234)' >&2\necho 'built with cc for x86_64-linux-gnu' >&2\n"


def fake_binary(path, script=VERSION_SCRIPT):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(script)
    path.chmod(0o755)
    return path


@pytest.fixture
def cfg(monkeypatch, tmp_path):
    """Config im Speicher, leeres Home, kein llama-server im PATH oder Programmordner."""
    data = {}
    monkeypatch.setattr(server, "load_config", lambda: dict(data))
    monkeypatch.setattr(server, "save_config", lambda d: data.update(d))
    monkeypatch.delenv("LLAMA_SERVER_PATH", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setattr(server.shutil, "which", lambda name: None)
    monkeypatch.setattr(server, "LLAMA_SEARCH_GLOBS", ("~/llama.cpp*/build*/bin/llama-server",
                                                       "~/*/llama.cpp*/build*/bin/llama-server"))
    monkeypatch.setattr(server, "PROGRAM_DIR", str(tmp_path / "programm"))   # ein Build im echten Ordner zählt nicht
    return data


def test_finds_build_in_home(cfg, tmp_path):
    old = fake_binary(tmp_path / "home" / "llama.cpp" / "build" / "bin" / "llama-server")
    new = fake_binary(tmp_path / "home" / "src" / "llama.cpp-neu" / "build-cuda" / "bin" / "llama-server")
    os.utime(old, (1, 1))
    assert server.resolve_llama_server_path() == str(new)        # neuester Build zuerst


def test_configured_path_wins(cfg, tmp_path):
    fake_binary(tmp_path / "home" / "llama.cpp" / "build" / "bin" / "llama-server")
    mine = fake_binary(tmp_path / "anderswo" / "llama-server")
    cfg["llama_server"] = str(mine)
    assert server.resolve_llama_server_path() == str(mine)


def test_nothing_found(cfg):
    assert not os.path.exists(server.resolve_llama_server_path())


def test_check_accepts_file_and_folder(tmp_path):
    binary = fake_binary(tmp_path / "llama.cpp" / "build" / "bin" / "llama-server")
    assert server.check_llama_server_binary(str(binary)) == (str(binary), "9999 (abc1234)")
    assert server.check_llama_server_binary(str(tmp_path / "llama.cpp"))[0] == str(binary)
    assert server.check_llama_server_binary(str(tmp_path / "llama.cpp" / "build" / "bin"))[0] == str(binary)


@pytest.mark.parametrize("make, message", [
    (lambda t: fake_binary(t / "bash"), "Datei llama-server"),                 # falscher Name: kein beliebiges Programm
    (lambda t: t / "fehlt" / "llama-server", "nicht gefunden"),
    (lambda t: (fake_binary(t / "llama-server").chmod(0o644), t / "llama-server")[1], "nicht ausführbar"),
    (lambda t: fake_binary(t / "llama-server", "#!/bin/sh\necho hallo\n"), "kein llama-server"),
])
def test_check_rejects(tmp_path, make, message):
    with pytest.raises(ValueError, match=message):
        server.check_llama_server_binary(str(make(tmp_path)))


def test_endpoints(cfg, tmp_path):
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    client = TestClient(server.app, base_url="http://localhost", client=("127.0.0.1", 50000))

    d = client.get("/api/llama-server-path").json()
    assert d["found"] is False and d["configured"] == ""

    # Speicher-Prognose sagt dann, was zu tun ist, statt „älterer Build?“
    model = tmp_path / "m.gguf"
    model.write_bytes(b"x")
    d = client.post("/api/fit-check", data={"model": "m.gguf", "folder": str(tmp_path)}).json()
    assert d["available"] is False and "llama-server nicht gefunden" in d["reason"]

    binary = fake_binary(tmp_path / "llama.cpp" / "build" / "bin" / "llama-server")
    fake_binary(binary.parent / "llama-fit-params")
    d = client.post("/api/llama-server-path", data={"path": str(tmp_path / "llama.cpp")}).json()
    assert d["success"] is True and "9999" in d["message"]
    assert cfg["llama_server"] == str(binary)
    assert d["found"] is True and d["resolved"] == str(binary) and d["fit_params"] is True

    d = client.post("/api/llama-server-path", data={"path": "/bin/sh"}).json()
    assert d["success"] is False and cfg["llama_server"] == str(binary)    # Fehler ändert nichts

    d = client.post("/api/llama-server-path", data={"path": ""}).json()
    assert d["success"] is True and cfg["llama_server"] is None


def test_none_in_config_is_valid():
    cleaned, warnings = server.validate_config({"llama_server": None})
    assert warnings == [] and cleaned.get("llama_server") is None


def test_browse_dirs_llama_mode(cfg, tmp_path):
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    client = TestClient(server.app, base_url="http://localhost", client=("127.0.0.1", 50000))
    bin_dir = tmp_path / "home" / "llama.cpp" / "build" / "bin"
    fake_binary(bin_dir / "llama-server")
    fake_binary(bin_dir / "llama-cli")                              # andere Programme nicht anbieten
    (bin_dir / "llama-server.txt").write_text("keine Programmdatei")  # nicht ausführbar
    (bin_dir / "unterordner").mkdir()

    d = client.get("/api/browse-dirs", params={"llama": "true"}).json()   # ohne Pfad: beim gefundenen Build
    assert d["path"] == str(bin_dir) and d["llama_servers"] == ["llama-server"] and d["dirs"] == ["unterordner"]

    d = client.get("/api/browse-dirs", params={"llama": "true", "path": str(bin_dir / "llama-server")}).json()
    assert d["path"] == str(bin_dir)                                # eingetragene Datei: ihr Ordner

    d = client.get("/api/browse-dirs", params={"path": str(bin_dir)}).json()
    assert "llama_servers" not in d                                 # Modell-Ordner-Dialog bleibt wie er war
