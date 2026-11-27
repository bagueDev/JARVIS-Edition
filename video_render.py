"""Rendert eine HTML-Seite Bild für Bild zu einem MP4 (Tool render_video).

Die Seite definiert window.renderFrame(t) (t in Sekunden) und/oder nutzt CSS-Animationen. Jedes Bild
wird für seinen Zeitpunkt neu gezeichnet und fotografiert, deshalb ruckelt nichts, auch wenn das
Rendern länger dauert als der Clip.

Die Seite stammt meist vom Modell: Sie läuft ohne Netzwerk und bekommt nur Dateien aus dem Ordner
der HTML-Datei.

Aufruf als eigener Prozess (Playwright darf nicht in der asyncio-Schleife des Servers laufen):
    python video_render.py '{"html": ..., "output": ..., "duration": 10}'
Die letzte Zeile der Ausgabe ist das Ergebnis als JSON.
"""
import json
import os
import subprocess
import sys
import tempfile
import threading
from urllib.parse import quote, unquote, urlsplit

DEFAULTS = {"width": 1920, "height": 1080, "fps": 30}
MAX_DURATION = 60
MAX_PIXELS = 3840 * 2160
FRAME_TIMEOUT_MS = 10000
ORIGIN = "http://render.local"

EXAMPLE = """<canvas id="c" width="1080" height="1920"></canvas>
<script>
const ctx = document.getElementById('c').getContext('2d');
window.renderFrame = (t) => {              // t = Zeit in Sekunden
  ctx.fillStyle = '#111'; ctx.fillRect(0, 0, 1080, 1920);
  ctx.globalAlpha = Math.min(1, t);        // 1 s einblenden
  ctx.fillStyle = '#fff'; ctx.font = '90px sans-serif'; ctx.textAlign = 'center';
  ctx.fillText('Hallo 👋', 540, 960 - 40 * Math.sin(t * 3));
  ctx.globalAlpha = 1;
};
if (!window.JARVIS_RENDER) {               // Vorschau im Browser
  const start = performance.now();
  (function loop() { renderFrame((performance.now() - start) / 1000); requestAnimationFrame(loop); })();
}
</script>"""

# Läuft vor den Skripten der Seite: eigene Animationsschleifen aus, CSS-Animationen anhalten
_INIT_SCRIPT = """
window.JARVIS_RENDER = true;
window.requestAnimationFrame = () => 0;
(() => {
  const pause = () => {
    const style = document.createElement('style');
    // :where hat keine Spezifität, eigene Abstände der Seite gewinnen
    style.textContent = ':where(body){margin:0}'
      + '*,*::before,*::after{animation-play-state:paused !important;transition:none !important}';
    document.documentElement.appendChild(style);
  };
  if (document.documentElement) pause();
  else new MutationObserver((_, observer) => {
    if (document.documentElement) { observer.disconnect(); pause(); }
  }).observe(document, {childList: true});
})();
"""

# Zeichnet den Zeitpunkt t: CSS-/Web-Animationen spulen, dann renderFrame(t) aufrufen
_SEEK_SCRIPT = """async ([t, timeout]) => {
  const known = window.__jarvisAnimations || (window.__jarvisAnimations = new Set());
  const seek = () => {
    document.getAnimations().forEach(a => known.add(a));
    known.forEach(a => { try { a.pause(); a.currentTime = t * 1000; } catch (e) {} });
  };
  seek();
  if (typeof window.renderFrame === 'function') {
    await Promise.race([
      window.renderFrame(t),
      new Promise((_, reject) => setTimeout(() => reject(new Error('renderFrame antwortet nicht')), timeout)),
    ]);
    seek();
  }
}"""

_CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8", ".htm": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8", ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
}


class RenderError(Exception):
    pass


def check_options(duration, width=None, height=None, fps=None):
    """Prüft die Angaben zum Clip. Rückgabe: (dict, None) oder (None, Fehlermeldung)."""
    try:
        duration = float(duration)
        width = int(width or DEFAULTS["width"])
        height = int(height or DEFAULTS["height"])
        fps = int(fps or DEFAULTS["fps"])
    except (TypeError, ValueError, OverflowError):
        return None, "duration, width, height und fps müssen Zahlen sein."
    if not 0 < duration <= MAX_DURATION:
        return None, f"duration muss zwischen 0 und {MAX_DURATION} Sekunden liegen."
    if not 1 <= fps <= 60:
        return None, "fps muss zwischen 1 und 60 liegen."
    if not (64 <= width <= 3840 and 64 <= height <= 3840) or width * height > MAX_PIXELS:
        return None, "width/height: je 64 bis 3840 Pixel, höchstens 4K (3840×2160)."
    # H.264 mit yuv420p braucht gerade Kantenlängen
    return {"duration": duration, "width": width - width % 2, "height": height - height % 2, "fps": fps}, None


def _inside(path: str, root: str) -> bool:
    return os.path.commonpath([path, root]) == root


def _abort_hanging(t: float, ffmpeg, part: str):
    """Eine Endlosschleife in der Seite lässt sich nicht unterbrechen: Ergebnis melden und Prozess beenden."""
    ffmpeg.kill()
    ffmpeg.wait()
    if os.path.exists(part):
        os.remove(part)
    print(json.dumps({"ok": False, "error": f"renderFrame hängt bei t={t:.2f} s (Endlosschleife?)."},
                     ensure_ascii=False), flush=True)
    os._exit(0)


def _screenshot(page) -> bytes:
    """Foto der Seite. Beim ersten Bild meldet Chromium gelegentlich "Unable to capture screenshot"."""
    from playwright.sync_api import Error as PlaywrightError
    for attempt in range(5):
        try:
            return page.screenshot(type="jpeg", quality=95)
        except PlaywrightError:
            if attempt == 4:
                raise
            page.wait_for_timeout(100)


def render(html: str, output: str, duration: float, width: int, height: int, fps: int) -> dict:
    """Rendert html nach output (MP4). Wirft RenderError mit einer Meldung für das Modell."""
    from playwright.sync_api import Error as PlaywrightError, sync_playwright

    html = os.path.realpath(html)
    root = os.path.dirname(html)
    frames = max(1, round(duration * fps))
    page_errors, missing, blocked = [], [], []

    def handle(route):
        url = urlsplit(route.request.url)
        if f"{url.scheme}://{url.netloc}" != ORIGIN:
            blocked.append(route.request.url)
            return route.abort()
        path = os.path.realpath(unquote(url.path))
        if not _inside(path, root) or not os.path.isfile(path):
            if not url.path.endswith("/favicon.ico"):
                missing.append(unquote(url.path))
            return route.fulfill(status=404, body="")
        kind = _CONTENT_TYPES.get(os.path.splitext(path)[1].lower())
        return route.fulfill(path=path, **({"content_type": kind} if kind else {}))

    part = output + ".part.mp4"
    ffmpeg = None
    with sync_playwright() as pw, tempfile.TemporaryFile() as ffmpeg_log:
        # Der Proxy führt ins Leere: auch was an route() vorbeigeht, erreicht kein Netz
        browser = pw.chromium.launch(
            proxy={"server": "http://127.0.0.1:9"},
            args=["--host-resolver-rules=MAP * ~NOTFOUND",
                  "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"])
        try:
            context = browser.new_context(viewport={"width": width, "height": height},
                                          device_scale_factor=1, service_workers="block")
            context.route("**/*", handle)
            # WebSockets ohne connect_to_server() bleiben Attrappen (close() im Handler würde blockieren)
            context.route_web_socket("**/*", lambda ws: None)
            context.add_init_script(_INIT_SCRIPT)
            page = context.new_page()
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.goto(ORIGIN + quote(html), wait_until="load", timeout=30000)
            page.evaluate("document.fonts.ready.then(() => true)")
            has_render, animations = page.evaluate(
                "[typeof window.renderFrame === 'function', document.getAnimations().length]")
            problem = None
            if not has_render:
                with open(html, encoding="utf-8", errors="replace") as f:
                    mentioned = "renderframe" in f.read().lower()
                if mentioned:  # sonst entstünde z. B. bei "function window_renderFrame" ein leeres Video
                    problem = ("Die Seite erwähnt renderFrame, aber window.renderFrame ist keine Funktion. "
                               "Genau so definieren: window.renderFrame = (t) => { ... }")
                elif not animations:
                    problem = "Die Seite hat weder window.renderFrame(t) noch CSS-Animationen."
            if problem:
                errors = "".join(f"\nJavaScript-Fehler: {e}" for e in page_errors[:3])
                raise RenderError(f"{problem}{errors}\nSo muss die Seite aufgebaut sein:\n{EXAMPLE}")

            ffmpeg = subprocess.Popen(
                ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-vcodec", "mjpeg",
                 "-framerate", str(fps), "-i", "-",
                 "-vf", "scale=in_range=full:out_range=tv,format=yuv420p",
                 "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-movflags", "+faststart", part],
                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=ffmpeg_log)
            first, moved = None, False
            for i in range(frames):
                t = i / fps
                watchdog = threading.Timer(FRAME_TIMEOUT_MS / 1000 + 5, _abort_hanging, [t, ffmpeg, part])
                watchdog.daemon = True
                watchdog.start()
                try:
                    try:
                        page.evaluate(_SEEK_SCRIPT, [t, FRAME_TIMEOUT_MS])
                    except PlaywrightError as e:
                        message = str(e).split("\n")[0]
                        raise RenderError(f"Fehler in renderFrame bei t={t:.2f} s: {message}")
                    image = _screenshot(page)
                finally:
                    watchdog.cancel()
                if first is None:
                    first = image
                elif image != first:
                    moved = True
                try:
                    ffmpeg.stdin.write(image)
                except BrokenPipeError:
                    break
            overflow = page.evaluate(
                "[document.documentElement.scrollWidth, document.documentElement.scrollHeight]")
            try:
                ffmpeg.stdin.close()
            except BrokenPipeError:
                pass
            if ffmpeg.wait() != 0:
                ffmpeg_log.seek(0)
                raise RenderError("ffmpeg: " + ffmpeg_log.read().decode(errors="replace")[-600:])
            os.replace(part, output)
        except PlaywrightError as e:
            raise RenderError("Browser: " + str(e).split("\n")[0])
        finally:
            if ffmpeg and ffmpeg.poll() is None:
                ffmpeg.kill()
                ffmpeg.wait()
            if os.path.exists(part):
                os.remove(part)
            browser.close()

    warnings = []
    if frames > 1 and not moved:
        warnings.append("Alle Bilder sind gleich: In der Seite bewegt sich nichts.")
    if overflow[0] > width + 2 or overflow[1] > height + 2:
        warnings.append(f"Die Seite ist mit {overflow[0]}×{overflow[1]} größer als das Video "
                        f"({width}×{height}), der Rest ist abgeschnitten.")
    if blocked:
        warnings.append(f"Netzwerk ist gesperrt, nicht geladen: {', '.join(sorted(set(blocked))[:3])}")
    if missing:
        warnings.append("Datei nicht gefunden oder außerhalb des HTML-Ordners: "
                        + ", ".join(sorted(set(missing))[:3]))
    warnings += [f"JavaScript-Fehler: {e}" for e in dict.fromkeys(page_errors[:3])]
    return {"frames": frames, "size": os.path.getsize(output), "warnings": warnings}


def main(argv):
    options = json.loads(argv[1])
    try:
        result = {"ok": True, **render(**options)}
    except RenderError as e:
        result = {"ok": False, "error": str(e)}
    except Exception as e:  # z. B. Chromium nicht installiert
        result = {"ok": False, "error": f"{type(e).__name__}: {str(e)[:600]}"}
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv)
