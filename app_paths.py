"""Wo Jarvis Einstellungen und Daten ablegt.

Aus dem Quellcode gestartet liegt alles wie bisher im Programmordner.
Im App-Modus (z. B. AppImage, Programmordner schreibgeschützt) setzt der Starter
JARVIS_HOME (Einstellungen: config.json, .env) und JARVIS_DATA (Chats, Datenbank,
Uploads, Sprachmodelle, Logs).
"""
import os

APP_DIR = os.path.dirname(os.path.abspath(__file__))
APP_MODE = bool(os.environ.get("JARVIS_HOME"))
CONFIG_DIR = os.path.abspath(os.environ.get("JARVIS_HOME") or APP_DIR)
DATA_DIR = os.path.abspath(os.environ.get("JARVIS_DATA") or CONFIG_DIR)

if APP_MODE:
    for _folder in (CONFIG_DIR, DATA_DIR):
        os.makedirs(_folder, exist_ok=True)


def config_path(name: str) -> str:
    return os.path.join(CONFIG_DIR, name)


def data_path(*parts: str) -> str:
    return os.path.join(DATA_DIR, *parts)
