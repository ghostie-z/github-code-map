# GitHub Code Map

An interactive dependency graph visualizer for GitHub repositories. Paste any public Python GitHub repository URL to map how files import and depend on each other, detect circular dependencies, and inspect hub files.

**Live Demo:** https://YOUR_LIVE_URL.onrender.com *(update after deploying)*

## Features

- **Static Dependency Analysis:** Clones and parses public Python repositories using Python's built-in `ast` module.
- **Import Resolution:** Resolves both absolute and relative imports across modules and packages (`__init__.py`).
- **Circular Dependency Detection:** Automatically highlights circular import loops in red.
- **Interactive Graph UI:**
  - Non-overlapping rounded file cards with `Spread`, `Hierarchy`, `Grid`, and `Concentric` layouts.
  - Live file search and neighborhood focus mode.
  - Detailed sidebar showing each file's imports, dependents ("Used By"), and external packages.
  - Repository overview highlighting top hub files and isolated files.

## Prerequisites

- Python 3.10+
- Git installed and available in your `PATH`

## Quick Start (Local)

```bash
git clone https://github.com/YOUR_USERNAME/github-code-map.git
cd github-code-map
python3 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000` in your browser.

## Run with Docker

```bash
git clone https://github.com/YOUR_USERNAME/github-code-map.git
cd github-code-map
docker build -t github-code-map .
docker run -p 8000:8000 github-code-map
```

Open `http://127.0.0.1:8000` in your browser.

## Project Structure

```text
github-code-map/
├── analyzer.py        # AST parser, import resolution, cycle detection
├── main.py            # FastAPI backend and GitHub repo cloning
├── requirements.txt   # Python dependencies
├── Dockerfile         # Container setup (Python + Git)
├── .gitignore         # Files ignored by Git
├── LICENSE            # MIT License
└── static/
    └── index.html     # Interactive Cytoscape.js frontend
```

## Contributing

Contributions are welcome! Feel free to open an issue or submit a pull request. Ideas for future improvements:
- Multi-language support (JavaScript/TypeScript, Go, Java) via `tree-sitter`
- Caching analyzed repositories by commit SHA
- Folder-level clustering for large repositories

