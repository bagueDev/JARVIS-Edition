"""Spracheingabe: WAV-Prüfung, Modellverwaltung, Endpunkte. Ohne echtes Modell und ohne Netz."""
import io
import os
import threading
import wave

import numpy as np
import pytest

import stt


def wav(seconds=1.0, rate=16000, channels=1, width=2, value=1000):
    frames = int(seconds * rate)
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(width)
        w.setframerate(rate)
        w.writeframes(int(value).to_bytes(width, "little", signed=True) * frames * channels)
    return out.getvalue()


class FakeModel:
    def __init__(self):
        self.calls = []

    def transcribe(self, audio, **options):
        self.calls.append((len(audio), options))
        part = type("Segment", (), {})
        a, b = part(), part()
        a.text, b.text = " Hallo ", " Jarvis. "
        return iter([a, b]), None


@pytest.fixture
def speech(monkeypatch, tmp_path):
    """SpeechToText mit gefälschtem Download und Modell; 'heruntergeladen' sind Ordner in tmp_path."""
    loaded = []

    def download(name, model_dir, local_only):
        path = os.path.join(model_dir, name)
        if local_only:
            if not os.path.isdir(path):
                raise FileNotFoundError(name)
        else:
            install(path)
        return path

    def load(path):
        model = FakeModel()
        loaded.append((os.path.basename(path), model))
        return model

    monkeypatch.setattr(stt, "_download_model", download)
    monkeypatch.setattr(stt, "_load_model", load)
    monkeypatch.setattr(stt.SpeechToText, "available", staticmethod(lambda: True))
    obj = stt.SpeechToText(model_dir=str(tmp_path / "models"))
    obj.loaded_models = loaded
    yield obj
    obj.unload()


def install(path, files=("model.bin", "config.json", "tokenizer.json")):
    os.makedirs(path, exist_ok=True)
    for name in files:
        open(os.path.join(path, name), "w").close()


def installed(speech, name="large-v3-turbo", **kwargs):
    install(os.path.join(speech.model_dir, name), **kwargs)


def test_read_wav():
    audio = stt.read_wav(wav(0.5))
    assert len(audio) == 8000 and audio.dtype == np.float32 and abs(audio[0] - 1000 / 32768) < 1e-6


@pytest.mark.parametrize("data", [
    b"", b"kein wav", wav(rate=44100), wav(channels=2), wav(width=1, value=1),
    wav(seconds=stt.MAX_SECONDS + 6),
])
def test_read_wav_rejects(data):
    with pytest.raises(stt.SpeechError):
        stt.read_wav(data)


def test_transcribe_loads_once_and_joins_segments(speech):
    installed(speech)
    assert speech.transcribe(wav(2)) == {"text": "Hallo Jarvis.", "duration": 2.0}
    speech.transcribe(wav(1), language="auto")
    assert [name for name, _ in speech.loaded_models] == ["large-v3-turbo"]
    calls = speech.loaded_models[0][1].calls
    assert calls[0][1]["language"] == "de" and calls[0][1]["vad_filter"] is True
    assert calls[1][1]["language"] is None


def test_switching_model_loads_the_other_one(speech):
    installed(speech)
    installed(speech, "small")
    speech.transcribe(wav(), name="large-v3-turbo")
    speech.transcribe(wav(), name="small")
    assert [name for name, _ in speech.loaded_models] == ["large-v3-turbo", "small"]
    assert speech.status()["loaded"] == "small"


def test_silence_needs_no_model(speech):
    installed(speech)
    assert speech.transcribe(wav(value=0))["text"] == ""
    assert speech.transcribe(wav(seconds=0))["text"] == ""
    assert speech.loaded_models == []


def test_missing_or_incomplete_model(speech):
    with pytest.raises(stt.SpeechError, match="herunterladen"):
        speech.transcribe(wav())
    installed(speech, files=("config.json",))       # abgebrochener Download
    assert speech.model_path("large-v3-turbo") is None
    assert speech.model_path("../../etc") is None


def test_idle_model_is_unloaded(speech):
    installed(speech)
    speech.idle_seconds = 0.05
    speech.transcribe(wav())
    speech._timer.join(2)
    assert speech.status()["loaded"] is None
    speech.transcribe(wav())
    assert len(speech.loaded_models) == 2


def test_outdated_timer_keeps_the_model(speech):
    installed(speech)
    speech.transcribe(wav())
    old = speech._uses
    speech.transcribe(wav())
    speech._unload_if_unused(old)                   # Timer, der schon lief, als neu diktiert wurde
    assert speech.status()["loaded"] == "large-v3-turbo"


def test_download(speech):
    assert [m["downloaded"] for m in speech.status()["models"]] == [False, False]
    speech.start_download("small")
    speech._download_thread.join(2)
    status = speech.status()
    assert status["downloading"] is None and status["download_error"] is None
    assert {m["name"]: m["downloaded"] for m in status["models"]} == {"large-v3-turbo": False, "small": True}
    with pytest.raises(stt.SpeechError):
        speech.start_download("tiny")


def test_only_one_download_and_errors_are_reported(speech, monkeypatch):
    release = threading.Event()

    def failing(name, model_dir, local_only):
        if local_only:
            raise FileNotFoundError(name)
        release.wait(2)
        raise ConnectionError("offline")

    monkeypatch.setattr(stt, "_download_model", failing)
    speech.start_download("small")
    with pytest.raises(stt.SpeechError, match="läuft bereits"):
        speech.start_download("large-v3-turbo")
    release.set()
    speech._download_thread.join(2)
    assert "ConnectionError" in speech.status()["download_error"]
    assert speech.status()["downloading"] is None


# ---------- Endpunkte ----------

@pytest.fixture
def client(monkeypatch, speech):
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    import server
    config = {}
    # echte config.json weder lesen noch schreiben
    monkeypatch.setattr(server, "load_config", lambda: dict(config))
    monkeypatch.setattr(server, "save_config", config.update)
    monkeypatch.setattr(server, "speech", speech)
    c = TestClient(server.app, base_url="http://localhost", client=("127.0.0.1", 50000))
    c.config = config
    return c


def post_audio(client, data, **kwargs):
    return client.post("/api/stt", files={"audio": ("a.wav", data, "audio/wav")}, **kwargs)


def test_endpoint_transcribes_with_configured_model(client, speech):
    installed(speech, "small")
    assert client.post("/api/stt/settings", data={"model": "small", "language": "en"}).status_code == 200
    assert client.config == {"stt_model": "small", "stt_language": "en"}
    response = post_audio(client, wav())
    assert response.json() == {"text": "Hallo Jarvis.", "duration": 1.0}
    assert speech.loaded_models[0][1].calls[0][1]["language"] == "en"


def test_endpoint_status(client):
    d = client.get("/api/stt/status").json()
    assert (d["model"], d["language"], d["max_seconds"], d["available"]) == ("large-v3-turbo", "de", 120, True)


def test_endpoint_errors(client):
    assert "herunterladen" in post_audio(client, wav()).json()["detail"]
    assert post_audio(client, b"x").status_code == 400
    assert post_audio(client, b"x" * (stt.MAX_BYTES + 1)).status_code == 413
    assert client.post("/api/stt/settings", data={"model": "x", "language": "de"}).status_code == 400
    assert client.post("/api/stt/settings", data={"model": "small", "language": "xx"}).status_code == 400
    assert client.post("/api/stt/download", data={"model": "x"}).status_code == 400
    assert client.config == {}


def test_foreign_website_cannot_use_it(client, speech):
    installed(speech)
    assert post_audio(client, wav(), headers={"origin": "http://boese.example"}).status_code == 403
    assert speech.loaded_models == []
