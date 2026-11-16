# legacy/

Nicht mehr gepflegte Dateien, die Jarvis im Normalbetrieb nicht braucht:

- `migrate_memory.py`, `migrate_rag.py`, `migrate_skills.py` – einmalige Migrationen alter Datenbestände (vor Version 3.0) in die gemeinsamen Collections `memory_v2`, `rag_v2` und `skills_v2`. Nur nötig, wenn du noch Daten aus einer Version vor 3.0 hast. Aufruf aus dem Projektordner, z. B. `.venv/bin/python legacy/migrate_rag.py --dry-run`; Jarvis vorher stoppen, Ollama muss laufen.
- `add_frontend_skill.py` – alter Einmal-Import des Skills `frontend-design` in die früheren Collections (`jarvis_skills`). Veraltet, seit Skills in `skills_v2` liegen.
- `Benutzerhandbuch V3.0.html` – alte HTML-Fassung des Handbuchs, ersetzt durch `Handbuch.md`.
