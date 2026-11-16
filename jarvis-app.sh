#!/bin/bash
# Jarvis als App: startet den Server (falls nötig) und öffnet ein eigenes Fenster.
# Beim Schließen des Fensters wird der Server samt Modell (llama-server) beendet, aber nur, wenn
# diese App ihn selbst gestartet hat. Lief er schon vorher, bleibt er unangetastet.
cd "$(dirname "$(readlink -f "$0")")"
HERE="$(pwd)"
URL="http://127.0.0.1:7860"
STARTED=0

alive() { curl -s -o /dev/null "$URL/" 2>/dev/null; }

if ! alive; then
    STARTED=1
    nohup ./start.sh > start.log 2>&1 &
    for i in $(seq 1 90); do
        alive && break
        sleep 1
    done
fi

if ! alive; then
    msg="Jarvis konnte nicht gestartet werden (siehe start.log)."
    command -v notify-send >/dev/null && notify-send "Jarvis Edition" "$msg"
    echo "$msg" >&2
    exit 1
fi

# Eigenes Fenster (GTK/WebKit des Systems); ohne das: normaler Browser (dann bleibt der Server an)
if /usr/bin/python3 -c 'import gi; gi.require_version("WebKit2","4.0")' 2>/dev/null; then
    /usr/bin/python3 jarvis_window.py "$URL"
else
    xdg-open "$URL"
    exit 0
fi

# Fenster wurde geschlossen
[ "$STARTED" = "1" ] || exit 0

# PID des Prozesses, der Port 7860 belegt; nur beenden, wenn es unser server.py aus diesem Ordner ist
PID=$(ss -tlnp "sport = :7860" 2>/dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2)
if [ -n "$PID" ] && tr '\0' ' ' < "/proc/$PID/cmdline" 2>/dev/null | grep -q 'server.py' \
   && [ "$(readlink -f "/proc/$PID/cwd")" = "$HERE" ]; then
    kill "$PID"                       # Server stoppt beim Beenden auch llama-server und MCP
    for i in $(seq 1 20); do
        kill -0 "$PID" 2>/dev/null || break
        sleep 1
    done
fi
