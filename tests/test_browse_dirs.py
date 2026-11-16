"""Ordner-Browser-Endpunkt /api/browse-dirs (nur Unterordner, keine Dateien, keine versteckten)."""
import os

import pytest

pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture
def client(monkeypatch, tmp_path):
    import server
    # echte config.json nie lesen: Standardordner = leeres tmp-Verzeichnis
    monkeypatch.setattr(server, "load_config", lambda: {"model_dir": str(tmp_path)})
    # Anfragen von Localhost mit Host "localhost", sonst blockt der Zugriffsschutz (IP "testclient", Host "testserver")
    return TestClient(server.app, base_url="http://localhost", client=("127.0.0.1", 50000))


def _tree(tmp_path):
    (tmp_path / "b_models").mkdir()
    (tmp_path / "A_models").mkdir()
    (tmp_path / ".hidden").mkdir()
    (tmp_path / "datei.txt").write_text("x")
    (tmp_path / "m1.gguf").write_text("x")
    (tmp_path / "M2.GGUF").write_text("x")


def test_lists_only_visible_dirs_sorted(client, tmp_path):
    _tree(tmp_path)
    d = client.get("/api/browse-dirs", params={"path": str(tmp_path)}).json()
    assert d["path"] == os.path.realpath(tmp_path)
    assert d["dirs"] == ["A_models", "b_models"]        # sortiert ohne Beachtung der Gross-/Kleinschreibung
    assert d["gguf_count"] == 2                          # .gguf case-insensitive gezaehlt
    assert d["error"] is None
    assert d["parent"] == os.path.dirname(os.path.realpath(tmp_path))


def test_default_uses_configured_model_dir(client, tmp_path):
    _tree(tmp_path)
    d = client.get("/api/browse-dirs").json()
    assert d["path"] == os.path.realpath(tmp_path)


def test_nonexistent_path_falls_back_to_existing_parent(client, tmp_path):
    _tree(tmp_path)
    d = client.get("/api/browse-dirs", params={"path": str(tmp_path / "b_models" / "gibtsnicht")}).json()
    assert d["path"] == os.path.realpath(tmp_path / "b_models")


def test_file_path_falls_back_to_its_folder(client, tmp_path):
    _tree(tmp_path)
    d = client.get("/api/browse-dirs", params={"path": str(tmp_path / "datei.txt")}).json()
    assert d["path"] == os.path.realpath(tmp_path)


def test_root_has_no_parent(client):
    d = client.get("/api/browse-dirs", params={"path": "/"}).json()
    assert d["path"] == "/" and d["parent"] is None


@pytest.mark.skipif(os.geteuid() == 0, reason="root darf alles lesen")
def test_unreadable_dir_reports_error(client, tmp_path):
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0)
    try:
        d = client.get("/api/browse-dirs", params={"path": str(locked)}).json()
    finally:
        locked.chmod(0o700)
    assert d["dirs"] == [] and d["error"]


def test_foreign_ip_is_blocked_by_access_guard(monkeypatch, tmp_path):
    import server
    monkeypatch.setattr(server, "load_config", lambda: {})
    foreign = TestClient(server.app, base_url="http://localhost", client=("8.8.8.8", 50000))
    assert foreign.get("/api/browse-dirs").status_code == 403
