#!/bin/bash
# Jarvis als App: startet den Server (falls nötig) und öffnet ein eigenes Fenster.
# Der Server läuft nach dem Schließen des Fensters weiter (z. B. für den Zugriff vom Handy).
cd "$(dirname "$(readlink -f "$0")")"
URL="http://127.0.0.1:7860"

if ! curl -s -o /dev/null "$URL/" 2>/dev/null; then
    nohup ./start.sh > start.log 2>&1 &
    for i in $(seq 1 90); do
        curl -s -o /dev/null "$URL/" 2>/dev/null && break
        sleep 1
    done
fi

if ! curl -s -o /dev/null "$URL/" 2>/dev/null; then
    msg="Jarvis konnte nicht gestartet werden (siehe start.log)."
    command -v notify-send >/dev/null && notify-send "Jarvis Edition" "$msg"
    echo "$msg" >&2
    exit 1
fi

# Eigenes Fenster (GTK/WebKit des Systems); ohne das: normaler Browser
if /usr/bin/python3 -c 'import gi; gi.require_version("WebKit2","4.0")' 2>/dev/null; then
    exec /usr/bin/python3 jarvis_window.py "$URL"
else
    exec xdg-open "$URL"
fi
