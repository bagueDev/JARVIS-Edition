#!/bin/bash
# Jarvis Edition - Starte Server + App (ohne Modell)
# Usage: ./start.sh
# Das Modell wird anschließend über das UI geladen (Setup-Tab -> Modell starten).

cd "$(dirname "$(readlink -f "$0")")"

# Hinweis: Der MCP-Server wird hier bewusst NICHT gestartet. Er wird bei Bedarf im Jarvis-UI
# gestartet (Tab MCP -> Starten), z. B. für die llama.cpp WebUI.

# Ollama starten (liefert die Embeddings für RAG/Gedächtnis: nomic-embed-text)
echo "🧠 Starte Ollama (Embeddings)..."
if ! command -v ollama >/dev/null 2>&1; then
    echo "⚠️  Ollama ist nicht installiert - RAG/Gedächtnis funktionieren ohne Embeddings nicht."
elif curl -s -o /dev/null "http://127.0.0.1:11434/api/tags" 2>/dev/null; then
    echo "✅ Ollama läuft bereits auf Port 11434"
else
    nohup ollama serve > ollama.log 2>&1 &
    OLLAMA_OK=0
    for i in {1..15}; do
        if curl -s -o /dev/null "http://127.0.0.1:11434/api/tags" 2>/dev/null; then
            OLLAMA_OK=1
            break
        fi
        sleep 1
    done
    if [ "$OLLAMA_OK" = "1" ]; then
        echo "✅ Ollama bereit auf http://127.0.0.1:11434"
    else
        echo "⚠️  Ollama startete nicht (Log: ollama.log)"
    fi
fi
if curl -s "http://127.0.0.1:11434/api/tags" 2>/dev/null | grep -q '"nomic-embed-text'; then
    echo "✅ Embedding-Modell nomic-embed-text vorhanden"
elif curl -s -o /dev/null "http://127.0.0.1:11434/api/tags" 2>/dev/null; then
    echo "⚠️  Embedding-Modell fehlt - bitte einmalig ausführen: ollama pull nomic-embed-text"
fi

echo ""
echo "🚀 Starte Jarvis UI..."
echo "📍 Öffne: http://localhost:7860"
echo "ℹ️  Kein Modell geladen - Modell bitte im UI auswählen und starten."
echo "=============================================="

source .venv/bin/activate
python server.py
