#!/bin/bash
# Legt einen Starter "Jarvis Edition" im Anwendungsmenü an (nur für den aktuellen Benutzer).
# Entfernen: ./install_launcher.sh --remove
DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
TARGET="$HOME/.local/share/applications/jarvis-edition.desktop"

if [ "$1" = "--remove" ]; then
    rm -f "$TARGET" && echo "Starter entfernt."
    exit 0
fi

mkdir -p "$(dirname "$TARGET")"
cat > "$TARGET" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Jarvis Edition
Comment=Lokaler KI-Assistent
Exec="$DIR/jarvis-app.sh"
Path=$DIR
Icon=$DIR/static/icon-512.png
Terminal=false
Categories=Utility;
StartupWMClass=jarvis_window.py
DESKTOP
chmod +x "$DIR/jarvis-app.sh" "$DIR/jarvis_window.py"
command -v update-desktop-database >/dev/null && update-desktop-database "$(dirname "$TARGET")" 2>/dev/null
echo "Starter angelegt: $TARGET"
