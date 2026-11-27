#!/usr/bin/python3
"""Öffnet Jarvis in einem eigenen App-Fenster (ohne Adressleiste).

Nutzt GTK3 + WebKit2GTK aus dem System (Ubuntu: python3-gi und gir1.2-webkit2-4.1, ersatzweise
4.0), also keine zusätzlichen pip-Pakete. Bewusst mit dem System-Python starten
(/usr/bin/python3), nicht mit der .venv. Aufruf: /usr/bin/python3 jarvis_window.py [URL]
Mit --check wird nur geprüft, ob die Pakete vorhanden sind (Exit-Code 0).

Mikrofon: wird nur der Jarvis-Seite für die Spracheingabe erlaubt.

Zoom: Strg und +/−, Strg und Mausrad, Strg+0 für 100 %. Der Wert wird gespeichert.
"""
import os
import subprocess
import sys
from urllib.parse import urlsplit

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
# Neuere Systeme (z. B. Ubuntu 24.04) haben nur noch 4.1, ältere oft nur 4.0; die API ist gleich
WEBKIT_VERSIONS = ("4.1", "4.0")
for _version in WEBKIT_VERSIONS:
    try:
        gi.require_version("WebKit2", _version)
        break
    except ValueError:
        pass
else:
    sys.exit("WebKit2GTK fehlt: gir1.2-webkit2-4.1 (oder 4.0) installieren.")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, WebKit2  # noqa: E402

# Fenster-Klasse = Name der .desktop-Datei, damit Dock/Taskleiste das Fenster dem Starter zuordnen
APP_ID = "jarvis-edition"
GLib.set_prgname(APP_ID)
GLib.set_application_name("Jarvis Edition")
Gdk.set_program_class(APP_ID)

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:7860"
HERE = os.path.dirname(os.path.abspath(__file__))
ICON = os.path.join(HERE, "static", "icon-512.png")
# Zoomstufe liegt beim Benutzer (~/.config), nicht im Projekt
ZOOM_FILE = os.path.join(GLib.get_user_config_dir(), APP_ID, "zoom")
ZOOM_MIN, ZOOM_MAX, ZOOM_STEP = 0.5, 2.5, 0.1


def clamp_zoom(level):
    return round(min(ZOOM_MAX, max(ZOOM_MIN, level)), 2)


def load_zoom():
    try:
        with open(ZOOM_FILE, encoding="utf-8") as f:
            return clamp_zoom(float(f.read()))
    except (OSError, ValueError):
        return 1.0


def set_zoom(view, level):
    level = clamp_zoom(level)
    view.set_zoom_level(level)
    try:
        os.makedirs(os.path.dirname(ZOOM_FILE), exist_ok=True)
        with open(ZOOM_FILE, "w", encoding="utf-8") as f:
            f.write(str(level))
    except OSError:
        pass                    # Zoom wirkt trotzdem, wird nur nicht gemerkt


def on_key_press(win, event, view):
    """Strg + / − / 0 wie im Browser (auch auf dem Ziffernblock)."""
    if not event.state & Gdk.ModifierType.CONTROL_MASK or event.state & Gdk.ModifierType.MOD1_MASK:
        return False
    if event.keyval in (Gdk.KEY_plus, Gdk.KEY_equal, Gdk.KEY_KP_Add):
        set_zoom(view, view.get_zoom_level() + ZOOM_STEP)
    elif event.keyval in (Gdk.KEY_minus, Gdk.KEY_KP_Subtract):
        set_zoom(view, view.get_zoom_level() - ZOOM_STEP)
    elif event.keyval in (Gdk.KEY_0, Gdk.KEY_KP_0):
        set_zoom(view, 1.0)
    else:
        return False
    return True


def on_scroll(view, event):
    """Strg + Mausrad zoomt, ohne Strg wird normal gescrollt."""
    if not event.state & Gdk.ModifierType.CONTROL_MASK:
        return False
    if event.direction == Gdk.ScrollDirection.SMOOTH:      # Touchpads und viele Mäuse
        delta = -event.delta_y
    else:
        delta = {Gdk.ScrollDirection.UP: 1, Gdk.ScrollDirection.DOWN: -1}.get(event.direction, 0)
    if delta:
        set_zoom(view, view.get_zoom_level() + delta * ZOOM_STEP)
    return True


def on_decide_policy(view, decision, decision_type):
    """Externe Links (andere Hosts) und Links mit target=_blank im Standardbrowser öffnen."""
    if decision_type in (WebKit2.PolicyDecisionType.NAVIGATION_ACTION,
                         WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION):
        uri = decision.get_navigation_action().get_request().get_uri() or ""
        base = URL.rstrip("/")
        new_window = decision_type == WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION
        if uri.startswith(("http://", "https://")) and (new_window or not uri.startswith(base)):
            subprocess.Popen(["xdg-open", uri])
            decision.ignore()
            return True
    return False


def on_create(view, navigation_action):
    """window.open() / target=_blank ohne Policy-Entscheidung: im Standardbrowser öffnen."""
    uri = navigation_action.get_request().get_uri() or ""
    if uri.startswith(("http://", "https://")):
        subprocess.Popen(["xdg-open", uri])
    return None


def same_origin(uri, other):
    a, b = urlsplit(uri or ""), urlsplit(other)
    return (a.scheme, a.netloc) == (b.scheme, b.netloc)


def on_permission_request(view, request):
    """Spracheingabe: nur das Mikrofon und nur für die Jarvis-Seite. Kamera und Bildschirm bleiben gesperrt."""
    if not isinstance(request, WebKit2.UserMediaPermissionRequest):
        return False                    # alles andere: WebKit-Standard (ablehnen)
    audio_only = request.props.is_for_audio_device and not request.props.is_for_video_device
    if audio_only and same_origin(view.get_uri(), URL):
        request.allow()
    else:
        request.deny()
    return True


def set_window_icon(win):
    """Icon in mehreren Größen setzen (ein einzelnes 512er-Bild nutzt X11 oft nicht als Fenster-Icon)."""
    try:
        Gtk.Window.set_default_icon_name(APP_ID)        # aus ~/.local/share/icons (install_launcher.sh)
        if os.path.exists(ICON):
            big = GdkPixbuf.Pixbuf.new_from_file(ICON)
            icons = [big.scale_simple(n, n, GdkPixbuf.InterpType.BILINEAR) for n in (16, 32, 48, 64, 128, 256)]
            win.set_icon_list(icons)
    except Exception:
        pass


def main():
    win = Gtk.Window(title="Jarvis Edition")
    win.set_default_size(1280, 860)
    set_window_icon(win)
    win.connect("destroy", Gtk.main_quit)
    view = WebKit2.WebView()
    view.connect("decide-policy", on_decide_policy)
    view.connect("create", on_create)
    view.get_settings().set_property("enable-media-stream", True)
    view.connect("permission-request", on_permission_request)
    view.set_zoom_level(load_zoom())
    view.connect("scroll-event", on_scroll)
    win.connect("key-press-event", on_key_press, view)
    view.load_uri(URL)
    win.add(view)
    win.show_all()
    Gtk.main()


if __name__ == "__main__" and sys.argv[1:] != ["--check"]:
    main()
