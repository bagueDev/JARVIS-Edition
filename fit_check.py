"""Speicher-Prognose vor dem Laden: passt das Modell mit diesen Einstellungen in VRAM und RAM?

Nutzt ``llama-fit-params`` aus demselben llama.cpp-Build wie llama-server. Das Werkzeug rechnet mit
der Logik von llama.cpp selbst (Trockenlauf ohne Laden des Modells) und beruecksichtigt deshalb
Kontextlaenge, KV-Cache-Typ (f16/q8_0/q4_0 ...), Flash Attention, Batchgroessen, -ngl,
--n-cpu-moe und Besonderheiten der Architektur (z. B. Hybrid-Modelle mit nur wenigen KV-Schichten).

Nicht von llama-fit-params erfasst und deshalb hier ergaenzt:
  * Draft-/MTP-Modelle (Schaetzung ueber die Dateigroesse)
  * VRAM/RAM des gerade laufenden llama-server: der wird beim Start beendet, sein Speicher zaehlt
    also als frei.
Fehlt das Werkzeug (aeltere Builds), liefert ``check`` ``{"available": False}``.
"""
import os
import re
import shutil
import subprocess
import threading

MB = 1024 * 1024
FIT_TIMEOUT = 90           # grosse MoE-Modelle brauchen fuer den Vorschlag einige Sekunden
MARGIN_MB = 1024           # wie llama.cpp (--fit-target): darunter wird es knapp (CUDA-Kontext, Desktop)
RAM_WARN_RATIO = 0.85

_lock = threading.Lock()   # nie zwei Trockenlaeufe gleichzeitig

_DEVICE_RE = re.compile(
    r"\|\s+-\s+(?P<name>.+?)\s+\|\s*(?P<total>-?\d+)\s*=\s*(?P<free>-?\d+)\s*\+\s*\(\s*(?P<self>-?\d+)\s*="
    r"\s*(?P<model>-?\d+)\s*\+\s*(?P<context>-?\d+)\s*\+\s*(?P<compute>-?\d+)\s*\)")
_HOST_RE = re.compile(
    r"\|\s+-\s+Host\s+\|\s*(?P<self>-?\d+)\s*=\s*(?P<model>-?\d+)\s*\+\s*(?P<context>-?\d+)\s*\+"
    r"\s*(?P<compute>-?\d+)")


def find_fit_binary(llama_server_path):
    """llama-fit-params neben dem llama-server-Binary (gleicher Build), sonst aus dem PATH."""
    if llama_server_path:
        cand = os.path.join(os.path.dirname(os.path.realpath(llama_server_path)), "llama-fit-params")
        if os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return shutil.which("llama-fit-params")


def build_args(binary, p, ngl=True, fit_target=None):
    """Kommandozeile wie beim Start (server.launch_server), nur die speicherrelevanten Flags."""
    args = [binary, "-m", p["model_path"], "-c", str(p["context"]),
            "-ctk", p["kv_cache_k"], "-ctv", p["kv_cache_v"],
            "-fa", "on" if p.get("flash_attn") else "auto",
            "-b", str(p["batch_size"]), "-ub", str(p["ubatch_size"])]
    if ngl:
        args += ["-ngl", str(p["gpu_layers"])]
        if p.get("cpu_moe"):
            args += ["--n-cpu-moe", str(p["n_cpu_moe"])]
    if fit_target is not None:
        args += ["--fit-target", str(int(fit_target))]
    return args + ["-v"]


def parse_breakdown(text):
    """Erste "memory breakdown"-Tabelle = Prognose fuer genau die uebergebenen Einstellungen."""
    devices, host = [], None
    started = False
    for line in text.splitlines():
        if "memory breakdown" in line:
            if started:
                break
            started = True
            continue
        if not started:
            continue
        m = _HOST_RE.search(line)
        if m:
            host = {k: int(v) for k, v in m.groupdict().items()}
            break           # Host-Zeile schliesst die Tabelle ab
        m = _DEVICE_RE.search(line)
        if m:
            d = m.groupdict()
            devices.append({"name": d.pop("name"), **{k: int(v) for k, v in d.items()}})
    if not devices and host is None:
        return None
    return {"devices": devices, "host": host or {"self": 0, "model": 0, "context": 0, "compute": 0}}


def parse_suggestion(stdout, stderr):
    """Vorschlag aus einem Lauf ohne -ngl: -ngl N bzw. (MoE) Anzahl der Schichten mit Experten im RAM."""
    m = re.search(r"-ngl\s+(\d+)", stdout or "")
    if not m:
        return None
    sug = {"ngl": int(m.group(1)), "n_cpu_moe": None}
    moe_layers = set(re.findall(r"blk\\\.(\d+)\\\.", stdout or ""))
    if moe_layers:
        sug["n_cpu_moe"] = len(moe_layers)
    last = re.findall(r"(\d+) layers(?: \(\s*(\d+) overflowing\))?,\s+(-?\d+) MiB used", stderr or "")
    if last:
        sug["vram_mb"] = int(last[-1][2])
    return sug


def _run(args):
    r = subprocess.run(args, capture_output=True, text=True, timeout=FIT_TIMEOUT)
    return r.returncode, r.stdout, r.stderr


def file_mb(path):
    try:
        return os.path.getsize(path) // MB
    except OSError:
        return 0


def assess(bd, *, draft_mb=0, llama_vram_mb=0, ram_available_mb=None, llama_ram_mb=0, has_gpu=True):
    """Prognose gegen freien Speicher halten. status: ok / warn / fail."""
    devs = bd["devices"]
    vram = None
    status = "ok"
    if devs:
        need = sum(d["self"] for d in devs) + draft_mb
        free = sum(d["free"] for d in devs) + llama_vram_mb
        vram = {
            "need_mb": need, "free_mb": free, "total_mb": sum(d["total"] for d in devs),
            "model_mb": sum(d["model"] for d in devs), "context_mb": sum(d["context"] for d in devs),
            "compute_mb": sum(d["compute"] for d in devs), "draft_mb": draft_mb,
        }
        if need > free:
            status = "fail"
        elif free - need < MARGIN_MB:
            status = "warn"
    ram = None
    host = bd["host"]["self"] + (0 if devs else draft_mb)
    if ram_available_mb is not None:
        free = ram_available_mb + llama_ram_mb
        ram = {"need_mb": host, "free_mb": free, "model_mb": bd["host"]["model"]}
        if host > free:
            status = "fail"
        elif host > free * RAM_WARN_RATIO and status == "ok":
            status = "warn"
    return {"status": status, "vram": vram, "ram": ram, "gpu": bool(devs) and has_gpu}


def check(p, *, binary, llama_vram_mb=0, ram_available_mb=None, llama_ram_mb=0, runner=None):
    """Kompletter Ablauf: Trockenlauf, Bewertung, bei "fail"/"warn" zusaetzlich ein Vorschlag."""
    runner = runner or _run
    if not binary:
        return {"available": False, "reason": "llama-fit-params nicht gefunden (älterer llama.cpp-Build?)"}
    draft_mb = 0
    if p.get("draft_path"):
        draft_mb = file_mb(p["draft_path"]) if p.get("draft_on_gpu", True) else 0
    with _lock:
        try:
            _rc, out, err = runner(build_args(binary, p))
        except subprocess.TimeoutExpired:
            return {"available": True, "status": "unknown", "error": "Prognose dauerte zu lange"}
        except OSError as e:
            return {"available": False, "reason": f"llama-fit-params nicht startbar: {e}"}
        bd = parse_breakdown(err)
        if bd is None:
            tail = (err or "").strip().splitlines()[-1:] or [""]
            return {"available": True, "status": "unknown", "error": f"Keine Prognose erhalten: {tail[0][:200]}"}
        res = assess(bd, draft_mb=draft_mb, llama_vram_mb=llama_vram_mb,
                     ram_available_mb=ram_available_mb, llama_ram_mb=llama_ram_mb)
        res.update(available=True, suggestion=None)
        if res["status"] != "ok" and res["vram"] and res["vram"]["need_mb"] > res["vram"]["free_mb"] - MARGIN_MB:
            # Vorschlag: llama.cpp selbst verteilen lassen. Der Speicher des laufenden Servers und
            # das Draft-Modell werden ueber die Ziel-Reserve verrechnet.
            target = MARGIN_MB + draft_mb - llama_vram_mb
            try:
                _rc, out2, err2 = runner(build_args(binary, p, ngl=False, fit_target=target))
                sug = parse_suggestion(out2, err2)
                if sug and "vram_mb" in sug:
                    sug["fits"] = sug["vram_mb"] + draft_mb <= res["vram"]["free_mb"]
                res["suggestion"] = sug
            except (subprocess.TimeoutExpired, OSError):
                pass
        return res
