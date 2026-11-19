"""Import von Unterhaltungen aus der llama.cpp-Web-UI (Export als ZIP mit .jsonl-Dateien).

Format einer .jsonl-Datei (eine Unterhaltung, ein JSON-Objekt pro Zeile):
    {"type": "session", "id": <convId>, "name": <Titel>, "currNode": <Nachrichten-ID>, "lastModified": <ms>, ...}
    {"type": "message", "message": {"id", "parent", "children", "role", "content", "timestamp",
                                    "type": "root"|"text"|"compaction", "model", "reasoningContent",
                                    "toolCalls": [{"id", "function": {"name", "arguments"}}],
                                    "toolCallId", "extra": [{"type": "TEXT", "name", "content"}]}}
Ältere Exporte (.json) mit {"conv": {...}, "messages": [...]} werden ebenfalls gelesen.

Die Nachrichten bilden einen Baum (neu generierte Antworten = Zweige). Übernommen wird der Pfad
bis ``currNode``, also das, was zuletzt in der llama.cpp-UI zu sehen war. Pro Benutzer-Nachricht
entsteht eine Jarvis-Antwort; Tool-Aufrufe und Denkprozess werden wie bei Jarvis als
einklappbare <details>-Blöcke dargestellt.
"""
import datetime
import io
import json
import re
import zipfile

SOURCE_APP = "llama-ui"
IMPORT_TAG = "llama-ui"
MAX_FILE_BYTES = 50 * 1024 * 1024
MAX_TOTAL_BYTES = 300 * 1024 * 1024
MAX_FILES = 2000


# --- Einlesen -----------------------------------------------------------------------------------

def read_conversations(name, data):
    """Liefert [(quelle, session, messages)] aus einer hochgeladenen Datei (ZIP, .jsonl oder .json).

    Nicht lesbare Teile werden als (quelle, None, Fehlertext) zurückgegeben.
    """
    lower = (name or "").lower()
    if lower.endswith(".zip") or data[:4] == b"PK\x03\x04":
        return _read_zip(name, data)
    return _parse_file(name, data)


def _read_zip(name, data):
    out, total = [], 0
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        return [(name, None, "Kein gültiges ZIP-Archiv")]
    entries = [i for i in zf.infolist() if not i.is_dir() and i.filename.lower().endswith((".jsonl", ".json"))]
    if not entries:
        return [(name, None, "Keine .jsonl-Dateien im ZIP gefunden")]
    for info in entries[:MAX_FILES]:
        label = info.filename.rsplit("/", 1)[-1]
        if info.file_size > MAX_FILE_BYTES or total + info.file_size > MAX_TOTAL_BYTES:
            out.append((label, None, "Datei zu groß"))
            continue
        total += info.file_size
        with zf.open(info) as f:
            out.extend(_parse_file(label, f.read(MAX_FILE_BYTES + 1)))
    return out


def _parse_file(name, data):
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return [(name, None, "Keine UTF-8-Textdatei")]
    stripped = text.lstrip()
    # Älteres Format: eine JSON-Datei mit {"conv", "messages"} oder einer Liste davon
    if stripped.startswith("[") or (stripped.startswith("{") and "\n{" not in stripped.strip()):
        try:
            obj = json.loads(text)
        except ValueError:
            obj = None
        if obj is not None:
            items = obj if isinstance(obj, list) else [obj]
            convs = [(name, i["conv"], i["messages"]) for i in items
                     if isinstance(i, dict) and isinstance(i.get("conv"), dict) and isinstance(i.get("messages"), list)]
            if convs:
                return convs
            if not (isinstance(obj, dict) and obj.get("type") == "session"):
                return [(name, None, "Unbekanntes Format (kein llama.cpp-UI-Export)")]
    session, messages = None, []
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            return [(name, None, "Ungültige JSON-Zeile")]
        if not isinstance(obj, dict):
            continue
        if obj.get("type") == "session":
            session = obj
        elif obj.get("type") == "message" and isinstance(obj.get("message"), dict):
            messages.append(obj["message"])
    if session is None:
        return [(name, None, "Unbekanntes Format (keine Sitzungszeile)")]
    return [(name, session, messages)]


# --- Umwandeln ----------------------------------------------------------------------------------

def active_path(session, messages):
    """Nachrichten vom Anfang bis currNode (Fallback: jüngstes Blatt) in Reihenfolge."""
    by_id = {m.get("id"): m for m in messages if isinstance(m, dict) and m.get("id")}
    node = by_id.get(session.get("currNode"))
    if node is None:
        leaves = [m for m in by_id.values() if not m.get("children")]
        if not leaves:
            return []
        node = max(leaves, key=lambda m: m.get("timestamp") or 0)
    path, seen = [], set()
    while node is not None and node.get("id") not in seen:
        seen.add(node["id"])
        path.append(node)
        node = by_id.get(node.get("parent"))
    return path[::-1]


def _fence(text):
    """Code-Block, der auch Backticks im Inhalt übersteht."""
    text = str(text or "")
    longest = max((len(m) for m in re.findall(r"`+", text)), default=0)
    ticks = "`" * max(3, longest + 1)
    return f"{ticks}\n{text}\n{ticks}"


def _details(summary, body):
    return f"<details>\n<summary>{summary}</summary>\n\n{body}\n\n</details>"


def _pretty_args(raw):
    try:
        return json.dumps(json.loads(raw), indent=2, ensure_ascii=False)
    except (TypeError, ValueError):
        return str(raw or "")


def _tool_block(call, result):
    fn = call.get("function") or {}
    name = fn.get("name") or "tool"
    args = _pretty_args(fn.get("arguments"))
    if result is None:
        body = f"**Argumente:**\n\n{_fence(args)}\n\n_Kein Ergebnis im Export._"
        return _details(f"🔧 **{name}** ⚠️ (ohne Ergebnis)", body)
    body = f"**Argumente:**\n\n{_fence(args)}\n\n**Ergebnis:**\n\n{_fence(result)}"
    return _details(f"🔧 **{name}** ✅ ({len(result)} Zeichen)", body)


def _attachments(extra):
    parts = []
    for e in extra or []:
        if not isinstance(e, dict):
            continue
        label = e.get("name") or "Anhang"
        if e.get("type") == "TEXT" and isinstance(e.get("content"), str):
            parts.append(f"📎 **{label}**\n\n{_fence(e['content'])}")
        else:
            parts.append(f"📎 _{label} ({e.get('type') or 'Anhang'}, nicht übernommen)_")
    return parts


class _Turn:
    """Sammelt die Teile einer Jarvis-Antwort (Text, Tool-Blöcke, Denkprozess)."""

    def __init__(self):
        self.parts, self.reasoning, self.pending = [], [], []   # pending: offene Tool-Aufrufe

    def add_assistant(self, m):
        self.flush_tools()
        if (m.get("reasoningContent") or "").strip():
            self.reasoning.append(m["reasoningContent"].strip())
        if (m.get("content") or "").strip():
            self.parts.append(m["content"].strip())
        self.pending = [c for c in (m.get("toolCalls") or []) if isinstance(c, dict)]

    def add_tool(self, m):
        cid = m.get("toolCallId")
        for i, call in enumerate(self.pending):
            if call.get("id") == cid:
                self.parts.append(_tool_block(self.pending.pop(i), str(m.get("content") or "")))
                return
        self.parts.append(_tool_block({"function": {"name": "tool"}}, str(m.get("content") or "")))

    def flush_tools(self):
        self.parts.extend(_tool_block(c, None) for c in self.pending)
        self.pending = []

    def message(self):
        self.flush_tools()
        content = "\n\n".join(p for p in self.parts if p)
        if self.reasoning:
            content += ("\n\n" if content else "") + _details("🧠 Denkprozess (klicken zum Öffnen)",
                                                              "\n\n---\n\n".join(self.reasoning))
        return {"role": "assistant", "content": content} if content else None


def convert(session, messages):
    """llama.cpp-UI-Unterhaltung -> Jarvis-Chat {"meta", "messages"} (ohne Dateinamen)."""
    out, turn, model = [], None, ""

    def close():
        nonlocal turn
        if turn is not None:
            msg = turn.message()
            if msg:
                out.append(msg)
        turn = None

    path = active_path(session, messages)
    for m in path:
        role, mtype = m.get("role"), m.get("type")
        if mtype == "root" or role == "system":
            continue
        if mtype == "compaction":
            close()
            out.append({"role": "assistant", "content": "✂️ [ZUSAMMENFASSUNG]\n" + str(m.get("content") or "").strip()})
            continue
        if role == "user":
            close()
            parts = [str(m.get("content") or "").strip()] + _attachments(m.get("extra"))
            text = "\n\n".join(p for p in parts if p)
            if text:
                out.append({"role": "user", "content": text})
        elif role == "assistant":
            turn = turn or _Turn()
            turn.add_assistant(m)
            model = m.get("model") or model
        elif role == "tool":
            turn = turn or _Turn()
            turn.add_tool(m)
    close()

    times = [m.get("timestamp") for m in path if isinstance(m.get("timestamp"), (int, float))]
    created = _dt(min(times) if times else session.get("lastModified"))
    modified = session.get("lastModified") or (max(times) if times else None)
    meta = {
        "timestamp": created.strftime("%Y-%m-%d"),
        "model": model,
        "title": re.sub(r"\s+", " ", str(session.get("name") or "")).strip()[:120] or None,
        "source": {"app": SOURCE_APP, "conv_id": str(session.get("id") or ""),
                   "last_modified": modified, "count": len(out)},
    }
    if not meta["title"]:
        meta.pop("title")
    return {"meta": meta, "messages": out}, created


def _dt(ms):
    try:
        return datetime.datetime.fromtimestamp(float(ms) / 1000)
    except (TypeError, ValueError, OverflowError, OSError):
        return datetime.datetime.now()


def filename_for(created):
    return created.strftime("chat_%Y-%m-%d_%H-%M-%S.json")


# --- Für den RAG-Import: nur Text --------------------------------------------------------------

RAG_PROVIDER = "llama.cpp"


def is_llama_export(path):
    """True, wenn die Datei wie ein llama.cpp-UI-Export aussieht (nicht ChatGPT/Claude)."""
    lower = path.lower()
    if lower.endswith(".jsonl"):
        return True
    if lower.endswith(".zip"):
        try:
            with zipfile.ZipFile(path) as zf:
                names = [i.filename.rsplit("/", 1)[-1].lower() for i in zf.infolist() if not i.is_dir()]
        except zipfile.BadZipFile:
            return False
        return "conversations.json" not in names and any(n.endswith(".jsonl") for n in names)
    return False


def rag_conversations(name, data):
    """[{id, title, date, text}] wie beim ChatGPT-/Claude-Import, plus Zahl der unlesbaren Dateien.

    Text = sichtbarer Verlauf als 'User: …' / 'Assistant: …', ohne Tool-Ausgaben und Denkprozess
    (die würden die semantische Suche mit Code- und Logtext verwässern).
    """
    convs, failed = [], 0
    for _, session, messages in read_conversations(name, data):
        if session is None:
            failed += 1
            continue
        lines, times = [], []
        for m in active_path(session, messages):
            if isinstance(m.get("timestamp"), (int, float)):
                times.append(m["timestamp"])
            if m.get("type") != "text" or m.get("role") not in ("user", "assistant"):
                continue
            txt = str(m.get("content") or "").strip()
            if txt:
                lines.append(("User" if m["role"] == "user" else "Assistant") + ": " + txt)
        convs.append({"id": str(session.get("id") or session.get("name") or ""),
                      "title": str(session.get("name") or "").strip() or "Ohne Titel",
                      "date": _dt(min(times) if times else session.get("lastModified")).strftime("%Y-%m-%d"),
                      "text": "\n\n".join(lines)})
    return convs, failed
