import ast
import os
from pathlib import Path
from typing import Dict, List, Set, Tuple

IGNORE_DIRS = {".git", "__pycache__", "venv", ".venv", "env", "node_modules", "dist", "build"}


def get_python_files(root_dir: Path) -> List[Path]:
    py_files = []
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS]
        for f in filenames:
            if f.endswith(".py"):
                py_files.append(Path(dirpath) / f)
    return py_files


def build_module_map(root_dir: Path, py_files: List[Path]) -> Dict[str, str]:
    """Maps dotted module names (e.g., 'app.utils') -> relative file path ('app/utils.py')."""
    module_map = {}
    for file_path in py_files:
        rel_path = file_path.relative_to(root_dir)
        parts = list(rel_path.with_suffix("").parts)
        if parts[-1] == "__init__":
            parts = parts[:-1]
        if parts:
            module_name = ".".join(parts)
            module_map[module_name] = rel_path.as_posix()
    return module_map


def resolve_import(
    current_file: Path,
    root_dir: Path,
    module: str | None,
    names: List[str],
    level: int,
    module_map: Dict[str, str],
) -> List[str]:
    targets = []
    rel_dir = current_file.relative_to(root_dir).parent

    if level > 0:
        # Relative import: e.g. from .utils import foo (level=1)
        parts = list(rel_dir.parts)
        up = level - 1
        base_parts = parts[: len(parts) - up] if up <= len(parts) else []
        if module:
            base_parts.extend(module.split("."))
        base_mod = ".".join(base_parts)
    else:
        base_mod = module or ""

    # Check if base_mod itself is a file/package
    if base_mod in module_map:
        targets.append(module_map[base_mod])

    # Check if imported names are submodules (e.g. `from pkg import submod`)
    for name in names:
        candidate = f"{base_mod}.{name}" if base_mod else name
        if candidate in module_map:
            targets.append(module_map[candidate])

    return targets


def find_cycles(adj: Dict[str, Set[str]]) -> Set[Tuple[str, str]]:
    """Returns edges (u, v) that are part of a circular dependency."""
    visited = set()
    rec_stack = set()
    cycle_edges = set()

    def dfs(node: str):
        visited.add(node)
        rec_stack.add(node)
        for neighbor in adj.get(node, []):
            if neighbor not in visited:
                dfs(neighbor)
            elif neighbor in rec_stack:
                cycle_edges.add((node, neighbor))
        rec_stack.remove(node)

    for node in adj:
        if node not in visited:
            dfs(node)
    return cycle_edges


def analyze_repo(repo_path: str) -> dict:
    root_dir = Path(repo_path).resolve()
    py_files = get_python_files(root_dir)
    module_map = build_module_map(root_dir, py_files)

    all_files = {f.relative_to(root_dir).as_posix() for f in py_files}
    adj: Dict[str, Set[str]] = {f: set() for f in all_files}
    external_deps: Dict[str, Set[str]] = {f: set() for f in all_files}

    for file_path in py_files:
        src = file_path.relative_to(root_dir).as_posix()
        try:
            source_code = file_path.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(source_code, filename=src)
        except SyntaxError:
            continue

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    matched = resolve_import(file_path, root_dir, alias.name, [], 0, module_map)
                    if matched:
                        adj[src].update(matched)
                    else:
                        external_deps[src].add(alias.name.split(".")[0])

            elif isinstance(node, ast.ImportFrom):
                names = [alias.name for alias in node.names]
                matched = resolve_import(
                    file_path, root_dir, node.module, names, node.level, module_map
                )
                if matched:
                    adj[src].update(matched)
                elif node.level == 0 and node.module:
                    external_deps[src].add(node.module.split(".")[0])

    # Remove self-loops
    for src in adj:
        adj[src].discard(src)

    cycle_edges = find_cycles(adj)

    # Build incoming dependency counts ("used by")
    in_degree = {f: 0 for f in all_files}
    for src, targets in adj.items():
        for tgt in targets:
            in_degree[tgt] += 1

    nodes = [
        {
            "id": f,
            "label": Path(f).name,
            "folder": str(Path(f).parent),
            "imports_count": len(adj[f]),
            "used_by_count": in_degree[f],
            "external_deps": sorted(external_deps[f]),
        }
        for f in sorted(all_files)
    ]

    edges = []
    for src, targets in adj.items():
        for tgt in sorted(targets):
            edges.append({
                "source": src,
                "target": tgt,
                "is_cycle": (src, tgt) in cycle_edges,
            })

    return {
        "stats": {
            "total_files": len(nodes),
            "total_connections": len(edges),
            "circular_dependencies": len(cycle_edges),
        },
        "nodes": nodes,
        "edges": edges,
    }
