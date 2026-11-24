#!/usr/bin/python3
"""Öffnet Jarvis in einem eigenen App-Fenster (ohne Adressleiste).

Nutzt GTK3 + WebKit2GTK aus dem System (Ubuntu: python3-gi, gir1.2-webkit2-4.0), also keine
zusätzlichen pip-Pakete. Bewusst mit dem System-Python starten (/usr/bin/python3), nicht mit
der .venv. Aufruf: /usr/bin/python3 jarvis_window.py [URL]
"""
import os
import subprocess
import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("WebKit2", "4.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, WebKit2  # noqa: E402

# Fenster-Klasse = Name der .desktop-Datei, damit Dock/Taskleiste das Fenster dem Starter zuordnen
APP_ID = "jarvis-edition"
GLib.set_prgname(APP_ID)
GLib.set_application_name("Jarvis Edition")
Gdk.set_program_class(APP_ID)

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:7860"
HERE = os.path.dirname(os.path.abspath(__file__))
ICON = os.path.join(HERE, "static", "icon-512.png")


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
    view.load_uri(URL)
    win.add(view)
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
