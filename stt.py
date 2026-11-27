"""Spracheingabe: Sprache zu Text mit faster-whisper.

Läuft komplett lokal auf der CPU, damit der VRAM für das Sprachmodell frei bleibt. Das Netz
wird nur für den ausdrücklich angestoßenen Modell-Download gebraucht. Aufnahmen werden nicht
gespeichert, der erkannte Text wird nicht protokolliert.
"""
import importlib.util
import io
import os
import threading
import wave

import numpy as np

MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "whisper_models")
MODELS = {"large-v3-turbo": 1.6, "small": 0.5}      # Download-Größe in GB
DEFAULT_MODEL = "large-v3-turbo"
LANGUAGES = ("de", "en", "auto")
SAMPLE_RATE = 16000
MAX_SECONDS = 120
# 16 Bit mono plus etwas Spielraum (der Browser stoppt erst nach dem letzten Audio-Block)
MAX_BYTES = (MAX_SECONDS + 5) * SAMPLE_RATE * 2 + 4096
IDLE_UNLOAD_SECONDS = 600                           # danach wird der RAM (ca. 0,5–1,5 GB) wieder frei


class SpeechError(Exception):
    """Fehler mit einer Meldung, die so in der Oberfläche angezeigt werden kann."""


def read_wav(data):
    """WAV (16 kHz, mono, 16 Bit) -> float32-Array. Anderes Format -> SpeechError."""
    try:
        with wave.open(io.BytesIO(data)) as w:
            if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, SAMPLE_RATE):
                raise SpeechError("Aufnahme muss WAV mit 16 kHz, mono und 16 Bit sein.")
            frames = w.readframes(w.getnframes())
    except (wave.Error, EOFError):
        raise SpeechError("Aufnahme ist keine gültige WAV-Datei.")
    audio = np.frombuffer(frames[:len(frames) // 2 * 2], dtype="<i2").astype(np.float32) / 32768.0
    if len(audio) > (MAX_SECONDS + 5) * SAMPLE_RATE:
        raise SpeechError(f"Aufnahme ist länger als {MAX_SECONDS} Sekunden.")
    return audio


def _download_model(name, model_dir, local_only):
    from faster_whisper.utils import download_model
    # use_auth_token=False: nie ein gespeichertes Hugging-Face-Token mitschicken
    return download_model(name, cache_dir=model_dir, local_files_only=local_only, use_auth_token=False)


def _load_model(path):
    import psutil
    from faster_whisper import WhisperModel
    threads = max(1, min(8, psutil.cpu_count(logical=False) or 4))
    return WhisperModel(path, device="cpu", compute_type="int8", cpu_threads=threads)


class SpeechToText:
    """Lädt das Modell erst beim ersten Diktat und entlädt es nach längerer Pause."""

    def __init__(self, model_dir=MODEL_DIR, idle_seconds=IDLE_UNLOAD_SECONDS):
        self.model_dir = model_dir
        self.idle_seconds = idle_seconds
        self._lock = threading.Lock()               # Laden, Erkennen, Entladen nacheinander
        self._model = None
        self._name = None
        self._timer = None
        self._uses = 0
        self._download_lock = threading.Lock()
        self._downloading = None
        self._download_error = None
        self._download_thread = None

    @staticmethod
    def available():
        return importlib.util.find_spec("faster_whisper") is not None

    def model_path(self, name):
        """Ordner des vollständig heruntergeladenen Modells, sonst None. Nutzt nie das Netz."""
        if name not in MODELS or not self.available():
            return None
        try:
            path = _download_model(name, self.model_dir, local_only=True)
        except Exception:
            return None
        complete = all(os.path.isfile(os.path.join(path, f))
                       for f in ("model.bin", "config.json", "tokenizer.json"))
        return path if complete else None

    def status(self):
        return {
            "available": self.available(),
            "models": [{"name": n, "size_gb": size, "downloaded": self.model_path(n) is not None}
                       for n, size in MODELS.items()],
            "downloading": self._downloading,
            "download_error": self._download_error,
            "loaded": self._name,
        }

    def start_download(self, name):
        if name not in MODELS:
            raise SpeechError("Unbekanntes Sprachmodell.")
        if not self.available():
            raise SpeechError("faster-whisper ist nicht installiert (pip install -r requirements.txt).")
        with self._download_lock:
            if self._downloading:
                raise SpeechError(f"Es läuft bereits ein Download ({self._downloading}).")
            self._downloading, self._download_error = name, None
        self._download_thread = threading.Thread(target=self._download, args=(name,), daemon=True)
        self._download_thread.start()

    def _download(self, name):
        try:
            _download_model(name, self.model_dir, local_only=False)
        except Exception as e:
            print(f"[STT] Download von {name} fehlgeschlagen: {e}")
            self._download_error = f"Download fehlgeschlagen ({type(e).__name__}). Internetverbindung prüfen."
        finally:
            self._downloading = None

    def transcribe(self, data, name=DEFAULT_MODEL, language="de"):
        """WAV-Bytes -> {"text", "duration"}."""
        audio = read_wav(data)
        duration = round(len(audio) / SAMPLE_RATE, 1)
        if not self.available():
            raise SpeechError("faster-whisper ist nicht installiert (pip install -r requirements.txt).")
        path = self.model_path(name)
        if path is None:
            raise SpeechError("Sprachmodell fehlt: im Settings-Tab unter „Spracheingabe“ herunterladen.")
        if not len(audio) or not np.any(audio):
            return {"text": "", "duration": duration}
        with self._lock:
            self._cancel_timer()
            try:
                if self._name != name:
                    self._model = self._name = None     # altes Modell zuerst freigeben
                    self._model = _load_model(path)
                    self._name = name
                segments, _ = self._model.transcribe(
                    audio, language=None if language == "auto" else language,
                    vad_filter=True,                    # Stille weglassen, sonst erfindet Whisper Text
                    beam_size=5, condition_on_previous_text=False)
                text = " ".join(s.text.strip() for s in segments).strip()
            finally:
                self._start_timer()
        return {"text": text, "duration": duration}

    def unload(self):
        with self._lock:
            self._cancel_timer()
            self._model = self._name = None

    def _start_timer(self):
        self._uses += 1
        if self._model is None or self.idle_seconds <= 0:
            return
        self._timer = threading.Timer(self.idle_seconds, self._unload_if_unused, args=(self._uses,))
        self._timer.daemon = True
        self._timer.start()

    def _cancel_timer(self):
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    def _unload_if_unused(self, uses):
        with self._lock:
            if uses == self._uses:                      # seit dem Start des Timers nicht benutzt
                self._model = self._name = None
                self._timer = None
