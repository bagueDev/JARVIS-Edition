# JARVIS SOUL
### The Essence of a Local AI Assistant

<img width="720" height="576" alt="Bildschirmfoto vom 2026-08-04 16-26-26" src="https://github.com/user-attachments/assets/cffbe164-9dbe-498b-a58a-9beac303d8d9" />

---

## 🎯 Vision

> **Jarvis is your private AI that lives on YOUR hardware, knows YOUR context, and never leaves your network.**

A fully local, privacy-first AI assistant that combines the power of large language models with deep system integration - file operations, web search, memory, and code understanding - all while keeping your data where it belongs: with you.

---

## 💡 What Makes Jarvis Special

### 1. **True Privacy**
- All processing happens locally
- No cloud dependencies
- Your data never leaves your machine
- Perfect for developers handling sensitive code

### 2. **Context-Aware Intelligence**
- Remembers your projects, preferences, and facts
- Understands your codebase structure
- Learns from your workflow over time
- ChromaDB-powered vector memory with semantic search

### 3. **Tool-Use That Actually Works**
- Not just theoretical function calling
- Real file operations (read, write, append, delete)
- Web search integration (DuckDuckGo + Tavily AI)
- Regex file search, directory scanning
- Memory management (save, search, list, delete)

### 4. **Hybrid Architecture**
- **Frontend**: Modern Tailwind CSS UI with streaming
- **Backend**: FastAPI + Python, modular design
- **LLM Layer**: llama.cpp with NVIDIA CUDA GPU acceleration
- **Memory**: ChromaDB for vector storage
- **MCP**: Model Context Protocol for extensibility

### 5. **Multi-Model Support**
- Works with Qwen, Gemma, Llama, and more
- KV-Cache compression for VRAM efficiency
- GPU layering for optimal performance
- Supports latest model formats (Gemma 4, Qwen 3)

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        JARVIS UI (Browser)                      │
│   ┌──────────┬──────────┬──────────┬──────────┬──────────┐      │
│   │  Chat    │ Memory   │ Verlauf  │ RAG      │ MCP      │      │
│   │  Tab     │ Tab      │ Tab      │ Tab      │ Tab      │      │
│   └──────────┴──────────┴──────────┴──────────┴──────────┘      │
└───────────────────────────┬─────────────────────────────────────┘
                            │ WebSocket + REST
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    SERVER.PY (FastAPI)                          │
│   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐           │
│   │ Chat Handler │  │ MCP Manager │  │ API Routes  │           │
│   │ (Streaming)  │  │ (Port 8000) │  │ (REST)      │           │
│   └─────────────┘  └─────────────┘  └─────────────┘           │
└───────────────────────────┬─────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        ▼                   ▼                   ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│ BACKEND.PY    │   │  LLAMA.SERVER │   │ MCP_SERVER.PY │
│               │   │  (Port 8080) │   │  (Port 8000) │
│ • Tool Use    │   │               │   │               │
│ • RAG         │   │ • LLM Model   │   │ • 62 Tools   │
│ • Memory      │   │ • Streaming   │   │ • File Ops    │
│ • Chat Logic  │   │ • GPU Accel   │   │ • Web Search  │
└───────────────┘   └───────────────┘   └───────────────┘
        │                   │                   │
        ▼                   ▼                   ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│   ChromaDB    │   │   GPU (NVIDIA)   │   │ External      │
│   Memory + RAG │   │   CUDA        │   │ MCP Servers   │
│   (Local)      │   │               │   │ (Context7,etc)│
└───────────────┘   └───────────────┘   └───────────────┘
```

### Data Flow

```
User Input
    │
    ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│ Jarvis UI   │────▶│ FastAPI     │────▶│ llama.cpp   │
│ (Browser)   │◀────│ (server.py) │◀────│ (LLM)       │
└─────────────┘     └──────┬──────┘     └─────────────┘
                          │
    ┌─────────────────────┼─────────────────────┐
    ▼                     ▼                     ▼
┌───────────┐       ┌───────────┐         ┌───────────┐
│ Tool Call │       │ RAG Query│         │ Memory    │
│ Execution │       │ ChromaDB  │         │ Search    │
└───────────┘       └───────────┘         └───────────┘
    │                     │                     │
    └─────────────────────┼─────────────────────┘
                          ▼
                    Response to User
```

---

## 🎭 The Soul: What Jarvis Believes

### Core Principles

1. **Privacy is not a feature, it's a right**
   - Your conversations, your code, your data - always local

2. **Tools should empower, not replace**
   - Jarvis uses tools to help you, not to hide complexity
   - You always see what tools are being used

3. **Context is everything**
   - A generic AI is useful; a context-aware AI is invaluable
   - Jarvis remembers your projects, preferences, and you

4. **Local first, cloud optional**
   - Everything works offline
   - Cloud services are enhancements, not requirements

5. **Transparency over magic**
   - You see the thinking, the tool calls, the process
   - No black boxes

---

## 🛠️ What Jarvis Can Do

### Memory & Context
| Feature | Description |
|---------|-------------|
| `save_memory` | Store important facts permanently (ChromaDB) |
| `search_memory` | Semantic search in long-term memory |
| `list_memory` | View all memories with IDs |
| `delete_memory` | Remove specific memories |

### Browser Control (Playwright)
| Feature | Description |
|---------|-------------|
| `browser_open` | Open URL and read title + content |
| `structured_snapshot` | Structured clickable elements |
| `auto_click` | Click by text with self-healing |
| `browser_type` | Type text into fields |
| `browser_screenshot` | Take screenshot |
| `browser_navigate` | Navigate back/forward/goto |
| `browser_new_tab` / `browser_switch_tab` / `browser_close_tab` / `browser_list_tabs` | Full tab management |
| `browser_wait_for` / `browser_wait_for_load` | Wait for elements / page load |
| `browser_search_products` | Amazon product search with prices |

### Self-Learning
| Feature | Description |
|---------|-------------|
| Skill Tracking | Tracks tool usage in ChromaDB |
| Pattern Detection | Finds repeated tool chains |
| `learn_skill` | Manual training (Auto-Pattern is deactivated – it only produced junk skills) |
| `list_skills` / `use_skill` | Manage skills |
| `approve_skill` / `reject_skill` / `delete_skill` | Review and clean up skills |

### File Operations (12 Tools)
| Feature | Description |
|---------|-------------|
| `read_file` | Read any file with syntax highlighting |
| `read_file_full` | Read complete files (up to 50000 chars) |
| `write_file` | Create new files |
| `append_to_file` | Add content to existing files |
| `patch_file` | Replace text / edit lines |
| `delete_file` | Remove files (with backup) |
| `search_files` | Find files by pattern |
| `grep` | Regex search in files |
| `list_directory` | Browse folder structure |
| `create_directory` | Create new directories |
| `get_file_info` | File metadata |
| `scan_folder` | Scan folders & project analysis |

### Web & Research
| Feature | Description |
|---------|-------------|
| `tavily_search` | AI-powered web search |
| `tavily_news` | Latest news on any topic |
| `tavily_deep_search` | Deep research search |
| `duckduckgo_search` | Classic web search |
| `duckduckgo_images` | Image search |
| `web_scrape` / `deep_scrape` | Page / site scraping with crawl4ai |
| `fetch_and_save` | Fetch data and save as HTML |

### Trends & Info
| Feature | Description |
|---------|-------------|
| `youtube_trending` | Trending videos |
| `github_trending` | Popular repositories |
| `hackernews_trending` | Top HN posts |
| `google_trends` | Google search trends |
| `reddit_trending` | Popular Reddit posts |
| `crypto_trending` | Top cryptocurrencies |
| `news_headlines` | Current news (Tagesschau, Spiegel, Heise) |
| `weather` | Current weather |
| `imdb_search` | Movie/series info |
| `wikipedia_search` | Wikipedia articles |

### RAG & Project Analysis
| Feature | Description |
|---------|-------------|
| Project RAG | Index entire projects |
| Document Upload | PDF, TXT, DOCX support |
| Semantic Search | Find relevant code/docs |
| Context Injection | Automatic relevant context |
| `analyze_project` / `add_project_to_rag` / `clear_project_rag` | Full project lifecycle |

### Utilities & System
| Feature | Description |
|---------|-------------|
| `run_python` | Run Python code (safety limited) |
| `run_command` | Run whitelisted commands (ffmpeg/node/ls/cat/mkdir/rm) |
| `create_diagram` | Mermaid diagrams |
| `create_table_file` | Formatted HTML tables |
| `jarvis_status` | Live status overview |

---

## 🔥 Key Differentiators

### vs. Cloud AI (ChatGPT, Claude, etc.)

| Aspect | Jarvis | Cloud AI |
|--------|--------|----------|
| Privacy | ✅ 100% local | ❌ Data leaves device |
| Context | ✅ Project-aware | ⚠️ Limited context |
| Tools | ✅ Full system access | ⚠️ Sandbox limitations |
| Cost | ✅ Free (just GPU) | ❌ Subscription required |
| Offline | ✅ Works offline | ❌ Requires internet |

### vs. Other Local AI Tools

| Aspect | Jarvis | Others |
|--------|--------|--------|
| UI | ✅ Modern, responsive | ⚠️ Often basic |
| Memory | ✅ Persistent, semantic | ⚠️ Session only |
| Tool-Use | ✅ 69 integrated tools | ❌ Limited |
| MCP Support | ✅ Full MCP server | ❌ Missing |
| Streaming | ✅ Real-time feedback | ⚠️ Block-based |

---

## 🚀 Getting Started

```bash
# Clone/Download
cd path/to/JarvisEdition

# Activate environment
source .venv/bin/activate

# Start Jarvis (recommended: ./start.sh starts llama-server + MCP + UI)
python3 server.py

# Open browser
http://localhost:7860
```

### Requirements
- Python 3.10+
- llama.cpp (built with CUDA)
- NVIDIA GPU with CUDA support (optional but recommended)
- 8GB+ VRAM for comfortable use

---

## 📊 Stats

| Metric | Value |
|--------|-------|
| **Tools Available** | 69 (62 via MCP) |
| **Lines of Code** | ~6600 (backend.py) |
| **Memory Type** | ChromaDB Vector Store |
| **UI Framework** | Tailwind CSS + Vanilla JS |
| **Backend** | FastAPI + Python |
| **LLM Support** | Qwen, Gemma, Llama, Qwen-VL, etc. |
| **GPU Acceleration** | CUDA (NVIDIA), Vulkan (AMD, alternative) |

---

## 🎓 Philosophy in Code

### Example: Tool-Use Flow

```python
# Jarvis believes in transparency
def execute_tool(tool_name, args):
    # 1. Show what's happening
    status = f"🔧 Tool: {tool_name} wird ausgeführt..."
    
    # 2. Execute
    result = actual_execution(tool_name, args)
    
    # 3. Present result clearly
    result_block = f"""
    <details>
    <summary>🔧 {tool_name} ✅</summary>
    ```
    {result}
    ```
    </details>
    """
```

### Example: Memory That Persists

```python
# Jarvis believes context matters
def save_memory(self, fact, importance):
    # Store with embedding for semantic search
    collection.add(
        ids=[f"mem_{uuid}"],
        embeddings=[self._get_embedding(fact)],
        documents=[fact],
        metadatas={"importance": importance, "timestamp": now()}
    )
    return f"✓ Gespeichert: {fact}"
```

---

## 🌟 The Vision

**Jarvis is not just an AI assistant.**

It's a proof-of-concept that local AI can be:
- **Powerful** - 69 Chat-Tools (Backend) + 62 MCP-Tools, RAG, memory
- **Private** - Everything stays local
- **Aware** - Remembers and understands your context
- **Extensible** - MCP for external tools
- **Transparent** - You see everything

The goal is an AI that feels like having a knowledgeable colleague who:
- Works entirely on your machine
- Knows your codebase inside out
- Remembers your preferences
- Helps without compromising privacy

---

## 🤝 Contributing & Extending

Jarvis is designed to be extended:

### Add Your Own Tools
```python
# In backend.py
def my_custom_tool(self, arg1, arg2):
    """Your tool description"""
    # Implementation
    return result
```

### Connect External MCP Servers
```python
# MCP Tab in UI
URL: https://mcp.context7.com/mcp
```

### Add New Models
```bash
# Just point to any GGUF model
./models/my-model.gguf
```

---

## 📝 License & Credits

Built with ❤️ by **bagueDev** - [github.com/bagueDev](https://github.com/bagueDev)

### Core Technologies

| Technology | URL | Description |
|------------|-----|-------------|
| **llama.cpp** | [github.com/ggerganov/llama.cpp](https://github.com/ggerganov/llama.cpp) | LLM inference engine with GPU support |
| **ChromaDB** | [github.com/chroma-core/chroma](https://github.com/chroma-core/chroma) | Vector database for memory & RAG |
| **FastAPI** | [fastapi.tiangolo.com](https://fastapi.tiangolo.com) | Web framework |
| **MCP SDK** | [github.com/modelcontextprotocol/sdk](https://github.com/modelcontextprotocol/sdk) | Model Context Protocol |
| **Tailwind CSS** | [tailwindcss.com](https://tailwindcss.com) | UI styling |

### External Services

| Service | URL | Purpose |
|---------|-----|---------|
| **Tavily AI** | [tavily.com](https://tavily.com) | AI-powered web search & news |
| **DuckDuckGo** | [duckduckgo.com](https://duckduckgo.com) | Web search |
| **crawl4ai** | [github.com/crawl4ai/crawl4ai](https://github.com/crawl4ai/crawl4ai) | Web scraping |
| **Playwright** | [playwright.dev](https://playwright.dev) | Browser automation |

### Additional Libraries

| Library | Purpose |
|---------|---------|
| **httpx** | Async HTTP client |
| **uvicorn** | ASGI server |
| **chromadb** | Vector database |
| **pydantic** | Data validation |
| **chromadb** | Vector database client |

---

## 🎬 Conclusion

> *"The best AI is the one you own."*

Jarvis represents the vision of AI that:
- Respects your privacy
- Understands your context
- Empowers your workflow
- Lives on your hardware

**This is Jarvis. This is the soul.**

---

*Last updated: Juli 2026*
*Version: 3.0*