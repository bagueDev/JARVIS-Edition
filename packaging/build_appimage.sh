#!/usr/bin/env bash
# Baut dist/Jarvis-<Version>-x86_64.AppImage: Server und Oberfläche im eigenen Fenster (Qt).
# Lädt ein eigenständiges Python, die Pakete aus requirements.txt (ohne llama-cpp-python),
# pywebview/PySide6 und appimagetool; am Rechner wird nichts installiert.
# Ins AppImage kommen nur Dateien, die im Git-Repository versioniert sind (keine config.json, Chats, Datenbank).
# Nicht enthalten: llama-server, Ollama, Modelle, ffmpeg, bubblewrap und der Chromium für die Browser-Tools
# (einmalig: Jarvis-*.AppImage --install-chromium).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${JARVIS_BUILD_DIR:-$HOME/.cache/jarvis-build}"
VERSION="${JARVIS_VERSION:-$(git -C "$ROOT" describe --tags --always 2>/dev/null | sed 's/^v//')}"

PY_URL="https://github.com/astral-sh/python-build-standalone/releases/download/20261201/cpython-3.12.16%2B20261201-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz"
PY_SHA="9c494efad4224aa6f6ed2e0083ff26abd2a743c6698451fd99758974b453a617"
TOOL_URL="https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage"
TOOL_SHA="e8c1169c4af66c3184d7ee110713d4be04befe671fa358e2c1591ee840553b03"

fetch() {   # URL Ziel SHA256
    [ -f "$2" ] && echo "$3  $2" | sha256sum -c --status && return
    curl -fL --retry 3 -o "$2" "$1"
    echo "$3  $2" | sha256sum -c --status || { echo "Prüfsumme falsch: $2" >&2; exit 1; }
}

mkdir -p "$WORK" "$ROOT/dist"
fetch "$PY_URL" "$WORK/python.tar.gz" "$PY_SHA"
fetch "$TOOL_URL" "$WORK/appimagetool" "$TOOL_SHA"
chmod +x "$WORK/appimagetool"

APPDIR="$WORK/Jarvis.AppDir"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/app"
tar -xzf "$WORK/python.tar.gz" -C "$APPDIR"
PY="$APPDIR/python/bin/python3"

# Pakete: wie requirements.txt, aber ohne llama-cpp-python (müsste kompiliert werden; Modelle laufen über llama-server)
grep -viE '^\s*llama-cpp-python' "$ROOT/requirements.txt" > "$WORK/requirements-app.txt"
"$PY" -I -m pip install --quiet --no-cache-dir --no-warn-script-location --prefer-binary -r "$WORK/requirements-app.txt" \
    "pywebview==6.*" qtpy "PySide6-Essentials==6.12.1" "PySide6-Addons==6.12.1" "PySide6-WebEngine==6.12.1.*"
"$PY" -I -m pip check

# Nicht benötigte Qt-Teile entfernen (Größe)
SITE="$("$PY" -I -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')"
( cd "$SITE/PySide6"
  rm -rf assistant designer linguist lupdate lrelease qmlls qmlformat qmllint qmlcachegen \
         include glue typesystems doc scripts examples Qt/metatypes Qt/modules
  rm -f Qt/resources/*.debug.* Qt/lib/libQt6Designer* Qt/lib/libQt6Quick3D* Qt/lib/libQt63D* \
        Qt/lib/libQt6Charts* Qt/lib/libQt6DataVisualization* Qt/lib/libQt6Graphs* Qt/lib/libQt6Pdf[A-Z]* \
        QtDesigner* QtQuick3D* Qt3D* QtCharts* QtDataVisualization* QtGraphs* QtPdf*
  find Qt/translations -type f ! -name '*_de.*' ! -name '*_en*' ! -path '*qtwebengine_locales*' -delete
  if [ -d Qt/translations/qtwebengine_locales ]; then
      find Qt/translations/qtwebengine_locales -type f ! -name 'de.pak' ! -name 'en-US.pak' -delete
  fi )

# Bibliotheken, die Qt unter X11 braucht und die nicht überall installiert sind
for lib in libxcb-cursor.so.0 libxcb-icccm.so.4 libxcb-keysyms.so.1 libxcb-image.so.0 \
           libxcb-render-util.so.0 libxcb-util.so.1 libxcb-xkb.so.1 libxkbcommon-x11.so.0; do
    path="$(/sbin/ldconfig -p | awk -v l="$lib" '$1 == l && /x86-64/ && !n++ {print $NF}')"
    if [ -n "$path" ]; then cp -L "$path" "$SITE/PySide6/Qt/lib/$lib"
    else echo "Warnung: $lib fehlt auf diesem Rechner und wird nicht eingepackt" >&2; fi
done

# Programmdateien: was Git kennt oder nicht ignoriert (config.json, .env, Chats, Datenbank und Logs
# sind in .gitignore und kommen nie hinein), ohne Tests, Screenshots und Werkzeuge
FILES=(-- '*.py' '*.jinja' 'static/**' 'tiktoken_cache/**' LICENSE README.md Handbuch.md config.example.json)
NEW="$(git -C "$ROOT" ls-files --others --exclude-standard "${FILES[@]}" | grep -vE '^(tests|tools|packaging)/' || true)"
[ -z "$NEW" ] || echo "Hinweis: nicht committete Dateien werden mit eingepackt: $(echo $NEW)" >&2
git -C "$ROOT" ls-files -z --cached --others --exclude-standard "${FILES[@]}" \
    | grep -zvE '^(tests|tools|packaging)/' \
    | (cd "$ROOT" && xargs -0 cp --parents -t "$APPDIR/app")
[ -f "$APPDIR/app/jarvis_app.py" ] || { echo "jarvis_app.py fehlt" >&2; exit 1; }
"$PY" -I -m compileall -q "$APPDIR/app" > /dev/null    # schreibgeschützt: Bytecode schon jetzt erzeugen

cp "$ROOT/static/icon-512.png" "$APPDIR/jarvis.png"
cat > "$APPDIR/jarvis.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Jarvis Edition
Comment=Lokaler KI-Assistent für llama.cpp
Exec=AppRun
Icon=jarvis
Categories=Development;Utility;
Terminal=false
StartupWMClass=Jarvis Edition
EOF

# Kein LD_LIBRARY_PATH: es würde sich auf den gestarteten llama-server vererben
cat > "$APPDIR/AppRun" <<'EOF'
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
exec "$HERE/python/bin/python3" -I -B "$HERE/app/jarvis_app.py" "$@"
EOF
chmod +x "$APPDIR/AppRun"

OUT="$ROOT/dist/Jarvis-$VERSION-x86_64.AppImage"
ARCH=x86_64 "$WORK/appimagetool" --appimage-extract-and-run "$APPDIR" "$OUT"
ls -lh "$OUT"
