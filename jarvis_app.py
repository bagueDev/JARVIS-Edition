#!/usr/bin/env python3
"""Jarvis als App (AppImage): Server und Oberfläche in einem eigenen Fenster.

Braucht pywebview mit Qt. Der Programmordner ist schreibgeschützt; Einstellungen liegen in
~/.config/jarvis, Daten (Chats, Datenbank, Uploads, Logs) in ~/.local/share/jarvis.
Der Server lauscht nur auf 127.0.0.1, im Heimnetz ist die App nicht erreichbar.

    Jarvis.AppImage                     App starten
    Jarvis.AppImage --install-chromium  Browser für Browser-Tools und Videos laden (einmalig)
"""
import fcntl
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request

APP_PORT = 7869     # eigener Port: kollidiert nicht mit Jarvis aus dem Quellcode (7860) und Kokoro (7865)
HERE = os.path.dirname(os.path.abspath(__file__))
ZOOM_MIN, ZOOM_MAX, ZOOM_STEP = 0.5, 2.5, 0.1


def _xdg(variable, fallback):
    return os.path.join(os.environ.get(variable) or os.path.expanduser(fallback), "jarvis")


os.environ.setdefault("JARVIS_HOME", _xdg("XDG_CONFIG_HOME", "~/.config"))
os.environ.setdefault("JARVIS_DATA", _xdg("XDG_DATA_HOME", "~/.local/share"))
DATA = os.environ["JARVIS_DATA"]
for _folder in (os.environ["JARVIS_HOME"], DATA):
    os.makedirs(_folder, exist_ok=True)
sys.path.insert(0, HERE)


def install_chromium():
    """Chromium für Playwright laden (landet wie bei der Installation aus dem Quellcode in ~/.cache/ms-playwright)."""
    return subprocess.call([sys.executable, "-I", "-m", "playwright", "install", "chromium"])


def log_to_file():
    """Ohne Terminal (Start aus dem Menü) Ausgaben in eine Log-Datei schreiben."""
    if sys.stdout is not None and sys.stdout.isatty():
        return
    log = open(os.path.join(DATA, "jarvis.log"), "a", buffering=1, encoding="utf-8")
    os.dup2(log.fileno(), 1)
    os.dup2(log.fileno(), 2)
    sys.stdout = sys.stderr = log


def single_instance():
    """Sperrdatei halten, solange die App läuft. None: es läuft schon eine."""
    handle = open(os.path.join(DATA, "app.lock"), "w")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def free_port():
    for port in (APP_PORT, 0):
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", port))
                return probe.getsockname()[1]
            except OSError:
                continue
    raise RuntimeError("Kein freier Port")


def load_zoom():
    try:
        with open(os.path.join(DATA, "zoom"), encoding="utf-8") as f:
            return min(ZOOM_MAX, max(ZOOM_MIN, float(f.read())))
    except (OSError, ValueError):
        return 1.0


def save_zoom(level):
    try:
        with open(os.path.join(DATA, "zoom"), "w", encoding="utf-8") as f:
            f.write(str(level))
    except OSError:
        pass


def enable_zoom():
    """Zoom im Qt-Fenster wie im GTK-Fenster: Strg + Plus/Minus/0 und Strg + Mausrad, Wert wird gemerkt.
    pywebview bietet das unter Qt nicht an; deshalb ein Ereignisfilter an der Web-Ansicht, die pywebview anlegt.
    Ein Filter für die ganze Anwendung blockiert das Laden der Seite."""
    try:
        from qtpy.QtCore import QEvent, QObject, Qt
        from webview.platforms import qt as qt_platform
    except Exception as e:      # ohne Zoom weiterlaufen
        print("[App] Zoom nicht verfügbar:", e)
        return

    keys = {Qt.Key_Plus: 1, Qt.Key_Equal: 1, Qt.Key_Minus: -1, Qt.Key_0: 0}

    class ZoomFilter(QObject):
        def __init__(self, view):
            super().__init__(view)
            self.view = view

        def set_zoom(self, level):
            level = round(min(ZOOM_MAX, max(ZOOM_MIN, level)), 2)
            self.view.setZoomFactor(level)
            save_zoom(level)

        def eventFilter(self, obj, event):
            kind = event.type()
            if kind not in (QEvent.KeyPress, QEvent.Wheel) or not event.modifiers() & Qt.ControlModifier:
                return False
            if kind == QEvent.KeyPress and event.key() in keys:
                step = keys[event.key()]
                self.set_zoom(1.0 if step == 0 else self.view.zoomFactor() + step * ZOOM_STEP)
                return True
            if kind == QEvent.Wheel and event.angleDelta().y():
                self.set_zoom(self.view.zoomFactor() + (ZOOM_STEP if event.angleDelta().y() > 0 else -ZOOM_STEP))
                return True
            return False

    original = qt_platform.BrowserView.__init__

    def init(self, window):
        original(self, window)
        view = self.webview
        zoom = ZoomFilter(view)
        view.installEventFilter(zoom)

        def after_load(_ok=True):
            # Eingaben landen im inneren Widget der Web-Ansicht; es entsteht erst beim Laden
            inner = view.focusProxy()
            if inner is not None and not inner.property("jarvis_zoom"):
                inner.installEventFilter(zoom)
                inner.setProperty("jarvis_zoom", True)
            view.setZoomFactor(load_zoom())     # die Seite setzt den Zoom beim Laden zurück

        view.loadFinished.connect(after_load)
        after_load()

    qt_platform.BrowserView.__init__ = init


def start_ollama():
    """Wie start.sh: Ollama (Embeddings für Gedächtnis und RAG) starten, falls installiert und aus."""
    try:
        urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=2)
        return
    except OSError:
        pass
    exe = shutil.which("ollama")
    if not exe:
        print("[App] Ollama ist nicht installiert - Gedächtnis und RAG funktionieren ohne Embeddings nicht.")
        return
    log = open(os.path.join(DATA, "ollama.log"), "a")
    subprocess.Popen([exe, "serve"], stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
    print("[App] Ollama gestartet")


def main():
    if "--install-chromium" in sys.argv[1:]:
        return install_chromium()
    log_to_file()
    lock = single_instance()
    if lock is None:
        print("Jarvis läuft bereits.")
        return 0
    start_ollama()

    sys.argv[0] = "jarvis"      # Qt benennt danach seine Ordner (~/.cache/jarvis statt ~/.cache/jarvis_app.py)
    import uvicorn
    import webview
    import server
    enable_zoom()

    port = free_port()
    srv = uvicorn.Server(uvicorn.Config(server.app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=srv.run, daemon=True).start()
    for _ in range(600):
        if srv.started:
            break
        time.sleep(0.1)
    url = "http://127.0.0.1:%d/" % port
    print("[App] Jarvis läuft auf", url)

    window = webview.create_window("Jarvis Edition", url, width=1280, height=900, min_size=(720, 560),
                                   background_color="#111827", text_select=True)
    # Beenden über Strg+C oder Abmelden soll denselben Weg gehen wie das Schließen
    for number in (signal.SIGINT, signal.SIGTERM):
        signal.signal(number, lambda *_: window.destroy())
    try:
        webview.start(gui="qt", private_mode=False, storage_path=os.path.join(DATA, "webview"),
                      icon=os.path.join(HERE, "static", "icon-512.png"))
    finally:
        server._stop_own_llama_server()     # kein belegter Grafikspeicher zurücklassen
        srv.should_exit = True
        lock.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
