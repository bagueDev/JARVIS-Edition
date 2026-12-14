# 🤖 Jarvis Edition – Benutzerhandbuch V3.5

## 📑 Inhaltsverzeichnis

1. [Überblick](#-1-überblick)
2. [Installation](#-2-installation)
3. [Erste Schritte](#-3-erste-schritte)
4. [Chat-Funktionen](#-4-chat-funktionen)
    * [4.1 Chatverläufe verwalten](#41-chatverläufe-verwalten)
    * [4.2 Bilder analysieren](#42-bilder-analysieren)
    * [4.3 Text vorlesen lassen](#43-text-vorlesen-lassen)
    * [4.4 Chat exportieren](#44-chat-exportieren)
    * [4.5 Direkter Tool-Router](#45-direkter-tool-router-chat-kommandos)
    * [4.6 Token-Monitoring](#46-token-monitoring-llamacpp)
    * [4.7 Thinking-Trennung](#47-thinking-trennung)
    * [4.8 Tool-Status](#48-tool-status)
    * [4.9 Spracheingabe](#49-spracheingabe-mikrofon)
    * [4.10 Vor Aktionen nachfragen](#410-vor-aktionen-nachfragen)
5. [Setup-Tab (Modell-Auswahl)](#-5-setup-dashboard-20)
6. [Parameter-Tab](#-6-parameter-tab)
7. [RAG-Tab (Dokumente)](#-7-rag-tab-dokumente)
8. [Tools-Tab](#-8-tools-tab)
    * [8.6 DuckDuckGo Websuche](#86-duckduckgo-websuche)
    * [8.8 Datei-Tools](#88-datei-tools)
    * [8.9 Projekt-Tools](#89-projekt-tools)
9. [Memory-Tab (Gedächtnis)](#-9-memory-tab-gedächtnis)
10. [Trend-Tools](#-10-trend-tools)
11. [Info-Tools](#-11-info-tools)
12. [Workflows (Anwendungsfälle)](#-12-workflows-anwendungsfälle)
13. [Glossar](#-13-glossar)
14. [FAQ (Häufige Fragen)](#-14-faq-häufige-fragen)
15. [Troubleshooting](#-15-troubleshooting)
16. [Intelligentes Kontext-Management](#-16-intelligentes-kontext-management)
17. [Neue Features (April 2026)](#-17-neue-features-april-2026)
18. [MCP: V.I.N.C.E.N.T.](#-18-mcp-vincent)

---

# 🤖 Jarvis Edition – Benutzerhandbuch V3.5

## 💡 1. Überblick

**Jarvis Edition** ist ein vollständig lokaler **KI-Assistent**, der auf deinem Computer läuft. Er kombiniert ein leistungsstarkes Sprachmodell mit Werkzeugen zur Dateiverarbeitung, Web-Recherche und Dokumentenanalyse.

### Hauptfunktionen
*   **LLM-Unterstützung:** **Qwen3**, **Gemma4** und weitere GGUF-Modelle.
*   **Tool Use:** Das Modell kann Dateien lesen, schreiben und bearbeiten.
*   **RAG:** Dokumente hochladen und Fragen dazu stellen.
*   **Projekt-Analyse:** Automatische Framework-Erkennung und semantisches RAG-Chunking (`search_files`).
*   **DuckDuckGo Websuche:** Aktuelle Informationen im Internet suchen.
*   **Intelligentes Kontext-Management:** Historie-Komprimierung (Auto-Compact), Context-Guard, Multi-Step Detection, Chat-Historie RAG.
*   **Trend-Tools:** YouTube, GitHub, Hacker News, Google Trends, Crypto.
*   **Info-Tools:** Wikipedia, Reddit, Wetter, IMDB, Nachrichten.
*   **Langzeit-Gedächtnis:** Persönliche Fakten merken.
*   **Spracheingabe:** Nachrichten per Mikrofon diktieren, lokal erkannt.

💡 **Gut zu wissen:** Alle Daten bleiben lokal auf deinem Rechner. Es werden **keine Daten an externe Server gesendet**. Du brauchst auch keine API-Keys für die Trend- und Info-Tools.

---

## 📦 2. Installation

### 2.1 Systemanforderungen
| Komponente | Empfehlung |
| :--- | :--- |
| **Betriebssystem** | Linux (NVIDIA GPU mit CUDA), macOS, Windows |
| **Python** | 3.10+ (getestet mit 3.10, siehe Hinweis in 2.2) |
| **RAM** | 16 GB+ (für größere Modelle) |
| **VRAM** | 8 GB+ (NVIDIA GeForce/RTX mit CUDA) |
| **GPU** | NVIDIA mit CUDA-Treiber (Linux/Windows) oder Metal (macOS); AMD alternativ mit Vulkan |
| **Sandbox** | Linux-Paket `bubblewrap` (`sudo apt install bubblewrap`); ohne es führt `run_python` keinen Code aus |

### 2.2 Abhängigkeiten installieren
⚠️ **Python-Version und Ubuntu 26.04:** Getestet ist Jarvis mit Python 3.10 unter Ubuntu 22.04. Mit Python 3.14 (Standard in Ubuntu 26.04) scheitert derzeit `pip install -r requirements.txt`. Ein möglicher, noch nicht getesteter Ausweg ist eine Umgebung mit Python 3.12, z. B. mit [uv](https://docs.astral.sh/uv/): `uv venv --seed --python 3.12 .venv` (ersetzt den ersten Befehl in Schritt 1). Unter Ubuntu 26.04 schlägt außerdem Schritt 3 fehl, weil Playwright den Browser dort erst ab Version 1.61 installiert; Video-Tool und Browser-Funktionen stehen dann nicht zur Verfügung.

```bash
# 1. Virtuelles Environment erstellen
python3 -m venv .venv
source .venv/bin/activate

# 2. Abhängigkeiten installieren
pip install --upgrade pip
pip install -r requirements.txt

# 3. Playwright-Browser für die Browser-Funktionen installieren
playwright install chromium

# 4. Konfiguration anlegen (Pfade zu Modellen/llama.cpp danach im Setup-Tab eintragen)
cp config.example.json config.json

# 5. Ollama für Embeddings (erforderlich für Gedächtnis und RAG)
ollama serve &
ollama pull nomic-embed-text
```

ℹ️ **Pfade:** Chats, Datenbank (`chroma_db/`), `temp/` und `uploads/` liegen immer im Projektordner, egal aus welchem Verzeichnis der Server gestartet wird. Nur Modell-Ordner, `llama-server` und `llama.cpp` stehen in `config.json`.

⚠️ **Ollama wird für Gedächtnis und RAG benötigt:** Die Embeddings (`nomic-embed-text`) kommen von Ollama auf Port 11434. `start.sh` startet Ollama automatisch mit, das Modell muss einmalig per `ollama pull nomic-embed-text` geladen werden. Ist Ollama nicht erreichbar, meldet Jarvis einen Fehler und speichert nichts.

### 2.3 llama-server herunterladen
Lade `llama.cpp` herunter und kompiliere es, oder lade das fertige Binary herunter. Wo es liegt, ist egal: Im **Setup-Tab** steht oben in der Karte „Modell-Auswahl“ das Feld **llama-server**. Über den Ordner-Knopf daneben öffnest du einen Dialog, der neben den Ordnern die `llama-server`-Dateien grün anzeigt; ein Klick darauf übernimmt und prüft sie. Du kannst den Pfad auch eintippen und mit ✓ speichern, oder nur den `llama.cpp`-Ordner angeben. Bleibt das Feld leer, sucht Jarvis selbst (Projektordner, `PATH`, `~/llama.cpp/build/bin` und ähnliche). Unter dem Feld steht, welcher `llama-server` benutzt wird.

💡 **Tipp:** Mit dem Skript `start.sh` kannst du den Server automatisch starten:
```bash
./start.sh Qwen3.5-9B
```

---

## 🚀 3. Erste Schritte

### 3.1 App starten
```bash
source .venv/bin/activate
python3 server.py
```
Die App öffnet sich im Browser unter `http://127.0.0.1:7860`.

**Als AppImage:** `./Jarvis-*-x86_64.AppImage` starten (oder doppelklicken). Jarvis öffnet sich in einem eigenen Fenster und ist nur auf diesem Rechner erreichbar (Port 7869). Einstellungen liegen in `~/.config/jarvis`, Chats und Datenbank in `~/.local/share/jarvis`, getrennt von einer Installation aus dem Quellcode. Zoom: `Strg` + `+`/`−`/`0` oder `Strg` + Mausrad. Für Browser-Tools und Videos einmalig `./Jarvis-*-x86_64.AppImage --install-chromium` ausführen. Bauen lässt sich das AppImage mit `packaging/build_appimage.sh` (Details in der README).

⚠️ **Netzwerk-Hinweis:** Die Jarvis-Oberfläche lauscht auf `0.0.0.0` und ist damit im lokalen Netzwerk erreichbar (z. B. vom Smartphone über `http://<IP-des-PCs>:7860`). Es gibt **keine Anmeldung**: Jeder im selben Netz hat vollen Zugriff auf Chat, Tools und Dateien im freigegebenen Ordner. Nutze Jarvis nur in vertrauenswürdigen Netzen (kein öffentliches WLAN). `llama-server` bleibt auf `127.0.0.1`. **Zugriffsschutz:** Jarvis lässt standardmäßig nur Localhost und dein Heimnetz zu (andere Adressen bekommen 403) und prüft bei Browser-Anfragen den `Origin`, damit fremde Webseiten nichts auslösen können. Details und Einstellungen (`allowed_ips`, `allowed_hosts`, `allowed_origins` in `config.json`) stehen in der README unter „Zugriffsschutz ohne Login".

### 3.2 Modell laden
Es gibt zwei Möglichkeiten:

**Option A: Mit `start.sh`**
```bash
./start.sh Qwen3.5-9B   # Qwen3.5 (Standard)
./start.sh Qwen3-8B      # Qwen3
./start.sh Llama-8B      # Llama 3.1
```

**Option B: Manuell in der App**
1.  Öffne den **Setup-Tab**. Beim ersten Mal den `llama-server` wählen (siehe 2.3).
2.  Trage den Modell-Ordner ein: `/media/Modelle`.
3.  Klicke auf 🔍 Scan.
4.  Wähle ein Modell aus dem Dropdown.
5.  Klicke auf 🚀 Server starten.

⏱️ **Geduld:** Das Laden des Modells kann 60-120 Sekunden dauern, abhängig von der Modellgröße und deiner GPU. Der Fortschritt wird in der Status-Box angezeigt.

### 3.3 Erste Konversation
Gib eine Frage in das Chat-Feld ein und drücke Enter:
*User:* Hallo, wer bist du?
*Jarvis:* Ich bin Jarvis, dein lokaler KI-Assistent...

---

## 💬 4. Chat-Funktionen

### 4.1 Chatverläufe verwalten
Gespeicherte Chats findest du im Tab **Verlauf**:
*   **Öffnen:** Ein Klick auf einen Chat lädt ihn und wechselt direkt zum Chat-Tab.
*   **Titel:** Jeder Chat bekommt automatisch einen lesbaren Titel (aus deiner ersten Nachricht). Über das ✏️-Symbol änderst du ihn.
*   **Gruppen:** Die Liste ist nach Heute, Gestern, Diese Woche und Monaten gruppiert. Pro Gruppe werden die ersten 15 Chats gezeigt, mit „Weitere N anzeigen" klappst du den Rest auf.
*   **Suche:** Das Suchfeld filtert schon beim Tippen und zeigt den passenden Textausschnitt.
*   **Mehrfachauswahl:** Der Button unter der Überschrift schaltet Kästchen ein, mit denen du mehrere Chats markierst und gemeinsam 🗑️ löschst.
*   Pro Chat gibt es außerdem 📦 Export und 🗑️ Löschen (beim Darüberfahren sichtbar).
*   **Ansichten:** Kanban mit einer Spalte je Monat (Jahr wählbar), nach Priorität (Chats per Drag & Drop verschieben) oder als Liste.
*   **Priorität:** Klick auf den farbigen Punkt einer Karte schaltet durch Ohne → High → Medium → Low.
*   **Tags, Anheften, Archiv:** Eigene Tags vergeben (auf Wunsch schlägt das Modell welche vor), wichtige Chats anheften, erledigte archivieren. Filter für Priorität, Tags und Archiv lassen sich kombinieren; `#tag` im Suchfeld sucht nur in Tags. In der Mehrfachauswahl gilt das alles für alle markierten Chats.
*   **Import aus der llama.cpp-Web-UI:** „Importieren" nimmt das Export-ZIP oder einzelne `.jsonl`-Dateien. Die Chats erscheinen mit Titel, Datum und dem Tag `#llama-ui` und lassen sich weiterführen. Ein erneuter Import legt keine Duplikate an. (Für die Suche per RAG statt im Verlauf: siehe 7.5.)

Dieselbe Liste steht auch unter **Settings → Chat-Verwaltung**. Den aktuellen Chat sicherst du mit „Chat speichern"; ein neuer Chat startet im Chat-Tab.

### 4.2 Bilder analysieren
Du kannst Bilder an deine Nachrichten anhängen. Unter dem Chat-Feld befindet sich ein Bild-Upload-Bereich. Unterstützte Formate: **JPEG, PNG, HEIC, AVIF, WEBP, TIFF**.

*User:* [Bild] Was ist auf diesem Bild zu sehen?
*Jarvis:* Auf dem Bild ist ein...

### 4.3 Text vorlesen lassen
Aktiviere die Checkbox 🔊 **Vorlesen** im Chat, dann wird jede Antwort nach dem Generieren automatisch vorgelesen. Der Button **TTS** stoppt die Ausgabe. Vorgelesen wird nur die Antwort selbst: Denkprozess und Tool-Ergebnisse bleiben stumm, Emojis und Smileys werden übersprungen, und statt eines Code-Blocks hörst du nur „Code im Chat“.

**Kokoro (empfohlen, lokal):** Jarvis nutzt standardmäßig [Kokoro](https://github.com/hexgrad/kokoro) – ein lokales, offenes Sprachmodell. Kokoro gehört **nicht** zu Jarvis und muss separat installiert und gestartet werden (z. B. `source .venv/bin/activate && python3 app.py` im Kokoro-Ordner). Jarvis erwartet eine Gradio-Oberfläche unter `http://127.0.0.1:7865` mit der Funktion `generate` (Eingaben: Text, Sprache, Stimme, Tempo, GPU, Format, Dateiname).

**Sprache und Stimme wählen:** Im Tab **Settings** gibt es die Karte **Sprachausgabe (Kokoro)**:

| Einstellung | Beschreibung |
| :--- | :--- |
| **Sprache** | Englisch (EN) oder Deutsch (DE) |
| **Stimme** | EN: 28 Stimmen (US/UK, weiblich/männlich); DE: Thorsten, Martin (männlich), Victoria (weiblich) |
| **Tempo** | 0,5x bis 2,0x |
| **GPU verwenden** | Kokoro auf der GPU berechnen; ohne GPU läuft es langsamer auf der CPU |

Mit **Speichern** werden die Werte in der `config.json` gespeichert (`kokoro_lang`, `kokoro_voice`, `kokoro_speed`, `kokoro_use_gpu`). **Testen** spricht einen Beispielsatz. Eine Statuszeile zeigt, ob Kokoro erreichbar ist.

💡 **Tipp:** Läuft das Sprachmodell (`llama-server`) auf der GPU und der VRAM ist knapp, weicht Kokoro automatisch auf die CPU aus. Dann dauert die Ausgabe länger – oder deaktiviere **GPU verwenden**.

**Fallback ohne Kokoro:** Ist Kokoro nicht erreichbar, nutzt Jarvis unter Linux `espeak` und unter macOS `say`. Diese Stimmen sind einfacher und die Sprach-/Stimmenauswahl hat dann keine Wirkung. Unter **Windows** gibt es ohne Kokoro keine Sprachausgabe. Die maximale Länge steuert `tts_max_chars` (Standard 3000 Zeichen).

### 4.4 Chat exportieren
Klicke auf 📦 **Export**, um den aktuellen Chat als JSON-Datei herunterzuladen.

### 4.5 Direkter Tool-Router (Chat-Kommandos)
Bestimmte Kurzbefehle werden im Chat ohne Modell direkt ausgeführt:

| Befehl | Ausgeführtes Tool |
| :--- | :--- |
| `list memory` / `merke: <fakt>` | `save_memory` |
| `search memory: <query>` | `search_memory` |
| `get memory: <id>` | `get_memory` |
| `delete memory: <id>` | `delete_memory` |
| `documents` | `list_documents` |
| `rag stats` | `rag_stats` |
| `status / jarvis status` | `jarvis_status` |
| `skills` | `list_skills` |

💡 **Gut zu wissen:** Die Erkennung ist bewusst konservativ: Nur kurze Kommandos (**max. 80 Zeichen**) werden direkt geroutet – normale Sätze laufen wie gewohnt über das Modell. Exakte Tool-Namen (z.B. `list_memory`) werden ebenfalls direkt erkannt.

### 4.6 Token-Monitoring (`llama.cpp`)
In der Header-Leiste stehen vier Werte. Die Token-Zahlen und die Geschwindigkeit kommen direkt von llama-server:

| Anzeige | Bedeutung |
| :--- | :--- |
| 📥 **In** | Prompt der letzten Anfrage (Frage, System-Prompt, Verlauf, Tool-Definitionen), also der belegte Context. `(neu 827)` ist der Teil, der neu verarbeitet wurde; der Rest kam aus dem Cache |
| 📤 **Out** | Erzeugte Tokens des ganzen Auftrags, über alle Tool-Runden (inklusive Denkprozess und Tool-Aufrufe) |
| 🚀 **Speed** | Schreibgeschwindigkeit in Tokens pro Sekunde, ohne Prompt-Verarbeitung und Tools |
| ⏱️ **Zeit** | Dauer der aktuellen Anfrage |

Während der Antwort ist Speed eine laufende Messung; am Ende steht der Wert des Servers. Schickt ein Server keine Zahlen, zeigt die Statuszeile `Tokens (geschätzt)`.
| 🕐 **Gesamt** | Kumulative Zeit aller Anfragen in dieser Session |
| ✏️ **Modus** | Aktueller Tool-Use-Modus: `edit` (schreiben erlaubt) oder `readonly` |

💡 **Tipp:** Die Gesamtzeit wird in `config.json` gespeichert und bleibt auch nach App-Neustart erhalten.

### 4.7 Thinking-Trennung
Modelle wie Qwen3.5 haben einen eingebauten Denkprozess. Dieser wird jetzt separat von der eigentlichen Antwort angezeigt:

> Antwort hier...
> `<details><summary>🧠 Denkprozess (klicken zum Öffnen)</summary>Der Denkprozess hier...</details>`

Der Denkprozess ist standardmäßig eingeklappt. Du siehst sofort die Antwort und kannst den Denkprozess bei Bedarf aufklappen.

### 4.8 Tool-Status
Wenn das Modell ein **Tool** ausführt, erscheint eine gelbe Box in der Sidebar: `🔧 write_file läuft...`. Die Box pulsiert, um anzuzeigen, dass gerade gearbeitet wird. Sobald das Tool fertig ist, verschwindet die Box.

💡 **Gut zu wissen:** Tool-Ausführungen können länger dauern (z.B. Dateien schreiben, Webseiten abrufen). Die **Tool-Status-Box** informiert dich darüber, dass das System nicht hängt, sondern arbeitet.

### 4.9 Spracheingabe (Mikrofon)
Du kannst deine Nachricht sprechen, statt sie zu tippen. Die Erkennung läuft mit [faster-whisper](https://github.com/SYSTRAN/faster-whisper) auf deinem Rechner (CPU), der VRAM bleibt für das Sprachmodell frei.

**Einmalig einrichten:** Im Tab **Settings** unter **Spracheingabe (Whisper)** ein Modell wählen und **Modell herunterladen** klicken (braucht Internet, danach nicht mehr).

**Diktieren:**
1.  Im Chat-Tab zweimal kurz `Strg` drücken (oder auf 🎤 klicken).
2.  Sprechen.
3.  Noch einmal zweimal `Strg`: Nach ein paar Sekunden steht der Text im Eingabefeld.
4.  Prüfen, bei Bedarf korrigieren und selbst auf **Senden** klicken.

`Esc` verwirft die Aufnahme, nach 120 Sekunden stoppt sie von selbst. Das Tastenkürzel wirkt nur, wenn Jarvis das aktive Fenster ist.

| Einstellung | Auswahl |
|-------------|---------|
| **Modell** | `large-v3-turbo` (genauer, 1,6 GB, Standard) oder `small` (schneller, 0,5 GB, mehr Fehler) |
| **Gesprochene Sprache** | Deutsch (Standard), Englisch oder automatisch erkennen |

**Wenn es nicht klappt:**
*   **„Das Mikrofon liefert keinen Ton“:** In den Ubuntu-Toneinstellungen Eingabegerät und Pegel prüfen.
*   **Von Handy oder anderem PC:** Über `http://192.168.…` erlaubt der Browser kein Mikrofon, nur über `http://localhost:7860` oder `https`.
*   **Bluetooth-Headset:** Während der Aufnahme wechselt es in den Freisprechmodus, die Tonqualität sinkt.

Aufnahmen werden nicht gespeichert.

### 4.10 Vor Aktionen nachfragen
Jarvis kann vor jeder Änderung anhalten und auf dein Ja warten. Praktisch beim Debuggen und Refactoring: Du siehst jede Änderung, bevor sie passiert.

**Einschalten:** Tab **Settings** → **Vor Aktionen nachfragen**. Der Schalter ist anfangs aus.

Unter dem Chat erscheint dann eine Box mit der betroffenen Datei und einer Vorschau:

| Aktion | Vorschau |
|--------|----------|
| Datei ändern oder neu schreiben | Unterschied zum bisherigen Inhalt (rot = entfällt, grün = neu) |
| Datei löschen | Größe und Inhalt der Datei |
| Befehl oder Python ausführen | Der vollständige Befehl bzw. Code |
| Alles andere | Die Angaben, mit denen das Tool aufgerufen wird |

*   **Ausführen:** Die Aktion läuft, danach arbeitet das Modell weiter.
*   **Ablehnen:** Nichts passiert. Das Modell erfährt die Ablehnung und, wenn du etwas ins Feld daneben schreibst, auch deinen Hinweis (z. B. „erst die Tests anpassen“).
*   **Weitere Dateiänderungen in diesem Auftrag ohne Rückfrage:** Für längere Umbauten. Gilt nur für Schreiben, Ändern und Anhängen im erlaubten Ordner und nur bis zur fertigen Antwort. Löschen, Ausführen und `config.json` fragen weiterhin.
*   **Stop**, **Neuer Chat** oder 10 Minuten ohne Antwort: Die Aktion wird nicht ausgeführt.
*   Wird die Datei geändert, während die Box offen ist (z. B. in deinem Editor), überschreibt Jarvis nichts, sondern meldet das dem Modell.

**Gefragt wird bei:** Dateien und Ordnern anlegen, ändern, löschen oder herunterladen, Dokumente, Tabellen, Diagramm-Dateien und Videos erzeugen, `run_python`, `run_command` (außer `ls` und `cat`), Klicken und Tippen im Browser, Erinnerungen, Skills und Projekt-RAG löschen.
**Nicht gefragt wird bei:** Lesen und Suchen, Erinnerungen speichern, Skills anlegen oder freigeben, Projekt ins RAG laden.

💡 **Gut zu wissen:** `node` fragt immer, auch bei ausgeschaltetem Schalter. Im Modus `read_only` wird Schreibendes wie bisher abgelehnt. Direkte Chat-Kommandos (4.5) bestätigst du mit `/confirm`. Ein bestätigter Befehl kann trotzdem noch vom Sicherheitsfilter blockiert werden. Behalte die Box im Blick, bevor du **Ausführen** klickst: `node`-Code kann alles, was dein Benutzerkonto darf. Python-Code läuft dagegen in einer Sandbox ohne Netz und ohne Zugriff auf deine Dateien (nur Linux, Paket `bubblewrap`; siehe README, Abschnitt „Sicherheit“).

---

## 🧰 5. Setup-Dashboard 2.0

Das **Setup-Tab** wurde in Version 2.5 komplett überarbeitet und dient nun als zentrales Kontrollzentrum. Es ist in logische Funktionskarten (Cards) unterteilt.

### ℹ️ Live-Überwachung
Rechts neben der Server-Verbindung findest du das neue **Server-Log**. Es zeigt dir in Echtzeit die echten Ausgaben des `llama-server` an. Du siehst sofort, wenn Layer geladen werden oder Speicherprobleme auftreten.

### 5.1 Die Dashboard-Karten
*   **Server-Verbindung:** Status und manuelle Verbindung via IP (Standard: `127.0.0.1`).
*   **Modell-Auswahl:** Ordner scannen, Modell wählen und Start/Stop Steuerung.
*   **Basis-Parameter:** Einstellung von Kontext-Größe (bis 128k), GPU-Layern und Threads.
*   **Speicher-Optimierung:** **KV-Cache Komprimierung** (`q4_0` spart ~72% VRAM) und Flash Attention.
*   **Beschleunigung (MTP):** Der Turbo-Modus für Multi-Token Prediction Modelle.

### 5.2 Multi-Token Prediction (MTP)
MTP ist eine moderne Technik, bei der das Modell mehrere Token gleichzeitig vorhersagt.
*   Aktiviere den Haken **Multi-Token Prediction**.
*   Wähle die Anzahl der Draft Tokens (Empfehlung: 4).
*   Starte ein kompatibles MTP-Modell.

#### Batch & Ubatch
In der MTP-Card kannst du zusätzlich **Batch Size** und **Ubatch Size** einstellen (Standard: 512 / 64, in 64er-Schritten). Diese Werte werden an den `llama-server` als `-b` und `-ub` übergeben:
*   **Batch Size (`-b`):** Wie viele Tokens der Server in einem Durchlauf verarbeitet. Höhere Werte erhöhen den Durchsatz, aber auch den VRAM-Verbrauch.
*   **Ubatch Size (`-ub`):** Micro-Batch – die effektive Verarbeitungsmenge pro Schritt. Muss ein Teiler der Batch Size sein.

💡 **Persistenz:** Die Werte werden in `config.json` gespeichert und beim nächsten Server-Start automatisch übernommen.

#### Chat-Template
*   **Default:** llama.cpp nimmt die Gesprächsvorlage aus der GGUF-Datei (`--jinja`). Das ist für die meisten Modelle richtig.
*   **Qwen CLI Fix / Gemma CLI Fix:** Angepasste Vorlagen für die Zusammenarbeit mit Claude Code. Sie greifen **nur**, wenn der Dateiname des Modells „qwen“ bzw. „gemma“ enthält. Bei allen anderen Modellen, zum Beispiel GLM, nimmt Jarvis trotzdem die Vorlage aus dem GGUF. Eine falsche Vorlage führt zu wirren Antworten.

**Einstellungen ändern:** Klickst du auf „Starten“, während dasselbe Modell schon läuft, vergleicht Jarvis die Einstellungen (Template, Kontext, KV-Cache, Batch, CPU-MoE, Flags …). Sind sie gleich, verbindet es sich nur. Haben sie sich geändert, startet es den Server mit den neuen Werten neu. Ein Server, den Jarvis nicht selbst erkennen kann, wird wie bisher nur verbunden.

#### CPU-MoE, HugePages (mlock) und zusätzliche Flags
*   **CPU-MoE (`--n-cpu-moe N`):** Nur für Mixture-of-Experts-Modelle. Die Experten-Gewichte der ersten **N** Layer liegen im System-RAM statt im VRAM (Feld *MoE-Layer*, Standard 15). Das spart VRAM und lässt größere MoE-Modelle auf kleinen Karten laufen, kostet aber etwas Geschwindigkeit. Dichte Modelle ignorieren die Option; unterstützt die `llama-server`-Binary sie nicht, wird sie übersprungen.
*   **HugePages (mlock):** Schaltet `--load-mode mmap+mlock` ein. Das Modell wird per mmap geladen und im RAM fest „gepinnt", sodass das Betriebssystem es nicht auslagern kann. Das vermeidet Ruckler durch Swapping, belegt aber dauerhaft RAM. Trotz des Namens richtet die Option keine Linux-HugePages ein. Voraussetzung ist ein ausreichendes Memlock-Limit (`ulimit -l`, sonst `CAP_IPC_LOCK` bzw. root); ist das Limit 0, fällt Jarvis auf `--load-mode none` zurück. Bei zu knappem RAM kann der Start scheitern, daher nur bei genug freiem Arbeitsspeicher aktivieren.
*   **Zusätzliche Flags (optional):** Freies Textfeld für weitere `llama-server`-Flags, z. B. `--no-mmap --threads-batch 8`. Sie werden beim Start unverändert ans Ende der Kommandozeile angehängt und in `config.json` gemerkt. Doppelt gesetzte Flags können die Felder oben überschreiben oder einen Startfehler auslösen.

### 5.3 Persistenter Workspace
Der gewählte Modell-Ordner und der Workspace bleiben nun dauerhaft gespeichert. Relative Dateinamen (wie `index.html`) werden automatisch im Workspace gesucht.

⚖️ **Der Hardware "Sweet Spot" (Stabilität)**
Wenn du große Modelle (**12B+**) auf einer 8GB Karte nutzt, kann der VRAM bei langen Chats vollaufen und zu Verbindungsabbrüchen führen.
*   **Das Problem:** NGL 99 zwingt alles in den VRAM. Ist dieser voll, stürzt der Server ab.
*   **Die Lösung:** Reduziere die **GPU-Layer auf 60-80**. Jarvis nutzt dann dein System-RAM als Puffer.
*   **Ergebnis:** Das Modell wird zwar etwas langsamer, wenn der VRAM voll ist, aber es bleibt absolut stabil und bricht den Chat nicht mehr ab.

---

## 🔢 6. Parameter-Tab

Hier kannst du die Generierungsparameter anpassen.

| Parameter | Bereich | Beschreibung |
| :--- | :--- | :--- |
| **Temperature** | 0.1 - 2.0 | Kreativität der Antworten. Niedrig = deterministisch, Hoch = kreativ |
| **Max Tokens** | 256 - 262144 | Maximale Länge der Antwort. Jarvis merkt sich die Stellung. Standard: 4096 |
| **Context** | 1024 - 131072 | Kontextfenster-Größe (wie viel Text das Modell "sehen" kann). Standard: 32768 |
| **Repeat Penalty** | 0.8 - 1.5 | Bestraft Wiederholungen. Höher = weniger Wiederholungen. Standard: 1.0 |
| **Top P** | 0.0 - 1.0 | Nucleus Sampling. Niedriger = fokussierter, Höher = vielfältiger. Standard: 0.9 |
| **Top K** | 0 - 100 | Anzahl der Token die betrachtet werden. 0=Alle, 40=Standard, 100=Mehr Vielfalt |

#### Werte pro Modell
Beim Laden eines Modells stellt Jarvis Temperature, Repeat Penalty, Top P und Top K automatisch ein. Die Werte kommen aus drei Quellen:
1.  **Eigene Werte:** Du hast für dieses Modell schon einmal einen Regler verändert. Jarvis merkt sich die Werte pro Modell (in `config.json` unter `model_sampling`).
2.  **Empfehlung aus der GGUF-Datei:** Viele Quantisierungen, etwa von Unsloth („UD“), enthalten die empfohlenen Werte des Herstellers, z. B. Qwen top_k 20, Gemma top_k 64, LFM Temperatur 0,1. Dann musst du nicht auf Hugging Face nachschauen.
3.  **Standard:** Hat die Datei keine Angaben, gelten die Jarvis-Standardwerte (0,7 / 1,0 / 0,9 / 40).

Unter den Reglern steht, woher die Werte kommen. Fährst du mit der Maus darüber, siehst du die GGUF-Angaben. **Zurücksetzen** löscht deine eigenen Werte für das Modell und holt die Empfehlung zurück. Werte wie `min_p`, die Jarvis nicht mitschickt, nimmt der llama-server direkt aus der GGUF-Datei.

### Presets
Wähle ein Preset aus dem Dropdown für schnelle Voreinstellungen:
*   **Standard Assistent**: Ausgewogene Einstellungen
*   **Dokumenten-Profi**: Optimiert für Dokumentenanalyse
*   **Coder**: Optimiert für Programmieraufgaben
*   **Kurz & Knapp**: Kurze, präzise Antworten

### KV-Cache Komprimierung
Im Setup-Tab kannst du die **KV-Cache Komprimierung** aktivieren, um VRAM zu sparen:

| Cache-Typ | Kompression | VRAM-Ersparnis | Qualität |
| :--- | :--- | :--- | :--- |
| f16 (Standard) | 1× | 0% | 100% |
| **q4_0 (Empfohlen)** | **3.56×** | **~72%** | **~99%** |
| q4_1 | 3.88× | ~74% | ~99% |
| iq4_nl | 3.44× | ~71% | ~99% |
| q5_0 | 4.33× | ~77% | ~99.5% |

⚠️ **Flash Attention:** Mit NVIDIA CUDA wird Flash Attention unterstützt. Bei einem Vulkan-Build (AMD) funktioniert es **NICHT** – bei Timeout beim Modell-Laden dann Flash Attention deaktivieren.

---

## 📚 7. RAG-Tab (Dokumente)

**RAG (Retrieval-Augmented Generation)** ermöglicht es, Dokumente hochzuladen und Fragen dazu zu stellen.

### 7.1 Dokument hochladen
Wechsle zum RAG-Tab. Ziehe eine Datei in den Upload-Bereich oder klicke zum Durchsuchen. Unterstützte Formate: **PDF, DOCX (inkl. Tabellen), XLSX, PPTX (inkl. Notizen), TXT, MD**. Zusätzlich lesbar: **HTML, CSV, JSON, XML, YAML, LOG** (als Text) sowie Web-URLs. Nicht unterstützt: alte Formate `.doc`, `.xls`, `.ppt`, ODT/ODS/ODP, EPUB, RTF sowie gescannte PDFs ohne Textebene (keine Texterkennung) – bitte vorher als DOCX/XLSX/PPTX/PDF speichern. Das Dokument wird in Chunks zerlegt und in **ChromaDB** gespeichert.

### 7.2 Web-URL einspeisen
Trage eine URL ein (z.B. `https://example.com`). Klicke auf 🌐 Laden. Der Inhalt wird heruntergeladen und indexiert.

### 7.3 Fragen stellen
Nach dem Hochladen kannst du im Chat Fragen zum Dokument stellen. Schalte dafür in der Chat-Leiste den Schalter **RAG** (Datenbank-Symbol) ein. Nur dann sucht Jarvis vor der Antwort in deinen Dokumenten und importierten Chats; ist er aus, bleibt der Kontext frei für normale Aufgaben wie „führe ls -la aus". Die Einstellung bleibt nach dem Neuladen erhalten.
*   Jarvis nimmt nur Treffer, die wirklich nah an der Frage liegen, und nur so viel Text, wie in den Context des geladenen Modells passt (etwa ein Viertel davon).
*   Wird der Prompt trotzdem zu groß, kürzt der **Context-Guard** ältere Nachrichten und schickt die Anfrage automatisch neu.
*   Kleine Modelle (um 4B) geben mit RAG eher einen Überblick; für genaue Antworten aus vielen Treffern sind 9B–12B besser.

*User:* Was sind die Hauptpunkte des Dokuments?
*Jarvis:* Basierend auf dem Dokument sind die Hauptpunkte...

### 7.4 Debug-Tools
Im RAG-Tab findest du auch Debug-Tools:
*   `list_documents`: Zeigt alle gespeicherten Dokumente.
*   `inspect_document`: Zeigt Chunks eines Dokuments.
*   `query_rag_debug`: Debug: Was findet **RAG** für eine Frage?
*   `rag_stats`: Statistiken (Anzahl Dokumente, Chunks).

### 7.5 Chats aus ChatGPT, Claude oder der llama.cpp-Web-UI importieren
Im RAG-Tab gibt es die Karte **Chats importieren**. Wähle dort das Export-ZIP oder die `conversations.json` deines ChatGPT- bzw. Claude-Datenexports oder den Export der llama.cpp-Web-UI (ZIP oder einzelne `.jsonl`-Datei). Copilot bietet keinen brauchbaren Export. Jarvis erkennt das Format automatisch.
*   Beim llama.cpp-Export wird nur der sichtbare Text übernommen (ohne Tool-Ausgaben und Denkprozess). Soll ein llama.cpp-Chat im **Verlauf-Tab** weitergeführt werden, nutze dort den Import.
*   Die Gespräche werden in Chunks zerlegt, mit Titel und Datum versehen und in den RAG eingebettet. Sie erscheinen **nicht** im Verlauf-Tab.
*   Der Import läuft im Hintergrund, eine Fortschrittsanzeige zeigt Gespräche und Chunks.
*   Ein erneuter Import überspringt bereits vorhandene Gespräche. Sehr kurze Gespräche (unter 40 Zeichen) werden ausgelassen.
*   Ollama muss laufen (Embedding-Modell `nomic-embed-text`), sonst bricht der Import mit einer Meldung ab. Bei vielen Gesprächen dauert er entsprechend.

### 7.7 Suchgenauigkeit (Embedding-Präfixe)
Jarvis kennzeichnet Fragen und gespeicherte Texte für `nomic-embed-text` unterschiedlich (`search_query:` / `search_document:`), wie es das Modell vorsieht. Das verbessert die Trefferauswahl. Bestehende Einträge aus RAG, Gedächtnis und Skills wurden dafür beim ersten Start einmalig im Hintergrund neu eingebettet; vorher legt Jarvis die Sicherung `chroma_db_backup_vor_praefix/` an. Die Meldungen stehen in `start.log` („EMBED-MIGRATION: fertig …“). Läuft Ollama dabei nicht, wird es beim nächsten Start wiederholt. Die Sicherung kannst du löschen, sobald die Suche gut funktioniert.

### 7.6 Quellen aus dem RAG löschen
Unter **Geladene Dokumente** steht jede Quelle (Datei, URL, Projekt) als eigene Zeile mit Chunk-Zahl. Das 🗑️-Symbol löscht die Quelle mit allen Chunks, nach einer Rückfrage.
*   **Importierte Chats** erscheinen gebündelt als eine aufklappbare Zeile. **Alle entfernen** löscht alle importierten Gespräche auf einmal (Dokumente und Projekt-RAG bleiben erhalten); im aufgeklappten Bereich lässt sich jedes Gespräch einzeln löschen (angezeigt werden bis zu 200).
*   Während ein Chat-Import läuft, ist „Alle entfernen" gesperrt.
*   Einen Button „Alle löschen" für den gesamten RAG gibt es bewusst nicht.

---

## 🔧 8. Tools-Tab

Der **Tools-Tab** ermöglicht erweiterte Funktionen wie Dateiverarbeitung und Projektanalyse.

### 8.1 Modus wählen
*   `read_only`: Nur Dateien lesen, keine Änderungen.
*   `edit`: Dateien lesen **UND** schreiben/bearbeiten.

Steht in der `config.json` ein anderer Wert, liest Jarvis nur.

⚠️ **Achtung:** Im `edit`-Modus kann das Modell Dateien erstellen, ändern und löschen. Jarvis hat jedoch einen integrierten **Prompt-Injection Schutz**. Wenn du vorher gefragt werden willst, schalte [Vor Aktionen nachfragen](#410-vor-aktionen-nachfragen) ein.

### 8.2 Prompt-Injection Schutz
Jarvis verfügt über einen integrierten Schutz gegen schädliche Prompts:

| Kategorie | Blockierte Befehle |
| :--- | :--- |
| **Dateisystem** | `rm -rf /`, `dd of=/dev/sda`, `shred`, `mkfs`, `format` |
| **Netzwerk** | `ssh user@host`, `nc -e /bin/sh`, `wget (extern)` |
| **Privilege Escalation** | `sudo rm`, `chmod 777`, `chown root:` |
| **Path Traversal** | `../../../etc/passwd` |
| **Shell-Injection** | `; rm -rf`, `| sh`, `&& rm` |

Blockierte Events werden in `security.log` protokolliert.

### 8.3 Erlaubter Ordner
Aus Sicherheitsgründen kann das Modell nur auf Dateien in einem festgelegten Ordner zugreifen. Trage den Pfad ein (z.B. `/home/Dokumente`) und klicke auf ✓ Setzen.

Auch in einem weit gefassten Ordner bleiben Jarvis' eigene Einstellungen (`config.json`, `.env`), die Datenbank und `security.log` für das Modell gesperrt. Jarvis' eigenen Code kann das Modell lesen und erklären, aber nicht ändern oder löschen. Ohne Eintrag ist der Ordner `arbeit/` (im Projektordner, beim AppImage in `~/.local/share/jarvis`).

### 8.4 Projekt analysieren
Jarvis kann beliebige Software-Projekte automatisch verstehen. Gib den Projektpfad ein (z.B. `/home/Projekt`) und klicke auf 🔍 Analysieren. Jarvis erkennt automatisch:
*   Frameworks (**FastAPI**, **React**, **Flask**, etc.)
*   Sprachen (**Python**, **JavaScript**, **TypeScript**, **HTML**)
*   Abhängigkeiten und Imports
*   Hauptdateien und Konfiguration

Klicke auf 🧠 In RAG laden für semantische Suche.

### 8.5 Projekt-RAG nutzen
Nach dem Laden in RAG kannst du projektbezogene Fragen stellen:
*User:* Erkläre die Projektstruktur
*User:* Was macht `generate_chat`?

💡 **Tipp:** Wichtig: Deaktiviere die **DuckDuckGo-Checkbox** für Projekt-Fragen! Siehe Abschnitt 8.6.

### 8.6 DuckDuckGo Websuche
Im Tools-Tab findest du die **DuckDuckGo-Checkbox**:
*   ☑️ **AN**: Allgemeine Fragen (Wetter, News, Trends, aktuelle Infos).
*   ☐ **AUS**: Projektbezogene Fragen (Codestruktur, Funktionen, Bugs).

### 8.7 Projekt vergessen
Klicke auf 🗑️ **Projekt vergessen**, um den Projekt-RAG zu löschen und mit einem neuen Projekt zu starten.

### 8.8 Datei-Tools
Das Modell kann verschiedene Dateioperationen durchführen. Diese werden automatisch via Tool-Calling aufgerufen.

| Tool | Beschreibung | Modus |
| :--- | :--- | :--- |
| `read_file` | Datei lesen (max 2000 Zeichen) | readonly, edit |
| `read_file_full` | Datei komplett lesen (bis 50000 Zeichen) | readonly, edit |
| `write_file` | Neue Datei erstellen / Datei schreiben | edit |
| `append_to_file` | Content am Ende einer Datei anfügen | edit |
| `patch_file` | Text ersetzen / Zeilen ändern | edit |
| `delete_file` | Datei löschen (mit Backup) | edit |
| `list_directory` | Verzeichnis-Inhalt auflisten | readonly, edit |
| `create_directory` | Neues Verzeichnis erstellen | edit |
| `get_file_info` | Datei-Informationen abrufen | readonly, edit |
| `grep` | Dateien nach Regex durchsuchen (rekursiv, mit Zeilennummern) | readonly, edit |
| `search_files` | Dateien nach Textmuster durchsuchen | readonly, edit |
| `scan_folder` | Ordner scannen & Projekt-Analyse | readonly, edit |

### 8.9 Projekt-Tools
| Tool | Beschreibung | Modus |
| :--- | :--- | :--- |
| `analyze_project` | Projekt analysieren (Framework, Sprachen, Abhängigkeiten) | readonly |
| `add_project_to_rag` | Projekt in RAG für semantische Suche laden | readonly |
| `clear_project_rag` | Projekt-RAG löschen | readonly |
| `list_documents` | Alle RAG-Dokumente mit Chunk-Zahlen auflisten | readonly |
| `inspect_document` | Alle Chunks eines Dokuments anzeigen | readonly |
| `query_rag_debug` | RAG-Debug: Top-N Chunks vor der Nutzung anzeigen | readonly |
| `rag_stats` | RAG-Statistiken (Dokumente, Chunks, Größe) | readonly |

**Beispiele für Datei-Operationen**
*User:* Lies die Datei `/home/test.py` $\rightarrow$ Modell nutzt `read_file`
*User:* Erstelle eine Datei `hello.txt` mit "Hallo Welt" $\rightarrow$ Modell nutzt `write_file`
*User:* Ersetze in `test.py` alle "foo" durch "bar" $\rightarrow$ Modell nutzt `patch_file`

---

## 🧠 9. Memory-Tab (Gedächtnis)

Das **Langzeit-Gedächtnis** speichert wichtige Fakten dauerhaft.

### 9.1 Fakten speichern
Trage einen Fakt ein (z.B. "Mein Name ist Max"). Wähle die Wichtigkeit: **LOW, NORMAL, HIGH**. Klicke auf 💾 Merken.

### 9.2 Erinnerungen abrufen
Trage einen Suchbegriff ein und klicke auf 🔍. Passende Erinnerungen werden angezeigt.

### 9.3 RAM-Warmup
Klicke auf 🚀 **RAM Warmup**, um alle Vektoren in den RAM zu laden für maximale Geschwindigkeit.

### 9.4 Automatische Erinnerung
Du kannst dem Modell auch im Chat sagen, dass es sich etwas merken soll:
*User:* Merke dir, dass mein Lieblingsfilm Interstellar ist
*Jarvis:* Ich habe es mir gemerkt! Dein Lieblingsfilm ist Interstellar.

### 9.5 Erinnerungen löschen
1.  Verwende `list_memory` um alle Erinnerungen mit IDs anzuzeigen.
2.  Finde die ID der Erinnerung, die du löschen möchtest.
3.  Verwende `delete_memory` mit der entsprechenden ID.

*User:* Liste meine Erinnerungen auf
*Assistant:* 1. ID: `mem_abc123` - Mein Name ist Max
2. ID: `mem_def456` - Ich mag Kaffee
*User:* Lösche die Erinnerung `mem_abc123`
*Assistant:* ✓ Erinnerung gelöscht: `mem_abc123`

**Verfügbare Memory-Tools:**
*   `save_memory`: Fakt speichern (Wichtigkeit: low, normal, high)
*   `search_memory`: Erinnerungen durchsuchen
*   `list_memory`: Alle Erinnerungen mit IDs auflisten
*   `get_memory`: Einzelne Erinnerung per ID abrufen
*   `delete_memory`: Bestimmte Erinnerung löschen

⚡ **Direkt im Chat:** Diese Tools lassen sich auch als Chat-Kommandos nutzen: `list memory`, `merke: <fakt>`, `search memory: <query>`, `get memory: <id>` oder `delete memory: <id>` – siehe Abschnitt 4.5.

---

## 📈 10. Trend-Tools

Jarvis kann aktuelle Trends aus verschiedenen Quellen abrufen. Alle Tools sind kostenlos und erfordern keine API-Keys.

*   **YouTube Trending:** *User:* Was ist gerade auf YouTube trending? $\rightarrow$ Modell nutzt `youtube_trending`.
*   **GitHub Trending:** *User:* Zeig mir die Top-Repositories für Python $\rightarrow$ Modell nutzt `github_trending(language="python")`.
*   **Hacker News:** *User:* Was sind die aktuellen Hacker News? $\rightarrow$ Modell nutzt `hackernews_trending()`.
*   **Google Trends:** *User:* Vergleiche die Suchtrends für Apple und Tesla $\rightarrow$ Modell nutzt `google_trends(keywords="Apple,Tesla")`.
*   **Crypto:** *User:* Was sind die Top 5 Kryptowährungen? $\rightarrow$ Modell nutzt `crypto_trending(limit=5)`.

---

## 📰 11. Info-Tools

Zusätzliche Informationsquellen:

| Tool | Beschreibung | Beispiel |
| :--- | :--- | :--- |
| `reddit_trending` | Beliebte Reddit Posts | Zeig Posts von r/programming |
| `wikipedia_search` | Wikipedia Artikel suchen | Was sagt Wikipedia über München? |
| `weather` | Wetter inkl. Prognose | Wie wird das Wetter in Berlin? |
| `imdb_search` | Filme/Serien auf IMDB | Suche Action-Filme auf IMDB |
| `news_headlines` | Aktuelle Nachrichten | Was gibt es Neues bei der Tagesschau? |

---

## 🔄 12. Workflows (Anwendungsfälle)

Jarvis kann komplexe Aufgaben durch eine Abfolge von Schritten lösen:

### Code debuggen
1. Scanne den Projekt-Ordner im Tools-Tab.
2. Setze den Modus auf **"edit"** und schalte bei Bedarf [Vor Aktionen nachfragen](#410-vor-aktionen-nachfragen) ein.
3. Frage: "Analysiere das Projekt in `/pfad/` und finde Fehler".
4. Jarvis liest die Dateien und identifiziert Probleme.
5. Frage: "Behebe den Fehler in `test.py`".
6. Jarvis wendet den Fix an. Mit eingeschalteter Rückfrage siehst du vorher den Unterschied und kannst ablehnen.

### Dokument analysieren
1. Lade das Dokument im RAG-Tab hoch (PDF, DOCX, XLSX, PPTX, TXT, MD).
2. Wechsle zum Chat-Tab.
3. Frage: "Was sind die Hauptpunkte dieses Dokuments?".
4. Jarvis analysiert und fasst zusammen.
5. Folgefragen möglich: "Erkläre Punkt 3 genauer".

### Datei erstellen
1. Setze Modus auf **"edit"** im Tools-Tab.
2. Setze erlaubten Ordner auf `/home/Dokumente`.
3. Frage: "Erstelle eine `index.html` mit Hello World".
4. Jarvis erstellt die Datei mit `write_file`.
5. Bestätigung: "✅ Datei gespeichert".

### Web-Recherche
1. Frage: "Was sind die neuesten Nachrichten?"
2. Jarvis nutzt das **`news_headlines` Tool**.
3. Jarvis fasst die Ergebnisse zusammen.
4. Optional: "Speichere als Tabelle".

### Persönliche Daten merken
1. Im Chat: "Merke dir, dass mein Name Max ist".
2. Jarvis speichert im **Langzeit-Gedächtnis**.
3. Später: "Wer bin ich?" $\rightarrow$ Jarvis antwortet: "Du bist Max".

### Projekt analysieren & Code verstehen
1. Wechsle zum Tools-Tab.
2. Gib den Projektpfad ein.
3. Klicke auf 🔍 **Analysieren**.
4. Klicke auf 🧠 **In RAG laden**.
5. Wechsle zum Chat-Tab.
6. Frage: "Erkläre die Projektstruktur".
7. **Wichtig:** Deaktiviere die DuckDuckGo-Checkbox für weitere Fragen!

---

## 📖 13. Glossar

*   **GGUF (GPT-Generated Unified Format):** Ein Dateiformat für quantisierte Sprachmodelle. GGUF-Dateien können direkt von `llama.cpp` geladen werden und enthalten das komplette Modell.
*   **RAG (Retrieval-Augmented Generation):** Eine Technik, bei der ein LLM durch externe Datenquellen ergänzt wird. Dokumente werden in Vektoren zerlegt und bei Fragen ähnlichste Textstellen als Kontext hinzugefügt.
*   **ChromaDB:** Eine **Vektordatenbank**, die für RAG verwendet wird. Sie speichert Dokument-Embeddings und ermöglicht schnelle Ähnlichkeitssuche.
*   **llama-server:** Der HTTP-Server von `llama.cpp`, der Modelle inference-fähig macht. Die Jarvis-App kommuniziert via REST-API mit ihm.
*   **Token:** Die kleinste Verarbeitungseinheit für LLMs. Ein Token entspricht etwa 0.75 Wörtern im Durchschnitt. Die Gesamtlänge wird in Tokens gemessen (Input + Output).
*   **Tool Use / Function Calling:** Die Fähigkeit eines LLMs, externe Werkzeuge aufzurufen. Jarvis kann z.B. Dateien lesen/schreiben, Webseiten abrufen oder das Wetter abfragen.
*   **Embedding:** Numerische Repräsentation von Text. Ähnliche Texte haben ähnliche Embeddings. Diese werden für Ähnlichkeitssuche in der Vektordatenbank verwendet.
*   **Temperature:** Ein Parameter, der die "Kreativität" der Antwort steuert. Niedrige Werte (0.0-0.3) = deterministisch, hohe Werte (0.7-1.0) = kreativ/überraschend.
*   **Context Window:** Die maximale Anzahl an Tokens, die ein Modell "sehen" kann. Bei 4096 Tokens kann das Modell 3000-4000 Wörter verarbeiten.
*   **Projekt-RAG:** Ein spezieller RAG-Index für Software-Projekte. Nach dem Laden werden alle Dateien semantisch indexiert. Bei Fragen zum Code werden automatisch relevante Stellen gefunden.
*   **Semantisches Chunking:** Das Aufteilen von Code in logische Einheiten (Funktionen, Klassen). Statt random Chunks werden Code-Blöcke zusammengehalten für bessere Kontext-Erkennung.
*   **Historie-Komprimierung:** Automatische Zusammenfassung der Chat-Historie ab einem einstellbaren Schwellwert (Standard 70 % des Contexts). Die letzten Nachrichten und die aktuelle Frage bleiben erhalten.
*   **Multi-Step Detection:** Automatische Erkennung unvollständiger Aufgaben nach Tool-Ausführungen. Jarvis prüft nach jedem Tool, ob die ursprüngliche Aufgabe noch nicht abgeschlossen ist und führt sie automatisch fort.
*   **Chat-Historie RAG:** Projekt-basierte Speicherung der Konversationshistorie in ChromaDB. Ermöglicht semantische Suche in alten Gesprächen und unbegrenzte Kontexthistorie ohne Token-Limit.
*   **MCP (Model Context Protocol):** Ein offenes Protokoll von Anthropic, das KI-Anwendungen mit externen Tools und Datenquellen verbindet. Jarvis selbst bringt keinen MCP-Server mit, siehe Kapitel 18.

---
## ❓ 14. FAQ (Häufige Fragen)

**Brauche ich eine Internetverbindung?**
Nein. Modell, Embeddings, RAG, Gedächtnis und Verlauf laufen lokal, und auch die Oberfläche lädt nichts aus dem Internet (Tailwind, Font Awesome und Mermaid liegen in `static/vendor/`, die Token-Tabelle in `tiktoken_cache/`). Internet brauchen nur Websuche, Trend- und Info-Tools und Crawl4AI.

**Welches Modell soll ich verwenden?**
Für die besten Ergebnisse empfehlen wir Modelle im **Q4_K_M** oder **Q5_K_M** Quantisierungsbereich. Qwen3.5-9B bietet gute Balance zwischen Qualität und Geschwindigkeit.

**Warum ist das Modell so langsam?**
Mögliche Ursachen:
*   GPU nicht aktiv (Prüfe mit `nvidia-smi` oder `gpustat`).
*   Modell zu groß für VRAM (Reduziere Kontextgröße).
*   CPU-Limit erreicht (Reduziere Threads).

**Kann ich eigene Daten hochladen?**
Ja! Nutze den **RAG-Tab** für Dokumente (PDF, DOCX, XLSX, PPTX, TXT, MD, HTML, CSV, JSON) oder Web-URLs. Diese werden lokal indexiert.

**Wie sicher ist Jarvis?**
Alle Daten bleiben lokal. Der erlaubte Ordner begrenzt den Dateizugriff. Im `read_only`-Modus können keine Dateien geändert werden. Mit [Vor Aktionen nachfragen](#410-vor-aktionen-nachfragen) passiert eine Änderung erst nach deinem Ja. Backups werden automatisch in `.backups/` erstellt.

---

## 🔍 15. Troubleshooting

### Server startet nicht
**Mögliche Ursachen:**
*   „llama-server nicht gefunden“ $\rightarrow$ im Setup-Tab im Feld „llama-server“ den Pfad wählen (siehe 2.3).
*   Port 8080 bereits belegt $\rightarrow$ Server stoppen oder anderen Port wählen.
*   Modell-Datei nicht gefunden $\rightarrow$ Pfad prüfen.
*   VRAM voll $\rightarrow$ Mit kleinerem Modell oder weniger Context versuchen.

### Speicher-Prognose nicht verfügbar
*   „llama-server nicht gefunden“ $\rightarrow$ Pfad im Setup-Tab wählen (siehe 2.3).
*   „llama-fit-params nicht gefunden“ $\rightarrow$ es muss im selben Ordner wie `llama-server` liegen. Neuere llama.cpp-Builds enthalten es; beim Bauen `--target llama-server llama-fit-params` angeben.

### Token-Box zeigt 0.0/s
Das bedeutet, dass die Generierung noch nicht gestartet wurde oder der Server nicht erreichbar ist. Prüfe:
1.  Ist der Server gestartet?
2.  Stimmt die Server-URL?
3.  Ist das Modell geladen?

### Modell antwortet nicht auf Tool-Calls
Stelle sicher, dass:
*   Der Modus auf **"edit"** gesetzt ist (für Schreib-Operationen).
*   Der erlaubte Ordner korrekt konfiguriert ist.
*   Die Datei im erlaubten Ordner liegt.

### RAG findet keine Dokumente
Prüfe im RAG-Tab:
*   Ist das Dokument hochgeladen? (Nutze `list_documents`).
*   Sind die Stats korrekt? (Nutze `rag_stats`).
*   Ist **Ollama** mit `nomic-embed-text` gestartet?

### Diagramm zeigt „⚠️ Diagramm-Fehler"
Das Modell hat ungültigen Mermaid-Code geschrieben. Typische Fehler (fehlende Kopfzeile, Klammern im Knotentext, `end` als Klassenname, ausgedachte Diagrammtypen) repariert Jarvis automatisch. Was übrig bleibt, ist nicht zu retten, zum Beispiel Platzhalter statt Daten. Klick auf den Hinweis zeigt Fehlermeldung und Rohcode; bitte Jarvis dann, das Diagramm mit gültiger Mermaid-Syntax neu zu erstellen.

### App startet nicht
```bash
# Prüfe Python-Version
python3 --version  # Sollte 3.10+ sein

# Prüfe virtuelle Umgebung
source .venv/bin/activate
pip list  # Zeigt installierte Pakete

# Fehlende Pakete installieren
pip install -r requirements.txt
```

---

## 🧠 16. Intelligentes Kontext-Management

Jarvis verfügt über ein intelligentes Kontext-Management-System, das automatisch die Konversation optimiert, um lange Gespräche effizient zu verarbeiten.

### 16.1 Historie-Komprimierung
Ab dem im Parameter-Tab einstellbaren **Auto-Compact-Schwellwert** (Standard **70 %** der Context-Size, 0 = aus) wird die Historie automatisch per LLM zusammengefasst. Bezugsgröße ist der Context abzüglich der Tool-Definitionen (~8.000 Tokens, werden bei jeder Anfrage mitgesendet):
*   System-Prompts bleiben unverändert.
*   Eine Zusammenfassung (Fakten, Entscheidungen, Dateipfade, Tool-Ergebnisse) ersetzt den alten Verlauf und erscheint im Chat als `✂️ [ZUSAMMENFASSUNG]`.
*   Die letzten 4 Nachrichten bleiben wörtlich erhalten (Tool-Ergebnisse darin auf 300 Zeichen gekürzt).
*   Aktuelle Frage bleibt vollständig erhalten.

💡 **Automatisch:** Du musst nichts manuell tun. Bei späteren Kompaktierungen wird auch die frühere Zusammenfassung mit zusammengefasst – wichtige Fakten daher mit `save_memory` ins Gedächtnis schreiben.

**Context-Guard:** Passt der Prompt trotzdem nicht in den Context (auch mitten in einer Tool-Schleife), kürzt Jarvis zuerst alte Tool-Ergebnisse auf 1.500 Zeichen, verwirft dann die ältesten Nachrichten und kürzt notfalls die letzte. Die Tokens werden über den `/tokenize`-Endpunkt des llama-servers gezählt (Tokenizer des geladenen Modells); ohne laufenden Server wird geschätzt. Bei sehr kleinem Context (z. B. 15k) bleibt nach Abzug der Tool-Definitionen wenig Platz für den Chat – empfohlen sind 32k oder mehr.

### 16.2 Multi-Step Detection
Jarvis erkennt automatisch, wenn eine Aufgabe nach einer Tool-Ausführung noch nicht abgeschlossen ist:
**Beispiel:**
*User:* "Erstelle `stable1.html` aus `webui_vulkan.py`"
*Jarvis:*
1. Liest die `webui_vulkan.py` Datei ✓
2. Erkennt: "Datei wurde gelesen, aber noch nicht erstellt!"
3. Erstellt `stable1.html` automatisch ✓

Das Modell wird im System-Prompt angewiesen, nach jeder Tool-Ausführung zu prüfen, ob die ursprüngliche Aufgabe abgeschlossen ist.

### 16.3 Chat-Historie RAG
Für jedes Projekt wird eine separate Chat-Historie in ChromaDB gespeichert:
*   **Projekt-basiert:** Separate Collection pro Projekt (z.B. `chat_history_Stable`).
*   **Semantische Suche:** Finde alte Gespräche über bestimmte Themen.
*   **Unbegrenzte Historie:** Keine Token-Limitierung für alte Gespräche.

### 16.4 Kombinierte Nutzung
Alle drei Komponenten arbeiten zusammen für ein nahtloses Konversationserlebnis:
1. Historie-Komprimierung ab dem eingestellten Schwellwert (Standard 70 %).
2. Multi-Step Detection für unvollständige Tasks.
3. RAG für Chat-Historie pro Projekt.
4. Modell erhält optimierten Kontext.

💡 **Vorteile:** Keine "hängengebliebenen" Konversationen mehr, automatische Weiterführung von Aufgaben, effiziente Nutzung des Token-Limits.

---

## 🚀 17. Neue Features (April 2026)

### 17.1 KV-Cache Komprimierung
Neu: **KV-Cache Komprimierung** für VRAM-Ersparnis! Wähle im Setup-Tab:
*   K-Cache Type: `q4_0` (empfohlen) für ~72% VRAM-Ersparnis.
*   V-Cache Type: `q4_0` (empfohlen).

### 17.2 Top-K Parameter
Neu im Settings-Tab: **Top-K Slider (0-100)**. Kontrolliert die Token-Vielfalt:
*   **0**: Aus (alle Token möglich)
*   **40**: Standard
*   **100**: Mehr Diversity

### 17.3 Max Tokens Erhöht
Max Tokens jetzt bis zu **262144 (256K)** einstellbar.

### 17.4 Gemma 4 Support
Neues `llama.cpp` in `llama.cpp_new/` mit **Gemma 4 Support**. Unterstützt Gemma 4 E4B und 26B A4B MoE Modelle.

### 17.5 Prompt-Injection Schutz
Jarvis hat jetzt einen integrierten Schutz gegen schädliche Prompts:
*   Command-Blacklist (`rm -rf`, `dd`, `sudo`, etc.).
*   Path-Safety (geschützte System-Pfade).
*   Content-Scanning (Shell-Injection Detection).
*   Security-Log in `security.log`.

### 17.6 Verbesserte Tool-Fehler Behandlung
Bei Tool-Fehlern fragt Jarvis jetzt nach Alternativen:
❌ *Zeile nicht gefunden*
**Mögliche Alternativen:**
1. Überprüfe die Schreibweise
2. Nutze Teilstrings
3. Lies die Datei erneut
4. Nutze `start_line`/`end_line`

"Soll ich es anders versuchen?"

---

## 🌐 18. MCP: V.I.N.C.E.N.T.

Mit **MCP** (Model Context Protocol) können andere KI-Anwendungen wie die `llama.cpp` WebUI Tools nutzen. Jarvis bringt dafür keinen eigenen Server mehr mit. Nimm das separate Projekt **[V.I.N.C.E.N.T.](https://github.com/bagueDev/V.I.N.CENT)**.

*   **Installation:** Getrennt von Jarvis, Anleitung in dessen README.
*   **Adresse:** Standardmäßig `http://127.0.0.1:8000/mcp`.
*   **Eigene Daten:** V.I.N.C.E.N.T. hat ein eigenes Gedächtnis und eigenes RAG. Auf die Daten von Jarvis greift es nicht zu.
*   **llama.cpp WebUI:** Startet Jarvis den `llama-server`, ist `--webui-mcp-proxy` schon gesetzt. Trage die Adresse in den MCP-Einstellungen der WebUI ein.

💡 **Gut zu wissen:** Welche Tools Jarvis selbst im Chat nutzt, zeigt der Tab **Tool-Übersicht**.

---
**Jarvis Edition – Benutzerhandbuch V3.5**
Letzte Aktualisierung: Dezember 2026
Entwickelt von bagueDev
Weitere Informationen und Updates: `/home/Dokumente/Jarvis/README.md`