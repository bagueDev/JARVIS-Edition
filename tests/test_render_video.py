"""render_video: Prüfungen ohne Browser, dazu echte Läufe mit Chromium und ffmpeg (sonst übersprungen)."""
import json
import os
import shutil
import socket
import subprocess
import threading

import pytest

import backend
import video_render


@pytest.fixture
def be(tmp_path):
    obj = backend.LLMBackend.__new__(backend.LLMBackend)
    obj.tool_mode = "edit"
    obj.allowed_base = str(tmp_path / "work")
    obj._pending_confirms = {}
    obj._config_file = str(tmp_path / "config.json")
    os.makedirs(obj.allowed_base)
    # Der Jarvis-Ordner zählt immer als erlaubt, im Test nur den Arbeitsordner zulassen
    base = os.path.realpath(obj.allowed_base)
    obj._is_path_allowed = lambda p: os.path.commonpath([os.path.realpath(p), base]) == base
    return obj


def page(be, name, html):
    path = os.path.join(be.allowed_base, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path


def call(be, **args):
    return be.execute_tool("render_video", args)


def test_check_options():
    options, error = video_render.check_options(15, 1081, 1920)
    assert error is None and options == {"duration": 15.0, "width": 1080, "height": 1920, "fps": 30}
    for bad in [(0,), (61,), ("x",), (5, 5000, 100), (5, 3840, 3840), (5, 100, 100, 120), (float("nan"),)]:
        assert video_render.check_options(*bad)[0] is None, bad


def test_registered_as_write_tool(be):
    assert "render_video" in backend.LLMBackend.WRITE_TOOLS
    assert "render_video" in backend.LLMBackend.CONFIRM_TOOLS
    be.tool_mode = "read_only"
    assert "read-only" in call(be, html_path="a.html", duration=1)


def test_rejects_bad_paths(be, tmp_path):
    page(be, "a.html", "<p>")
    outside = tmp_path / "outside.html"
    outside.write_text("<p>")
    os.symlink(outside, os.path.join(be.allowed_base, "link.html"))
    for path in [str(outside), "link.html"]:
        assert "Zugriff verweigert" in call(be, html_path=path, duration=1) or \
            "Sicherheitswarnung" in call(be, html_path=path, duration=1)
    assert "Zugriff verweigert" in call(be, html_path="a.html", duration=1, output_path=str(tmp_path / "x.mp4"))
    assert ".mp4" in call(be, html_path="a.html", duration=1, output_path="x.txt")
    assert "nicht gefunden" in call(be, html_path="fehlt.html", duration=1)
    assert "requires" in call(be, html_path="a.html")


# ---------- echte Läufe ----------

def _chromium_available():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            return os.path.exists(pw.chromium.executable_path)
    except Exception:
        return False


real = pytest.mark.skipif(not shutil.which("ffmpeg") or not _chromium_available(),
                          reason="ffmpeg oder Chromium fehlt")


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
         "stream=codec_name,width,height,pix_fmt,nb_read_frames", "-of", "json", path],
        capture_output=True, text=True, check=True).stdout
    return json.loads(out)["streams"][0]


def pixel(path, second, x, y):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(second), "-i", path, "-frames:v", "1",
         "-vf", f"format=rgb24,crop=2:2:{x}:{y}", "-f", "rawvideo", "-"],
        capture_output=True, check=True).stdout
    return tuple(raw[:3])


def close(color, expected):
    return all(abs(a - b) < 25 for a, b in zip(color, expected))


@real
def test_render_frame_is_exact(be):
    # Erste Sekunde rot, danach blau; eine eigene Animationsschleife darf nicht stören
    page(be, "clip.html", """<canvas id=c width=320 height=240></canvas><script>
      const x = document.getElementById('c').getContext('2d');
      const paint = color => { x.fillStyle = color; x.fillRect(0, 0, 320, 240); };
      window.renderFrame = t => paint(t < 1 ? '#ff0000' : '#0000ff');
      requestAnimationFrame(function loop() { paint('#00ff00'); requestAnimationFrame(loop); });
    </script>""")
    result = call(be, html_path="clip.html", duration=2, width=320, height=240, fps=10)
    assert result.startswith("✅"), result
    assert "⚠️" not in result, result
    video = os.path.join(be.allowed_base, "clip.mp4")
    info = probe(video)
    assert (info["codec_name"], info["width"], info["height"], info["pix_fmt"], info["nb_read_frames"]) == \
        ("h264", 320, 240, "yuv420p", "20")
    assert close(pixel(video, 0.5, 0, 0), (255, 0, 0))
    assert close(pixel(video, 1.5, 318, 238), (0, 0, 255))
    # zweiter Lauf überschreibt nichts
    assert "clip_2.mp4" in call(be, html_path="clip.html", duration=0.2, width=320, height=240, fps=10)
    assert not [f for f in os.listdir(be.allowed_base) if f.endswith(".part.mp4")]


@real
def test_css_animation_follows_timeline(be):
    page(be, "css.html", """<style>#b{width:100vw;height:100vh;background:red;
      animation:k 0.1s linear 1s forwards}@keyframes k{to{background:blue}}</style><div id=b></div>""")
    result = call(be, html_path="css.html", duration=2, width=320, height=240, fps=10)
    assert result.startswith("✅"), result
    video = os.path.join(be.allowed_base, "css.mp4")
    assert close(pixel(video, 0.5, 10, 10), (255, 0, 0))
    assert close(pixel(video, 1.5, 10, 10), (0, 0, 255))


@real
def test_error_messages_help_the_model(be):
    page(be, "still.html", "<h1>Hallo</h1>")
    result = call(be, html_path="still.html", duration=1)
    assert result.startswith("❌") and "renderFrame" in result and "<canvas" in result
    page(be, "wrong.html", "<style>p{animation:k 1s}@keyframes k{to{opacity:0}}</style><p>x</p>"
                           "<script>function window_renderFrame(t) {}</script>")
    result = call(be, html_path="wrong.html", duration=1)
    assert "keine Funktion" in result, result
    page(be, "broken.html", "<script>window.renderFrame = t => nope();</script>")
    result = call(be, html_path="broken.html", duration=1, width=320, height=240)
    assert "t=0.00" in result and "nope" in result
    assert not [f for f in os.listdir(be.allowed_base) if f.endswith(".mp4")]


@real
def test_endless_loop_is_aborted(be):
    page(be, "loop.html", "<script>window.renderFrame = t => { while (t > 0) {} };</script>")
    result = call(be, html_path="loop.html", duration=1, width=320, height=240, fps=10)
    assert "hängt bei t=0.10" in result, result
    assert os.listdir(be.allowed_base) == ["loop.html"]


@real
def test_example_from_error_message_renders(be):
    page(be, "beispiel.html", video_render.EXAMPLE)
    result = call(be, html_path="beispiel.html", duration=1, width=1080, height=1920, fps=5)
    assert result.startswith("✅") and "⚠️" not in result, result


@real
def test_page_has_no_network_and_only_its_folder(be, tmp_path):
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen()
    port = server.getsockname()[1]
    hits = []

    def accept():
        while True:
            try:
                connection, _ = server.accept()
            except OSError:
                return
            hits.append(1)
            connection.close()

    threading.Thread(target=accept, daemon=True).start()
    (tmp_path / "geheim.js").write_text("window.leaked = true;")
    page(be, "net.html", f"""<img src="http://127.0.0.1:{port}/a.png">
      <script src="../geheim.js"></script><script src="file://{tmp_path}/geheim.js"></script><script>
      fetch('http://127.0.0.1:{port}/f').catch(() => 0);
      fetch('http://localhost:{port}/g', {{mode: 'no-cors'}}).catch(() => 0);
      try {{ new WebSocket('ws://127.0.0.1:{port}/w'); }} catch (e) {{}}
      navigator.sendBeacon('http://127.0.0.1:{port}/b', 'x');
      try {{ new Worker(URL.createObjectURL(new Blob(
        ["fetch('http://127.0.0.1:{port}/k').catch(()=>0)"]))); }} catch (e) {{}}
      window.renderFrame = t => {{ document.body.style.background = window.leaked ? 'red' : 'rgb(0,' +
        Math.round(t * 100) + ',0)'; }};
    </script>""")
    try:
        result = call(be, html_path="net.html", duration=1, width=320, height=240, fps=10)
    finally:
        server.close()
    assert result.startswith("✅"), result
    assert hits == []
    assert "Netzwerk ist gesperrt" in result and "außerhalb des HTML-Ordners" in result
    assert close(pixel(os.path.join(be.allowed_base, "net.mp4"), 0, 100, 100), (0, 0, 0))
