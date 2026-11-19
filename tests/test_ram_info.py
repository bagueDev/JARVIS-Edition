"""RAM-Anzeige: mmap-Erkennung, Swap-Aktivitaet, Prozess-Aufteilung und Endpunkt /api/ram."""
from collections import namedtuple

import pytest

import ram_info

MB = ram_info.MB


@pytest.mark.parametrize("args, expected", [
    (["llama-server", "-m", "x.gguf"], True),                          # Standard = mmap
    (["llama-server", "--no-mmap"], False),
    (["llama-server", "--mlock"], False),
    (["llama-server", "--load-mode", "mmap+mlock"], False),
    (["llama-server", "--load-mode", "none"], False),
    (["llama-server", "--load-mode", "mmap"], True),
    (["llama-server", "--load-mode=mmap+mlock"], False),
    ([], True),
])
def test_uses_plain_mmap(args, expected):
    assert ram_info.uses_plain_mmap(args) is expected


@pytest.fixture
def fresh_swap(monkeypatch):
    monkeypatch.setattr(ram_info, "_last_swap", {"ts": None, "bytes": None, "rate": 0.0})


def test_swap_rate(fresh_swap):
    assert ram_info.swap_rate(1000 * MB, 100.0) == 0.0            # erster Aufruf: kein Vergleich
    assert ram_info.swap_rate(1000 * MB, 105.0) == 0.0            # alter Swap-Bestand, nichts los
    assert ram_info.swap_rate(1050 * MB, 110.0) == pytest.approx(10.0)
    assert ram_info.swap_rate(9999 * MB, 110.5) == pytest.approx(10.0)   # < 1 s: Wert halten


Proc = namedtuple("Proc", "info")
Mem = namedtuple("Mem", "rss")
VM = namedtuple("VM", "total available cached")
SW = namedtuple("SW", "total used sin sout")


def _fake_system(monkeypatch, cmdline):
    procs = [
        Proc({"name": "llama-server", "memory_info": Mem(8000 * MB), "cmdline": cmdline}),
        Proc({"name": "ollama", "memory_info": Mem(300 * MB), "cmdline": ["ollama", "serve"]}),
        Proc({"name": "ollama", "memory_info": Mem(200 * MB), "cmdline": ["ollama", "runner"]}),
        Proc({"name": "firefox", "memory_info": Mem(900 * MB), "cmdline": []}),
        Proc({"name": "kworker", "memory_info": None, "cmdline": None}),   # kein Zugriff
    ]
    monkeypatch.setattr(ram_info.psutil, "process_iter", lambda attrs: procs)
    monkeypatch.setattr(ram_info.psutil, "virtual_memory",
                        lambda: VM(32000 * MB, 20000 * MB, 5000 * MB))
    monkeypatch.setattr(ram_info.psutil, "swap_memory", lambda: SW(2048 * MB, 1000 * MB, 0, 0))


def test_get_ram_info(monkeypatch, fresh_swap):
    _fake_system(monkeypatch, ["llama-server", "-m", "x.gguf", "--cpu-moe"])
    d = ram_info.get_ram_info()
    assert d["total_mb"] == 32000 and d["used_mb"] == 12000 and d["cache_mb"] == 5000
    assert d["swap_used_mb"] == 1000 and d["swap_active"] is False
    assert d["processes"] == [
        {"name": "llama-server", "used_mb": 8000},
        {"name": "Ollama", "used_mb": 500},                       # beide Ollama-Prozesse summiert
        {"name": "Sonstiges", "used_mb": 3500},
    ]
    assert d["llama_mmap"] is True


def test_mlock_no_mmap_hint(monkeypatch, fresh_swap):
    _fake_system(monkeypatch, ["llama-server", "--load-mode", "mmap+mlock"])
    assert ram_info.get_ram_info()["llama_mmap"] is False


def test_endpoint(monkeypatch, fresh_swap):
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    import server

    _fake_system(monkeypatch, ["llama-server"])
    client = TestClient(server.app, base_url="http://localhost", client=("127.0.0.1", 50000))
    d = client.get("/api/ram").json()
    assert d["total_mb"] == 32000 and d["processes"][0]["name"] == "llama-server"
