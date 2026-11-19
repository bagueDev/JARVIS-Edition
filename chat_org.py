"""Chats organisieren: Prioritaet, eigene Tags, Anheften, Archivieren, Tag-Vorschlaege per LLM.

Alles liegt im ``meta``-Block der Chat-JSON-Datei (kein Zusatzspeicher):
    "meta": {..., "priority": "high"|"medium"|"low", "tags": ["code", ...],
             "pinned": true, "archived": true}
Fehlende Felder bedeuten: keine Prioritaet, keine Tags, nicht angeheftet, nicht archiviert.
"""
import json
import re

PRIORITIES = ("high", "medium", "low")
ORG_KEYS = ("priority", "tags", "pinned", "archived")
MAX_TAGS = 10
MAX_TAG_LEN = 30
SUGGEST_MAX = 4


def clean_tag(tag):
    """Kleinschreibung, Leerraum zu einem Bindestrich, ohne Sonderzeichen am Rand; '' wenn unbrauchbar."""
    t = re.sub(r"\s+", "-", str(tag or "").strip().lower().lstrip("#"))
    t = re.sub(r"[^\w\-äöüß.+]", "", t).strip("-.")
    return t[:MAX_TAG_LEN]


def clean_tags(tags):
    out = []
    for t in tags or []:
        c = clean_tag(t)
        if c and c not in out:
            out.append(c)
    return out[:MAX_TAGS]


def org_fields(meta):
    """Organisationsfelder fuer die UI, immer vollstaendig."""
    meta = meta or {}
    prio = meta.get("priority")
    return {
        "priority": prio if prio in PRIORITIES else None,
        "tags": clean_tags(meta.get("tags")),
        "pinned": bool(meta.get("pinned")),
        "archived": bool(meta.get("archived")),
    }


def apply_changes(meta, changes):
    """Aenderungen auf einen meta-Block anwenden. Gibt den neuen Block zurueck.

    changes (alles optional):
      priority: "high"|"medium"|"low"|None   (None/"" = entfernen)
      tags: [...]           ersetzt alle Tags
      add_tags / remove_tags: [...]
      pinned / archived: bool
    """
    meta = dict(meta or {})
    if "priority" in changes:
        p = changes["priority"]
        if p in PRIORITIES:
            meta["priority"] = p
        elif p in (None, "", "none"):
            meta.pop("priority", None)
        else:
            raise ValueError(f"Unbekannte Priorität: {p}")
    tags = clean_tags(meta.get("tags"))
    if "tags" in changes:
        tags = clean_tags(changes["tags"])
    for t in clean_tags(changes.get("add_tags")):
        if t not in tags:
            tags.append(t)
    remove = set(clean_tags(changes.get("remove_tags")))
    tags = [t for t in tags if t not in remove][:MAX_TAGS]
    if tags:
        meta["tags"] = tags
    else:
        meta.pop("tags", None)
    for key in ("pinned", "archived"):
        if key in changes:
            if changes[key]:
                meta[key] = True
            else:
                meta.pop(key, None)
    return meta


def preserved(old_meta):
    """Felder, die beim erneuten Speichern eines Chats erhalten bleiben muessen (inkl. Import-Herkunft)."""
    return {k: v for k, v in (old_meta or {}).items() if k in ORG_KEYS + ("source",)}


# --- Tag-Vorschlaege -------------------------------------------------------------------------

def _text(content):
    if isinstance(content, list):
        return " ".join(i.get("text", "") for i in content if isinstance(i, dict) and i.get("type") == "text")
    return str(content or "")


def suggest_prompt(title, messages, existing_tags, limit=2500):
    """Kurzer Prompt aus Titel + Anfang des Gespraechs. Vorhandene Tags werden bevorzugt."""
    parts, used = [], 0
    for m in messages or []:
        if not isinstance(m, dict) or m.get("role") not in ("user", "assistant"):
            continue
        t = re.sub(r"\s+", " ", _text(m.get("content"))).strip()
        if not t:
            continue
        t = f"{m['role']}: {t[:600]}"
        if used + len(t) > limit:
            break
        parts.append(t)
        used += len(t)
    known = ", ".join(existing_tags[:40]) if existing_tags else "(noch keine)"
    return (
        "Ordne den folgenden Chat mit 1 bis 3 kurzen Tags ein (Themen wie code, recherche, privat, "
        "linux, jarvis-dev). Nutze nach Möglichkeit bereits vorhandene Tags.\n"
        f"Vorhandene Tags: {known}\n\n"
        f"Titel: {title}\n{chr(10).join(parts)}\n\n"
        'Antworte NUR mit einem JSON-Array, z. B. ["code", "linux"].'
    )


def parse_suggestion(text):
    """Tags aus der LLM-Antwort holen (JSON-Array, sonst kommagetrennt); Denk-Bloecke ignorieren."""
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    text = re.sub(r"^.*</think>", "", text, flags=re.S).strip()
    for m in re.finditer(r"\[[^\[\]]*\]", text):
        try:
            data = json.loads(m.group(0))
        except ValueError:
            continue
        if isinstance(data, list):
            return clean_tags(str(x) for x in data)[:SUGGEST_MAX]
    line = text.strip().splitlines()[-1] if text.strip() else ""
    words = [w for w in re.split(r"[,;]", line) if 0 < len(w.split()) <= 3]
    return clean_tags(words)[:SUGGEST_MAX]
