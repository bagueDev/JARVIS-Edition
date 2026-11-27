"""Sampling-Werte pro Modell: GGUF-Metadaten lesen, eigene Werte speichern. Nur temporäre Dateien."""
import json
import struct

import pytest


def _s(text):
    b = text.encode()
    return struct.pack("<Q", len(b)) + b


def write_gguf(path, kvs):
    """Minimale GGUF-v3-Datei nur mit Metadaten. kvs: [(name, typ, wert)]"""
    out = b"GGUF" + struct.pack("<IQQ", 3, 0, len(kvs))
    fmt = {4: "<I", 5: "<i", 6: "<f", 7: "<?", 12: "<d"}
    for name, vtype, value in kvs:
        out += _s(name) + struct.pack("<I", vtype)
        if vtype == 8:
            out += _s(value)
        elif vtype == 9:                              # Array (etype, werte)
            etype, items = value
            out += struct.pack("<IQ", etype, len(items))
            out += b"".join(_s(x) if etype == 8 else struct.pack(fmt[etype], x) for x in items)
        else:
            out += struct.pack(fmt[vtype], value)
    path.write_bytes(out + b"\0" * 64)


def test_read_sampling(tmp_path):
    import gguf_meta
    p = tmp_path / "Qwen-Test.gguf"
    write_gguf(p, [
        ("general.architecture", 8, "qwen3"),
        ("tokenizer.ggml.tokens", 9, (8, ["a", "bb", "ccc"] * 1000)),     # muss übersprungen werden
        ("tokenizer.ggml.scores", 9, (6, [0.5] * 100)),
        ("general.sampling.top_k", 5, 20),
        ("general.sampling.top_p", 6, 0.95),
        ("general.sampling.temp", 6, 1.0),
        ("general.sampling.penalty_repeat", 6, 1.05),
        ("general.sampling.mirostat", 7, False),                           # unbekannt -> ignoriert
    ])
    assert gguf_meta.read_sampling(str(p)) == {"top_k": 20, "top_p": 0.95, "temperature": 1.0, "repeat_penalty": 1.05}
    q = tmp_path / "ohne.gguf"
    write_gguf(q, [("general.architecture", 8, "glm")])
    assert gguf_meta.read_sampling(str(q)) == {}
    (tmp_path / "kaputt.gguf").write_bytes(b"GGUF\3\0\0\0" + b"\xff" * 20)
    assert gguf_meta.read_sampling(str(tmp_path / "kaputt.gguf")) == {}
    assert gguf_meta.read_sampling(str(tmp_path / "fehlt.gguf")) == {}


def test_is_moe(tmp_path):
    import gguf_meta
    moe, dense, zero = tmp_path / "moe.gguf", tmp_path / "dense.gguf", tmp_path / "null.gguf"
    write_gguf(moe, [("general.architecture", 8, "qwen3moe"), ("qwen3moe.expert_count", 4, 128)])
    write_gguf(dense, [("general.architecture", 8, "gemma4"), ("gemma4.embedding_length_per_layer_input", 4, 256)])
    write_gguf(zero, [("llama.expert_count", 4, 0)])
    assert gguf_meta.is_moe(str(moe)) is True
    assert gguf_meta.is_moe(str(dense)) is False and gguf_meta.is_moe(str(zero)) is False
    assert gguf_meta.is_moe(str(tmp_path / "fehlt.gguf")) is False


def test_endpoints_gguf_and_saved(tmp_path, monkeypatch):
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    import server
    p = tmp_path / "Qwen-Test.gguf"
    write_gguf(p, [("general.sampling.top_k", 5, 20), ("general.sampling.temp", 6, 1.0)])
    cfg = {"model_dir": str(tmp_path)}
    monkeypatch.setattr(server, "load_config", lambda: json.loads(json.dumps(cfg)))
    monkeypatch.setattr(server, "save_config", lambda d: cfg.update(d))
    monkeypatch.setattr(server, "running_llama_cmd", lambda port=8080: ["llama-server", "-m", str(p), "--port", "8080"])
    client = TestClient(server.app, base_url="http://localhost", client=("127.0.0.1", 50000))

    d = client.get("/api/model/sampling").json()
    assert d == {"success": True, "model": "Qwen-Test.gguf", "gguf": {"top_k": 20, "temperature": 1.0}, "saved": {}}
    r = client.post("/api/model/sampling", data={"model": "Qwen-Test.gguf",
                                                 "values": json.dumps({"temperature": "0.6", "top_k": "30", "x": 1})}).json()
    assert r["saved"] == {"temperature": 0.6, "top_k": 30}
    assert client.get("/api/model/sampling").json()["saved"] == {"temperature": 0.6, "top_k": 30}
    client.post("/api/model/sampling", data={"model": "anderes.gguf", "values": json.dumps({"top_p": 0.8})})
    client.post("/api/model/sampling", data={"model": "Qwen-Test.gguf", "reset": "true"})
    assert cfg["model_sampling"] == {"anderes.gguf": {"top_p": 0.8}}                # nur dieses Modell gelöscht
    assert client.post("/api/model/sampling", data={"model": "x", "values": "kaputt"}).json()["success"] is False

    # ohne laufenden Server: Modellname + Modellordner
    monkeypatch.setattr(server, "running_llama_cmd", lambda port=8080: None)
    monkeypatch.setattr(server.backend, "llama_model_name", "Qwen-Test.gguf")
    assert client.get("/api/model/sampling").json()["gguf"] == {"top_k": 20, "temperature": 1.0}
    monkeypatch.setattr(server.backend, "llama_model_name", None)
    assert client.get("/api/model/sampling").json()["success"] is False
