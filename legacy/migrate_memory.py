#!/usr/bin/env python3
"""Einmalige Migration: führt das Gedächtnis aus chroma_db/memory_collection (Jarvis-Chat)
und .chroma/jarvis_memory (MCP) in die gemeinsame Collection chroma_db/memory_v2 zusammen.

- Alle Einträge werden mit nomic-embed-text (Ollama) neu eingebettet, Duplikate (gleicher Text) übersprungen.
- Die alten Collections bleiben unverändert (Backup).
- Jarvis-Server vorher stoppen (ChromaDB ist nicht für mehrere Prozesse gedacht). Ollama muss laufen.

Aufruf:  .venv/bin/python legacy/migrate_memory.py [--dry-run] [--base ORDNER]
"""
import argparse, os, sys, datetime
import chromadb, requests

ap = argparse.ArgumentParser()
ap.add_argument("--dry-run", action="store_true")
ap.add_argument("--base", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # Projektordner (Skript liegt in legacy/)
ap.add_argument("--model", default="nomic-embed-text")
a = ap.parse_args()

def embed(text):
    r = requests.post("http://127.0.0.1:11434/api/embeddings", json={"model": a.model, "prompt": text}, timeout=60)
    r.raise_for_status()
    e = r.json().get("embedding")
    if not e or not any(e):
        raise RuntimeError("leeres Embedding")
    return e

def load(path, name):
    try:
        col = chromadb.PersistentClient(path=path).get_collection(name)
    except Exception as ex:
        print(f"  (übersprungen: {name} in {path}: {ex})"); return []
    r = col.get(include=["documents", "metadatas"])
    return [(i, d, m or {}) for i, d, m in zip(r["ids"], r["documents"], r["metadatas"]) if d and d.strip()]

chat_path = os.path.join(a.base, "chroma_db")
src = [("Chat", load(chat_path, "memory_collection")),
       ("MCP", load(os.path.join(a.base, ".chroma"), "jarvis_memory"))]
for n, items in src:
    print(f"{n}: {len(items)} Einträge")

target = chromadb.PersistentClient(path=chat_path).get_or_create_collection("memory_v2", metadata={"hnsw:space": "cosine"})
have = set(target.get(include=["documents"])["documents"])
added = skipped = failed = 0
for n, items in src:
    for mid, doc, meta in items:
        if doc in have:
            skipped += 1; continue
        meta = dict(meta); meta.setdefault("type", "fact"); meta.setdefault("importance", "normal")
        meta.setdefault("source", "user"); meta["migrated_from"] = n
        meta.setdefault("timestamp", datetime.datetime.now().isoformat())
        if a.dry_run:
            added += 1; have.add(doc); continue
        try:
            target.add(ids=[mid], embeddings=[embed(doc)], documents=[doc], metadatas=[meta])
            added += 1; have.add(doc)
        except Exception as ex:
            failed += 1; print(f"  ✗ {mid}: {ex}")
print(f"Fertig{' (dry-run)' if a.dry_run else ''}: {added} übernommen, {skipped} Duplikate, {failed} Fehler. memory_v2: {target.count()}")
