#!/usr/bin/env python3
"""Einmalige Migration: führt die Skills aus chroma_db/jarvis_skills (Jarvis-Chat) und
.chroma/jarvis_skills (MCP) in die gemeinsame Collection chroma_db/skills_v2 zusammen.

- Embeddings: nomic-embed-text (Ollama), Cosine-Abstand. Gleiche IDs werden nur einmal übernommen.
- Die alten Collections bleiben unverändert (Backup).
- Jarvis-Server vorher stoppen (ChromaDB ist nicht für mehrere Prozesse gedacht). Ollama muss laufen.

Aufruf:  .venv/bin/python legacy/migrate_skills.py [--dry-run] [--base ORDNER]
"""
import argparse, json, os
import chromadb, requests

ap = argparse.ArgumentParser()
ap.add_argument("--dry-run", action="store_true")
ap.add_argument("--base", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # Projektordner (Skript liegt in legacy/)
ap.add_argument("--model", default="nomic-embed-text")
a = ap.parse_args()

def embed_text(document, meta):  # identisch zu LLMBackend._skill_embed_text
    parts = []
    try:
        d = json.loads(document)
        if isinstance(d, dict):
            parts += [str(d.get("name", "")), str(d.get("description", ""))]
    except Exception:
        parts.append(str(document)[:400])
    meta = meta or {}
    parts += [str(meta.get(k, "")) for k in ("name", "keyword", "keywords", "description", "tool")]
    return " ".join(p for p in parts if p).strip()[:1500] or "skill"

def embed(text):
    r = requests.post("http://127.0.0.1:11434/api/embeddings", json={"model": a.model, "prompt": text}, timeout=60)
    r.raise_for_status()
    e = r.json().get("embedding")
    if not e or not any(e):
        raise RuntimeError("leeres Embedding")
    return e

def load(path):
    try:
        r = chromadb.PersistentClient(path=path).get_collection("jarvis_skills").get(include=["documents", "metadatas"])
        return list(zip(r["ids"], r["documents"], r["metadatas"]))
    except Exception as ex:
        print(f"  (übersprungen: {path}: {ex})"); return []

chat_path = os.path.join(a.base, "chroma_db")
sources = [("Chat", load(chat_path)), ("MCP", load(os.path.join(a.base, ".chroma")))]
for n, items in sources:
    print(f"{n}: {len(items)} Skills")

target = chromadb.PersistentClient(path=chat_path).get_or_create_collection("skills_v2", metadata={"hnsw:space": "cosine"})
have = set(target.get()["ids"])
added = skipped = failed = 0
for n, items in sources:
    for sid, doc, meta in items:
        if sid in have or not doc:
            skipped += 1; continue
        meta = dict(meta or {}) or {"migrated_from": n}
        if a.dry_run:
            added += 1; have.add(sid); continue
        try:
            target.add(ids=[sid], embeddings=[embed(embed_text(doc, meta))], documents=[doc], metadatas=[meta])
            added += 1; have.add(sid)
        except Exception as ex:
            failed += 1; print(f"  ✗ {sid}: {ex}")
print(f"Fertig{' (dry-run)' if a.dry_run else ''}: {added} übernommen, {skipped} übersprungen, {failed} Fehler. skills_v2: {target.count()}")
