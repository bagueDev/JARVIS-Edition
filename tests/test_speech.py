"""Sprachausgabe: Vorgelesen wird nur die Antwort, auch nach Tool-Aufrufen."""
import json

import pytest

import chat_fakes


@pytest.fixture
def be(tmp_path, monkeypatch):
    be, _ = chat_fakes.make_backend(tmp_path, monkeypatch, [])
    be.spoken = []
    # nichts abspielen, nur festhalten, was nach der Bereinigung vorgelesen würde
    monkeypatch.setattr(be, "_speak_text", lambda text: be.spoken.append(be._clean_for_speech(text)))
    return be


def _language(be, monkeypatch, lang):
    monkeypatch.setattr(be, "_kokoro_settings", lambda: ("http://127.0.0.1:1", lang, "x", 1.0, False))


class ThinkingResponse(chat_fakes.FakeResponse):
    """Wie FakeResponse, schickt zur Antwort einen Denkprozess (mit und ohne Streaming)."""

    def json(self):
        data = super().json()
        if not self.calls:
            data["choices"][0]["message"]["reasoning_content"] = "Geheime Überlegung."
        return data

    def iter_lines(self):
        if not self.calls:
            delta = {"reasoning_content": "Geheime Überlegung."}
            yield b"data: " + json.dumps({"choices": [{"delta": delta}]}).encode()
        yield from super().iter_lines()


def _chat(be, monkeypatch, rounds, speak=True):
    llm = chat_fakes.FakeLLM(rounds)

    def post(url, payload, *args, **kwargs):
        response = llm.post(url, payload)
        response.__class__ = ThinkingResponse
        return response

    monkeypatch.setattr(be, "_post_chat", post)
    history = [{"role": "user", "content": "Hallo"}]
    statuses = [item[1] for item in be.generate_chat(history, "", 0.1, 512, 1.0, 0.9, 40, None, speak_active=speak)]
    return history, statuses


def test_reasoning_is_shown_but_not_spoken(be, monkeypatch):
    history, _ = _chat(be, monkeypatch, [])
    assert be.spoken == ["Fertig."]
    assert "Geheime Überlegung." in history[-1]["content"]


def test_answer_after_tool_call_is_spoken(be, monkeypatch):
    history, statuses = _chat(be, monkeypatch, [[("list_directory", {"path": "."})]])
    assert be.spoken == ["Fertig."]
    assert "list_directory" in history[-1]["content"]
    assert any("Lese vor" in s for s in statuses)
    assert "Lese vor" not in statuses[-1]


def test_nothing_is_spoken_when_switched_off(be, monkeypatch):
    _chat(be, monkeypatch, [[("list_directory", {"path": "."})]], speak=False)
    assert be.spoken == []


@pytest.mark.parametrize("lang, hint", [("DE", "Code im Chat."), ("EN", "Code in the chat.")])
def test_code_blocks_are_only_announced(be, monkeypatch, lang, hint):
    _language(be, monkeypatch, lang)
    text = "Hier:\n\n```python\nimport os\nprint('```')\n```\n\n```bash\nls\n```\n\nFertig."
    assert be._clean_for_speech(text) == f"Hier: {hint} Fertig."


@pytest.mark.parametrize("text, expected", [
    ("Nutze ```ls -la```\nDann weiter.", "Nutze ls -la Dann weiter."),
    ("Nutze `patch_file`.", "Nutze patch_file."),
    ("So: ```python\nx = 1\n```\nEnde.", "So: Code im Chat. Ende."),
    ("Anfang.\n```python\nx = 1", "Anfang. Code im Chat."),
    ("~~~\nx = 1\n~~~\nEnde.", "Code im Chat. Ende."),
    ("````md\n```\ninnen\n```\n````\nEnde.", "Code im Chat. Ende."),
])
def test_code_variants(be, monkeypatch, text, expected):
    _language(be, monkeypatch, "DE")
    assert be._clean_for_speech(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("<think>\ngeheim\n</think>\nAntwort.", "Antwort."),
    ("geheim\n</think>\n\nAntwort.", "Antwort."),
    ("<think>\nnur geheim", ""),
    ("Das Tag <think> steht im Text.", "Das Tag <think> steht im Text."),
    ("Antwort.\n\n<details>\n<summary>🧠 Denkprozess</summary>\n\ngeheim\n\n</details>", "Antwort."),
    ("_🔧 read_file wird ausgeführt..._\nAntwort.", "Antwort."),
])
def test_reasoning_and_ui_markup_are_removed(be, text, expected):
    assert be._clean_for_speech(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("Gern geschehen 😊!", "Gern geschehen!"),
    ("✅ Erledigt 👍🏽 und 👨‍👩‍👧 gespeichert ⚠️", "Erledigt und gespeichert"),
    ("1️⃣ Start 🇩🇪 ⭐", "1 Start"),
    ("Hallo :) Bis dann ;-). Super :D ^^", "Hallo Bis dann. Super"),
    ("🎉", ""),
])
def test_smileys_are_not_spoken(be, text, expected):
    assert be._clean_for_speech(text) == expected


@pytest.mark.parametrize("text", [
    "Müller zahlt 5 € bei 20 °C – schön.",
    "Hinweis: (siehe oben) um 12:30, Verhältnis 1:3.",
    "8) Achter Punkt: Pfad C:Daten",
])
def test_normal_characters_are_kept(be, text):
    assert be._clean_for_speech(text) == text

