"""Gemeinsame Helfer für Tests der Chat-Schleife: echtes Backend, nachgestellter llama-server.

Alles läuft in temporären Ordnern, kein Netz, kein Modell, die echte config.json bleibt unberührt.
"""
import json

import backend


class FakeResponse:
    status_code = 200
    text = ""

    def __init__(self, calls, text):
        self.calls, self.answer = calls, text
        # eine Runde als Cut([...]) simuliert den Abbruch am Antwortlimit
        self.finish = "length" if isinstance(calls, Cut) else None

    @staticmethod
    def _args(a):
        # Text wird unverändert gesendet, damit sich unfertiges JSON nachstellen lässt
        return a if isinstance(a, str) else json.dumps(a)

    def raise_for_status(self):
        pass

    def json(self):
        # wie llama-server ohne Streaming: tool_calls OHNE "index"
        message = {"role": "assistant", "content": self.answer}
        if self.calls:
            message["tool_calls"] = [
                {"type": "function", "function": {"name": n, "arguments": self._args(a)}} for n, a in self.calls]
        return {"choices": [{"message": message, "finish_reason": self.finish}]}

    def iter_lines(self):
        deltas = [{"tool_calls": [{"index": i, "function": {"name": n, "arguments": self._args(a)}}]}
                  for i, (n, a) in enumerate(self.calls)]
        if self.answer:
            deltas.append({"content": self.answer})
        for delta in deltas:
            yield b"data: " + json.dumps({"choices": [{"delta": delta}]}).encode()
        if self.finish:
            yield b"data: " + json.dumps({"choices": [{"delta": {}, "finish_reason": self.finish}]}).encode()
        yield b"data: [DONE]"


class Cut(list):
    """Tool-Aufrufe einer Antwort, die am Limit abgeschnitten wurde."""


class FakeLLM:
    """Antwortet der Reihe nach mit den Tool-Aufrufen aus `rounds`, danach mit "Fertig."."""

    def __init__(self, rounds):
        self.rounds = list(rounds)
        self.requests = []

    def post(self, url, payload, *args, **kwargs):
        self.requests.append(json.loads(json.dumps(payload)))
        if self.rounds:
            return FakeResponse(self.rounds.pop(0), "")
        return FakeResponse([], "Fertig.")


def make_backend(tmp_path, monkeypatch, rounds, confirm=False):
    chats = tmp_path / "saved_chats"
    chats.mkdir(exist_ok=True)
    monkeypatch.setattr(backend, "CHAT_DIR", str(chats))
    monkeypatch.setattr(backend, "TOOLS_DIR", str(chats / "downloads"))
    monkeypatch.setattr(backend, "log_security_event", lambda *a, **k: None)
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"confirm_tools": confirm}), encoding="utf-8")
    be = backend.LLMBackend()
    be._config_file = str(config)
    be.chroma_path = str(tmp_path / "chroma_db")
    be._chroma_initialized = False
    be.collection = None
    be.use_rag = False
    be.project_rag = False
    be.current_knowledge = None
    be.scan_context = None
    be.tool_mode = "edit"
    be.allowed_base = be.scan_root = str(tmp_path)
    be.llama_server_url = "http://127.0.0.1:9"
    llm = FakeLLM(rounds)
    be._post_chat = llm.post
    be._model_supports_tools = lambda: True
    be._calibrate_tokens = lambda messages: None
    be._effective_ctx = lambda ctx: 0
    return be, llm


def start_chat(be, message="mach das"):
    history = [{"role": "user", "content": message}]
    return be.generate_chat(history, "System", 0.7, 1024, 1.0, 0.9, 40, None)


def run_chat(be, decide=None):
    """Lässt den Chat komplett laufen. `decide(anfrage)` beantwortet Rückfragen; ohne Antwort bleibt
    die Entscheidung leer. Rückgabe: (Verlauf, Liste der Rückfragen)."""
    history, requests = [], []
    for item in start_chat(be):
        history = item[0]
        if len(item) > 4:
            requests.append(item[4])
            if decide:
                item[4]["decision"] = decide(item[4])
    return history, requests
