from config_schema import validate_config


def test_valid_config_unchanged():
    raw = {"context": 4096, "compact_pct": 50, "kokoro_url": "http://127.0.0.1:7865", "custom_key": "x"}
    cleaned, warnings = validate_config(raw)
    assert warnings == []
    assert cleaned["context"] == 4096 and cleaned["custom_key"] == "x"


def test_bad_value_dropped_rest_kept():
    cleaned, warnings = validate_config({"context": 10, "batch_size": 256})
    assert "context" not in cleaned
    assert cleaned["batch_size"] == 256
    assert any("context" in w for w in warnings)


def test_string_number_coerced():
    cleaned, _ = validate_config({"context": "32768"})
    assert cleaned["context"] == 32768


def test_template_and_url_validated():
    cleaned, warnings = validate_config({"chat_template": "foo", "kokoro_url": "ftp://x"})
    assert "chat_template" not in cleaned and "kokoro_url" not in cleaned
    assert len(warnings) == 2


def test_api_key_never_in_warnings():
    _, warnings = validate_config({"tavily_api_key": 123456789, "context": 1})
    assert not any("123456789" in w for w in warnings)


def test_access_keys_accepted():
    cleaned, warnings = validate_config({"allowed_ips": ["10.0.0.0/8"], "allowed_hosts": ["a"], "allowed_origins": []})
    assert warnings == [] and cleaned["allowed_ips"] == ["10.0.0.0/8"]


def test_non_dict_never_raises():
    cleaned, warnings = validate_config(["nope"])
    assert cleaned == {} and warnings


def test_chat_template_default_is_kept():
    """"default" (Vorlage aus dem GGUF) muss gespeichert bleiben, sonst fällt der Start auf Qwen zurück."""
    cleaned, warnings = validate_config({"chat_template": "default"})
    assert cleaned["chat_template"] == "default" and not warnings


def test_launch_uses_chosen_template(tmp_path, monkeypatch):
    """"Default" startet mit --jinja, auch wenn vorher Qwen gespeichert war; ohne Angabe gilt die gespeicherte Wahl."""
    import pytest
    pytest.importorskip("httpx")
    import subprocess
    import requests
    from fastapi.testclient import TestClient
    import server
    (tmp_path / "glm.gguf").write_bytes(b"x")
    cfg = {"chat_template": "qwen"}
    monkeypatch.setattr(server, "load_config", lambda: dict(cfg))
    monkeypatch.setattr(server, "save_config", lambda d: cfg.update(d))
    monkeypatch.setattr(requests, "get", lambda *a, **k: (_ for _ in ()).throw(requests.ConnectionError()))
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, "", ""))
    cmds = []

    def fake_popen(cmd, *a, **k):
        cmds.append(cmd)
        raise RuntimeError("nicht wirklich starten")
    monkeypatch.setattr(subprocess, "Popen", fake_popen)
    monkeypatch.setattr(server, "resolve_llama_server_path", lambda: str(tmp_path / "glm.gguf"))
    client = TestClient(server.app, base_url="http://localhost", client=("127.0.0.1", 50000))
    for choice in ("default", None):
        data = {"model": "glm.gguf", "folder": str(tmp_path)}
        if choice:
            data["chat_template"] = choice
        client.post("/api/launch-server", data=data)
    assert len(cmds) == 2
    assert "--jinja" in cmds[0] and "--chat-template-file" not in cmds[0]
    assert "--jinja" in cmds[1] and cfg["chat_template"] == "default"      # gespeicherte Wahl bleibt "default"
