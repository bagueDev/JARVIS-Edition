"""RAM-/Swap-Auslastung fuer die Anzeige im UI (Header-Badge + Karte "GPU & RAM" im Setup-Tab).

Wichtig bei MoE-Modellen mit --cpu-moe: die Experten liegen im RAM. Wird der knapp, lagert das
System aus (Swap) oder wirft gemappte Modellseiten aus dem Cache – beides bremst die Generierung
stark. Deshalb wird neben der Belegung auch die *aktuelle* Swap-Aktivitaet gemessen: ein alter,
laengst ruhender Swap-Bestand ist harmlos, laufendes Ein-/Auslagern nicht.
"""
import threading
import time

import psutil

MB = 1024 * 1024
SWAP_ACTIVE_MB_S = 1.0      # ab diesem Ein-/Auslagerungs-Tempo gilt Swap als "aktiv"

_lock = threading.Lock()
_last_swap = {"ts": None, "bytes": None, "rate": 0.0}


def _label(name: str):
    n = (name or "").lower()
    if "llama-server" in n or "llama_server" in n:
        return "llama-server"
    if "ollama" in n:
        return "Ollama"
    return None


def uses_plain_mmap(cmdline: list) -> bool:
    """True, wenn llama-server das Modell per mmap ohne mlock laedt (Standard ohne Flags).

    Dann zaehlt Linux die Modelldaten als Cache, und der freie RAM wirkt groesser, als er fuer das
    Modell tatsaechlich ist (die Seiten koennen unter Druck verdraengt werden).
    """
    args = list(cmdline or [])
    if "--no-mmap" in args or "--mlock" in args:
        return False
    for i, a in enumerate(args):
        if a.startswith("--load-mode"):
            value = a.split("=", 1)[1] if "=" in a else (args[i + 1] if i + 1 < len(args) else "")
            return value.strip() == "mmap"
    return True


def _processes():
    """RSS je Gruppe (llama-server, Ollama) und ob llama-server mit reinem mmap laeuft."""
    groups, plain_mmap = {}, False
    for p in psutil.process_iter(["name", "memory_info", "cmdline"]):
        label = _label(p.info.get("name"))
        mem = p.info.get("memory_info")
        if not label or mem is None:
            continue
        groups[label] = groups.get(label, 0) + mem.rss
        if label == "llama-server" and uses_plain_mmap(p.info.get("cmdline")):
            plain_mmap = True
    return groups, plain_mmap


def swap_rate(sin_sout_bytes: int, now: float) -> float:
    """Ein-+Auslagerungen in MB/s seit dem letzten Aufruf (erster Aufruf: 0)."""
    with _lock:
        last_ts, last_bytes = _last_swap["ts"], _last_swap["bytes"]
        if last_ts is not None and now - last_ts < 1.0:
            return _last_swap["rate"]          # mehrere Fenster kurz hintereinander: Wert halten
        rate = 0.0
        if last_ts is not None and sin_sout_bytes >= last_bytes:
            rate = (sin_sout_bytes - last_bytes) / MB / (now - last_ts)
        _last_swap.update(ts=now, bytes=sin_sout_bytes, rate=rate)
        return rate


def get_ram_info() -> dict:
    vm = psutil.virtual_memory()
    sw = psutil.swap_memory()
    used = vm.total - vm.available           # wie "free": Cache zaehlt als verfuegbar
    groups, plain_mmap = _processes()
    procs = [{"name": k, "used_mb": v // MB} for k, v in sorted(groups.items(), key=lambda kv: -kv[1])]
    rest = used - sum(groups.values())
    if rest > 0:
        procs.append({"name": "Sonstiges", "used_mb": rest // MB})
    rate = swap_rate(sw.sin + sw.sout, time.monotonic())
    return {
        "total_mb": vm.total // MB,
        "used_mb": used // MB,
        "cache_mb": getattr(vm, "cached", 0) // MB,
        "swap_total_mb": sw.total // MB,
        "swap_used_mb": sw.used // MB,
        "swap_rate_mb_s": round(rate, 1),
        "swap_active": rate >= SWAP_ACTIVE_MB_S,
        "processes": procs,
        "llama_mmap": plain_mmap,
    }
