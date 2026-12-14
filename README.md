<p align="center">
  <img src="static/icon-512.png" alt="Jarvis Edition App-Icon" width="160" />
</p>

# 🤖 Jarvis Edition – Lokale KI-Assistant mit RAG, ChromaDB & Tool-Use

> **Lokale KI-Assistant** mit Streaming-Chat, Funktion-Calling (71 Tools), Langzeit-Gedächtnis und Projekt-Analyse mit RAG, mit voller **GPU-Beschleunigung über NVIDIA CUDA**. Modell, Gedächtnis und Daten bleiben auf deinem Rechner.

Technisch betrachtet ist Jarvis ein **Agent-Harness**: `backend.py` übernimmt Tool-Orchestrierung, Sicherheitsgates (Pfad-Checks, Read-Only-Modus, Command-Whitelist) und Kontext-Management rund um ein beliebiges lokales GGUF-Modell – das Modell selbst liefert nur die Inferenz, die Agentenfähigkeiten kommen aus dem Harness.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-FCC624?logo=linux&logoColor=black)
![llama.cpp](https://img.shields.io/badge/llama.cpp-CUDA%20Inference-FF6F00?logo=gnu&logoColor=white)
![GPU](https://img.shields.io/badge/GPU-CUDA%20(NVIDIA)-76B900)
![UI](https://img.shields.io/badge/UI-Tailwind%20CSS-06B6D4)

<img width="720" alt="Demo: Jarvis analysiert ein Projekt mit einem Tool und antwortet mit Tabelle und Liste" src="screenshots/demo.gif" />

> [!WARNING]
> **Nur im vertrauenswürdigen Heimnetz betreiben.** Jarvis hat **keinen Login** (bewusst) und lauscht auf `0.0.0.0`. Wer das Netz erreicht, in dem es läuft, kann chatten und Tools nutzen (Dateien lesen/schreiben, Befehle ausführen, Webzugriff). Der eingebaute Zugriffsschutz (`access_guard.py`) lässt nur Localhost und dein Heimnetz zu, ersetzt aber keine Anmeldung.
> - **Nie ins Internet stellen:** kein Port-Forwarding im Router, keine Freigabe über Tunnel/Reverse-Proxy.
> - **Nicht in fremden oder öffentlichen Netzen** starten (WLAN im Café, Hotel, Uni usw.).
> - Wer mit anderen Personen im selben Netz sitzt, sollte `allowed_ips` in `config.json` eng setzen. Details: [Netzwerk & Mobile](#-netzwerk--mobile) und [Sicherheit](#️-sicherheit).

---

## 📋 Inhaltsverzeichnis

- [🔒 Lokalität](#-lokalität)
- [✨ Features](#-features)
- [⚙️ Installation](#️-installation)
- [🚀 Schnellstart](#-schnellstart)
- [🖥️ UI-Übersicht](#️-ui-übersicht)
- [🧠 Kontext-Management & Tool-Use](#-kontext-management--tool-use)
- [🔧 Verfügbare Tools (71)](#-verfügbare-tools-71)
- [📂 Projekt-Analyse & RAG](#-projekt-analyse--rag)
- [🦙 llama-server manuell starten](#-llama-server-manuell-starten)
- [⚙️ Konfiguration (config.json)](#️-konfiguration-configjson)
- [🔌 API Endpoints](#-api-endpoints)
- [🔗 MCP: V.I.N.C.E.N.T.](#-mcp-vincent)
- [📡 Netzwerk & Mobile](#-netzwerk--mobile)
- [🛡️ Sicherheit](#️-sicherheit)
- [💡 Tipps & Best Practices](#-tipps--best-practices)
- [📜 Changelog](#-changelog)
- [❤️ Credits](#️-credits--danksagung)

---

## 🔒 Lokalität

**Was auf deinem Rechner bleibt:** Sprachmodell (llama.cpp), Embeddings (Ollama), Gedächtnis und RAG (ChromaDB), Chats, Spracheingabe (faster-whisper) und Sprachausgabe mit Kokoro. Kein Konto, keine Cloud-KI.

**Wann etwas ins Netz geht:** wenn das Modell ein Web-Tool nutzt (Suche, Scraping, Browser, Downloads, Trends, Wetter) oder ein von dir bestätigtes `node`-Skript das Netz anspricht, und wenn du eine Webseite ins RAG lädst. Dann verlassen Suchbegriffe und Adressen deinen Rechner; Tavily braucht dafür einen API-Key. Außerdem bei der Installation und beim Laden von Modellen.

> **Gemessen** (3. Dezember 2026, Version 3.3.d, mit `strace`): Beim Start, beim Öffnen aller Tabs sowie bei Gedächtnis, RAG, Dateiliste, Code-Analyse und `run_python` baute der Jarvis-Server keine Verbindung ins Internet auf, nur zu Adressen auf demselben Rechner. Nicht Teil der Messung: Ollama und llama-server selbst, Web- und Browser-Tools, Spracheingabe und Desktop-App.

---

## ✨ Features

- **Streaming-Chat mit Tool-Use** – Das Modell ruft Werkzeuge auf, um Dateien zu lesen/schreiben, Web zu scrapen, Erinnerungen zu speichern und mehr
- **71 integrierte Tools** – Datei-Operationen, Browser-Automation, Websuche, Trends, Gedächtnis, RAG, Skills & Utilities
- **Intelligentes Kontext-Management** – Auto-Compact (Schwellwert einstellbar, Standard 70%) mit Context-Guard, Multi-Step Auto-Continue, Chat-Historie RAG
- **Projekt-Analyse** – Automatische Framework-/Sprachen-Erkennung, Import-Parsing und semantisches RAG-Chunking in ChromaDB
- **Langzeit-Gedächtnis** – Fakten in ChromaDB speichern und per Vektorsuche wiederfinden (via Ollama `nomic-embed-text`)
- **RAG** – PDF-, DOCX-, XLSX-, PPTX-, TXT-/MD-/HTML-/CSV-Dokumente oder Web-URLs einlesen und über den Chat befragen
- **Browser-Automation** – Playwright-basiert mit `structured_snapshot` + Self-Healing `auto_click`
- **Vor Aktionen nachfragen (optional)** – Jarvis zeigt Diff, Befehl oder Code und wartet auf **Ausführen** oder **Ablehnen**; danach arbeitet das Modell weiter
- **Direkter Tool-Router** – Kurzkommandos wie `list memory` oder `merke: <fakt>` werden ohne Modell sofort ausgeführt
- **GPU-Beschleunigung** – Volle GPU-Nutzung über NVIDIA CUDA (llama.cpp; alternativ Vulkan für AMD), KV-Cache-Komprimierung für ~72% VRAM-Ersparnis
- **llama.cpp-Flags ohne Terminal** – Alle Server-Parameter (Context, KV-Cache, GPU-Layers, Batch/Ubatch, MTP) werden im Setup-Tab als verständliche UI-Felder statt als CLI-Flags eingestellt
- **LLM-agnostisch** – Beliebige GGUF-Modelle (Qwen3, Gemma 4, ...) über `llama-server`
- **Prompt-Injection-Schutz** – Command-Blacklist, Path-Safety und `security.log`
- **Sprachausgabe (optional)** – Antworten vorlesen lassen über lokales [Kokoro](https://github.com/hexgrad/kokoro) (Englisch & Deutsch, Stimme/Tempo in der UI wählbar); Fallback `espeak` (Linux) / `say` (macOS)
- **Spracheingabe** – 2× `Strg` oder Mikrofon-Knopf im Chat; die Erkennung läuft lokal mit [faster-whisper](https://github.com/SYSTRAN/faster-whisper) auf der CPU, der VRAM bleibt frei fürs Sprachmodell
- **Responsive UI** – Optimiert für Desktop, Tablet und Mobile (Touch)

---

## ⚙️ Installation

### Voraussetzungen

| Abhängigkeit | Zweck |
|--------------|-------|
| **Python 3.10+** | Laufzeit |
| **llama.cpp `llama-server`** | Lokales LLM-Inference (CUDA-Build für NVIDIA-GPU) |
| **Ein GGUF-Modell** | z. B. Qwen3 9B Q5_K_M oder Gemma 4 26B |
| **Ollama** | Embedding-Modell `nomic-embed-text` für RAG |
| **bubblewrap** (Linux) | Sandbox für `run_python`: `sudo apt install bubblewrap`. Ohne sie führt Jarvis keinen Python-Code aus |

> **Python-Version und Ubuntu 26.04:** Getestet ist Jarvis mit Python 3.10 unter Ubuntu 22.04. Mit Python 3.14 (Standard in Ubuntu 26.04) scheitert derzeit `pip install -r requirements.txt`; ein möglicher, noch nicht getesteter Ausweg ist eine Umgebung mit Python 3.12, z. B. mit [uv](https://docs.astral.sh/uv/): `uv venv --seed --python 3.12 .venv` (ersetzt den ersten Befehl in Schritt 2). Unter Ubuntu 26.04 schlägt außerdem Schritt 4 fehl, weil Playwright den Browser dort erst ab Version 1.61 installiert; Video-Tool und Browser-Funktionen stehen dann nicht zur Verfügung.

> **Neuinstallation geprüft** (3. Dezember 2026, Version 3.3.d, Ubuntu 22.04, Python 3.10): Installation der Python-Pakete und von Chromium nach Anleitung, 449 Tests bestanden, Oberfläche startet. Nicht Teil der Prüfung: Ollama, llama.cpp-Build, Chat mit Modell, Mikrofon, Desktop-App.

### Schritte

```bash
# 1. Repository klonen und wechseln
git clone https://github.com/bagueDev/JARVIS-Edition.git
cd JARVIS-Edition

# 2. Virtuelles Environment anlegen und aktivieren
python3 -m venv .venv
source .venv/bin/activate

# 3. Abhängigkeiten installieren
pip install --upgrade pip
pip install -r requirements.txt

# 4. Playwright-Browser für die Browser-Automation installieren
playwright install chromium

# 5. Konfiguration anlegen (Pfade zu Modellen/llama.cpp anschließend im Setup-Tab oder in config.json eintragen)
cp config.example.json config.json

# 6. Ollama starten und Embedding-Modell laden (erforderlich für Gedächtnis und RAG)
ollama serve &
ollama pull nomic-embed-text
```

> **Pfade:** Chats (`saved_chats/`), Datenbank (`chroma_db/`), `temp/` und `uploads/` liegen immer im Projektordner, egal aus welchem Verzeichnis der Server gestartet wird. Nur Modell-Ordner, `llama-server` und `llama.cpp` sind in `config.json` einzutragen (`config.json` ist nicht im Repo, `config.example.json` enthält nur Platzhalter wie `/path/to/models`). Mit den Umgebungsvariablen `JARVIS_HOME` (Einstellungen) und `JARVIS_DATA` (Chats, Datenbank, Logs) lassen sich beide an einen anderen Ort legen; das AppImage nutzt das.

> `./start.sh` startet Ollama automatisch mit. Ist Ollama nicht erreichbar, meldet Jarvis einen Fehler, statt wertlose Vektoren zu speichern.

### llama.cpp kompilieren (CUDA für NVIDIA-GPU)

> **Hinweis:** Du kannst einen fertigen Build (mit OpenSSL-Support) auch direkt von den [llama.cpp Releases](https://github.com/ggerganov/llama.cpp/releases) herunterladen – dann entfällt das Kompilieren.

Wer es selbst bauen möchte:

```bash
git clone https://github.com/ggerganov/llama.cpp
cd llama.cpp
cmake -B build -DGGML_CUDA=ON -DLLAMA_OPENSSL=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build --target llama-server llama-fit-params --config Release
```

Den Pfad zu `build/bin/llama-server` wählst du danach im **Setup-Tab** im Feld „llama-server“ (Ordner-Knopf daneben). Ohne Eintrag sucht Jarvis selbst: im Projektordner (`llama-server-mcp` oder `llama.cpp_new/build/bin`), im `PATH` und in üblichen Ordnern wie `~/llama.cpp/build/bin`. `llama-fit-params` aus demselben Build braucht die [Speicher-Prognose](#speicher-prognose-vor-dem-laden-setup-tab).

> **Hinweis:** `LLAMA_OPENSSL=ON` wird nur für den MCP-over-HTTPS-Proxy (z. B. Context7) benötigt. Ohne HTTPS-MCP reicht `-DGGML_CUDA=ON`. Für AMD-GPUs stattdessen `-DGGML_VULKAN=ON` verwenden.

### Tests (optional)

```bash
pip install -r requirements-dev.txt
pytest
```

Die Tests (Zugriffsschutz, Dateizugriff der Tools, Datenordner, Chats, Chat-Import, Config-Prüfung, RAG-Quellen löschen) laufen in wenigen Sekunden mit temporären Ordnern. Deine echten Chats, dein RAG und deine `config.json` bleiben unberührt. Es wird weder ein Modell noch Ollama benötigt.

### Spracheingabe (Whisper)

Im Chat zweimal kurz `Strg` drücken (oder das 🎤 anklicken), sprechen und noch einmal zweimal `Strg` drücken: Der erkannte Text landet im Eingabefeld und wird **nicht automatisch gesendet**, du kannst ihn also vorher korrigieren. `Esc` verwirft die Aufnahme, nach 120 Sekunden stoppt sie von selbst. Das Tastenkürzel wirkt, solange Jarvis das aktive Fenster ist; Kombinationen wie `Strg`+`C` lösen nichts aus.

**Einmalig einrichten:** `faster-whisper` kommt mit `pip install -r requirements.txt`. Das Modell lädst du im Tab **Settings** → *Spracheingabe (Whisper)* herunter (von Hugging Face nach `whisper_models/`), danach läuft alles ohne Internet.

| Modell | Download | RAM | Wartezeit für 7 s Sprache* | Erkennung |
|--------|----------|-----|----------------------------|-----------|
| `large-v3-turbo` (Standard) | 1,6 GB | ca. 1,8 GB | ca. 8–9 s | deutlich genauer |
| `small` | 0,5 GB | ca. 0,6 GB | ca. 2 s | schneller, mehr Fehler |

<sub>*gemessen auf einem Intel i7-7700 (4 Kerne) mit synthetischer deutscher Sprache; mit echter Stimme kann die Genauigkeit abweichen.</sub>

Das Modell wird erst beim ersten Diktat geladen und nach 10 Minuten ohne Nutzung wieder entladen. Aufnahmen werden nicht gespeichert, der erkannte Text wird nicht protokolliert. Sprache: Deutsch, Englisch oder automatisch.

**Mikrofon-Freigabe:** Browser erlauben das Mikrofon nur über `http://localhost:7860` oder `https`. Von anderen Geräten im Heimnetz (`http://192.168.…`) funktioniert die Spracheingabe deshalb nicht. Die Desktop-App erlaubt nur das Mikrofon und nur der Jarvis-Seite; Kamera und Bildschirm bleiben gesperrt. Bluetooth-Headsets wechseln für das Mikrofon in den Freisprechmodus, dabei sinken Aufnahme- und Wiedergabequalität.

### Sprachausgabe (optional: Kokoro)

Kokoro ist **nicht** Teil von Jarvis und muss separat installiert und gestartet werden. Jarvis erwartet eine Gradio-Oberfläche unter `kokoro_url` (Standard `http://127.0.0.1:7865`) mit der Funktion `generate` (Eingaben: Text, Sprache `EN`/`DE`, Stimme, Tempo, GPU, Format, Dateiname). Sprache, Stimme, Tempo und GPU wählst du im Tab **Settings** → *Sprachausgabe (Kokoro)*; aktiviert wird die Ausgabe per 🔊-Checkbox im Chat. Ohne Kokoro nutzt Jarvis `espeak` (Linux) bzw. `say` (macOS), unter Windows gibt es dann keine Sprachausgabe. Die zugehörigen Felder der `config.json`: `kokoro_url`, `kokoro_lang`, `kokoro_voice`, `kokoro_speed`, `kokoro_use_gpu`, `tts_max_chars`.

### Modell herunterladen

Ein passendes GGUF-Modell besorgen: Auf **Hugging Face** nach `gguf textgen` suchen, z. B. Qwen 3.5 9B oder Gemma 4 – das GGUF herunterladen und den Pfad in `config.json` hinterlegen (siehe [Konfiguration](#️-konfiguration-configjson)).

---

## 🚀 Schnellstart

### Empfohlen: `start.sh`

Das Skript startet Ollama (Embeddings) + Web-UI. Das Modell wird anschließend im UI gestartet (Setup-Tab):

```bash
./start.sh          # Qwen 3.5 9B (Standard)
./start.sh gemma    # Gemma 4 4B
```

Öffne dann: **http://localhost:7860**

### Als AppImage (Linux)

Eine einzelne Datei mit eigenem Python und allen Paketen, ohne Installation. Fertig gebaut liegt sie ab Version 3.4 unter [Releases](https://github.com/bagueDev/JARVIS-Edition/releases) bei (`chmod +x Jarvis-*-x86_64.AppImage`, dann starten). Selbst bauen (lädt Python und appimagetool mit geprüfter Prüfsumme, braucht etwa 3 GB Platz im Build-Ordner `~/.cache/jarvis-build`):

```bash
packaging/build_appimage.sh          # ergibt dist/Jarvis-<Version>-x86_64.AppImage (ca. 600 MB)
```

Starten per Doppelklick oder `./Jarvis-*-x86_64.AppImage`. Jarvis öffnet sich in einem eigenen Fenster (Qt), Zoom wie bei der Desktop-App.

- **Eigene Daten:** Einstellungen liegen in `~/.config/jarvis`, Chats, Datenbank, Uploads und Logs in `~/.local/share/jarvis`. Eine Installation aus dem Quellcode bleibt davon getrennt, ihre Chats sieht das AppImage nicht.
- **Nur auf diesem Rechner:** Der Server lauscht auf `127.0.0.1:7869` (nicht 7860), vom Smartphone oder aus dem Heimnetz ist das AppImage nicht erreichbar.
- **Nicht enthalten:** llama.cpp, Ollama, Modelle, ffmpeg und bubblewrap werden wie bei der normalen Installation auf dem Rechner erwartet. Den `llama-server` wählst du im Setup-Tab. Ollama startet die App mit, wenn es installiert ist. Den Browser für Browser-Tools und Videos lädt einmalig `./Jarvis-*-x86_64.AppImage --install-chromium`.
- Modelle laufen nur über `llama-server`; das direkte Laden mit `llama-cpp-python` gibt es im AppImage nicht.
- Läuft das AppImage schon, öffnet ein zweiter Start kein weiteres Fenster. Beim Schließen beendet es den `llama-server`, den es selbst gestartet hat.

Geprüft (14. Dezember 2026, Ubuntu 22.04): alle Tests mit dem Python des AppImage, Start mit leerem Home-Ordner, alle Tabs, Gedächtnis, RAG, Chats, `run_python`-Sandbox. Nicht geprüft: Mikrofon im Qt-Fenster, andere Distributionen.

### Als Desktop-App (Linux)

```bash
./install_launcher.sh     # legt "Jarvis Edition" im Anwendungsmenü an (nur für deinen Benutzer)
./jarvis-app.sh           # oder direkt starten
```

Der Starter startet den Server (falls er noch nicht läuft), wartet bis er bereit ist und öffnet Jarvis in einem eigenen Fenster ohne Adressleiste und mit dem Jarvis-Icon. Das Fenster nutzt GTK3 + WebKit2GTK des Systems (Ubuntu: `python3-gi` und `gir1.2-webkit2-4.1`, auf älteren Systemen genügt `gir1.2-webkit2-4.0`), es sind keine pip-Pakete nötig; ohne diese Pakete öffnet sich stattdessen der Standardbrowser. Externe Links werden im Standardbrowser geöffnet. Für die [Spracheingabe](#spracheingabe-whisper) gibt das Fenster der Jarvis-Seite das Mikrofon frei. **Textgröße (z. B. bei 4K):** `Strg` + `+`/`−` oder `Strg` + Mausrad vergrößert und verkleinert die ganze Oberfläche (50–250 %), `Strg` + `0` setzt auf 100 % zurück; die App merkt sich den Wert. Schließt du das Fenster, beendet die App den Server samt Modell (`llama-server`) – aber nur, wenn sie ihn selbst gestartet hat. Lief Jarvis schon vorher (z. B. per `./start.sh`), bleibt es unangetastet. Zeigt die Taskleiste statt des Jarvis-Icons ein allgemeines Symbol, `./install_launcher.sh` einfach erneut ausführen (es legt das Icon auch ins Icon-Theme des Benutzers). Entfernen: `./install_launcher.sh --remove`.

### Manuell: Custom UI

```bash
cd /pfad/zum/projekt
source .venv/bin/activate
python3 server.py
```

Öffne dann: **http://localhost:7860**

---

## 🖥️ UI-Übersicht

Die Oberfläche ist in klar getrennte Tabs aufgeteilt, die oben in einer festen Tab-Leiste liegen. Jeder Tab deckt einen Bereich ab – vom Chat über die Modell-Verwaltung bis zu RAG und Tools –, sodass alle Funktionen ohne Terminal erreichbar sind.

### Tab-Struktur

| Tab | Beschreibung |
|-----|--------------|
| **Chat** | Haupt-Chat mit Streaming, Thinking-Indikator, Progress-Bar und Tool-Status |
| **Setup** | llama-server verbinden/starten, Modell-Auswahl, alle llama.cpp-Parameter als UI-Felder und Karte „GPU & RAM“ (VRAM mit Last/Temperatur, RAM, Swap inkl. aktiver Auslagerung, jeweils Belegung durch llama-server/Ollama) – wichtig bei MoE-Modellen mit `--cpu-moe`. Dazu eine **Speicher-Prognose vor dem Laden**: passt das Modell mit Kontext, KV-Cache-Typ, `-ngl` und CPU-MoE in VRAM/RAM? Bei Platzmangel mit Vorschlag zum Übernehmen (braucht `llama-fit-params` aus demselben llama.cpp-Build) |
| **RAG** | Dokumente hochladen (PDF, DOCX, XLSX, PPTX, TXT, MD, HTML, CSV, JSON), Web-URLs laden oder ChatGPT-/Claude-Chats importieren |
| **Tools** | Tool-Modus (Read Only/Edit), Base-Folder, DuckDuckGo-Checkbox und Projekt-Analyse |
| **Memory** | Langzeit-Gedächtnis: Fakten speichern und durchsuchen |
| **Verlauf** | Chat-Historie als Kanban (Spalte je Monat, Jahr wählbar) oder nach Priorität (Drag & Drop) oder als Liste; Priorität High/Medium/Low, eigene Tags (auch per KI vorgeschlagen), Anheften, Archiv, Filter, Suche in Inhalt/Titel/Tags, Umbenennen, Export (MD), Löschen und Mehrfachauswahl |
| **Settings** | System-Prompt Vorlagen, Parameter (Temperature, Max Tokens, Top-K, etc.), Sprachausgabe und Spracheingabe |
| **Tool-Übersicht** | Alle Tools, die Jarvis im Chat nutzen kann, nach Kategorien |

<table>
<tr>
<td><img width="300" alt="Jarvis Edition Tools-Tab" src="screenshots/tools_tab.png" /></td>
<td><img width="300" alt="Jarvis Edition Memory-Tab" src="screenshots/memory_tab.png" /></td>
</tr>
<tr>
<td><img width="300" alt="Jarvis Edition Setup-Tab" src="screenshots/setup_tab.png" /></td>
<td><img width="300" alt="Jarvis Edition Tool-Übersicht" src="screenshots/tool_uebersicht.png" /></td>
</tr>
</table>

### Chats organisieren (Verlauf-Tab)

- **Monate:** eine Spalte pro Monat (neueste links), Jahr oben wählbar, Tages-Trenner, Spalten einklappbar; angeheftete Chats in einer eigenen Spalte ganz links
- **Priorität:** Spalten High / Medium / Low / Ohne, Chats per Drag & Drop verschieben (im Auswahlmodus mehrere auf einmal); Jahr und Monat als Filter
- **Liste:** die klassische Ansicht mit aufklappbaren Zeiträumen
- **Priorität setzen:** Klick auf den farbigen Punkt einer Karte (ohne → High → Medium → Low)
- **Tags:** eigene Tags je Chat, Vorschläge aus vorhandenen Tags; „KI“ lässt das geladene Modell passende Tags vorschlagen
- **Filter:** Priorität, Tags und Archiv kombinierbar; die Suche findet Inhalt, Titel und Tags (`#tag` sucht nur in Tags)
- **Mehrfachauswahl:** Priorität, Tags, Anheften und Archivieren für alle markierten Chats
- **Import aus der llama.cpp-Web-UI:** „Importieren“ nimmt das Export-ZIP (oder einzelne `.jsonl`-Dateien). Übernommen wird der zuletzt aktive Zweig jeder Unterhaltung mit Titel und Datum; Tool-Aufrufe, Denkprozess und Text-Anhänge erscheinen wie bei Jarvis als aufklappbare Blöcke. Importierte Chats bekommen den Tag `#llama-ui`. Ein erneuter Import legt keine Duplikate an, aktualisiert aber Unterhaltungen, die in der llama.cpp-UI weitergingen – außer sie wurden inzwischen in Jarvis weitergeführt.

Priorität, Tags, Anheften und Archiv stehen im `meta`-Block der jeweiligen Chat-Datei und bleiben beim Weiterchatten erhalten.

<img width="720" alt="Verlauf-Tab als Kanban nach Monaten" src="screenshots/verlauf_kanban.png" />

### GPU & RAM im Blick (Setup-Tab)

Die Karte „GPU & RAM“ zeigt alle 5 Sekunden VRAM (mit Last und Temperatur), Arbeitsspeicher und Swap – jeweils mit Aufteilung nach llama-server, Ollama und Sonstigem. Beim Swap zählt nicht der Füllstand, sondern ob gerade aktiv ausgelagert wird; ein alter, ruhender Swap-Bestand ist harmlos. Kurzfassung als Badges im Header (VRAM, RAM), ein Klick darauf öffnet den Setup-Tab.

<img width="720" alt="Karte GPU & RAM im Setup-Tab" src="screenshots/gpu_ram.png" />

### Speicher-Prognose vor dem Laden (Setup-Tab)

Bevor ein Modell geladen wird, rechnet Jarvis aus, ob es mit den gewählten Einstellungen in VRAM und RAM passt. Grundlage ist ein Trockenlauf mit `llama-fit-params` aus demselben llama.cpp-Build: Kontextlänge, KV-Cache-Typ (f16/q8_0/q4_0), Flash Attention, Batch, GPU-Layers und CPU-MoE fließen mit ein, ebenso Besonderheiten der Architektur (z. B. Hybrid-Modelle mit nur wenigen KV-Schichten). Der Speicher eines laufenden llama-server zählt als frei, da er beim Start beendet wird.

Passt das Modell nicht, schlägt Jarvis passende Werte vor (z. B. Experten von N Schichten in den RAM, weniger GPU-Layers oder kleinerer KV-Cache-Typ), die sich per Klick übernehmen lassen. Beispiel: GLM-4.7-Flash (15,8 GB) auf einer 12-GB-Karte – mit CPU-MoE 15 passt es nicht, nach „Übernehmen“ (CPU-MoE 23) schon:

<table>
<tr>
<th>Passt nicht – mit Vorschlägen</th>
<th>Nach „Übernehmen“</th>
</tr>
<tr>
<td><img width="360" alt="Speicher-Prognose: Modell passt nicht, mit Vorschlägen" src="screenshots/fit_check.png" /></td>
<td><img width="360" alt="Speicher-Prognose: Modell passt nach Übernahme des Vorschlags" src="screenshots/fit_check_ok.png" /></td>
</tr>
</table>

### llama.cpp-Flags visuell machen (Setup-Tab)

Statt Kommandozeilen-Flags merken zu müssen, werden die wichtigsten `llama-server`-Parameter im **Setup-Tab** als Eingabefelder, Slider und Schalter dargestellt:

| UI-Feld (Setup-Tab) | llama.cpp-Flag | Zweck |
|---------------------|----------------|-------|
| Context-Länge | `-c` | Kontext-Größe in Tokens (z. B. 32768) |
| Max Tokens | `-n` | Maximale Antwortlänge |
| GPU-Layers | `-ngl` | Anzahl GPU-Layer (99 = alle, Volllast auf GPU) |
| CPU-Threads | `-t` | Anzahl der CPU-Threads |
| KV-Cache-Typ | `-ctk` / `-ctv` | KV-Cache-Komprimierung (q4_0 = ~72% VRAM-Ersparnis) |
| Batch / Ubatch | `-b` / `-ub` | Batch-Größen für die Generierung (MTP) |
| MTP Turbo | `--spec-type draft-mtp`, `--spec-draft-n-max` | Multi-Token-Prediction für kompatible Modelle, Draft Tokens = Token pro Runde |
| MTP-Draft-Modell (optional) | `--model-draft` | Separate MTP-Head-Datei statt selbstständigem MTP-GGUF |
| HugePages (mlock) | `--load-mode mmap+mlock` | Modell im RAM festhalten, kein Auslagern (braucht `CAP_IPC_LOCK` bzw. passende Limits) |
| Flash Attention | `-fa` | Flash Attention (⚠️ nicht mit AMD Vulkan; mit CUDA unterstützt) |
| Draft-Modell (Speculative Decoding) | `--model-draft`, `--spec-type draft-simple` | Kleines Modell derselben Familie schlägt Token vor, das Hauptmodell prüft sie |
| Draft GPU Layers | `--n-gpu-layers-draft` | GPU-Layer des Draft-Modells |
| Draft-Tokens | `--spec-draft-n-max` | Wie viele Token das Draft-Modell pro Runde vorausschlägt |
| Reasoning-Flag | `--reasoning on` / `off` | Denkprozess an/aus (aus = kompatibel mit Claude Code, ca. 10 % schneller) |
| Prompt-Cache | `--cache-ram 0` | Deaktiviert gegen OOM auf 8GB-Karten |

Die Werte werden in `config.json` gespeichert und beim Server-Start automatisch als Flags an `llama-server` übergeben. Ein Live-Log zeigt zusätzlich die echten Server-Ausgaben in Echtzeit.

**Speicher-Optimierung:** K- und V-Cache lassen sich getrennt quantisieren (f16, q8_0, q4_0 …); quantisierter V-Cache braucht Flash Attention, das sonst automatisch (`-fa auto`) aktiviert wird. HugePages/mlock hält das Modell fest im RAM; ohne ausreichende Rechte (`CAP_IPC_LOCK`) lädt der Server normal, bei zu niedrigen Limits kann der Start fehlschlagen.

**MTP (Multi-Token-Prediction):** Das Modell sagt mehrere Token auf einmal voraus. Braucht ein kompatibles GGUF (z. B. Qwen 3.5 MTP) oder eine separate MTP-Head-Datei als Draft-Modell und etwas mehr VRAM. Batch- und Ubatch-Größe stehen in derselben Karte.

<img width="720" alt="Speicher-Optimierung und MTP im Setup-Tab" src="screenshots/mtp_speicher.png" />

**Speculative Decoding:** Ein zweites, kleineres Modell mit gleichem Vokabular (z. B. aus derselben Modellfamilie) schlägt mehrere Token vor, das Hauptmodell bestätigt sie in einem Durchgang. Das beschleunigt die Ausgabe, kostet aber zusätzlichen VRAM. Mehr Draft-Tokens bringen mehr Speedup-Potenzial, aber auch mehr verworfene Token. Nicht gleichzeitig mit MTP nutzbar.

**Reasoning:** Schaltet den Denkprozess des Modells ein oder aus. Ausgeschaltet ist der Server kompatibel mit Claude Code und je nach Hardware etwa 10 % schneller.

<img width="720" alt="Speculative Decoding und Reasoning im Setup-Tab" src="screenshots/speculative_reasoning.png" />

### Visuelle Status-Anzeigen

Während einer Konversation siehst du:

1. **Thinking-Indikator** – "🤔 Denke nach..." (pulsierend) wenn das Modell beginnt zu antworten
2. **Progress-Bar** – Fortschrittsbalken mit Token-Count und Speed (t/s)
3. **Tool-Status** – Gelbe Anzeige "🔧 Lese Datei: ..." wenn Tools ausgeführt werden
4. **Tool-Use Modal** – Popup-Fenster mit Tool-Details (Echtzeit-Feedback, klickbar zum Schließen)
5. **Stats-Leiste** – In, Out, Speed und Zeit in der Header-Leiste, mit den Zahlen von llama-server:
   - **In** – Prompt der letzten Anfrage, also der belegte Context. `15835 (neu 827)` heißt: 827 Tokens wurden neu verarbeitet, der Rest kam aus dem Cache
   - **Out** – erzeugte Tokens des ganzen Auftrags, über alle Tool-Runden
   - **Speed** – reine Schreibgeschwindigkeit, ohne Prompt-Verarbeitung und Tools

---

## 🧠 Kontext-Management & Tool-Use

Ob das geladene Modell Tools bekommt, meldet der llama-server selbst (anhand des Chat-Templates). Nur wenn er dazu nichts sagt, entscheidet der Modellname (Qwen, Gemma, …).

### Historie-Komprimierung

Ab dem im Parameter-Tab einstellbaren **Auto-Compact-Schwellwert** (Standard 70 % der Context-Size, 0 = aus) wird die Historie automatisch per LLM zusammengefasst. Bezugsgröße ist der Context abzüglich der Tool-Definitionen (~8.000 Tokens, werden bei jeder Anfrage mitgesendet).

- **System-Prompts** bleiben unverändert
- **Zusammenfassung** des bisherigen Verlaufs (Fakten, Entscheidungen, Dateipfade, Tool-Ergebnisse) ersetzt den alten Verlauf, im Chat als `✂️ [ZUSAMMENFASSUNG]` sichtbar
- **Letzte 4 Nachrichten** bleiben wörtlich erhalten (Tool-Ergebnisse darin auf 300 Zeichen gekürzt)
- **Aktuelle Frage** bleibt vollständig erhalten

Bei späteren Kompaktierungen wird auch die frühere Zusammenfassung mit zusammengefasst; wichtige Fakten daher mit `save_memory` ins Gedächtnis schreiben.

**Context-Guard:** Passt der Prompt trotzdem nicht in den Context (auch mitten in einer Tool-Schleife), kürzt Jarvis zuerst alte Tool-Ergebnisse auf 1.500 Zeichen, verwirft dann die ältesten Nachrichten und kürzt notfalls die letzte. Tokens werden über den `/tokenize`-Endpunkt des llama-servers kalibriert (Tokenizer des geladenen Modells), ohne laufenden Server als Schätzung.

### Multi-Step Auto-Continue

Jarvis erkennt automatisch, wenn eine Aufgabe nach einer Tool-Ausführung noch nicht abgeschlossen ist:

```
User:  "Erstelle stable1.html aus webui_vulkan.py"

Jarvis:
1. Liest die webui_vulkan.py Datei ✓
2. Erkennt: "Datei wurde gelesen, aber noch nicht erstellt!"
3. Erstellt stable1.html automatisch ✓
```

### Offline-Betrieb

Die Weboberfläche lädt nichts aus dem Internet: Tailwind CSS, Font Awesome, Mermaid und KaTeX liegen unter `static/vendor/` (Versionen und Lizenzen in `static/vendor/README.md`). Internet brauchen nur Funktionen, die es von Natur aus brauchen: Websuche (Tavily, DuckDuckGo) und Crawl4AI. Die Tabelle für das Token-Zählen (tiktoken `cl100k_base`) liegt in `tiktoken_cache/`, sonst würde sie beim ersten Start aus dem Internet geladen. Nach neuen Tailwind-Klassen in `static/index.html` einmal `tools/build_tailwind.sh` ausführen.

### RAG im Chat nur bei Bedarf

Dokumente und importierte Chats im RAG werden **nur mitgeschickt, wenn im Chat der Schalter „RAG“** (Datenbank-Symbol neben dem Lautsprecher) an ist. Standardmäßig ist er aus, damit normale Anfragen wie „führe ls -la aus“ keinen Context verbrauchen. Der Browser merkt sich die Einstellung.

- **Menge:** höchstens etwa ein Viertel des Contexts (2.000–32.000 Zeichen), statt fest 32.000 Zeichen
- **Relevanz:** von den 10 besten Treffern bleiben nur die, die nicht deutlich schlechter als der beste sind
- **Embedding-Präfixe:** `nomic-embed-text` bekommt `search_query: ` vor Fragen und `search_document: ` vor gespeicherten Texten, wie vom Modell vorgesehen. Bestehende Einträge (RAG, Gedächtnis, Skills) werden beim ersten Start einmalig im Hintergrund neu eingebettet; vorher wird `chroma_db_backup_vor_praefix/` angelegt. Fortschritt: `GET /api/rag/embed-migration`
- **Context-Guard:** Meldet llama-server, dass der Prompt zu groß ist, lernt Jarvis aus der echten Token-Zahl einen Faktor für das geladene Modell und kürzt entsprechend nach (die eigene Schätzung zählt bei Code und deutschem Text oft zu wenig)

### Chat-Historie RAG

Für jedes Projekt wird eine separate Chat-Historie in ChromaDB gespeichert:

- **Projekt-basiert:** Separate Collection pro Projekt (z.B. `chat_history_Stable`)
- **Semantische Suche:** Finde alte Gespräche über bestimmte Themen
- **Unbegrenzte Historie:** Keine Token-Limitierung für alte Gespräche

### Direkter Tool-Router (Chat-Kommandos)

Bestimmte Kurzbefehle werden im Chat **ohne Modell** direkt ausgeführt:

| Befehl | Ausgeführtes Tool |
|--------|-------------------|
| `list memory` / `zeige erinnerungen` | `list_memory` |
| `merke: <fakt>` / `merke dir: <fakt>` | `save_memory` |
| `search memory: <query>` / `erinnerungen suchen: <query>` | `search_memory` |
| `get memory: <id>` | `get_memory` |
| `delete memory: <id>` / `lösche erinnerung: <id>` | `delete_memory` |
| `documents` / `liste dokumente` | `list_documents` |
| `rag stats` / `rag statistik` | `rag_stats` |
| `memory stats` / `erinnerungen status` | `get_memory_stats` |
| `status` / `jarvis status` | `jarvis_status` |
| `skills` / `liste skills` | `list_skills` |
| `tool usage` / `tool-statistik` | `show_tool_usage` |
| `learned patterns` / `skill vorschläge` | `review_learned_patterns` |

- Erkennung ist konservativ: nur kurze Kommandos (max. 80 Zeichen) werden geroutet; normale Sätze gehen ans Modell
- Exakte Tool-Namen (z.B. `list_memory`) werden ebenfalls direkt erkannt

### DuckDuckGo Websuche

Im Tools-Tab kannst du die DuckDuckGo-Checkbox aktivieren:

| Checkbox | Nutzung |
|----------|---------|
| ☑️ AN | Allgemeine Fragen (Wetter, News, Trends, aktuelle Infos) – Suche wird dem Prompt vorangestellt |
| ☐ AUS | Projektbezogene Fragen (Codestruktur, Funktionen, Bugs) – **für Projekt-RAG deaktivieren** |

### Tool-Fehler-Behandlung

Bei Tool-Fehlern reagiert Jarvis intelligent:

1. **Stoppt** weitere Versuche des gleichen fehlgeschlagenen Tools
2. **Informiert** den Benutzer über das Problem
3. **Fragt** nach Alternativen: "Soll ich es anders versuchen?"
4. **Schlägt** mögliche Alternativen vor

---

## 🔧 Verfügbare Tools (71)

Die komplette Tool-Liste wird dynamisch aus `backend.get_tools()` geladen (auch für den Tab **Tool-Übersicht** der UI). Aktuell laufende Liste: `GET /api/tools`.

### Datei-Operationen

| Tool | Beschreibung | Modus |
|------|-------------|-------|
| `read_file` | Datei lesen (max 2000 Zeichen) | read_only, edit |
| `read_file_full` | Datei komplett lesen (bis 50000 Zeichen) | read_only, edit |
| `write_file` | Datei schreiben / neue Datei erstellen | edit |
| `append_to_file` | Content am Datei-Ende anfügen | edit |
| `patch_file` | Text ersetzen / Zeilen ändern | edit |
| `delete_file` | Datei löschen (mit Backup) | edit |
| `list_directory` | Verzeichnis-Inhalt auflisten | read_only, edit |
| `create_directory` | Neues Verzeichnis erstellen | edit |
| `get_file_info` | Datei-Informationen abrufen | read_only, edit |
| `grep` | Dateien nach Regex durchsuchen (rekursiv, mit Zeilennummern) | read_only, edit |
| `search_files` | Dateien nach Textmuster durchsuchen | read_only, edit |
| `scan_folder` | Ordner scannen & Projekt-Analyse | read_only, edit |
| `analyze_code` | Python-Datei statisch (AST) auf Refactoring-Kandidaten prüfen: lange/komplexe Funktionen, unbenutzte Imports, bare except u. a. – ohne Code auszuführen | read_only, edit |

### Web & Browser

| Tool | Beschreibung | Modus |
|------|-------------|-------|
| `web_scrape` | Webseite als sauberes Markdown scrapen (crawl4ai) | read_only, edit |
| `deep_scrape` | Website rekursiv crawlen (bis N Seiten) | read_only, edit |
| `fetch_and_save` | Websuche/Daten fetchen und als HTML speichern | edit |
| `browser_open` | URL im Browser öffnen, Titel + Inhalt zurückgeben | read_only, edit |
| `browser_navigate` | Zu URL navigieren oder Vor/Zurück | read_only, edit |
| `browser_click` | Element per Selektor oder Text klicken | edit |
| `browser_type` | Text in Input-Feld eingeben | edit |
| `browser_screenshot` | Screenshot der aktuellen Seite | read_only, edit |
| `browser_new_tab` | Neuen Tab öffnen | read_only, edit |
| `browser_switch_tab` | Tab wechseln (Index) | read_only, edit |
| `browser_close_tab` | Tab schließen | edit |
| `browser_list_tabs` | Offene Tabs auflisten | read_only |
| `browser_wait_for` | Auf Element warten (CSS-Selektor) | read_only |
| `browser_wait_for_load` | Warten bis Seite geladen | read_only |
| `auto_click` | Klick per Text-Suche mit Self-Healing Fallback | edit |
| `structured_snapshot` | Interaktive Elemente (Links, Buttons, Inputs) mit IDs auflisten | read_only |

### Websuche

| Tool | Beschreibung | Modus |
|------|-------------|-------|
| `duckduckgo_search` | Websuche mit DuckDuckGo | read_only |
| `duckduckgo_images` | Bildsuche mit DuckDuckGo | read_only |
| `tavily_search` | Websuche mit Tavily AI (aktueller, besser) | read_only |
| `tavily_news` | Nachrichten mit Tavily AI | read_only |
| `tavily_deep_search` | Tiefe Websuche mit Tavily | read_only |
| `browser_search_products` | Produktsuche auf Amazon mit Preis | read_only, edit |

### Trends

| Tool | Beschreibung | Modus |
|------|-------------|-------|
| `youtube_trending` | Trending YouTube Videos | read_only |
| `github_trending` | Trending GitHub Repos | read_only |
| `hackernews_trending` | Top Hacker News Posts | read_only |
| `google_trends` | Google Suchtrends | read_only |
| `reddit_trending` | Beliebte Reddit Posts | read_only |
| `crypto_trending` | Top Kryptowährungen | read_only |
| `news_headlines` | Aktuelle Nachrichten (Tagesschau, Spiegel, Heise) | read_only |

### Memory

| Tool | Beschreibung | Modus |
|------|-------------|-------|
| `save_memory` | Fakt im Langzeit-Gedächtnis speichern | read_only, edit |
| `search_memory` | Erinnerungen durchsuchen | read_only, edit |
| `list_memory` | Alle Erinnerungen mit IDs auflisten | read_only, edit |
| `get_memory` | Einzelne Erinnerung per ID abrufen | read_only, edit |
| `delete_memory` | Bestimmte Erinnerung löschen | read_only, edit |

### RAG & Projekte

| Tool | Beschreibung | Modus |
|------|-------------|-------|
| `list_documents` | Alle RAG-Dokumente mit Chunk-Zahlen auflisten | read_only |
| `inspect_document` | Alle Chunks eines Dokuments anzeigen | read_only |
| `query_rag_debug` | RAG-Debug: Top-N Chunks vor der Nutzung anzeigen | read_only |
| `rag_stats` | RAG-Statistiken (Dokumente, Chunks, Größe) | read_only |
| `analyze_project` | Projekt analysieren (Framework, Sprachen, Abhängigkeiten) | read_only |
| `add_project_to_rag` | Projekt in RAG für semantische Suche laden | read_only |
| `clear_project_rag` | Projekt-RAG löschen | read_only |

### Self-Learning & Skills

| Tool | Beschreibung | Modus |
|------|-------------|-------|
| `list_skills` | Alle selbstgelernten Skills auflisten | read_only |
| `use_skill` | Skill per Keyword ausführen | read_only, edit |
| `learn_skill` | Jarvis manuell auf ein Tool trainieren | edit |
| `review_learned_patterns` | Offene Skill-Vorschläge anzeigen | read_only |
| `approve_skill` | Skill-Vorschlag bestätigen | edit |
| `reject_skill` | Skill-Vorschlag verwerfen | edit |
| `delete_skill` | Gelernten Skill löschen | edit |
| `show_tool_usage` | Tool-Nutzungsstatistiken | read_only |

### Info

| Tool | Beschreibung | Modus |
|------|-------------|-------|
| `weather` | Wetter für Ort | read_only |
| `imdb_search` | Filme/Serien auf IMDB | read_only |
| `wikipedia_search` | Wikipedia Artikel suchen | read_only |

### Utilities & System

| Tool | Beschreibung | Modus |
|------|-------------|-------|
| `run_python` | Berechnungen mit Python in einer [Sandbox](#run_python-in-der-sandbox): kein Netz, keine Dateien; nur Linux mit bubblewrap (max 8000 Zeichen) | read_only, edit |
| `create_diagram` | Mermaid-Diagramme generieren (Architecture, Flowchart, Mindmap, …) | read_only, edit |
| `create_table_file` | Formatierte HTML-Tabellen aus strukturierten Daten | edit |
| `run_command` | `ls`, `cat` (auch read_only), `mkdir`, `rm`, `ffmpeg` im erlaubten Ordner; `node` nur nach Bestätigung (Knopf im Chat, bei direkten Kommandos `/confirm`); keine Pipes oder Umleitungen | read_only, edit |
| `jarvis_status` | Status von Jarvis (Tools, Skills, Memory, Modell) | read_only |
| `render_video` | HTML-Animation als MP4-Video rendern | edit |

### Videos aus HTML (`render_video`)

Jarvis schreibt eine HTML-Seite und rendert sie Bild für Bild zu einem MP4, zum Beispiel: *„Erstelle eine 15-Sekunden-Story im Hochformat über diese fünf Meldungen, mit Emoji-Effekten.“*

- Die Seite definiert `window.renderFrame(t)` (`t` in Sekunden) oder nutzt CSS-Animationen. Jedes Bild wird exakt berechnet, deshalb ruckelt auch bei langsamem Rendern nichts.
- Standard 1920×1080 bei 30 fps, Hochformat 1080×1920; höchstens 60 Sekunden und 4K. Ohne Ton.
- Die Seite läuft ohne Netzwerk und lädt nur Dateien aus ihrem eigenen Ordner. Vorhandene Videos werden nicht überschrieben.
- Benötigt `ffmpeg` und den Playwright-Browser (`playwright install chromium`).

---

## 📂 Projekt-Analyse & RAG

Jarvis kann beliebige Software-Projekte automatisch verstehen und bei Fragen zum Code relevante Informationen bereitstellen.

### Wie es funktioniert

1. **Projekt analysieren** – Klick auf "Analysieren"
   - Framework-Erkennung (FastAPI, Flask, React, etc.)
   - Sprachen-Erkennung (Python, JavaScript, TypeScript, HTML)
   - Import-/Abhängigkeits-Parsing
   - Dateistatistiken

2. **In RAG laden** – Klick auf "In RAG laden"
   - Semantisches Chunking nach Funktionen/Klassen
   - Vektorisierung mit Ollama nomic-embed-text
   - Speicherung in ChromaDB

3. **Automatischer Kontext** (Hybrid-Modus)
   - Bei projektbezogenen Fragen: Automatisch relevante Code-Teile hinzufügen
   - Keywords: "Code", "Funktion", "API", `patch_file`, etc.
   - Dateinamen im Text erkannt → automatisch Kontext

### Unterstützte Projekt-Typen

| Sprache | Frameworks | Chunking |
|---------|-----------|----------|
| Python | FastAPI, Flask, Django, Gradio, Streamlit | Nach def/class |
| JavaScript/TypeScript | React, Vue, Angular, Next.js, Express | Nach function/const/class |
| HTML | - | Nach Tags |
| CSS | - | - |

---

## 🦙 llama-server manuell starten

### Mit KV-Cache-Komprimierung (empfohlen für VRAM-Ersparnis)

```bash
# Pfad zum llama.cpp-Build (mit Gemma 4 Support)
./llama.cpp_new/build/bin/llama-server \
  -m ./models/Qwen_Qwen3.5-9B-Q5_K_M.gguf \
  -c 32768 \
  -ngl 99 \
  -t 4 \
  --host 127.0.0.1 \
  --port 8080 \
  --jinja \
  -ctk q4_0 \
  -ctv q4_0
```

### KV-Cache-Komprimierung

| Cache-Typ | Kompression | VRAM-Ersparnis | Qualität |
|-----------|------------|----------------|----------|
| f16 (Standard) | 1× | 0% | 100% |
| q4_0 | 3.56× | ~72% | ~99% |
| q4_1 | 3.88× | ~74% | ~99% |
| iq4_nl | 3.44× | ~71% | ~99% |
| q5_0 | 4.33× | ~77% | ~99.5% |
| q5_1 | 4.78× | ~79% | ~99.7% |

**Empfehlung:** `-ctk q4_0 -ctv q4_0` für beste Balance (VRAM / Qualität)

### Mit MCP-Proxy & HTTPS Support

```bash
./llama-server-mcp \
  -m ./models/Qwen_Qwen3.5-9B-Q5_K_M.gguf \
  -c 32768 \
  -ngl 99 \
  -t 4 \
  --host 127.0.0.1 \
  --port 8080 \
  --jinja \
  --webui-mcp-proxy \
  -ctk q4_0 \
  -ctv q4_0
```

> **Hinweis:** `llama-server-mcp` ist das Binary aus `llamaCppMCP/` mit OpenSSL-Support. Es kann HTTPS MCP-Server verbinden (z. B. Context7).

### Flash Attention

**⚠️ Achtung:** Mit NVIDIA CUDA wird Flash Attention unterstützt. Bei einem Vulkan-Build (AMD) funktioniert es NICHT – bei Timeout beim Modell-Laden dann Flash Attention deaktivieren.

### Kommando-Optionen

| Flag | Beschreibung | Empfehlung |
|------|-------------|------------|
| `--jinja` | Jinja-Chattemplate für Tool Calls | ✅ Immer aktiv |
| `-c 32768` | Context-Größe | 32K Standard |
| `-ngl 99` | GPU Layers (CUDA) | 99 = Alle |
| `-t 4` | CPU-Threads | 4-8 |
| `-ctk q4_0` | KV-Cache K-Typ | q4_0 empfohlen |
| `-ctv q4_0` | KV-Cache V-Typ | q4_0 empfohlen |

---

## ⚙️ Konfiguration (config.json)

Die Datei `config.json` speichert persistente Einstellungen (wird automatisch erstellt; im AppImage unter `~/.config/jarvis/config.json`):

```json
{
  "tool_mode": "edit",
  "allowed_base": "/pfad/zum/workspace",
  "default_model": "Qwen_Qwen3.5-9B-Q5_K_M.gguf",
  "model_dir": "/pfad/zu/modelle",
  "llama_server": "./llama-server-mcp",
  "auto_detect_llama": false,
  "batch_size": 512,
  "ubatch_size": 64,
  "total_session_time": 0.0,
  "tavily_api_key": "tvly-..."
}
```

| Option | Beschreibung | Standard |
|--------|-------------|----------|
| `tool_mode` | `read_only` (nur Lesen) oder `edit` (Lesen + Schreiben). Jeder andere Wert gilt als `read_only`. | `edit` |
| `allowed_base` | Erlaubter Basisordner für Datei-Operationen | `arbeit/` |
| `default_model` | Bevorzugtes Modell (z.B. `Qwen_Qwen3.5-9B-Q5_K_M.gguf`) | - |
| `model_dir` | Ordner mit den GGUF-Modellen (für `start.sh`) | - |
| `llama_server` | Pfad zum `llama-server`-Binary, auch im Setup-Tab wählbar. Leer: automatische Suche | automatisch |
| `auto_detect_llama` | Auto-Detection des llama-servers aktivieren | `true` |
| `batch_size` | Batch-Größe für das Modell (`-b`, wird an llama-server übergeben) | `512` |
| `ubatch_size` | Micro-Batch-Größe (`-ub`, wird an llama-server übergeben) | `64` |
| `tavily_api_key` | API Key für Tavily AI Websuche | - |
| `confirm_tools` | Vor Aktionen nachfragen (Schalter im Settings-Tab) | `false` |
| `max_tokens` | Maximale Länge einer Antwort (Regler „Max Tokens“, wird gemerkt) | `4096` |
| `stt_model` | Sprachmodell der Spracheingabe (`large-v3-turbo` oder `small`) | `large-v3-turbo` |
| `stt_language` | Gesprochene Sprache (`de`, `en`, `auto`) | `de` |

---

## 🔌 API Endpoints

### Server & Model

| Endpoint | Methode | Beschreibung |
|----------|---------|--------------|
| `/api/server-status` | GET | llama-server und Ollama Status |
| `/api/gpu` | GET | VRAM-/GPU-Auslastung (NVIDIA über `nvidia-smi`, AMD über sysfs; ohne GPU `available: false`) |
| `/api/ram` | GET | RAM-/Swap-Auslastung, Belegung durch llama-server/Ollama, aktuelle Swap-Aktivität, mmap-Hinweis |
| `/api/llama-server-path` | GET/POST | Welcher `llama-server` benutzt wird / Pfad prüfen und speichern (leer = automatisch suchen) |
| `/api/fit-check` | POST | Speicher-Prognose vor dem Laden (Trockenlauf mit `llama-fit-params`), Bewertung gegen freien VRAM/RAM, Vorschlag für `-ngl`/CPU-MoE |
| `/api/models` | GET | Verfügbare GGUF-Modelle |
| `/api/launch-server` | POST | llama-server starten (Modell, Context, KV-Cache, Flash Attention, MTP, `batch_size`, `ubatch_size`) |
| `/api/stop-server` | POST | llama-server stoppen |
| `/api/connect` | POST | Mit existierendem Server verbinden |

### Projekt-Analyse

| Endpoint | Methode | Beschreibung |
|----------|---------|--------------|
| `/api/project/status` | GET | Aktueller Projekt-Status |
| `/api/project/analyze` | POST | Projekt analysieren (Framework, Sprachen, Abhängigkeiten) |
| `/api/project/load-rag` | POST | Projekt in RAG laden |
| `/api/project/clear-rag` | POST | Projekt-RAG löschen |

### RAG

| Endpoint | Methode | Beschreibung |
|----------|---------|--------------|
| `/api/rag/upload` | POST | Dokument hochladen |
| `/api/rag/url` | POST | URL für RAG laden |
| `/api/rag/import-chats` | POST | ChatGPT-/Claude-Export (`conversations.json` oder ZIP) oder llama.cpp-UI-Export (ZIP/`.jsonl`) in den RAG importieren (läuft im Hintergrund) |
| `/api/rag/import-chats/status` | GET | Fortschritt des Chat-Imports |
| `/api/rag/embed-migration` | GET | Fortschritt des einmaligen Neu-Einbettens mit nomic-Präfixen |
| `/api/rag/documents` | GET | Geladene Dokumente |
| `/api/rag/stats` | GET | RAG-Statistiken |
| `/api/rag/sources` | GET | RAG-Quellen mit Chunk-Zahl und Typ |
| `/api/rag/delete-source` | POST | Alle Chunks einer Quelle löschen |
| `/api/rag/delete-chat-imports` | POST | Alle importierten ChatGPT-/Claude-Gespräche löschen |

### Memory

| Endpoint | Methode | Beschreibung |
|----------|---------|--------------|
| `/api/memory/save` | POST | Fakt speichern |
| `/api/memory/search` | POST | Erinnerungen durchsuchen |
| `/api/memory/warmup` | POST | RAM Warmup für schnellere Suche |

### Chat

| Endpoint | Methode | Beschreibung |
|----------|---------|--------------|
| `/ws/chat` | WebSocket | Streaming Chat (token, tool, done, error events) |
| `/api/chats` | GET | Chat-Liste (Dateinamen) |
| `/api/chats/meta` | GET | Chat-Liste mit Titel, Zeitstempel, Nachrichtenzahl, Priorität, Tags, Pin/Archiv |
| `/api/chats/search` | POST | Chat-Verlauf durchsuchen: Inhalt, Titel und Tags (`#tag` nur Tags) |
| `/api/chats/organize` | POST | Priorität, Tags (setzen/hinzufügen/entfernen), Anheften, Archivieren für einen oder mehrere Chats (JSON) |
| `/api/chats/suggest-tags` | POST | Tag-Vorschläge vom geladenen Modell (bevorzugt vorhandene Tags) |
| `/api/chats/import-llama` | POST | Export der llama.cpp-Web-UI importieren (ZIP, `.jsonl` oder älteres `.json`, mehrere Dateien möglich) |
| `/api/chat/{name}` | GET/DELETE/POST | Chat laden/löschen; `POST /api/chat/save` speichert den aktuellen Chat |
| `/api/chat/rename/{name}` | POST | Chat umbenennen (Form-Feld `title`) |
| `/api/chat/preview/{name}` | GET | Chat-Vorschau |
| `/api/chat/export/{name}` | GET | Chat als Markdown exportieren |
| `/api/reset` | POST | Kontext zurücksetzen |

### Spracheingabe

| Endpoint | Methode | Beschreibung |
|----------|---------|--------------|
| `/api/stt` | POST | Aufnahme (Feld `audio`, WAV mit 16 kHz, mono, 16 Bit, höchstens 120 s) in Text umwandeln |
| `/api/stt/status` | GET | Verfügbarkeit, heruntergeladene Modelle, laufender Download, Einstellungen |
| `/api/stt/settings` | POST | Modell und Sprache speichern (`model`, `language`) |
| `/api/stt/download` | POST | Modell-Download starten (`model`) |

### Settings

| Endpoint | Methode | Beschreibung |
|----------|---------|--------------|
| `/api/presets` | GET | Preset-Liste |
| `/api/preset/{name}` | GET | Preset abrufen |
| `/api/config` | GET | Aktuelle Konfiguration |
| `/api/set-mode` | POST | Tool-Modus setzen |
| `/api/set-base` | POST | Base-Folder setzen |
| `/api/set-confirm` | POST | „Vor Aktionen nachfragen“ ein- oder ausschalten (`enabled`) |

### Tools

| Endpoint | Methode | Beschreibung |
|----------|---------|--------------|
| `/api/tools` | GET | Verfügbare Tools (71 Stück, dynamisch) |

---

## 🔗 MCP: V.I.N.C.E.N.T.

Jarvis bringt keinen eigenen MCP-Server mehr mit. Wer Tools per [Model Context Protocol](https://modelcontextprotocol.io) in anderen Programmen nutzen will (z. B. in der llama.cpp WebUI), nimmt das separate Projekt **[V.I.N.C.E.N.T.](https://github.com/bagueDev/V.I.N.CENT)**.

- Es wird getrennt von Jarvis installiert und gestartet, die Anleitung steht in dessen README.
- Sein MCP-Server läuft standardmäßig unter `http://127.0.0.1:8000/mcp`.
- Er hat ein eigenes Gedächtnis und eigenes RAG. Auf die Daten von Jarvis (Dokumente, Chats, Erinnerungen) greift er nicht zu.

**llama.cpp WebUI:** Startet Jarvis den `llama-server`, ist `--webui-mcp-proxy` schon gesetzt. In den MCP-Einstellungen der WebUI trägst du die Adresse des Servers ein. Genauso lassen sich externe MCP-Server verbinden, z. B. Context7 (`https://mcp.context7.com/mcp`, Code-Dokumentation).

---

## 📡 Netzwerk & Mobile

### LAN-Zugriff

In `server.py` ist der Host auf `0.0.0.0` gesetzt, damit Jarvis im lokalen Netzwerk erreichbar ist:

| Gerät | URL |
|-------|-----|
| **iPhone/iPad** | `http://192.168.1.x:7860` |
| **Android** | `http://192.168.1.x:7860` |
| **Anderer PC** | `http://192.168.1.x:7860` |

Die [Spracheingabe](#spracheingabe-whisper) geht über diese `http`-Adressen nicht, weil Browser das Mikrofon nur über `localhost` oder `https` freigeben.

**Sicherheitshinweis:**
- ⚠️ **Keine Anmeldung** (bewusst): Stattdessen schützt `access_guard.py` auf Netzwerk-Ebene (siehe unten). Wer im freigegebenen Netz ist, hat trotzdem vollen Zugriff auf Chat, Tools und den freigegebenen Ordner – nur in vertrauenswürdigen Netzen nutzen (kein öffentliches WLAN)
- llama-server bleibt lokal (127.0.0.1) – nur Jarvis UI ist von außen erreichbar

### Zugriffsschutz ohne Login

Jarvis prüft jede HTTP- und WebSocket-Anfrage (`access_guard.py`):

- **IP-Freigabe:** Standardmäßig sind nur Localhost und die Netze der eigenen Netzwerkschnittstellen (Heimnetz, z. B. `192.168.188.0/24`) erlaubt. Alle anderen Adressen bekommen `403`.
- **Origin-Prüfung:** Eine Anfrage mit `Origin`-Header muss von der Adresse kommen, über die Jarvis aufgerufen wird. Fremde Webseiten im Browser können so weder Aktionen auslösen noch Antworten lesen (der frühere offene CORS-Zugriff `*` ist entfernt).
- **Host-Prüfung:** Nur IP-Adressen, `localhost`, der Rechnername (und `<name>.local`) sowie eigene Einträge sind als Hostname erlaubt (Schutz vor DNS-Rebinding).

Optional in `config.json` (Änderungen brauchen einen Neustart):

| Schlüssel | Bedeutung |
|-----------|-----------|
| `allowed_ips` | Liste aus IPs/CIDRs, ersetzt die automatisch ermittelten Netze (Localhost bleibt immer erlaubt), z. B. `["192.168.188.0/24", "10.8.0.5"]` |
| `allowed_hosts` | Zusätzliche Hostnamen, z. B. `["jarvis.lan"]` |
| `allowed_origins` | Zusätzliche erlaubte Origins, z. B. `["https://jarvis.example"]` |

Skripte ohne `Origin`-Header (curl) sind nur von der IP-Freigabe betroffen.

### Mobile-Optimierung

- **Responsive Tabs** – Scrollbare Tab-Leiste auf kleinen Screens
- **Adaptive Grids** – 1 Spalte (Mobile) → 2 Spalten (Tablet) → 3 Spalten (Desktop)
- **Touch-optimiert** – Größere Buttons und Input-Felder für Touch
- **Versteckte Scrollbars** – Sauberes Design

| Gerät | Grid-Spalten | Tabs |
|-------|--------------|------|
| Mobile (<768px) | 1 | Icons + Kurzname |
| Tablet (768-1024px) | 2 | Icons + Text |
| Desktop (>1024px) | 2-3 | Vollständig |

---

## 🛡️ Sicherheit

Jarvis verfügt über einen integrierten Schutz gegen Prompt-Injection-Angriffe (Sicherheitsstufe 2).

### Vor Aktionen nachfragen

Schalter im Settings-Tab (`confirm_tools`, anfangs aus). Bevor Jarvis im Chat Dateien ändert oder löscht, Befehle oder Python ausführt oder im Browser klickt, zeigt eine Box die betroffene Datei mit Diff, Befehl oder Code. Erst **Ausführen** startet die Aktion; **Ablehnen** (mit optionalem Hinweis), **Stop** oder 10 Minuten ohne Antwort führen nichts aus. Für Umbauten lassen sich weitere Dateiänderungen eines Auftrags gemeinsam freigeben, Löschen und Ausführen fragen weiter. Lesen und Suchen läuft ohne Rückfrage, `node` fragt immer. Details im [Handbuch](Handbuch.md#410-vor-aktionen-nachfragen).

### run_python in der Sandbox

Der Code aus `run_python` läuft in einer [bubblewrap](https://github.com/containers/bubblewrap)-Sandbox mit zusätzlichem seccomp-Filter:

- Vom Rechner sieht er nur das System (`/usr`) und die Python-Pakete, beides nur lesbar. Home-Ordner, Projekte, Chats und `config.json` sind nicht vorhanden.
- Er kann keine Dateien anlegen oder ändern, hat kein Netz (auch nicht zu `localhost`), keine Umgebungsvariablen und sieht keine anderen Prozesse.
- Er kann keine eigenen Namespaces anlegen, sich also auch keine beschreibbaren Laufwerke einhängen.
- Begrenzt sind Laufzeit (10 s), Arbeitsspeicher (1 GB je Prozess), Zahl der Prozesse (ab Linux 5.14) und Länge der Ausgabe. Eine harte Grenze für den Speicher aller Prozesse zusammen gibt es nicht.

Ohne bubblewrap, unter macOS/Windows oder auf anderen Prozessoren als x86_64 und ARM64 wird kein Code ausgeführt. Getestet unter Ubuntu 22.04; neuere Ubuntu-Versionen können bubblewrap einschränken, dann meldet das Tool, dass die Sandbox nicht startet. Eine Sandbox ist keine virtuelle Maschine: Gegen Lücken im Linux-Kernel schützt sie nicht.

Für `run_command` und `node` gilt die Sandbox nicht.

### Dateizugriff der Tools

Die Datei-Tools (`read_file`, `write_file`, `grep`, `list_files`, Screenshots usw.) arbeiten nur im erlaubten Ordner (`allowed_base`, Tools-Tab). Auch wenn dieser Ordner sehr weit gefasst ist, bleiben `config.json`, `.env`, die Datenbank (`chroma_db`) und `security.log` gesperrt, ebenso Verweise (Symlinks) darauf. Aus dem Programmordner sind nur `tools/` und `uploads/` zusätzlich freigegeben. Jarvis' eigene Programmdateien (Code, Oberfläche) darf das Modell lesen, aber nie ändern oder löschen, auch nicht, wenn ein übergeordneter Ordner wie das Home freigegeben ist; das gilt auch für `rm`, `mkdir` und `ffmpeg` in `run_command`. Ohne Eintrag ist der erlaubte Ordner `arbeit/`: im Projektordner bzw. beim AppImage in `~/.local/share/jarvis`. `node` führt beliebigen Code aus und fragt deshalb immer nach.

### Blockierte Befehle

| Kategorie | Beispiele |
|-----------|-----------|
| **Dateisystem-Gefahr** | `rm -rf /`, `dd of=/dev/sda`, `shred`, `mkfs`, `format` |
| **Netzwerk-Gefahr** | `ssh user@host`, `nc -e /bin/sh`, `wget` (extern) |
| **Privilege Escalation** | `sudo rm`, `chmod 777`, `chown root:` |
| **Path Traversal** | `../../../etc/passwd` |
| **Shell-Injection** | `; rm -rf`, `| sh`, `&& rm` |

### Geschützte System-Pfade

```
/etc/passwd, /etc/shadow, /etc/sudoers
/proc, /sys, /dev
/var/log, /boot, /root/.ssh
```

### Sicherheits-Log

Alle blockierten Events werden in `security.log` protokolliert (im Projektordner, beim AppImage in `~/.local/share/jarvis`):

```
[SECURITY] 2026-04-14T... | BLOCKED_COMMAND | Pattern 'rm\s+-rf\s+[/]' in command: rm -rf /
[SECURITY] 2026-04-14T... | BLOCKED_PATH | Path traversal detected: ../../../etc/passwd
```

### Top-K Parameter

Im Settings-Tab kannst du den Top-K Parameter anpassen:

| Wert | Effekt |
|------|--------|
| 0 | Aus (alle Token möglich) |
| 1-20 | Fast deterministisch |
| 40 | Standard (empfohlen) |
| 60-100 | Mehr Varianz/Diversity |

**Werte pro Modell:** Beim Laden eines Modells übernimmt Jarvis die empfohlenen Sampling-Werte aus den GGUF-Metadaten (`general.sampling.*`), sofern vorhanden. Eigene Änderungen an den Reglern merkt es sich pro Modell. „Zurücksetzen“ holt die Empfehlung zurück. Endpunkte: `GET/POST /api/model/sampling`.

**Empfehlung für Tool-Calling:** 40-64

---

## 💡 Tipps & Best Practices

* **Modellwahl** – Für gute Balance zwischen Qualität und Geschwindigkeit eignen sich Modelle im Q4_K_M oder Q5_K_M Quantisierungsbereich.
* **Context-Länge** – 32768 ist ein guter Standardwert. Max Tokens: 16384 (Option bis 256K).
* **KV-Cache-Komprimierung** – q4_0/q4_0 spart ~72% KV-Cache VRAM. Für Gemma 4 26B: Q4_0 oder niedriger.
* **Tool-Modus** – `edit` Modus erlaubt Schreiboperationen, `read_only` ist sicherer.
* **Modell-Wechsel** – Über den Setup-Tab ein anderes Modell auswählen und Server neu starten.
* **Auto-Detection** – In config.json deaktivieren, wenn immer das gleiche Modell verwendet werden soll.
* **Projekt-RAG** – Für besseres Code-Verständnis: Projekt erst analysieren, dann in RAG laden.
* **Websuche** – DuckDuckGo-Checkbox für aktuelle Informationen aktivieren; bei Projekt-Fragen deaktivieren.
* **Multi-Step** – Jarvis macht nach dem Lesen automatisch weiter. Wenn nicht: "Mache weiter!" sagen.
* **Historie-Komprimierung** – Automatisch ab dem eingestellten Schwellwert (Standard 70 %) aktiv. Keine Aktion nötig.
* **Mathe-Formeln** – LaTeX im Chat (`$$…$$`, `$…$`, `\[…\]`, `\(…\)`) wird mit KaTeX dargestellt, auch offline.
* **Mermaid-Diagramme** – `create_diagram` für Flowcharts, Architektur und Sequenzdiagramme. Typische Modellfehler im Mermaid-Code (fehlende Kopfzeile, Klammern im Knotentext, `end` als Klassenname) repariert der Chat beim Anzeigen; was nicht zu retten ist, erscheint als aufklappbarer Hinweis mit Rohcode.
* **Self-Learning** – `learn_skill` für gezieltes Training, `use_skill` zum Ausführen. (Auto-Pattern ist deaktiviert.)

---

## 📜 Changelog

### 3.5 (Dezember 2026)
- Eine Überschrift direkt nach einem Tool-Block wurde als `## …` angezeigt statt als Überschrift.
- README zeigt ein Demo-GIF statt des Standbilds.
- About-Tab und Handbuch auf Version 3.5.

### 3.4.a (Dezember 2026)

**🔒 Sicherheit**
- Jarvis' eigene Programmdateien sind für die Tools schreibgeschützt (lesen geht weiter), auch wenn ein übergeordneter Ordner freigegeben ist.
- Ohne Eintrag ist der erlaubte Ordner jetzt `arbeit/` statt des ganzen Projektordners. Wer `allowed_base` gesetzt hat, merkt nichts.
- `save_file` legte relative Pfade im Startordner des Servers ab; jetzt im erlaubten Ordner wie die anderen Datei-Tools.

**💬 Chat**
- Antworten zeigen Markdown: Überschriften, Listen (auch verschachtelt und als Aufgabenliste), Tabellen, Zitate, Trennlinien, Kursiv, Durchgestrichen und Links (nur http/https). Eigene Nachrichten bleiben Text.
- Die blaue Blase der eigenen Nachrichten hatte eine überflüssige Leerzeile.

### 3.4 (Dezember 2026)

**🔒 Sicherheit**
- `read_file` prüfte den Pfad nicht, `grep` und `browser_screenshot` konnten den erlaubten Ordner verlassen. Alle drei bleiben jetzt im erlaubten Ordner.
- `config.json`, `.env`, Datenbank und `security.log` sind für die Tools immer gesperrt. Der Programmordner ist nicht mehr freigegeben, nur `tools/` und `uploads/`.
- Die Tests schreiben nicht mehr in das echte `security.log`.

**📦 AppImage**
- Neu: `packaging/build_appimage.sh` baut Jarvis als einzelne Datei mit eigenem Fenster, siehe [Als AppImage](#als-appimage-linux).
- Einstellungen und Daten lassen sich mit `JARVIS_HOME` und `JARVIS_DATA` vom Programmordner trennen.

**🗂️ Aufklappbare Abschnitte**
- Tool-Übersicht, Setup und Settings: Abschnitte per Klick auf die Überschrift auf- und zuklappen, der Zustand wird gemerkt. Zugeklappt zeigt die Überschrift, was darin eingeschaltet ist (z. B. „aktiv“ bei MTP).
- Tool-Übersicht mit Suchfeld und „Alle aufklappen“.

**⚙️ Setup-Tab**
- Neues Feld „llama-server“ mit Ordner-Dialog; ohne Eintrag sucht Jarvis in üblichen Ordnern. Fehlt llama-server, sagen Speicher-Prognose und „Server starten“, wo er einzutragen ist.
- Stürzte llama-server beim Start ab, fehlte das Log in der Fehlermeldung, wenn Jarvis aus einem anderen Ordner gestartet wurde.

### 3.3.e (Dezember 2026)

**🔒 Lokalität**
- Neuer README-Abschnitt: was auf dem Rechner bleibt, wann etwas ins Netz geht, und eine Messung der Netzverbindungen.
- „komplett offline“ (README) und „100% Lokal“ (About-Tab) sind durch genauere Angaben ersetzt.

### 3.3.d (Dezember 2026)

**🐛 Behoben**
- Beim Start erschien eine `RequestsDependencyWarning`. `chardet` ist jetzt auf 5.2.0 festgelegt.

**📖 Doku**
- Neuer Screenshot vom Chat und Hinweis zur geprüften Neuinstallation.

### 3.3.c (November 2026)

**🔒 Sicherheit**
- Ein unbekannter Wert für `tool_mode` in der `config.json` (z. B. `off`) gab Schreibzugriff. Er gilt jetzt als `read_only`, ein fehlender Eintrag bleibt `edit`.

**📖 Doku**
- Der Changelog-Eintrag zu 3.2 ist ergänzt.

### 3.3.b (November 2026)

**🔊 Sprachausgabe**
- Vorgelesen wird nur noch die Antwort, der Denkprozess bleibt stumm.
- Auch die Antwort nach Tool-Aufrufen wird vorgelesen.
- Code-Blöcke werden nur angekündigt („Code im Chat“), Emojis und Text-Smileys übersprungen.

**🐛 Behoben**
- Statuszeilen im Chat erscheinen grau und kursiv, der Tool-Name fett, statt mit rohen `_` und `**`.

### 3.3.a (November 2026)

**🧰 Oberfläche**
- Die Tool-Übersicht erklärt jedes Tool mit einem kurzen Satz, die Skill-Tools haben eine eigene Kategorie.
- Der About-Tab zeigt die tatsächliche Anzahl der Tools.
- Die Stellung des Reglers „Max Tokens“ bleibt nach dem Neuladen erhalten (`max_tokens` in `config.json`).

**🐛 Behoben**
- `config.example.json` enthielt `"tool_mode": "off"`. Mit diesem Wert lud die Oberfläche die Einstellungen nur teilweise. Die Vorlage steht jetzt auf `edit`, und ein unbekannter Wert bricht das Laden nicht mehr ab.

**📖 Doku**
- Handbuch: Inhaltsverzeichnis repariert, Hinweis zur Python-Version und Schritt `playwright install chromium` ergänzt.
- README: Link zu den Credits und Wert des Nur-Lese-Modus (`read_only`) korrigiert.

### 3.3 (November 2026)

**🔒 Read Only repariert**
- Im Tab „Tools“ sendete die Auswahl „Read Only“ den falschen Wert. Der Server lehnte ihn ab, und der Schreibzugriff blieb bestehen. Der Fehler steckte seit 3.0 in der Oberfläche.

**🔗 MCP-Server entfernt**
- Jarvis hat keinen eigenen MCP-Server mehr (`mcp_server.py`, `mcp.json`, Abhängigkeit `mcp`). Für MCP gibt es das separate Projekt [V.I.N.C.E.N.T.](#-mcp-vincent) mit eigenem Speicher.
- Der Tab „MCP“ heißt jetzt „Tool-Übersicht“ und zeigt die Tools, die Jarvis im Chat nutzen kann.
- Entfernt sind auch ungenutzte API-Endpoints: `/api/rag/search`, `/api/memory/list`, `/api/memory/item/{id}`, `/api/memory/stats` und `/api/skills/*`.

**📸 Doku**
- Neue Screenshots, README und Handbuch angepasst.

### 3.2 (November 2026)

Fasst 3.2 bis 3.2.l zusammen. Den eigenen MCP-Server und die API `/api/rag/search` gibt es seit 3.3 nicht mehr.

**🔒 Sicherheit**
- `run_python` läuft in einer Sandbox (bubblewrap und seccomp): ohne Netz und ohne Zugriff auf eigene Dateien. Voraussetzung ist Linux mit bubblewrap, sonst wird kein Code ausgeführt. Vorher ließ sich die Prüfung umgehen.
- `run_command` prüft auch im Chat die Datei-Argumente, erlaubt nur exakte Befehlsnamen und keine Pipes oder Umleitungen. `node` läuft nur nach Bestätigung.

**💬 Chat & Tools**
- Neuer Schalter *Vor Aktionen nachfragen*: Datei-Änderungen (mit Diff), Befehle, Python und Browser-Klicks lassen sich vorher prüfen und ablehnen.
- Spracheingabe über Mikrofon-Knopf oder 2× `Strg`, lokal mit faster-whisper.
- Neues Tool `render_video`: HTML-Animationen als MP4 (bis 60 Sekunden und 4K, ohne Ton).
- LaTeX-Formeln werden dargestellt, typische Mermaid-Fehler der Modelle repariert.
- Jarvis fragt den llama-server, ob ein Modell Tools unterstützt.
- Behoben: mehrere Aufrufe desselben Tools in einer Antwort, abgeschnittene Tool-Aufrufe, `write_file` ohne Inhalt, `patch_file`, ein zu strenger Inhaltsfilter und das Speicherlimit von `run_python`.
- Die Token-Anzeige übernimmt die Zahlen von llama-server.

**⚙️ Modelle & llama.cpp**
- Empfohlene Sampling-Werte aus der GGUF-Datei, eigene Werte je Modell speicherbar.
- Speicher-Prognose vor dem Laden, VRAM- und RAM-Anzeige.
- Qwen- und Gemma-Template nur bei passendem Modell, Neustart des Servers bei geänderten Einstellungen.

**🧠 RAG & Verlauf**
- nomic-Präfixe für Fragen und Texte (die Datenbank wird einmalig neu eingebettet), RAG im Chat nur per Schalter.
- Verlauf mit Kanban-Ansicht, Priorität, Tags, Anheften und Archiv.
- Gespräche aus der llama.cpp-Web-UI lassen sich auch in den Verlauf importieren.

**🖥️ App & Installation**
- Zoom im App-Fenster (`Strg` + `+`/`−`/`0`), eigenes Icon in Dock und Taskleiste.
- Die Oberfläche braucht kein CDN mehr.
- Ohne `sentence-transformers` belegt die `.venv` rund 1,5 GB statt rund 5,8 GB.
- Ubuntu 26.04 wird noch nicht unterstützt.
- Alte Migrations-Skripte und die Continue.dev-Konfiguration sind entfernt.

### 3.1 (November 2026)

**📁 Ordner-Browser & Setup**
- Neben den Feldern *Modell-Ordner*, *MTP-Draft-Modell-Ordner* und *Draft-Modell-Ordner* öffnet ein Ordner-Symbol einen Auswahl-Dialog (`/api/browse-dirs`, listet nur Unterordner). Mit „Diesen Ordner wählen" wird der Pfad übernommen und die Modell-Liste neu geladen.
- Der Button **Server öffnen** nutzt die URL aus dem Feld *Server URL*. Da `llama-server` nur auf `127.0.0.1` lauscht, ist er nur aktiv, wenn Jarvis auf dem PC selbst geöffnet ist (am Handy ausgegraut mit Hinweis).
- Auswahllisten sind im App-Fenster dunkel statt weiß. Die Startseite wird mit `Cache-Control: no-cache` ausgeliefert, damit das App-Fenster nach Updates nicht die alte Seite zeigt.
- Im App-Fenster öffnen Links mit `target="_blank"` (z. B. „Server öffnen") im Standardbrowser.

**🧱 Robustheit & Tests**
- Chats, Datenbank und Standard-Modellordner liegen immer im Projektordner, unabhängig vom Startverzeichnis.
- Automatische Tests (`pytest`, 59 Tests) für Zugriffsschutz, Chats, Chat-Import, Config-Schema, RAG-Quellen, Embeddings und den Ordner-Browser. Siehe „Tests (optional)".

### November 2026

**🔌 MCP nur auf Wunsch**
- `start.sh` (und damit der Desktop-Starter) startet den MCP-Server nicht mehr automatisch. Er wird im Jarvis-UI gestartet, wenn man ihn für die llama.cpp WebUI braucht.

**🖥️ Desktop-App & Icon**
- Neues App-Icon (`static/`, erzeugt von `tools/make_icon.py`), Favicon, Apple-Touch-Icon und `manifest.json` ("Zum Startbildschirm hinzufügen" am Handy).
- Starter für den Linux-Desktop: `jarvis-app.sh`, `jarvis_window.py` (eigenes App-Fenster) und `install_launcher.sh` (Menü-Eintrag).
- Beim Schließen des App-Fensters werden Server, Modell und MCP-Server mit beendet (nur wenn die App den Server gestartet hat). Der Server stoppt dazu beim Beenden auch einen im UI gestarteten MCP-Server.

**⚡ Gebündelte Embeddings & Handbuch**
- Embeddings werden gebündelt über Ollama (`/api/embed`, 16 Texte pro Aufruf) berechnet – beim Chat-Import und beim Hinzufügen von Dokumenten zum RAG. Im Test rund 4–5× schneller bei identischen Vektoren. Ältere Ollama-Versionen ohne `/api/embed` fallen automatisch auf Einzelaufrufe zurück; bei Fehlern wird weiterhin abgebrochen statt Nullvektoren zu speichern.
- Das Handbuch wird nur noch als `Handbuch.md` gepflegt. Die alte HTML-Fassung ist entfernt.

**🔒 Zugriffsschutz ohne Login**
- Neue IP-Freigabeliste (Standard: Localhost + Heimnetz) und Origin-/Host-Prüfung für HTTP und WebSocket (`access_guard.py`); der offene CORS-Zugriff (`*`) wurde entfernt. Optionale Config-Schlüssel: `allowed_ips`, `allowed_hosts`, `allowed_origins`.

**🗂️ Chat-Verlauf & Chat-Import**
- Chats haben lesbare Titel (aus der ersten Nachricht, per Stift-Symbol umbenennbar). Der Verlauf-Tab öffnet einen Chat per Klick direkt im Chat-Tab, gruppiert nach Heute/Gestern/Diese Woche/Monat, zeigt pro Gruppe die ersten 15 Einträge ("Weitere N anzeigen") und sucht live beim Tippen.
- **Mehrfachauswahl** mit Massenlöschen; Verlauf-Tab und Chat-Verwaltung (Settings) nutzen dieselbe Liste.
- Fixes: „Chat speichern" warf einen Fehler (vertauschte Argumente), die Liste in der Chat-Verwaltung wurde nie gerendert, und die Enter-Taste in der Verlauf-Suche funktionierte nicht.
- **Chat-Import (RAG):** ChatGPT- und Claude-Exporte (`conversations.json` oder Export-ZIP) sowie Exporte der llama.cpp-Web-UI (ZIP oder `.jsonl`, nur Text ohne Tool-Ausgaben und Denkprozess) lassen sich im RAG-Tab importieren. Die Gespräche werden eingebettet (nicht in den Verlauf übernommen); erneuter Import überspringt vorhandene Gespräche. Benötigt Ollama mit `nomic-embed-text`. Befragen lassen sie sich im Chat mit eingeschaltetem „RAG“-Schalter.

**⚙️ Setup-Tab**
- **CPU-MoE** (`--n-cpu-moe N`): Experten-Gewichte der ersten N Layer von MoE-Modellen im RAM statt VRAM. **HugePages (mlock)** setzt `--load-mode mmap+mlock` (Modell im RAM gepinnt, kein Swapping; benötigt ausreichendes Memlock-Limit).
- Neues Feld **Zusätzliche Flags** (optional): frei eingegebene `llama-server`-Flags (z. B. `--no-mmap --threads-batch 8`) werden beim Start ans Ende der Kommandozeile angehängt und in `config.json` (`extra_flags`) gemerkt.

### 3.0 (September 2026)

**🧠 Gemeinsames Gedächtnis & Embeddings**
- Jarvis-Chat und MCP-Server (llama.cpp-UI) nutzen jetzt **ein** Gedächtnis: Die MCP-Tools `save_/search_/list_/get_/delete_memory` gehen über die Jarvis-API (`/api/memory/*`), `server.py` muss dafür laufen.
- Neue Collection `memory_v2` mit Cosine-Abstand; `migrate_memory.py` (mit 3.2 entfernt) übernimmt die alten Einträge aus Chat und MCP (neu eingebettet, Duplikate entfernt).
- Embeddings: Ollama `nomic-embed-text` ist jetzt Pflicht und wird von `start.sh` mitgestartet. Fällt Ollama aus, gibt es eine Fehlermeldung statt gespeicherter Nullvektoren.
- RAG-Dokumente und Projekt-Index liegen jetzt in `rag_v2` (Cosine-Abstand). `migrate_rag.py` (mit 3.2 entfernt) hat den alten Bestand neu eingebettet: 761 → 273 Chunks (Nullvektoren behoben, Duplikate und `backup/`-Dateien entfernt). Das Indexieren bricht bei Ollama-Ausfall mit Fehlermeldung ab.
- Skills liegen jetzt ebenfalls zentral in `skills_v2` (Cosine, 768 Dimensionen) und werden von Chat und MCP über die Jarvis-API (`/api/skills/*`) geteilt. `migrate_skills.py` (mit 3.2 entfernt) hat die beiden alten Bestände zusammengeführt (12 Skills). Behebt zudem einen Dimensionsfehler beim Ausführen selbstgelernter Skills im Chat.
- Hinweis: Die Skills `hf_hyperframes*` und `hf_gsap` stammen noch aus der entfernten Hyperframes-Anbindung und sind veraltet.

**📏 Context-Guard & Token-Zählung**
- Behebt den 400-Fehler „request exceeds the available context size": Die ~8.000 Tokens der Tool-Definitionen wurden bisher nicht mitgezählt, und die Tool-Schleife hatte keinen Schutz.
- Auto-Compact-Schwelle berücksichtigt jetzt die Tool-Definitionen; neuer Context-Guard (`_fit_messages`) kürzt Tool-Ergebnisse bzw. verwirft älteste Nachrichten vor jeder Anfrage, auch in der Tool-Schleife.
- Token-Zählung wird einmal pro Modell über `/tokenize` des llama-servers kalibriert (statt nur GPT-4-Tokenizer `tiktoken`); Fallback ohne Server ist eine Schätzung.
- Doku zur Historie-Komprimierung korrigiert (einstellbarer Schwellwert, Standard 70 % statt „85 %").

**📄 RAG-Upload**
- Neu lesbar: **XLSX** (alle Tabellenblätter, max. 50.000 Zeilen) und **PPTX** (Folientexte, Tabellen, Notizen); bei **DOCX** werden jetzt auch Tabellen gelesen. Neue Abhängigkeiten: `openpyxl`, `python-pptx` (inkl. `lxml`, `XlsxWriter`) in `requirements.txt` – nach dem Update `pip install -r requirements.txt`.
- Der Datei-Dialog bietet zusätzlich HTML, CSV, JSON, XML, YAML und LOG an. Alte Formate (`.doc`, `.xls`, `.ppt`, ODT, EPUB, RTF) und Binärdateien werden jetzt mit klarem Hinweis abgelehnt, statt Zeichensalat zu indexieren.
- Sicherheit: Dateinamen bei `/api/rag/upload` und `/api/upload` werden bereinigt (Schutz vor Pfad-Traversal wie `../x`).

**🔊 Sprachausgabe (Kokoro)**
- Neue Karte „Sprachausgabe (Kokoro)" im Parameter-Tab: Sprache (EN/DE), Stimme, Tempo und GPU-Nutzung wählbar, inkl. Testen-Button und Statusanzeige.
- Neue Config-Keys `kokoro_lang`, `kokoro_use_gpu` (zusätzlich zu `kokoro_url`, `kokoro_voice`, `kokoro_speed`, `tts_max_chars`); neue Endpunkte `/api/tts/settings` und `/api/tts/test`.
- Bug behoben: Der Kokoro-Aufruf sendete 4 statt der erwarteten 7 Parameter und fiel stillschweigend auf espeak zurück.

**🔌 MCP-Server auf V.I.N.C.E.N.T.-Basis**
- `mcp_server.py` basiert jetzt auf der GitHub-Weiterentwicklung (SSRF-Schutz, isoliertes `run_python`, Skill-Suggest/Approve/Reject, `delete_skill`, `get_memory`, `run_command`, chunked writes).
- CORS- und `/mcp`-Routing-Fixes, MCP-Autostart in `start.sh`, Port-resistenter Start.

**🦙 llama.cpp & Konfiguration**
- Update auf neuen llama.cpp-Build (jetzt NVIDIA CUDA) mit OpenSSL, Flags modernisiert (`--reasoning off`, `--load-mode`, `-fa on|auto`).
- Alle Pfade (`model_dir`, `llama_server`, `llama_cpp_dir`) zentral in `config.json`; `config.example.json` als Vorlage.
- Config-Save-Bug behoben (Save überschrieb andere Keys).

**🧹 Aufgeräumt**
- Hyperframes-Integration entfernt; `run_command` erlaubt nur noch `ffmpeg`, `ls`, `cat`, `mkdir`. Bug (`parts` undefiniert) behoben.

### 2.5.2 (August 2026)

**🧹 „Ordner scannen" aus Tools-Tab entfernt**
- UI-Kästchen im Tools-Tab und der `/api/scan-folder`-Endpoint wurden entfernt (hatte keinen RAG-Bezug).
- Das Agent-Tool `scan_folder` (Projekt-Analyse) bleibt vollständig erhalten.

### 2.5.1 (Juli 2026)

**⚡ Direkter Tool-Router (Chat-Befehle)**
- Kurze Kommandos wie `list memory`, `zeige erinnerungen`, `merke: <Fakt>`, `search memory: <query>` oder `lösche erinnerung: <id>` werden **direkt ausgeführt** – ohne Umweg über das Modell.
- Status-Befehle: `status`, `skills`, `documents`, `rag stats`, `memory stats`.
- Konservative Erkennung: nur kurze, kommandoartige Nachrichten (max. 80 Zeichen) – normale Sätze laufen über das Modell.
- Fallback: Die gleichen Tools bleiben als normale Tool-Calls (und via `<<TOOL>>`-Marker) verfügbar.

**⚙️ Batch & Ubatch-Steuerung (MTP)**
- Neue Felder im Setup-Tab (MTP-Card): `batch_size` und `ubatch_size` direkt in der UI einstellbar.
- Persistenz in `config.json`, automatische Übergabe an llama-server (`-b` / `-ub`).
- `start.sh` liest die Werte aus der Config (Defaults: `512` / `64`); `/api/server-status` liefert die laufenden Werte.

**📊 Setup Dashboard 2.0 & Live-Logs**
- Setup-Tab als modulares Card-System (Basis, Speicher, Beschleunigung).
- Live Server-Log im UI: echte Ausgaben des `llama-server` in Echtzeit.
- MCP SSE Sync Fix: Kommunikation zwischen llama-server und Jarvis MCP-Server über `/mcp/sse`.
- VRAM-Optimierung: Prompt-Cache standardmäßig deaktiviert (`--cache-ram 0`) gegen OOM auf 8GB-Karten.
- Compression Fix: Historie-Zusammenfassung funktioniert bei allen Context-Größen.

**⚙️ Gemma 4 Reasoning-Toggle**
- Neuer UI-Schalter: Reasoning-Trace bei Gemma 4 deaktivierbar.
- `--chat-template-kwargs '{"enable_thinking":false}'` wird dynamisch übergeben.
- Bis zu 3x schneller bei Gemma 4 26B-A4B (128 statt 41 tok/s auf RTX 3090 laut Bench).
- Automatische Erkennung: Toggle wird deaktiviert, wenn kein Gemma geladen ist.

**🛡️ Google Trends 429-Rate-Limit-Fix**
- Browser User-Agent gesetzt → Google erkennt pytrends nicht mehr als Bot.
- 3s Delay vor jedem Request, 3x Retry mit Backoff (5s/10s/15s).
- Fallback-Hinweis auf `news_headlines` / `tavily_news` wenn Google trotzdem blockt.

**📂 Modell-Ordner nicht mehr hartcodiert**
- `folder`-Parameter im `/api/launch-server`-Endpoint; UI liest das `model-folder`-Feld.

### 2.4.2 (Mai 2026)

**🚀 Stabilität & Workspace-Fokus**
- **Persistent Workspace** – Basis-Ordner wird in `config.json` gespeichert; UI-Backend und MCP-Server teilen sich den "Root Folder".
- **Connection Stability Fix** – Umstellung auf `127.0.0.1` (behebt "Errno 111 Connection refused" durch IPv6-Auflösung unter Linux).
- **Context Leak Protection** – `scan_folder` ignoriert `venv`, `node_modules`, `dist`; Limit von 30 Dateien / 50 Zeilen pro Vorschau.
- **MTP Turbo Mode** – Multi-Token Prediction für kompatible GGUF-Modelle (z. B. Qwen 3.5 MTP).
- **Patch-File Path Fix** – `patch_file` setzt den Arbeitsfokus nicht mehr fälschlich auf `downloads` zurück.

### 2.3 (Mai 2026)

**🔧 MCP-Tab repariert & dynamisches Tool-Listing**
- Tools mit Font Awesome Icons, kategorienbasierte Anzeige, automatisches Laden beim Tab-Wechsel.
- Continue.dev Integration fix (`.continue/mcpServers/jarvis.yaml`, `schema: v1`).
- MCP-Server auf `streamable-http` (Port 8000); `/api/tools` dynamisch aus `backend.get_tools()`.
- Loop-Limit 4 → 25; Default-Modus `edit`; Pfad-Sicherheit `is_path_allowed()` in allen Zugriffen.

**🎨 Frontend-Design Skill**
- Neuer Skill `frontend-design` für distinktive, nicht-generische Webdesigns (Typography, Color & Theme, Motion, Backgrounds).
- Vermeidung von "KI-Slop" – keine generischen Gray-900-Designs mehr.

**🧹 Aufgeräumt & Stabilisiert**
- Auto-Pattern deaktiviert (produzierte Müll-Skills); ChromaDBs resynct.
- Tool-Duplikate entfernt; Gradio aus `requirements.txt` entfernt; About-Tab aktualisiert.

---

## ❤️ Credits & Danksagung

### Core Technologies

| Technologie | URL | Beschreibung |
|------------|-----|-------------|
| **llama.cpp** | [github.com/ggerganov/llama.cpp](https://github.com/ggerganov/llama.cpp) | LLM Inference Engine mit GPU-Support |
| **ChromaDB** | [github.com/chroma-core/chroma](https://github.com/chroma-core/chroma) | Vektordatenbank für Memory & RAG |
| **FastAPI** | [fastapi.tiangolo.com](https://fastapi.tiangolo.com) | Web Framework |
| **faster-whisper** (SYSTRAN) | [github.com/SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) | Spracheingabe, MIT |
| **CTranslate2** (OpenNMT) | [github.com/OpenNMT/CTranslate2](https://github.com/OpenNMT/CTranslate2) | Rechenkern für faster-whisper, MIT |
| **Whisper** (OpenAI) | [github.com/openai/whisper](https://github.com/openai/whisper) | Spracherkennungs-Modell, MIT |
| **Tailwind CSS** | [tailwindcss.com](https://tailwindcss.com) | UI Styling |

### Externe Services & Libraries

| Service | URL | Zweck |
|---------|-----|-------|
| **Tavily AI** | [tavily.com](https://tavily.com) | AI-gestützte Websuche & News |
| **DuckDuckGo** | [duckduckgo.com](https://duckduckgo.com) | Klassische Websuche |
| **crawl4ai** | [github.com/crawl4ai/crawl4ai](https://github.com/crawl4ai/crawl4ai) | Web Scraping |
| **Playwright** | [playwright.dev](https://playwright.dev) | Browser Automatisierung |
| **KaTeX** | [katex.org](https://katex.org) | Mathe-Formeln im Chat |
| **Mermaid** | [mermaid.js.org](https://mermaid.js.org) | Diagramme as Code |

### Lizenzen & Drittsoftware

Jarvis selbst steht unter der [MIT-Lizenz](LICENSE). Die folgenden Programme und Modelle sind **nicht** Teil dieses Repos, werden separat installiert und haben jeweils eigene Lizenzen:

- **llama.cpp (`llama-server`)**, **Ollama**, **Kokoro**, **Playwright**, **ChromaDB**, **FastAPI** und die übrigen Python-Pakete aus `requirements.txt` – die Lizenz steht im jeweiligen Projekt.
- **Whisper-Modelle der Spracheingabe** (beim Download nach `whisper_models/`): die Umwandlungen [Systran/faster-whisper-small](https://huggingface.co/Systran/faster-whisper-small) und [mobiuslabsgmbh/faster-whisper-large-v3-turbo](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo) der OpenAI-Modelle, laut Modellseite jeweils MIT.
- **Sprachmodelle (GGUF)** wie Qwen oder Gemma: Lizenz und Nutzungsbedingungen liegen beim jeweiligen Modell-Anbieter (z. B. auf der Modellseite bei Hugging Face). Bitte vor einer Weitergabe oder gewerblichen Nutzung prüfen.
- **Externe Dienste** (Tavily, DuckDuckGo) unterliegen deren Nutzungsbedingungen. Für Tavily brauchst du einen eigenen API-Key in `config.json`.

> **Hinweis:** Getestet ist Jarvis nur unter **Linux** (Ubuntu, NVIDIA-GPU). Windows und macOS sind ungetestet.

---

Viel Spaß beim Experimentieren mit deiner eigenen lokalen KI-Assistant!
