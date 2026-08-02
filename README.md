# Jarvis Edition – Lokale KI-Assistant mit RAG, ChromaDB & Tool-Use – AMD Vulkan Edition

## 🆕 Neu in Version 2.6.0 (Juni 2026)

### ⚡ Direkter Tool-Router (Chat-Befehle)
- **Sofortige Tool-Ausführung**: Kurze Kommandos wie `list memory`, `zeige erinnerungen`, `merke: <Fakt>`, `search memory: <query>` oder `lösche erinnerung: <id>` werden **direkt ausgeführt** – ohne den Umweg über das Modell.
- **Status-Befehle**: `status`, `skills`, `documents`, `rag stats` und `memory stats` liefern sofort den Zustand von Jarvis.
- **Konservative Erkennung**: Nur kurze, kommandoartige Nachrichten (max. 80 Zeichen) werden als Direktkommando interpretiert – normale Sätze laufen weiter über das Modell.
- **Fallback**: Die gleichen Tools sind weiterhin als normale Tool-Calls (und via `<<TOOL>>`-Marker) verfügbar.

### ⚙️ Batch & Ubatch-Steuerung (MTP)
- **Neue Felder im Setup-Tab (MTP-Card)**: `batch_size` und `ubatch_size` sind direkt in der UI einstellbar.
- **Persistenz**: Die Werte werden in `config.json` gespeichert und beim Server-Start automatisch übergeben (`-b` / `-ub`).
- **Start.sh**: `start.sh` liest `BATCH_SIZE` / `UBATCH_SIZE` aus der Config und startet den llama-server damit (Defaults: `512` / `64`).
- **Status-Anzeige**: `/api/server-status` liefert die aktuell laufenden Werte zurück.

## 🆕 Neu in Version 2.5.0 (Mai 2026)

### 📊 Setup Dashboard 2.0 & Live-Logs
- **Modularer Aufbau**: Das Setup-Tab wurde komplett in ein übersichtliches Card-System umgestellt. Parameter sind nun nach Funktion gruppiert (Basis, Speicher, Beschleunigung).
- **Live Server-Log**: Ein integriertes Terminal-Fenster im UI zeigt die echten Ausgaben des `llama-server` in Echtzeit. Ideal für die Überwachung von Speicherbedarf und Ladezeiten.
- **MCP SSE Sync Fix**: Ein kritischer Fehler bei der Tool-Nutzung (Invalid HTTP request) wurde behoben. Die Kommunikation zwischen `llama-server` und dem Jarvis MCP-Server wurde über den `/mcp/sse` Pfad synchronisiert.
- **VRAM Optimierung**: Standardmäßige Deaktivierung des Prompt-Caches (`--cache-ram 0`), um OOM-Abstürze auf 8GB Karten bei der neuen `llama.cpp` Version zu verhindern.
- **Compression Fix**: Die automatische Historie-Zusammenfassung funktioniert nun zuverlässig bei allen Kontext-Größen (Hardlimit entfernt).

### ⚙️ Gemma 4 Reasoning-Toggle
- **Neuer UI-Schalter** im Setup-Tab: Reasoning-Trace bei Gemma 4 deaktivierbar
- `--chat-template-kwargs '{"enable_thinking":false}'` wird dynamisch an llama-server übergeben
- **Bis zu 3x schneller** bei Gemma 4 26B-A4B (128 statt 41 tok/s auf RTX 3090 lt. Bench)
- Automatische Erkennung: Toggle wird deaktiviert wenn kein Gemma geladen ist

### 🛡️ Google Trends 429-Rate-Limit-Fix
- **Browser User-Agent** gesetzt → Google erkennt pytrends nicht mehr als Bot
- **3s Delay** vor jedem Request, **3x Retry** mit Backoff (5s/10s/15s)
- **Fallback-Hinweis** auf `news_headlines` / `tavily_news` wenn Google trotzdem blockt
- Gefixt in: `backend.py` (`_get_google_trends`) + `mcp_server.py` (`google_trends`)

### 📂 Modell-Ordner nicht mehr hartcodiert
- `folder`-Parameter im `/api/launch-server`-Endpoint
- UI liest `model-folder`-Feld aus und sendet es mit → Modelle aus beliebigen Verzeichnissen ladbar

## 🆕 Neu in Version 2.4.2 (Mai 2026)

### 🚀 Stabilität & Workspace-Fokus
- **Persistent Workspace**: Der Basis-Ordner wird jetzt in `config.json` gespeichert. Sowohl das UI-Backend als auch der MCP-Server teilen sich diesen "Root Folder". Relative Pfade (wie `index.html`) werden automatisch korrekt aufgelöst.
- **Connection Stability Fix**: Umstellung von `localhost` auf `127.0.0.1` im gesamten Projekt. Verhindert die "Errno 111 Connection refused" Fehler, die durch IPv6-Auflösungsprobleme unter Linux auftraten.
- **Context Leak Protection**: `scan_folder` wurde gehärtet. Große Ordner wie `venv`, `node_modules` und `dist` werden nun ignoriert. Zudem gibt es ein Limit von 30 Dateien und 50 Zeilen pro Vorschau, um Token-Explosionen (exceed context size) zu verhindern.
- **MTP Turbo Mode**: Unterstützung für Multi-Token Prediction (MTP) in der UI. Aktivierbar für kompatible GGUF-Modelle (wie Qwen 3.5 MTP) zur massiven Beschleunigung der Generierung.
- **Patch-File Path Fix**: Ein kritischer Bug wurde behoben, bei dem das `patch_file` Tool den Arbeitsfokus nach einer Operation fälschlicherweise in den `downloads`-Ordner zurückgesetzt hat.

## 🆕 Neu in Version 2.3 (May 2026)

### 🔧 MCP-Tab repariert & dynamisches Tool-Listing
- **Tools werden wieder angezeigt** mit Font Awesome Icons (nicht nur Emojis)
- **Kategorien-Basierte Anzeige**: Datei-Operationen, Web & Browser, Gedächtnis, System & Skills, Suche & Trends, Infos, Utilities
- **Automatisches Laden** beim Wechsel zum MCP-Tab
- **Continue.dev Integration** fix: Korrekte YAML-Konfiguration mit `schema: v1` und `mcpServers` Block
- **MCP Server**: Zurück zu `streamable-http` Transport (stabiler für Web-Integration)
- **/api/tools dynamisch**: Holt Tool-Liste jetzt live aus `backend.get_tools()` statt hartkodiertem Array → immer aktuell

### 🎨 Frontend-Design Skill
- **Neuer Skill**: `frontend-design` für distinktive, nicht-generische Webdesigns
- **Jarvis Edition Design-Prinzipien**: Typography, Color & Theme, Motion, Backgrounds, Spatial Composition
- **Automatische Anwendung**: Bei Prompts wie "Baue eine Seite" werden Design-Prinzipien automatisch angewendet
- **Vermeidung von "KI-Slop"**: Keine generischen Gray-900 Designs mehr!

### 🛠️ Technische Verbesserungen
- **MCP Server**: `streamable-http` Transport auf `/mcp` (Port 8000)
- **Continue.dev Config**: `.continue/mcpServers/jarvis.yaml` mit korrektem Format
- **CORS-Handling**: DNS-Rebinding-Schutz deaktiviert für lokale Entwicklung
- **Tool-Display**: Font Awesome Icons statt Emojis für professionelleres Look
- **Pfad-Sicherheit**: `is_path_allowed()` in allen HyperFrames-Tools
- **Loop-Limit 4 → 25**: Mehr Iterationen für komplexe Video-Workflows
- **Default Mode → edit**: write_file/Datei-Änderungen ohne Tab-Klick

### 🎬 Hyperframes-Integration (Video Rendering)
- **Neue Tools**: `hyperframes_init`, `hyperframes_render`, `hyperframes_preview`, `run_command`
- **Terminal-Zugriff**: Whitelist-basiert für `npx hyperframes`, `ffmpeg`, `node`, `ls`, `cat`, `mkdir`, `rm`
- **ChromaDB Skills**: `hyperframes`, `hyperframes-cli`, `hyperframes-media`, `gsap` in beide DBs (11 Skills total)
- **Browser-Studio**: Preview-Server mit Timeline-Editor für visuelle Bearbeitung
- **50+ Catalog-Blöcke**: Shader-Transitions, Social-Overlays, Data-Charts via `npx hyperframes add`
- **9 Init-Templates**: product-promo, warm-grain, kinetic-type, swiss-grid uvm.
- **TTS & Transcribe**: Kokoro TTS + Whisper Transcribe für Voiceovers
- **npx-Timeouts gefixt**: `npm_config_yes=true` in allen subprocess-Aufrufen – kein "Proceed?"-Prompt-Hang mehr

### 🧹 Aufgeräumt & Stabilisiert
- **Auto-Pattern deaktiviert**: Produziert nur Müll-Skills ("3x hackernews_trending") und desynct DBs
- **ChromaDBs resynct**: Beide Instanzen (`.chroma/` + `chroma_db/`) haben identische 11 Skills
- **Tool-Duplikate entfernt**: fetch_url, browser_type, browser_screenshot, browser_navigate waren 2-3x definiert – jetzt sauber
- **Gradio entfernt**: Aus requirements.txt (wird nicht mehr aktiv genutzt)
- **About-Tab**: Version 2.3, HyperFrames in Features + Tools/APIs, Version aktualisiert
- **Tool-Icons ergänzt**: Alle 52 Tools haben Font Awesome Icons in getToolIcon()

---

## Überblick

Jarvis Edition ist eine Desktop-Anwendung die ein mächtiges, vollständig lokales KI-System bereitstellt:

* **Modernes Custom UI** – Tailwind CSS basiertes UI mit Streaming-Chat, Tool-Use Modal und Fortschrittsanzeige
* **Intelligentes Kontext-Management** – Historie-Komprimierung bei 85% Token-Limit, Multi-Step Auto-Continue, Chat-Historie RAG
* **Intelligente Projekt-Analyse** – Automatische Framework-Erkennung (Python, JS/TS, HTML), Import-Parsing und semantisches RAG-Chunking
* **RAG (Retrieval‑Augmented Generation)** – Dokumente (PDF, TXT, DOCX) oder Web‑URLs werden in ChromaDB eingespeist
* **Tool Use / Function Calling** – Das Modell kann Werkzeuge aufrufen, um Dateien zu lesen, zu schreiben oder Web‑Inhalte zu holen
* **Multi-Step Auto-Continue** – Modell macht automatisch weiter nach dem Lesen von Dateien
* **Thinking & Progress Indikatoren** – Visuelle Rückmeldung während der Generierung (🤔 Denke nach..., Fortschrittsbalken, Tool-Status)
* **Tool Use Modal** – Zeigt Tool-Ausführungen mit Echtzeit-Feedback (keine Mindestzeit mehr)
* **Tool-Results als einklappbare Blöcke** – Vollständige Ergebnisse, klickbar zum Öffnen/Spannen
* **DuckDuckGo Websuche** – Checkbox für automatische Websuche bei Fragen
* **Sticky Tabs** – Tab-Leiste und Stats-Leiste bleiben beim Scrollen oben
* **Chat-Bereich scrollt** – Lange Konversationen bleiben scrollbar
* **Gruppierter Chat-Verlauf** – Chat-Historie nach Datum organisiert (Heute, Gestern, Diese Woche, etc.)
* **Persistente Einstellungen** – `tool_mode`, `allowed_base`, `default_model` und `auto_detect_llama` in `config.json`
* **Auto-Detection** – Erkennt automatisch laufende llama-server Instanzen
* **Modell-Wechsel** – Einfaches Wechseln zwischen GGUF-Modellen über die UI
* **Langzeit‑Gedächtnis** – Manuelles Speichern wichtiger Fakten in ChromaDB (Vektorsuche)
* **Sprachmodell** – Beliebige GGUF‑Modelle (z. B. Qwen3, Gemma4) werden über `llama-server` (HTTP) geladen
* **GPU‑Support** – Vollständige GPU‑Nutzung über Vulkan auf AMD‑GPUs
* **Ollama für Embeddings** – Lokales Embedding-Modell für RAG-Funktionalität
* **KV-Cache Komprimierung** – q4_0/q4_0 Kompression für ~73% VRAM-Ersparnis
* **Top-K Parameter** – Kontrolle über die Token-Vielfalt bei der Generierung
* **Prompt-Injection Schutz** – Command-Blacklist und Path-Safety für mehr Sicherheit
* **Gemma 4 Support** – Mit neuem llama.cpp (Version 8779+) für Multimodal-Modelle
* **MCP-Server Support** – Jarvis Tools für andere AI-Apps via Model Context Protocol verfügbar machen
* **Tavily AI Suche** – 3 Tools: tavily_search, tavily_news, tavily_deep_search (API Key in config.json)
* **Neue Tools** – append_to_file (anhängen), grep (Regex-Suche)
* **crawl4ai Web-Scrape** – web_scrape (1 Seite) + deep_scrape (mehrere Seiten, max 50/5)
* **Browser-Steuerung** – Playwright-basierte Browser-Kontrolle mit structured_snapshot + auto_click (Self-Healing)
* **Mermaid-Diagramme** – Flowcharts, Architektur, Sequenzdiagramme direkt im Chat (create_diagram Tool)<br>⚠️ *Hinweis: Mermaid-Diagramme werden nur in der Jarvis Web-UI (Port 7860) korrekt dargestellt. Die llama.cpp Server-UI (Port 8080) kann Mermaid-Code nicht rendern.*
* **Self-Learning (manuell)** – Skills via `learn_skill` / `use_skill` (Auto-Pattern deaktiviert – erzeugt nur Müll)
* **Tab Management** – 6 neue Browser-Tools: browser_new_tab, browser_switch_tab, browser_close_tab, browser_list_tabs
* **Browser Wait Functions** – browser_wait_for (CSS-Selector) + browser_wait_for_load (Page-Load)
* **Erweiterte Mermaid-Diagramme** – Pie, Gantt, State, Journey, Git-Diagramme jetzt unterstützt
* **Self-Learning Fixes** – Pattern-Erkennung für Tool-Ketten + Einzel-Tool-Wiederholungen funktioniert jetzt
* **Alle 52 MCP-Tools** – Vollständige Integration mit _record_tool_call() für Self-Learning

### Selbstgelernte Skills (ChromaDB – manuell)

Skills werden nicht mehr automatisch erstellt (Auto-Pattern deaktiviert – produziert nur Müll). 
Stattdessen: `learn_skill` für gezieltes Training, `use_skill` zum Ausführen.
* **Mobile-Optimierung** – Responsive UI für iOS und Tablets
* **LAN-Zugriff** – Von anderen Geräten im Netzwerk erreichbar
* **Vulkan + HTTPS** – llama-server-mcp mit GPU-Beschleunigung und HTTPS/MCP-Proxy

## Schnellstart

### Custom UI starten

```bash
cd "/home/bauedev/Dokumente/Jarvis Edition"
source venv/bin/activate
python3 server.py
```

Öffne: http://localhost:7860

### Gradio UI (Klassisch)

```bash
cd "/home/bauedev/Dokumente/Jarvis Edition"
source venv/bin/activate
python3 app10.py
```

Öffne: http://localhost:7860

## UI-Übersicht

### Tab-Struktur

| Tab | Beschreibung |
|-----|--------------|
| **Chat** | Haupt-Chat mit Streaming, Thinking-Indikator, Progress-Bar und Tool-Status |
| **Setup** | Server-Verbindung, Modell-Auswahl und Server-Start/Stop |
| **RAG** | Dokumente hochladen (PDF, TXT, DOCX) oder Web-URLs laden |
| **Tools** | Tool-Modus (Read Only/Edit), Base-Folder, DuckDuckGo-Checkbox und Projekt-Analyse |
| **Memory** | Langzeit-Gedächtnis: Fakten speichern und durchsuchen |
| **Verlauf** | Chat-Historie mit Suche, Vorschau, Export (MD) und Löschen |
| **Settings** | System-Prompt Vorlagen und Parameter (Temperature, Max Tokens, etc.) |
| **MCP** | MCP-Server Status, Start/Stop für Model Context Protocol |

### Visuelle Status-Anzeigen

Während einer Konversation siehst du:

1. **Thinking-Indikator** – "🤔 Denke nach..." (pulsierend) wenn das Modell beginnt zu antworten
2. **Progress-Bar** – Fortschrittsbalken mit Token-Count und Speed (t/s)
3. **Tool-Status** – Gelbe Anzeige "🔧 Lese Datei: ..." wenn Tools ausgeführt werden
4. **Tool-Use Modal** – Popup-Fenster mit Tool-Details (Echtzeit-Feedback, klickbar zum Schließen)
5. **Stats-Leiste** – In/Out Tokens, Speed und Zeit in der Header-Leiste

### Projekt-Analyse (Tools-Tab)

Im Tools-Tab kannst du Projekte analysieren und in RAG laden:

```
┌─────────────────────────────────────┐
│ 💻 Projekt-Analyse                   │
│ [___/Pfad/zum/Projekt___________] │
│                                       │
│ [🔍 Analysieren]                    │
│ [🧠 In RAG laden] (nach Analyse)    │
│ [🗑️ Projekt vergessen]              │
│                                       │
│ ✅ Projekt geladen | Chunks: 97     │
└─────────────────────────────────────┘
```

### DuckDuckGo Websuche

Im Tools-Tab findest du die DuckDuckGo-Checkbox:

| Checkbox | Nutzung |
|----------|---------|
| ☑️ AN | Allgemeine Fragen (Wetter, News, Trends, aktuelle Infos) |
| ☐ AUS | Projektbezogene Fragen (Codestruktur, Funktionen, Bugs) |

### Sticky Interface

- **Tab-Leiste** bleibt oben beim Scrollen
- **Stats-Leiste** im Chat-Tab bleibt beim Scrollen sichtbar
- **Input-Bereich** bleibt immer am unteren Rand

## Intelligentes Kontext-Management

Jarvis verfügt über ein intelligentes Kontext-Management-System, das automatisch die Konversation optimiert.

### Historie-Komprimierung

Wenn der Token-Verbrauch 85% des Limits überschreitet, wird die Historie automatisch komprimiert:

- **System-Prompt** bleibt erhalten
- **Wichtige Tool-Results** werden extrahiert (max 5)
- **Assistant-Zusammenfassungen** werden komprimiert (max 3)
- **Aktuelle Frage** bleibt vollständig erhalten

### Multi-Step Auto-Continue

Jarvis erkennt automatisch, wenn eine Aufgabe nach einer Tool-Ausführung noch nicht abgeschlossen ist:

```
Beispiel:
User: "Erstelle stable1.html aus webui_vulkan.py"

Jarvis:
1. Liest die webui_vulkan.py Datei ✓
2. Erkennt: "Datei wurde gelesen, aber noch nicht erstellt!"
3. Erstellt stable1.html automatisch ✓
```

### Chat-Historie RAG

Für jedes Projekt wird eine separate Chat-Historie in ChromaDB gespeichert:

- **Projekt-basiert:** Separate Collection pro Projekt (z.B. `chat_history_Stable`)
- **Semantische Suche:** Finde alte Gespräche über bestimmte Themen
- **Unbegrenzte Historie:** Keine Token-Limitierung für alte Gespräche

## Voraussetzungen

* **Ollama** läuft lokal und stellt das Modell `nomic-embed-text` bereit  
  ```bash
  ollama pull nomic-embed-text
  ```
* **llama‑server** aus dem llama.cpp Projekt  
  ```bash
  /home/bauedev/Downloads/llama.cpp/build/bin/llama-server
  ```
* **Python 3.10+** mit virtuellem Environment
* **GGUF‑Modell** im Ordner `/media/bauedev/Datengrab/Modelle`

## Projektstruktur

```
JarvisEdition/
├── server.py                 # FastAPI Backend (Custom UI)
├── static/
│   └── index.html           # Tailwind CSS Frontend (Custom UI)
├── app10.py                 # Gradio‑UI (Klassisch)
├── backend.py               # Kernlogik (~4200 Zeilen: LLM, RAG, Tool Use, Memory, Projekt-Analyse, Kontext-Management, Security)
├── mcp_server.py             # MCP-Server mit 63 Tools (File, Web, Trends, Info, Hyperframes)
├── add_hyperframes_skills.py # Hyperframes Skills in ChromaDB importieren
├── mcp.json                  # MCP-Konfiguration für llama.cpp
├── config.json               # (automatisch) Persistente Einstellungen
├── requirements.txt         # Python‑Abhängigkeiten
├── security.log             # Sicherheitslog (Prompt-Injection Events)
├── saved_chats/             # Chat‑Verläufe (JSON)
│   └── downloads/           # Tool‑generierte Dateien
├── uploads/                 # Hochgeladene Dateien
├── downloads/               # Download-Verzeichnis
├── chroma_db/               # ChromaDB‑Datenbank (Vektorspeicher für RAG + Projekt-RAG + Chat-Historie)
├── llama.cpp_new/           # Neues llama.cpp (Version 8779+, Gemma 4 Support)
│   └── build/bin/
│       └── llama-server     # Kompilierter Server
├── llamaCppMCP/             # llama.cpp mit HTTPS/OpenSSL Support (MCP over HTTPS)
│   └── build/bin/
│       └── llama-server     # Kompilierter Server mit SSL
├── llama-server-mcp         # Kopie von llamaCppMCP/llama-server (Standard-Binary)
├── venv/                    # Virtuelles Python‑Environment
└── .backups/                # (automatisch) Sicherungskopien
```

## Konfiguration (config.json)

Die Datei `config.json` speichert persistente Einstellungen:

```json
{
  "tool_mode": "edit",
  "allowed_base": "/home/bauedev/Dokumente",
  "default_model": "Qwen_Qwen3.5-9B-Q5_K_M.gguf",
  "auto_detect_llama": false,
  "batch_size": 512,
  "ubatch_size": 64,
  "total_session_time": 0.0,
  "tavily_api_key": "tvly-..."
}
```

| Option | Beschreibung | Standard |
|--------|-------------|----------|
| `tool_mode` | `read` (nur Lesen) oder `edit` (Lesen + Schreiben) | `edit` |
| `allowed_base` | Erlaubter Basisordner für Datei-Operationen | `/home/bauedev/Dokumente` |
| `default_model` | Bevorzugtes Modell (z.B. `Qwen_Qwen3.5-9B-Q5_K_M.gguf`) | - |
| `auto_detect_llama` | Auto-Detection des llama-servers aktivieren | `true` |
| `batch_size` | Batch-Größe für das Modell (`-b`, wird an llama-server übergeben) | `512` |
| `ubatch_size` | Micro-Batch-Größe (`-ub`, wird an llama-server übergeben) | `64` |
| `tavily_api_key` | API Key für Tavily AI Websuche | - |

## API Endpoints (Custom UI)

### Server & Model

| Endpoint | Methode | Beschreibung |
|----------|---------|--------------|
| `/api/server-status` | GET | llama-server und Ollama Status |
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
| `/api/rag/documents` | GET | Geladene Dokumente |
| `/api/rag/stats` | GET | RAG-Statistiken |
| `/api/rag/clear` | POST | Alle Dokumente löschen |

### Memory

| Endpoint | Methode | Beschreibung |
|----------|---------|--------------|
| `/api/memory/save` | POST | Fakt speichern |
| `/api/memory/search` | POST | Erinnerungen durchsuchen |
| `/api/memory/list` | POST | Alle Erinnerungen mit IDs auflisten |
| `/api/memory/delete` | POST | Erinnerung löschen |
| `/api/memory/warmup` | POST | RAM Warmup für schnellere Suche |

### Chat

| Endpoint | Methode | Beschreibung |
|----------|---------|--------------|
| `/ws/chat` | WebSocket | Streaming Chat (token, tool, done, error events) |
| `/api/chats` | GET | Chat-Liste |
| `/api/chats/search` | POST | Chat-Verlauf durchsuchen |
| `/api/chat/{name}` | GET/DELETE/POST | Chat laden/speichern/löschen |
| `/api/chat/preview/{name}` | GET | Chat-Vorschau |
| `/api/chat/export/{name}` | GET | Chat als Markdown exportieren |
| `/api/reset` | POST | Kontext zurücksetzen |

### Settings

| Endpoint | Methode | Beschreibung |
|----------|---------|--------------|
| `/api/presets` | GET | Preset-Liste |
| `/api/preset/{name}` | GET | Preset abrufen |
| `/api/config` | GET | Aktuelle Konfiguration |
| `/api/set-mode` | POST | Tool-Modus setzen |
| `/api/set-base` | POST | Base-Folder setzen |

### MCP

| Endpoint | Methode | Beschreibung |
|----------|---------|-------------|
| `/api/mcp/status` | GET | MCP-Server Status (running/stopped) |
| `/api/mcp/start` | POST | MCP-Server starten (Port 8000) |
| `/api/mcp/stop` | POST | MCP-Server stoppen |

### Tools

| Endpoint | Methode | Beschreibung |
|----------|---------|--------------|
| `/api/scan-folder` | POST | Ordner scannen |
| `/api/tools` | GET | Verfügbare Tools (72 Stück, dynamisch) |

## Projekt-Analyse & Intelligenter RAG-Kontext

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
   - Keywords: "Code", "Funktion", "API", "patch_file", etc.
   - Dateinamen im Text erkannt → automatisch Kontext

### Unterstützte Projekt-Typen

| Sprache | Frameworks | Chunking |
|---------|-----------|----------|
| Python | FastAPI, Flask, Django, Gradio, Streamlit | Nach def/class |
| JavaScript/TypeScript | React, Vue, Angular, Next.js, Express | Nach function/const/class |
| HTML | - | Nach Tags |
| CSS | - | - |

## Tool Use

Das Modell kann Dateien lesen, schreiben, ändern und löschen — sowie Webseiten abrufen.

**Verbessertes Tool-Use (2026):**
- **Loop-Limit erhöht** auf 25 (von 2) für komplexere multi-step Tasks
- **Vollständige Tool-Results** ohne Kürzung (vorher max. 500 Zeichen)
- **Einklappbare Ergebnis-Blöcke** im Chat (klickbar zum Öffnen)
- **Echtzeit-Feedback** ohne Mindest-Wartezeit (Modal schließt sofort nach Abschluss)
- **Spinner-Animation** während Tool-Ausführung

### write_file Tool (NEUE DATEIEN)

Für das Erstellen neuer Dateien:
- **Voller Pfad**: `write_file(path='/home/bauedev/Dokumente/test.py', content='...')`
- Das Modell wird angewiesen, dieses Tool für neue Dateien zu verwenden
- Ergänzend: `append_to_file` zum Anhängen, `create_directory` für neue Ordner

### DuckDuckGo Websuche

Im Tools-Tab kannst du die DuckDuckGo-Checkbox aktivieren:
- Bei aktivierter Checkbox wird jede Frage zuerst bei DuckDuckGo gesucht
- Suchergebnisse werden dem Prompt vorangestellt
- Das Modell antwortet mit aktuellen Informationen

**Wichtig für Projekt-RAG:**
- Die Checkbox sollte **DEAKTIVIERT** sein, wenn du Fragen über dein geladenes Projekt stellst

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

### Unterstützte Tools (72 Stück)

Die komplette Tool-Liste wird dynamisch aus `backend.get_tools()` geladen (auch im Tools-Tab der UI und im MCP-Server).

#### Datei-Operationen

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

#### Web & Browser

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

#### Websuche

| Tool | Beschreibung | Modus |
|------|-------------|-------|
| `duckduckgo_search` | Websuche mit DuckDuckGo | read_only |
| `duckduckgo_images` | Bildsuche mit DuckDuckGo | read_only |
| `tavily_search` | Websuche mit Tavily AI (aktueller, besser) | read_only |
| `tavily_news` | Nachrichten mit Tavily AI | read_only |
| `tavily_deep_search` | Tiefe Websuche mit Tavily | read_only |
| `browser_search_products` | Produktsuche auf Amazon mit Preis | read_only, edit |

#### Trends

| Tool | Beschreibung | Modus |
|------|-------------|-------|
| `youtube_trending` | Trending YouTube Videos | read_only |
| `github_trending` | Trending GitHub Repos | read_only |
| `hackernews_trending` | Top Hacker News Posts | read_only |
| `google_trends` | Google Suchtrends | read_only |
| `reddit_trending` | Beliebte Reddit Posts | read_only |
| `crypto_trending` | Top Kryptowährungen | read_only |
| `news_headlines` | Aktuelle Nachrichten (Tagesschau, Spiegel, Heise) | read_only |

#### Memory

| Tool | Beschreibung | Modus |
|------|-------------|-------|
| `save_memory` | Fakt im Langzeit-Gedächtnis speichern | read_only, edit |
| `search_memory` | Erinnerungen durchsuchen | read_only, edit |
| `list_memory` | Alle Erinnerungen mit IDs auflisten | read_only, edit |
| `get_memory` | Einzelne Erinnerung per ID abrufen | read_only, edit |
| `delete_memory` | Bestimmte Erinnerung löschen | read_only, edit |

#### RAG & Projekte

| Tool | Beschreibung | Modus |
|------|-------------|-------|
| `list_documents` | Alle RAG-Dokumente mit Chunk-Zahlen auflisten | read_only |
| `inspect_document` | Alle Chunks eines Dokuments anzeigen | read_only |
| `query_rag_debug` | RAG-Debug: Top-N Chunks vor der Nutzung anzeigen | read_only |
| `rag_stats` | RAG-Statistiken (Dokumente, Chunks, Größe) | read_only |
| `analyze_project` | Projekt analysieren (Framework, Sprachen, Abhängigkeiten) | read_only |
| `add_project_to_rag` | Projekt in RAG für semantische Suche laden | read_only |
| `clear_project_rag` | Projekt-RAG löschen | read_only |

#### Self-Learning & Skills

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

#### Info

| Tool | Beschreibung | Modus |
|------|-------------|-------|
| `weather` | Wetter für Ort | read_only |
| `imdb_search` | Filme/Serien auf IMDB | read_only |
| `wikipedia_search` | Wikipedia Artikel suchen | read_only |

#### Utilities & System

| Tool | Beschreibung | Modus |
|------|-------------|-------|
| `run_python` | Python-Code ausführen (safety limited, max 8000 Zeichen) | read_only, edit |
| `create_diagram` | Mermaid-Diagramme generieren (Architecture, Flowchart, Mindmap, …) | read_only, edit |
| `create_table_file` | Formatierte HTML-Tabellen aus strukturierten Daten | edit |
| `hyperframes_init` | Neues HyperFrames-Videoprojekt erstellen (9 Templates) | read_only, edit |
| `hyperframes_render` | Video rendern (quality/fps/format/variables/gpu/docker) | read_only, edit |
| `hyperframes_preview` | Preview-Server mit Studio UI starten | read_only, edit |
| `run_command` | Erlaubte Kommandos ausführen (Whitelist: npx hyperframes/ffmpeg/node/ls/cat/mkdir/rm) | read_only, edit |
| `jarvis_status` | Status von Jarvis (Tools, Skills, Memory, Modell) | read_only |

## llama-server manuell starten

### Mit KV-Cache Komprimierung (empfohlen für VRAM-Ersparnis)

```bash
# Pfad zum neuen llama.cpp (mit Gemma 4 Support)
/home/bauedev/Dokumente/Jarvis\ Edition/llama.cpp_new/build/bin/llama-server \
  -m /media/bauedev/Datengrab/Modelle/Qwen_Qwen3.5-9B-Q5_K_M.gguf \
  -c 32768 \
  -ngl 99 \
  -t 4 \
  --host 127.0.0.1 \
  --port 8080 \
  --jinja \
  -ctk q4_0 \
  -ctv q4_0
```

### KV-Cache Komprimierung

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
/home/bauedev/Dokumente/Jarvis\ Edition/llama-server-mcp \
  -m /media/bauedev/Datengrab/Modelle/Qwen_Qwen3.5-9B-Q5_K_M.gguf \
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

**Hinweis:** `llama-server-mcp` ist das Binary aus `llamaCppMCP/` mit OpenSSL-Support. Es kann HTTPS MCP-Server verbinden (z.B. Context7).

### Flash Attention

**⚠️ Achtung:** Flash Attention funktioniert NICHT mit AMD Vulkan! 
Bei Timeout beim Modell-Laden: Flash Attention deaktivieren.

### Kommando-Optionen

| Flag | Beschreibung | Empfehlung |
|------|-------------|------------|
| `--jinja` | Jinja-Chattemplate für Tool Calls | ✅ Immer aktiv |
| `-c 32768` | Context-Größe | 32K Standard |
| `-ngl 99` | GPU Layers (Vulkan) | 99 = Alle |
| `-t 4` | CPU-Threads | 4-8 |
| `-ctk q4_0` | KV-Cache K-Typ | q4_0 empfohlen |
| `-ctv q4_0` | KV-Cache V-Typ | q4_0 empfohlen |

## Installation

```bash
# Virtuelles Environment anlegen und aktivieren
python3 -m venv venv
source venv/bin/activate

# Abhängigkeiten installieren
pip install --upgrade pip
pip install -r requirements.txt

# Ollama starten und Embedding-Modell laden
ollama serve &
ollama pull nomic-embed-text
```

## Prompt-Injection Schutz (Sicherheitsstufe 2)

Jarvis verfügt über einen integrierten Schutz gegen Prompt-Injection-Angriffe:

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

Alle blockierten Events werden in `security.log` protokolliert:

```
[SECURITY] 2026-04-14T... | BLOCKED_COMMAND | Pattern 'rm\s+-rf\s+[/]' in command: rm -rf /
[SECURITY] 2026-04-14T... | BLOCKED_PATH | Path traversal detected: ../../../etc/passwd
```

## Top-K Parameter

Im Settings-Tab kannst du den Top-K Parameter anpassen:

| Wert | Effekt |
|------|--------|
| 0 | Aus (alle Token möglich) |
| 1-20 | Fast deterministisch |
| 40 | Standard (empfohlen) |
| 60-100 | Mehr Varianz/Diversity |

**Empfehlung für Tool-Calling:** 40-64

## Tool-Fehler Behandlung

Bei Tool-Fehlern reagiert Jarvis intelligent:

1. **Stoppt** weitere Versuche des gleichen fehlgeschlagenen Tools
2. **Informiert** den Benutzer über das Problem
3. **Fragt** nach Alternativen: "Soll ich es anders versuchen?"
4. **Schlägt** mögliche Alternativen vor

### Verbesserte Fehlermeldungen

```
❌ Keine Zeile gefunden mit: '<div id="bookingStatus">'

Mögliche Alternativen:
1. Überprüfe die genaue Schreibweise (Groß-/Kleinschreibung)
2. Nutze einen Teilstring des gesuchten Textes
3. Lies die Datei mit read_file_full und prüfe den genauen Inhalt
4. Nutze 'new_content' mit 'start_line' und 'end_line'
```

## MCP-Server (Model Context Protocol)

Jarvis kann als MCP-Server fungieren und seine Tools für andere AI-Anwendungen bereitstellen, z.B. llama.cpp WebUI.

### Was ist MCP?

Das Model Context Protocol (MCP) ist ein offenes Protokoll von Anthropic, das KI-Anwendungen mit externen Tools und Datenquellen verbindet. Mit MCP können AI-Apps auf Tools eines anderen Systems zugreifen.

### Architektur

```
┌─────────────────┐      ┌─────────────────┐      ┌─────────────────┐
│   llama.cpp     │      │   Jarvis UI     │      │   MCP-Server    │
│   WebUI         │─────▶│   (Frontend)   │      │   (Port 8000)   │
│   + MCP Client  │      │                 │      │                 │
└─────────────────┘      └─────────────────┘      └─────────────────┘
                                │                         │
                                │                         │
                          ┌──────┴──────┐           ┌───────┴───────┐
                          │  server.py  │           │ 63 Tools      │
                          │  (FastAPI)  │           │ File/Web/Info │
                          └─────────────┘           └───────────────┘
```

### Nutzung mit llama.cpp WebUI

**Voraussetzung:** llama-server muss mit `--webui-mcp-proxy` Flag gestartet werden (ist in Jarvis automatisch aktiviert).

**Schritte:**

1. **MCP-Server starten**
   - Öffne den **MCP-Tab** in Jarvis
   - Klicke auf **▶ Server starten**
   - Status zeigt "🟢 Läuft auf Port 8000"

2. **MCP-Server in llama.cpp WebUI konfigurieren**
   - Öffne die llama.cpp WebUI
   - Gehe zu den MCP/Einstellungen
   - Füge einen neuen MCP-Server hinzu mit der URL: `http://localhost:8000/mcp`

3. **Tools verwenden**
   - Alle Jarvis-Tools sind jetzt in llama.cpp WebUI verfügbar
   - Das Modell kann Dateien lesen/schreiben, Web suchen, Tavily nutzen, Trends abrufen, etc.

### Externe MCP-Server

Jarvis kann auch **externe MCP-Server** verbinden:

| Server | URL | Beschreibung |
|--------|-----|--------------|
| **Context7** | `https://mcp.context7.com/mcp` | Code-Dokumentation (React, Node, Python, etc.) |
| **Tavily** | `https://mcp.tavily.com/mcp?api_key=DEIN_KEY` | Websuche & News (benötigt API Key) |

**Hinweis:** Tavily MCP erwartet den API-Key als `Authorization: Bearer` Header. Für Tavily werden die integrierten Tools empfohlen (`tavily_search`, etc.).

### Verfügbare MCP-Tools (63 Tools)

Der MCP-Server stellt dieselben 63 Tools bereit wie der Chat (dynamisch aus `backend.get_tools()`), inklusive:
- **Datei-Operationen (11):** `read_file`, `write_file`, `append_to_file`, `patch_file`, `list_directory`, `create_directory`, `search_files`, `grep`, `get_file_info`, `delete_file`, `scan_folder`
- **Browser-Automation (14):** `browser_open`, `browser_navigate`, `browser_click`, `browser_type`, `browser_screenshot`, `structured_snapshot`, `auto_click`, `browser_new_tab`, `browser_switch_tab`, `browser_close_tab`, `browser_list_tabs`, `browser_wait_for`, `browser_wait_for_load`, `browser_search_products`
- **Web & Suche (7):** `web_scrape`, `deep_scrape`, `duckduckgo_search`, `duckduckgo_images`, `tavily_search`, `tavily_news`, `tavily_deep_search`
- **Trends (7):** `youtube_trending`, `github_trending`, `hackernews_trending`, `google_trends`, `reddit_trending`, `news_headlines`, `imdb_search`
- **Info & Utilities (5):** `weather`, `jarvis_status`, `create_diagram`, `run_python`, `run_command`
- **Self-Learning & Skills (8):** `learn_skill`, `use_skill`, `list_skills`, `show_tool_usage`, `review_learned_patterns`, `approve_skill`, `reject_skill`, `delete_skill`
- **Gedächtnis (5):** `save_memory`, `search_memory`, `list_memory`, `get_memory`, `delete_memory`
- **Projekt & RAG (3):** `analyze_project`, `add_project_to_rag`, `clear_project_rag`
- **HyperFrames (3):** `hyperframes_init`, `hyperframes_render`, `hyperframes_preview`

Die vollständige, aktuell laufende Liste liefert jederzeit `/api/tools`.

### mcp.json Konfiguration

Die `mcp.json` Datei enthält die Server-Konfiguration für llama.cpp:

```json
{
  "mcpServers": {
    "Jarvis": {
      "transport": "streamable-http",
      "url": "http://localhost:8000/mcp"
    }
  }
}
```

### Sicherheit

Der MCP-Server:
- Läuft nur lokal auf Port 8000
- Hat denselben Prompt-Injection Schutz wie Jarvis
- Blockiert gefährliche Befehle (rm -rf, dd, etc.)
- Nur erlaubte Dateipfade sind zugänglich

## Hyperframes-Integration (Video-Rendering)

HyperFrames ist ein Open-Source Video-Rendering-Framework von HeyGen: **HTML + CSS + GSAP → MP4**. Jarvis stellt HyperFrames als voll integrierte Tool-Suite bereit.

### Voraussetzungen

```bash
node --version   # >= 22
ffmpeg -version # muss installiert sein
```

### Nutzung via Chat

```
User: "Mach ein 10s Produkt-Video über Jarvis"

→ Jarvis ruft hyperframes_init("jarvis-intro", template="product-promo")
→ Schreibt composition.html mit GSAP-Animationen
→ run_command("npx hyperframes lint")      # Syntax-Prüfung
→ run_command("npx hyperframes inspect")    # Visuelle Inspektion
→ hyperframes_render(quality="high")        # → jarvis-intro/renders/*.mp4
```

### Nutzung via Chat (mit Studio-Editor)

```
User: "Erstell ein Video und lass mich im Editor bearbeiten"

→ hyperframes_init("mein-video")
→ hyperframes_preview(port=3002)
→ Jarvis: "Studio UI: http://localhost:3002/#project/mein-video"
→ Du: Öffnest den Link, bearbeitest visuell
→ Du: "Render jetzt"
→ hyperframes_render(project_dir="mein-video")
```

### ChromaDB Skills

| Skill | Inhalt |
|-------|--------|
| `hyperframes` | HTML composition, captions, TTS, transitions, house-style, patterns |
| `hyperframes-cli` | CLI dev-loop: init, lint, inspect, preview, render, doctor |
| `hyperframes-media` | TTS (Kokoro), transcribe (Whisper), remove-background |
| `gsap` | GSAP timelines, easing, sequencing, performance |

Die Skills werden automatisch in der ChromaDB gefunden und vom Agenten bei passenden Prompts angewendet.

### CLI-Referenz (via `run_command`)

```bash
run_command("npx hyperframes lint")                    # Syntax-Prüfung
run_command("npx hyperframes inspect")                 # Visuelle Inspektion
run_command("npx hyperframes doctor")                  # Umgebungs-Check
run_command("npx hyperframes add flash-through-white") # Catalog-Block
run_command("npx hyperframes tts --text 'Hallo'")      # Text-to-Speech
run_command("npx hyperframes transcribe audio.wav")    # Transkription
```

### Workflow-Tipps

- **Immer zuerst linten** vor dem Rendern
- **`quality="draft"`** für schnelle Iterationen, **`"high"`** für finale Ausgabe
- **`format="webm"`** für transparentes Video
- **Variablen** via `variables='{"title":"Mein Video"}'` für parametrisierte Kompositionen
- **Studio UI** für visuelle Feinjustage: `hyperframes_preview(port=3002)`

## Netzwerk-Zugriff (LAN / iOS)

Jarvis kann im lokalen Netzwerk genutzt werden:

### Aktivierung

In `server.py` ist der Host auf `0.0.0.0` gesetzt:

```python
def start_server(host="0.0.0.0", port=7860):
```

### Zugriff von anderen Geräten

| Gerät | URL |
|-------|-----|
| **iPhone/iPad** | `http://192.168.1.x:7860` |
| **Android** | `http://192.168.1.x:7860` |
| **Anderer PC** | `http://192.168.1.x:7860` |

### Sicherheit

- ⚠️ Kein Passwort-Schutz im LAN
- llama-server bleibt lokal (127.0.0.1) - nur Jarvis UI ist von außen erreichbar
- MCP-Server bleibt lokal

## Mobile-Optimierung

Jarvis UI ist für mobile Geräte optimiert:

### Features

- **Responsive Tabs** - Scrollbare Tab-Leiste auf kleinen Screens
- **Adaptive Grids** - 1 Spalte (Mobile) → 2 Spalten (Tablet) → 3 Spalten (Desktop)
- **Touch-optimiert** - Größere Buttons und Input-Felder für Touch
- **Versteckte Scrollbars** - Sauberes Design

### Breakpoints

| Gerät | Grid-Spalten | Tabs |
|-------|--------------|------|
| Mobile (<768px) | 1 | Icons + Kurzname |
| Tablet (768-1024px) | 2 | Icons + Text |
| Desktop (>1024px) | 2-3 | Vollständig |

## Tipps & Best Practices

* **Modellwahl** – Für guten Balance zwischen Qualität und Geschwindigkeit empfehle ich Modelle im Q4_K_M oder Q5_K_M Quantisierungsbereich.
* **Context‑Länge** – 32768 ist ein guter Standardwert. Max Tokens: 16384 (Option bis 256K).
* **KV-Cache Komprimierung** – q4_0/q4_0 spart ~72% KV-Cache VRAM. Für Gemma 4 26B: Q4_0 oder niedriger.
* **Tool-Modus** – `edit` Modus erlaubt Schreiboperationen, `read_only` ist sicherer.
* **Modell-Wechsel** – Über Setup-Tab einfach anderes Modell auswählen und Server neu starten.
* **Auto-Detection** – Deaktiviere in config.json wenn du immer das gleiche Modell verwenden willst.
* **Tool-Use Modal** – Zeigt Tool-Ausführungen mit Echtzeit-Feedback (keine Mindestzeit).
* **Projekt-RAG** – Für besseres Code-Verständnis: Projekt erst analysieren, dann in RAG laden.
* **Websuche** – DuckDuckGo-Checkbox für aktuelle Informationen aktivieren.
* **Multi-Step** – Jarvis macht nach dem Lesen automatisch weiter. Wenn nicht: "Mache weiter!" sagen.
* **Historie-Komprimierung** – Automatisch bei 85% Token-Limit aktiv. Keine Aktion nötig.
* **Top-K Parameter** – Werte 0-100. 0=Alle Token, 40=Standard, 100=Mehr Vielfalt.
* **Gemma 4 Support** – Neues llama.cpp in `llama.cpp_new/` Ordner. Gemma 4 26B für MoE-Architektur.
* **Prompt-Injection Schutz** – Sicherheitslog in `security.log`. Command-Blacklist und Path-Safety aktiv.
* **Tool-Fehler** – Bei Fehlern fragt Jarvis nach Alternativen: "Soll ich es anders versuchen?"
* **Neue Tools** – Nutze append_to_file zum Erweitern, grep zum Durchsuchen
* **Tab Management** – Neue Browser-Tools: browser_new_tab, browser_switch_tab, browser_close_tab, browser_list_tabs
* **Mermaid-Diagramme** – Jetzt mit Pie, Gantt, State, Journey, Git-Diagrammen
* **Self-Learning** – Pattern-Erkennung repariert: Erstellt Skills nach 3+ gleichen Tool-Aufrufen
* **Self-Learning (manuell)** – `learn_skill` für gezieltes Training, `use_skill` zum Ausführen. Auto-Pattern deaktiviert.
* **LAN-Zugriff** – Jarvis von iPhone/Android via http://IP:7860 erreichbar
* **Mobile UI** – Responsive Design für Touch-Geräte optimiert

## Lizenz

Dieses Projekt ist für den privaten und edukativen Gebrauch gedacht. Beachte bitte die Lizenzbedingungen der verwendeten Modelle sowie von Ollama und den jeweiligen Bibliotheken.

---

## ❤ Credits & Danksagung

### Core Technologies

| Technologie | URL | Beschreibung |
|------------|-----|-------------|
| **llama.cpp** | [github.com/ggerganov/llama.cpp](https://github.com/ggerganov/llama.cpp) | LLM Inference Engine mit GPU-Support |
| **ChromaDB** | [github.com/chroma-core/chroma](https://github.com/chroma-core/chroma) | Vektordatenbank für Memory & RAG |
| **FastAPI** | [fastapi.tiangolo.com](https://fastapi.tiangolo.com) | Web Framework |
| **MCP SDK** | [github.com/modelcontextprotocol/sdk](https://github.com/modelcontextprotocol/sdk) | Model Context Protocol |
| **Tailwind CSS** | [tailwindcss.com](https://tailwindcss.com) | UI Styling |

### Externe Services & Libraries

| Service | URL | Zweck |
|---------|-----|-------|
| **Tavily AI** | [tavily.com](https://tavily.com) | AI-gestützte Websuche & News |
| **DuckDuckGo** | [duckduckgo.com](https://duckduckgo.com) | Klassische Websuche |
| **crawl4ai** | [github.com/crawl4ai/crawl4ai](https://github.com/crawl4ai/crawl4ai) | Web Scraping |
| **Playwright** | [playwright.dev](https://playwright.dev) | Browser Automatisierung |
| **Crawl4AI** | [github.com/unclecode/crawl4ai](https://github.com/unclecode/crawl4ai) | Web Scraping & Crawling |
| **Mermaid** | [mermaid.js.org](https://mermaid.js.org) | Diagramme as Code |
| **Context7** | [mcp.context7.com](https://mcp.context7.com) | Bibliotheksdokumentation für LLMs |

---

Viel Spaß beim Experimentieren mit deiner eigenen lokalen KI‑Assistant!
