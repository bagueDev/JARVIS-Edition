#!/usr/bin/env python3
"""Einmalige Migration: überträgt chroma_db/rag_collection nach chroma_db/rag_v2 (Cosine-Abstand).

- Alle Chunks werden mit nomic-embed-text (Ollama) neu eingebettet (die alten enthielten teils Nullvektoren).
- Doppelte Chunks (gleicher Text) werden übersprungen, Dateien unter backup/ werden ausgelassen.
- Die alte Collection bleibt unverändert (Backup).
- Jarvis-Server vorher stoppen (ChromaDB ist nicht für mehrere Prozesse gedacht). Ollama muss laufen.

Aufruf:  .venv/bin/python legacy/migrate_rag.py [--dry-run] [--base ORDNER]
"""
import argparse, os
import chromadb, requests

ap = argparse.ArgumentParser()
ap.add_argument("--dry-run", action="store_true")
ap.add_argument("--base", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # Projektordner (Skript liegt in legacy/)
ap.add_argument("--model", default="nomic-embed-text")
a = ap.parse_args()

def embed(text):
    r = requests.post("http://127.0.0.1:11434/api/embeddings", json={"model": a.model, "prompt": text}, timeout=120)
    r.raise_for_status()
    e = r.json().get("embedding")
    if not e or not any(e):
        raise RuntimeError("leeres Embedding")
    return e

client = chromadb.PersistentClient(path=os.path.join(a.base, "chroma_db"))
old = client.get_collection("rag_collection")
data = old.get(include=["documents", "metadatas"])
target = client.get_or_create_collection("rag_v2", metadata={"hnsw:space": "cosine"})
have = set(target.get(include=["documents"])["documents"])
print(f"Quelle: {len(data['ids'])} Chunks, rag_v2 enthält bereits {len(have)}")

added = dup = backup = failed = 0
for cid, doc, meta in zip(data["ids"], data["documents"], data["metadatas"]):
    meta = dict(meta or {})
    if not doc or not doc.strip():
        continue
    if any(str(meta.get(k, "")).replace("\\", "/").startswith("backup/") for k in ("name", "file", "source")):
        backup += 1; continue
    if doc in have:
        dup += 1; continue
    if a.dry_run:
        added += 1; have.add(doc); continue
    try:
        target.add(ids=[cid], embeddings=[embed(doc[:2000])], documents=[doc], metadatas=[meta])
        added += 1; have.add(doc)
    except Exception as ex:
        failed += 1; print(f"  ✗ {cid}: {ex}")
    if added and added % 50 == 0:
        print(f"  ... {added}")
print(f"Fertig{' (dry-run)' if a.dry_run else ''}: {added} übernommen, {dup} Duplikate, {backup} aus backup/, {failed} Fehler. rag_v2: {target.count()}")
