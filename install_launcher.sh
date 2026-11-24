#!/bin/bash
# Legt einen Starter "Jarvis Edition" im Anwendungsmenü an (nur für den aktuellen Benutzer).
# Entfernen: ./install_launcher.sh --remove
DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
TARGET="$HOME/.local/share/applications/jarvis-edition.desktop"
ICONS="$HOME/.local/share/icons/hicolor"

if [ "$1" = "--remove" ]; then
    rm -f "$TARGET" "$ICONS"/*/apps/jarvis-edition.png
    command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -t "$ICONS" 2>/dev/null
    echo "Starter entfernt."
    exit 0
fi

mkdir -p "$(dirname "$TARGET")"
# Icon ins Icon-Theme des Benutzers (Name statt Pfad: der Projektordner kann Leerzeichen enthalten)
for size in 192 512; do
    mkdir -p "$ICONS/${size}x${size}/apps"
    cp "$DIR/static/icon-$size.png" "$ICONS/${size}x${size}/apps/jarvis-edition.png"
done
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -t "$ICONS" 2>/dev/null
cat > "$TARGET" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Jarvis Edition
Comment=Lokaler KI-Assistent
Exec="$DIR/jarvis-app.sh"
Path=$DIR
Icon=jarvis-edition
Terminal=false
Categories=Utility;
StartupWMClass=jarvis-edition
DESKTOP
chmod +x "$DIR/jarvis-app.sh" "$DIR/jarvis_window.py"
command -v update-desktop-database >/dev/null && update-desktop-database "$(dirname "$TARGET")" 2>/dev/null
echo "Starter angelegt: $TARGET"
