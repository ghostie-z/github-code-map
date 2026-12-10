# GitHub Code Map

An interactive dependency graph visualizer for GitHub repositories. Paste any public Python repository URL to map how files import and depend on each other, detect circular dependencies, and inspect hub files.

## Features
- Clones and statically analyzes public GitHub repositories via Python `ast`
- Resolves absolute and relative imports across modules and packages
- Detects and highlights circular dependencies in red
- Interactive graph with search, focus mode, zoom/pan, and multiple layouts
- Identifies most-used hub files and external dependencies

## Prerequisites
- Python 3.10+
- Git installed and available in PATH

## Quick Start
```bash
git clone https://github.com/<your-username>/github-code-map.git
cd github-code-map
python -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload