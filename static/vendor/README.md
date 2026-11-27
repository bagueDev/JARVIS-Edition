# Lokale Frontend-Bibliotheken

Damit die Weboberfläche ohne Internet läuft, liegen die Bibliotheken hier statt auf einem CDN.

| Datei | Version | Quelle | Lizenz |
|---|---|---|---|
| `tailwind.css` | Tailwind CSS 3.4.17 | gebaut mit `tools/build_tailwind.sh` | MIT |
| `mermaid.min.js` | Mermaid 12.3.0 | npm `mermaid@12.3.0/dist/mermaid.min.js` | MIT (`mermaid.LICENSE`) |
| `katex/` | KaTeX 0.19.1 (nur `woff2`-Schriften) | npm `katex@0.19.1/dist` | MIT (`katex/LICENSE`) |
| `fontawesome/` | Font Awesome Free 6.4.0 | cdnjs `font-awesome/6.4.0` (CSS + Webfonts) | Icons CC BY 4.0, Fonts SIL OFL 1.1, Code MIT (`fontawesome/LICENSE.txt`) |

`tailwind.css` enthält nur die Klassen, die `static/index.html` tatsächlich benutzt. Kommen neue
Klassen dazu, einmal `tools/build_tailwind.sh` ausführen (braucht Node.js und dabei Internet).
