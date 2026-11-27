"""Liest Angaben aus dem Kopf einer GGUF-Datei: empfohlene Sampling-Werte und ob es ein MoE-Modell ist.

Kein externes Paket nötig: Es wird nur der Metadaten-Teil am Dateianfang gelesen, nicht die Gewichte.
"""
import os
import struct

# GGUF-Wertetypen -> struct-Format (fixe Größe); 8 = String, 9 = Array
_FIXED = {0: "<B", 1: "<b", 2: "<H", 3: "<h", 4: "<I", 5: "<i", 6: "<f", 7: "<?", 10: "<Q", 11: "<q", 12: "<d"}

# GGUF-Schlüssel -> Name in Jarvis (wie im Chat-Request)
SAMPLING_KEYS = {
    "general.sampling.temp": "temperature",
    "general.sampling.top_p": "top_p",
    "general.sampling.top_k": "top_k",
    "general.sampling.min_p": "min_p",
    "general.sampling.penalty_repeat": "repeat_penalty",
}

_cache = {}
_moe_cache = {}


def _read(f, fmt):
    size = struct.calcsize(fmt)
    data = f.read(size)
    if len(data) != size:
        raise ValueError("GGUF-Kopf unvollständig")
    return struct.unpack(fmt, data)[0]


def _read_str(f):
    n = _read(f, "<Q")
    if n > 1 << 24:
        raise ValueError("GGUF-String zu lang")
    return f.read(n).decode("utf-8", errors="replace")


def _read_value(f, vtype):
    if vtype in _FIXED:
        return _read(f, _FIXED[vtype])
    if vtype == 8:
        return _read_str(f)
    if vtype == 9:                                    # Array: überspringen (z. B. Tokenizer-Listen)
        etype, count = _read(f, "<I"), _read(f, "<Q")
        if etype in _FIXED:
            f.seek(struct.calcsize(_FIXED[etype]) * count, os.SEEK_CUR)
        elif etype == 8:
            for _ in range(count):
                f.seek(_read(f, "<Q"), os.SEEK_CUR)
        else:
            for _ in range(count):
                _read_value(f, etype)
        return None
    raise ValueError(f"Unbekannter GGUF-Typ {vtype}")


def _metadata(f):
    """Liefert alle (Name, Wert)-Paare aus dem Kopf; nichts, wenn die Datei keine GGUF ab Version 2 ist."""
    if f.read(4) != b"GGUF" or _read(f, "<I") < 2:
        return
    _read(f, "<Q")                                    # Anzahl Tensoren
    for _ in range(_read(f, "<Q")):                   # Anzahl Metadaten
        name = _read_str(f)
        yield name, _read_value(f, _read(f, "<I"))


def is_moe(path: str) -> bool:
    """True, wenn die Datei ein Mixture-of-Experts-Modell ist (<architektur>.expert_count > 0)."""
    try:
        st = os.stat(path)
    except OSError:
        return False
    key = (path, st.st_mtime, st.st_size)
    if key not in _moe_cache:
        try:
            with open(path, "rb", buffering=1 << 20) as f:
                _moe_cache[key] = any(name.endswith(".expert_count") and isinstance(value, int) and value > 0
                                      for name, value in _metadata(f))
        except (OSError, ValueError, struct.error):
            return False
    return _moe_cache[key]


def read_sampling(path: str) -> dict:
    """Empfohlene Werte aus der GGUF-Datei, z. B. {"temperature": 1.0, "top_k": 20}. Leer, wenn keine da sind."""
    try:
        st = os.stat(path)
    except OSError:
        return {}
    key = (path, st.st_mtime, st.st_size)
    if key in _cache:
        return dict(_cache[key])
    result = {}
    try:
        with open(path, "rb", buffering=1 << 20) as f:
            for name, value in _metadata(f):
                if name in SAMPLING_KEYS and isinstance(value, (int, float)) and not isinstance(value, bool):
                    jname = SAMPLING_KEYS[name]
                    result[jname] = int(value) if jname == "top_k" else round(float(value), 3)
    except (OSError, ValueError, struct.error):
        return {}
    _cache[key] = dict(result)
    return result
