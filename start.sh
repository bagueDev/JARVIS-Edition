#!/bin/bash
# Jarvis Edition - Starte Server + App (ohne Modell)
# Usage: ./start.sh
# Das Modell wird anschließend über das UI geladen (Setup-Tab -> Modell starten).

cd /media/bauedev/System2/Jarvis\ Edition

# MCP-Server starten (wird sonst von der llama.cpp WebUI als localhost-MCP benötigt)
echo "🖥️  Starte MCP-Server..."
if ss -tln 2>/dev/null | grep -q ':8000 '; then
    echo "✅ MCP-Server läuft bereits auf Port 8000"
else
    .venv/bin/python mcp_server.py > mcp_server.log 2>&1 &
    MCP_OK=0
    for i in {1..15}; do
        if curl -s -o /dev/null "http://127.0.0.1:8000/mcp" 2>/dev/null; then
            MCP_OK=1
            break
        fi
        sleep 1
    done
    if [ "$MCP_OK" = "1" ]; then
        echo "✅ MCP-Server bereit auf http://127.0.0.1:8000/mcp"
    else
        echo "⚠️  MCP-Server startete nicht (Log: mcp_server.log)"
    fi
fi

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
