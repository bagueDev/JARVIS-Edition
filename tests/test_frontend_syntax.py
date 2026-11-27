"""Ein Syntaxfehler in einem Skript der index.html legt die ganze Oberfläche lahm (keine Tabs, keine Knöpfe)."""
import os
import re
import shutil
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.mark.skipif(not shutil.which("node"), reason="node nicht installiert")
def test_inline_scripts_have_valid_syntax(tmp_path):
    html = open(os.path.join(ROOT, "static", "index.html"), encoding="utf-8").read()
    scripts = list(re.finditer(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S))
    assert scripts
    for i, match in enumerate(scripts):
        path = tmp_path / f"inline_{i}.js"
        path.write_text(match.group(1), encoding="utf-8")
        result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)
        line = html[:match.start()].count("\n") + 1
        assert result.returncode == 0, f"Skript ab Zeile {line} in index.html:\n{result.stderr[:800]}"
