#!/usr/bin/env python3
"""
Add frontend-design skill to BOTH Jarvis ChromaDB instances:
1. .chroma/ (used by MCP Server - mcp_server.py)
2. chroma_db/ (used by Jarvis Chat - backend.py)
"""
import sys
import os
import json
from datetime import datetime

# Add project to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import chromadb
    from chromadb.utils import embedding_functions
except ImportError:
    print("Error: chromadb not found. Run: pip install chromadb")
    sys.exit(1)

def add_skill_to_collection(client, collection_name="jarvis_skills"):
    """Add the frontend-design skill to a given ChromaDB collection."""
    
    # Get or create skills collection
    try:
        collection = client.get_collection(collection_name)
    except:
        try:
            collection = client.create_collection(collection_name)
            print(f"  Created new collection '{collection_name}'")
        except Exception as e:
            print(f"  Error creating collection: {e}")
            return False
    
    # Skill definition with frontend-design principles
    skill_name = "frontend-design"
    skill_description = "Create distinctive, production-grade frontend interfaces with unique aesthetics. Avoids generic AI designs."
    
    # Keywords for matching user prompts
    keywords = "build a site,create webpage,design page,frontend,landing page,build website,create site,web design,UI design,frontend design"
    
    # Tool to execute (write_file for creating HTML/CSS/JS files)
    tool_name = "write_file"
    
    # Arguments template - this is the key part that encodes the design principles
    args_template = json.dumps({
        "prompt": """Create a distinctive frontend design with these principles:

1. TYPOGRAPHY: Use unique font pairings via Google Fonts (Orbitron/Rajdhani for techy, Playfair Display/Montserrat for luxury, Space Mono/Inter for minimalist). NEVER use generic fonts like Arial or default system fonts.

2. COLOR & THEME: Commit to a cohesive aesthetic. Use CSS variables for consistency:
   :root {
     --primary: #YOUR_COLOR;
     --accent: #ACCENT_COLOR;
     --bg: #BACKGROUND;
     --text: #TEXT_COLOR;
   }
   Dominant colors with sharp accents outperform timid, evenly-distributed palettes.

3. MOTION: Use high-impact animations (not just micro-interactions):
   - Staggered reveals on page load (animation-delay)
   - Scroll-triggered animations
   - Gradient animations (background-position shifts)
   - CSS-only solutions preferred for HTML.

4. BACKGROUNDS & VISUAL DETAILS: Create atmosphere with:
   - Gradient meshes or noise textures
   - Geometric patterns or layered transparencies
   - Dramatic shadows and decorative borders
   - Custom cursors and grain overlays
   - NO solid gray backgrounds (avoid gray-900/gray-800 patterns)

5. SPATIAL COMPOSITION: Use asymmetry and grid-breaking elements. Avoid centered, balanced layouts.

6. MEMORABLE VISUAL MOTIF: Every design needs one unforgettable element.

Always generate working code (HTML/CSS/JS or React/Vue as requested) that is production-ready with exceptional attention to aesthetic details.""",
        "filename": "OUTPUT_FILE_PLACEHOLDER"
    })
    
    # Skill data as JSON string (for documents field) AND as dict (for metadatas field)
    skill_data = {
        "name": skill_name,
        "description": skill_description,
        "tool": tool_name,
        "args": args_template,
        "keywords": keywords,
        "success_count": 1,
        "last_tool": tool_name,
        "created_at": datetime.now().isoformat()
    }
    
    # Create embedding for the skill (using the keywords + description)
    embedding_text = f"{skill_name} {skill_description} {keywords}"
    
    # Check if skill already exists
    try:
        existing = collection.get(where={"name": skill_name})
        if existing and len(existing['ids']) > 0:
            print(f"  Skill '{skill_name}' already exists. Updating...")
            collection.update(
                ids=[existing['ids'][0]],
                documents=[json.dumps(skill_data)],  # Store dict as JSON string in documents
                metadatas=[skill_data]  # Store dict in metadatas
            )
        else:
            print(f"  Adding skill '{skill_name}'...")
            collection.add(
                ids=[f"skill_{skill_name}"],
                documents=[json.dumps(skill_data)],  # Store dict as JSON string in documents
                metadatas=[skill_data]  # Store dict in metadatas
            )
        print(f"  ✓ Skill added to {collection_name}!")
        return True
    except Exception as e:
        print(f"  Error: {e}")
        return False

def add_frontend_design_skill():
    """Add skill to ChromaDB (single unified store used by both services)."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    success = True
    
    # Unified chroma_db/ is used by both backend.py and mcp_server.py
    print("=== Adding to chroma_db/ (unified store) ===")
    try:
        chroma_path = os.path.join(base_dir, "chroma_db")
        client = chromadb.PersistentClient(path=chroma_path)
        if not add_skill_to_collection(client, "jarvis_skills"):
            success = False
    except Exception as e:
        print(f"  Error connecting to chroma_db/: {e}")
        success = False
    
    if success:
        print("\n✓ Skill 'frontend-design' added to chroma_db/!")
    else:
        print("\n⚠ Some operations failed. Check messages above.")
    return success

if __name__ == "__main__":
    add_frontend_design_skill()
