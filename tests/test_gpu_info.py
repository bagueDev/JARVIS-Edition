"""VRAM-Anzeige: Parser fuer nvidia-smi, AMD-sysfs-Fallback und Endpunkt /api/gpu."""
import pytest

import gpu_info


NVIDIA_GPUS = "0, NVIDIA GeForce RTX 3060, 6648, 12288, 11, 50\n"
NVIDIA_APPS = (
    "24620, /home/someone/llama.cpp/build/bin/llama-server, 6196\n"
    "3100, /usr/local/bin/ollama, 900\n"
)


def test_parse_nvidia_gpus():
    assert gpu_info.parse_nvidia_gpus(NVIDIA_GPUS) == [{
        "index": 0, "name": "NVIDIA GeForce RTX 3060", "used_mb": 6648,
        "total_mb": 12288, "util_pct": 11, "temp_c": 50,
    }]


def test_parse_nvidia_gpus_tolerates_na_sensors():
    g = gpu_info.parse_nvidia_gpus("0, Tesla T4, 100, 15360, [N/A], [N/A]\n")[0]
    assert g["util_pct"] is None and g["temp_c"] is None and g["used_mb"] == 100


def test_parse_nvidia_apps_keeps_only_program_name():
    apps = gpu_info.parse_nvidia_apps(NVIDIA_APPS)
    assert [a["name"] for a in apps] == ["llama-server", "ollama"]
    assert all("/home" not in a["name"] for a in apps)   # kein Pfad mit Benutzername im UI


def test_summarize_groups_and_rest():
    gpus = gpu_info.parse_nvidia_gpus(NVIDIA_GPUS)
    procs = gpu_info.summarize_processes(gpus, gpu_info.parse_nvidia_apps(NVIDIA_APPS))
    assert procs == [
        {"name": "llama-server", "used_mb": 6196},
        {"name": "Ollama", "used_mb": 900},
    ]   # 6196 + 900 > 6648 -> kein negativer "Sonstiges"-Eintrag

    procs = gpu_info.summarize_processes(gpus, [{"pid": 1, "name": "llama-server", "used_mb": 6000}])
    assert procs[-1] == {"name": "Sonstiges", "used_mb": 648}


def test_amd_sysfs(tmp_path):
    dev = tmp_path / "card0" / "device"
    (dev / "hwmon" / "hwmon3").mkdir(parents=True)
    (dev / "mem_info_vram_total").write_text(str(16 * 1024**3))
    (dev / "mem_info_vram_used").write_text(str(4 * 1024**3))
    (dev / "gpu_busy_percent").write_text("37")
    (dev / "hwmon" / "hwmon3" / "temp1_input").write_text("61000")
    (tmp_path / "card1" / "device").mkdir(parents=True)   # Intel-iGPU o. ae. ohne VRAM-Dateien
    info = gpu_info._amd(str(tmp_path))
    assert info["vendor"] == "amd" and info["processes"] == []
    assert info["gpus"] == [{"index": 0, "name": "AMD GPU (card0)", "used_mb": 4096,
                             "total_mb": 16384, "util_pct": 37, "temp_c": 61}]


@pytest.fixture
def fresh_cache(monkeypatch):
    monkeypatch.setattr(gpu_info, "_cache", {"ts": 0.0, "data": None})


def test_no_gpu_reports_unavailable(monkeypatch, fresh_cache):
    monkeypatch.setattr(gpu_info, "_nvidia", lambda: None)
    monkeypatch.setattr(gpu_info, "_amd", lambda: None)
    assert gpu_info.get_gpu_info() == {"available": False}


def test_endpoint(monkeypatch, fresh_cache):
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    import server

    monkeypatch.setattr(gpu_info, "_nvidia", lambda: {
        "vendor": "nvidia", "gpus": gpu_info.parse_nvidia_gpus(NVIDIA_GPUS), "processes": []})
    client = TestClient(server.app, base_url="http://localhost", client=("127.0.0.1", 50000))
    d = client.get("/api/gpu").json()
    assert d["available"] is True and d["used_mb"] == 6648 and d["total_mb"] == 12288
