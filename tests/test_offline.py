"""Offline-Betrieb: keine CDN-Abhängigkeiten im Frontend, tiktoken-Tabelle liegt im Projekt."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_frontend_loads_no_external_scripts_or_styles():
    html = open(os.path.join(ROOT, "static", "index.html"), encoding="utf-8").read()
    tags = re.findall(r"<(?:script|link)\b[^>]*>", html)
    external = [t for t in tags
                if (t.startswith("<script") or 'rel="stylesheet"' in t) and re.search(r'(?:src|href)="(?:https?:)?//', t)]
    assert external == []
    for path in re.findall(r'(?:src|href)="/static/(vendor/[^"]+)"', html):
        assert os.path.isfile(os.path.join(ROOT, "static", path)), path


def test_katex_fonts_are_bundled():
    base = os.path.join(ROOT, "static", "vendor", "katex")
    css = open(os.path.join(base, "katex.min.css"), encoding="utf-8").read()
    fonts = re.findall(r"url\((fonts/[^)]+\.woff2)\)", css)
    assert fonts
    for path in fonts:
        assert os.path.isfile(os.path.join(base, path)), path


def test_tiktoken_works_from_bundled_cache():
    import backend  # setzt TIKTOKEN_CACHE_DIR
    import tiktoken
    assert os.environ["TIKTOKEN_CACHE_DIR"].endswith("tiktoken_cache")
    assert os.path.isfile(os.path.join(ROOT, "tiktoken_cache", "9b5ad71b2ce5302211f9c61530b329a4922fc6a4"))
    assert len(tiktoken.get_encoding("cl100k_base").encode("Hallo Jarvis")) > 0
