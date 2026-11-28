"""Statuszeilen und Tool-Namen erscheinen im Chat formatiert, nicht mit rohen "_" und "**"."""
import json
import os
import re
import shutil
import subprocess

import pytest

import chat_fakes

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node nicht installiert")


def _function(html, name):
    match = re.search(rf"^( *)function {name}\(.*?^\1}}$", html, re.S | re.M)
    assert match, name
    return match.group(0)


def _render(tmp_path, texts):
    """Lässt formatContent aus der index.html in node laufen."""
    html = open(os.path.join(ROOT, "static", "index.html"), encoding="utf-8").read()
    script = tmp_path / "render.js"
    script.write_text("\n".join([
        _function(html, "escapeHtml"), _function(html, "formatContent"),
        "function extractMath(text) { return text; }",
        f"console.log(JSON.stringify({json.dumps(texts)}.map(formatContent)));",
    ]), encoding="utf-8")
    result = subprocess.run(["node", str(script)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr[:800]
    return json.loads(result.stdout)


def test_status_lines_from_backend_are_italic(tmp_path, monkeypatch):
    be, _ = chat_fakes.make_backend(tmp_path, monkeypatch, [[("list_directory", {"path": "."})]])
    history, _ = chat_fakes.run_chat(be)
    content = history[-1]["content"]
    assert "_🔧 list_directory wird ausgeführt..._" in content

    shown = _render(tmp_path, [content])[0]
    assert '<em class="text-gray-400">🔧 list_directory wird ausgeführt...</em>' in shown
    assert "<summary>🔧 <strong>list_directory</strong> ✅" in shown
    assert "**" not in shown.split("</summary>")[0]
    # im Verlauf bleibt die Markierung, sonst ginge die Zeile wieder ans Modell
    assert "wird ausgeführt" not in be._strip_ui_markup(content)


def test_all_status_variants(tmp_path):
    texts = ["_⏸️ write_file: Bestätigung angefragt_",
             "Text\n\n_✂️ write_file: Aufruf unvollständig_\n\nWeiter",
             "_⏸️ write_file: Bestätigung angefragt_ [Abgebrochen] | Zeit: 3.0s"]
    for shown in _render(tmp_path, texts):
        assert '<em class="text-gray-400">' in shown and "_<" not in shown and ">_" not in shown
        assert not re.search(r"_(?!file)", shown)


@pytest.mark.parametrize("text", [
    "Die Datei heißt _init_.py",
    "Schreib _wichtig_ so.",
    "```\n_🔧 x wird ausgeführt..._\n```",
    "Er schrieb: _🔧 x wird ausgeführt..._",
])
def test_other_underscores_stay(tmp_path, text):
    shown = _render(tmp_path, [text])[0]
    assert "<em" not in shown and shown.count("_") == text.count("_")
