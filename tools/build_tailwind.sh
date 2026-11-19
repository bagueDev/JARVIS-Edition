#!/usr/bin/env bash
# Baut static/vendor/tailwind.css aus den Klassen, die static/index.html benutzt.
# Nötig, wenn neue Tailwind-Klassen in index.html dazukommen (sonst fehlt deren Styling).
# Braucht einmalig Node.js und Internet (lädt tailwindcss 3.4.17 über npx).
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
printf '@tailwind base;\n@tailwind components;\n@tailwind utilities;\n' > "$tmp/in.css"
printf 'module.exports = { content: ["%s/static/index.html"], theme: { extend: {} }, plugins: [] };\n' "$PWD" > "$tmp/tailwind.config.js"
npx --yes tailwindcss@3.4.17 -c "$tmp/tailwind.config.js" -i "$tmp/in.css" -o static/vendor/tailwind.css --minify
echo "static/vendor/tailwind.css neu gebaut."
