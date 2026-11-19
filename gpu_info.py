"""VRAM-/GPU-Auslastung fuer die Anzeige im UI (Header-Badge + Setup-Karte).

Quellen, in dieser Reihenfolge:
  1. NVIDIA: ``nvidia-smi`` (keine Python-Abhaengigkeit, liefert auch Belegung pro Prozess)
  2. AMD:    sysfs ``/sys/class/drm/card*/device/mem_info_vram_*`` (ohne Aufteilung nach Prozess)
Gibt es keins von beiden, liefert ``get_gpu_info()`` ``{"available": False}`` und das UI blendet
die Anzeige aus.
"""
import glob
import os
import shutil
import subprocess
import threading
import time

_CACHE_SECONDS = 2.0
_cache = {"ts": 0.0, "data": None}
_lock = threading.Lock()


def _to_int(value):
    try:
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return None   # z. B. "[N/A]" bei Karten ohne Temperatur-/Lastsensor


def parse_nvidia_gpus(text: str) -> list:
    """CSV aus ``--query-gpu=index,name,memory.used,memory.total,utilization.gpu,temperature.gpu``."""
    gpus = []
    for line in text.strip().splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 6:
            continue
        used, total = _to_int(parts[2]), _to_int(parts[3])
        if used is None or not total:
            continue
        gpus.append({
            "index": _to_int(parts[0]),
            "name": parts[1],
            "used_mb": used,
            "total_mb": total,
            "util_pct": _to_int(parts[4]),
            "temp_c": _to_int(parts[5]),
        })
    return gpus


def parse_nvidia_apps(text: str) -> list:
    """CSV aus ``--query-compute-apps=pid,process_name,used_memory``.

    Nur der Programmname wird zurueckgegeben, nie der volle Pfad (der enthaelt oft den Benutzernamen).
    """
    apps = []
    for line in text.strip().splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 3:
            continue
        used = _to_int(parts[-1])
        if used is None:
            continue
        name = os.path.basename(",".join(parts[1:-1])) or "?"
        apps.append({"pid": _to_int(parts[0]), "name": name, "used_mb": used})
    return apps


def _label(name: str) -> str:
    n = name.lower()
    if "llama-server" in n or "llama_server" in n:
        return "llama-server"
    if "ollama" in n:
        return "Ollama"
    return name


def summarize_processes(gpus: list, apps: list) -> list:
    """Belegung nach llama-server / Ollama / einzelne Rechenprozesse + 'Sonstiges' (Desktop, Browser ...)."""
    groups = {}
    for app in apps:
        label = _label(app["name"])
        groups[label] = groups.get(label, 0) + app["used_mb"]
    total_used = sum(g["used_mb"] for g in gpus)
    rest = total_used - sum(groups.values())
    out = [{"name": k, "used_mb": v} for k, v in sorted(groups.items(), key=lambda kv: -kv[1])]
    if rest > 0:
        out.append({"name": "Sonstiges", "used_mb": rest})
    return out


def _run(args: list) -> str:
    return subprocess.run(args, capture_output=True, text=True, timeout=3, check=True).stdout


def _nvidia():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    try:
        gpus = parse_nvidia_gpus(_run([
            exe, "--query-gpu=index,name,memory.used,memory.total,utilization.gpu,temperature.gpu",
            "--format=csv,noheader,nounits"]))
    except (subprocess.SubprocessError, OSError):
        return None
    if not gpus:
        return None
    try:
        apps = parse_nvidia_apps(_run([
            exe, "--query-compute-apps=pid,process_name,used_memory", "--format=csv,noheader,nounits"]))
    except (subprocess.SubprocessError, OSError):
        apps = []
    return {"vendor": "nvidia", "gpus": gpus, "processes": summarize_processes(gpus, apps)}


def _read_int(path: str):
    try:
        with open(path) as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return None


def _amd(sysfs_root: str = "/sys/class/drm"):
    gpus = []
    for dev in sorted(glob.glob(os.path.join(sysfs_root, "card[0-9]*", "device"))):
        total = _read_int(os.path.join(dev, "mem_info_vram_total"))
        used = _read_int(os.path.join(dev, "mem_info_vram_used"))
        if not total or used is None:
            continue
        temp = None
        for hw in glob.glob(os.path.join(dev, "hwmon", "hwmon*", "temp1_input")):
            t = _read_int(hw)
            if t is not None:
                temp = t // 1000
                break
        card = os.path.basename(os.path.dirname(dev))
        gpus.append({
            "index": len(gpus),
            "name": f"AMD GPU ({card})",
            "used_mb": used // (1024 * 1024),
            "total_mb": total // (1024 * 1024),
            "util_pct": _read_int(os.path.join(dev, "gpu_busy_percent")),
            "temp_c": temp,
        })
    if not gpus:
        return None
    return {"vendor": "amd", "gpus": gpus, "processes": []}


def get_gpu_info() -> dict:
    """Aktuelle GPU-Werte; Ergebnis wird kurz gecacht, damit mehrere offene Fenster nicht stapeln."""
    with _lock:
        now = time.monotonic()
        if _cache["data"] is not None and now - _cache["ts"] < _CACHE_SECONDS:
            return _cache["data"]
        info = _nvidia() or _amd()
        data = {"available": False} if info is None else {
            "available": True,
            **info,
            "used_mb": sum(g["used_mb"] for g in info["gpus"]),
            "total_mb": sum(g["total_mb"] for g in info["gpus"]),
        }
        _cache.update(ts=now, data=data)
        return data
