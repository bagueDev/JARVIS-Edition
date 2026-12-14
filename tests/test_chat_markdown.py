"""Markdown in Antworten: Überschriften, Listen, Tabellen usw. Modelltext wird nie zu eigenem HTML."""
import json
import os
import re
import shutil
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node nicht installiert")
FUNCTIONS = ("escapeHtml", "mdInline", "mdCells", "mdTable", "mdList", "renderMarkdown", "formatContent")


def _render(tmp_path, texts, markdown=True):
    """Lässt formatContent aus der index.html in node laufen."""
    html = open(os.path.join(ROOT, "static", "index.html"), encoding="utf-8").read()
    parts = [re.search(rf"^( *)function {name}\(.*?^\1}}$", html, re.S | re.M).group(0) for name in FUNCTIONS]
    parts += re.findall(r"^ *const MD_[A-Z_]+ = .*;$", html, re.M)
    parts += ["function extractMath(text) { return text; }",
              f"console.log(JSON.stringify({json.dumps(texts)}.map(t => formatContent(t, {json.dumps(markdown)}))));"]
    script = tmp_path / "render.js"
    script.write_text("\n".join(parts), encoding="utf-8")
    result = subprocess.run(["node", str(script)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr[:800]
    return json.loads(result.stdout)


def test_headings_lists_quote_rule(tmp_path):
    shown = _render(tmp_path, ["# Titel\n\n## Teil *zwei*\nText **fett**\n\n- a\n- b\n  - b1\n\n1. eins\n2. zwei\n\n> Zitat\n\n---\nEnde"])[0]
    assert '<div class="md-h md-h1">Titel</div>' in shown
    assert '<div class="md-h md-h2">Teil <em>zwei</em></div>' in shown
    assert "<strong>fett</strong>" in shown
    assert '<ul class="md-list"><li>a</li><li>b<ul class="md-list"><li>b1</li></ul></li></ul>' in shown
    assert '<ol class="md-list"><li>eins</li><li>zwei</li></ol>' in shown
    assert '<blockquote class="md-quote"><p class="md-p">Zitat</p></blockquote>' in shown
    assert '<hr class="md-hr">' in shown and "#" not in shown


def test_ordered_list_start_and_tasks(tmp_path):
    shown = _render(tmp_path, ["3. drei\n4. vier", "- [ ] offen\n- [x] erledigt"])
    assert '<ol class="md-list" start="3">' in shown[0]
    assert "☐ offen" in shown[1] and "☑ erledigt" in shown[1]


def test_table_with_alignment(tmp_path):
    shown = _render(tmp_path, ["| Name | Wert |\n|:-----|-----:|\n| a | 1 |\n| b \\| c | 2 |\n\nDanach"])[0]
    assert '<table class="md-table"><thead><tr><th style="text-align:left">' not in shown   # links ist Standard
    assert "<th>Name</th>" in shown and '<th style="text-align:right">Wert</th>' in shown
    assert '<td>a</td><td style="text-align:right">1</td>' in shown
    assert "<td>b | c</td>" in shown                     # \| ist ein Strich im Text
    assert shown.endswith('<p class="md-p">Danach</p>')


def test_heading_right_after_tool_block(tmp_path):
    # Backend hängt die Antwort ohne Zeilenumbruch an "</details>" (Tool-Block vor der eigentlichen Antwort)
    text = "<details>\n<summary>🔧 **analyze_project** ✅ (6 Zeichen)</summary>\n\n```\nErgebnis\n```\n</details>## Überblick\n\nText"
    shown = _render(tmp_path, [text])[0]
    assert '<div class="md-h md-h2">Überblick</div>' in shown and "##" not in shown
    assert shown.index("<details>") < shown.index("md-h2")
    plain = _render(tmp_path, [text], markdown=False)[0]
    assert "<details>" in plain and not plain.startswith("<br>")


def test_code_stays_code(tmp_path):
    shown = _render(tmp_path, ["Nutze `*nicht kursiv*` und `__init__`\n\n```python\n# kein Titel\n- keine Liste\n```"])[0]
    assert "<em>" not in shown and "md-h" not in shown and "md-list" not in shown
    assert "*nicht kursiv*" in shown and "__init__" in shown and "# kein Titel" in shown


def test_snake_case_and_math_like_text_stay_plain(tmp_path):
    shown = _render(tmp_path, ["Die Funktion read_file_full und 2 * 3 * 4 sind normal."])[0]
    assert "<em>" not in shown


@pytest.mark.parametrize("text", [
    "<script>alert(1)</script>",
    "<img src=x onerror=alert(1)>",
    "[klick](javascript:alert(1))",
    '[klick](https://example.org/" onmouseover="alert(1))',
    "| <b>x</b> |\n|---|\n| <script>y</script> |",
    "# <svg onload=alert(1)>",
])
def test_model_text_never_becomes_markup(tmp_path, text):
    shown = _render(tmp_path, [text])[0]
    assert "<script" not in shown and "<img" not in shown and "<svg" not in shown and "<b>" not in shown
    assert "javascript:" not in shown or 'href="javascript:' not in shown
    for attrs in re.findall(r"<a ([^>]*)>", shown):
        assert re.fullmatch(r'href="https?://[^"]*" target="_blank" rel="noopener noreferrer" class="md-a"', attrs), attrs


def test_safe_link(tmp_path):
    shown = _render(tmp_path, ["Siehe [Doku](https://example.org/a?b=1&c=2)."])[0]
    assert '<a href="https://example.org/a?b=1&amp;c=2" target="_blank" rel="noopener noreferrer" class="md-a">Doku</a>' in shown


def test_user_messages_keep_plain_text(tmp_path):
    shown = _render(tmp_path, ["# keine Überschrift\n- keine Liste\n**fett**"], markdown=False)[0]
    assert shown == "# keine Überschrift<br>- keine Liste<br><strong>fett</strong>"
