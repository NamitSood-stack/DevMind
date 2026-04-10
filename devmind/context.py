import os
from pathlib import Path
from typing import Optional
from devmind.config import load_config

# File types we care about
CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".cpp", ".c", ".h",
    ".cs", ".go", ".rs", ".rb", ".php", ".swift", ".kt", ".r", ".sql",
    ".html", ".css", ".scss", ".json", ".yaml", ".yml", ".toml", ".env",
    ".md", ".txt", ".sh", ".bash", ".dockerfile", "dockerfile",
}

# Always skip these
IGNORE_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "env",
    "dist", "build", ".next", ".nuxt", "target", "vendor", ".idea",
    ".vscode", "coverage", ".pytest_cache", "eggs", ".eggs",
}

IGNORE_FILES = {
    ".DS_Store", "package-lock.json", "yarn.lock", "poetry.lock",
    "Pipfile.lock", ".gitignore",
}


def scan_project(root: Path) -> list[dict]:
    """Scan project and return a list of file metadata."""
    cfg = load_config()
    max_size = cfg["max_file_size_kb"] * 1024
    files = []

    for dirpath, dirnames, filenames in os.walk(root):
        # Prune ignored directories in-place
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS]

        for fname in filenames:
            if fname in IGNORE_FILES:
                continue

            fpath = Path(dirpath) / fname
            ext = fpath.suffix.lower()

            if ext not in CODE_EXTENSIONS and fname.lower() not in CODE_EXTENSIONS:
                continue

            try:
                size = fpath.stat().st_size
                if size > max_size:
                    continue
                rel = fpath.relative_to(root)
                files.append({
                    "path": fpath,
                    "relative": str(rel),
                    "size": size,
                    "ext": ext,
                })
            except (OSError, ValueError):
                continue

    return files


def detect_project_type(files: list[dict]) -> str:
    """Guess the project type from file extensions."""
    exts = {f["ext"] for f in files}
    names = {Path(f["relative"]).name for f in files}

    if "requirements.txt" in names or "setup.py" in names or ".py" in exts:
        return "Python"
    if "package.json" in names:
        if ".ts" in exts or ".tsx" in exts:
            return "TypeScript/Node"
        return "JavaScript/Node"
    if "Cargo.toml" in names:
        return "Rust"
    if "go.mod" in names:
        return "Go"
    if ".java" in exts:
        return "Java"
    if ".cpp" in exts or ".c" in exts:
        return "C/C++"
    if ".rb" in exts:
        return "Ruby"
    return "Unknown"


def read_file(path: Path) -> Optional[str]:
    """Read a file, returning None if it can't be decoded."""
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return None


def build_file_tree(files: list[dict], root: Path) -> str:
    """Build a compact tree string from the file list."""
    lines = [str(root.name) + "/"]
    paths = sorted(f["relative"] for f in files)
    for p in paths:
        depth = p.count(os.sep)
        indent = "  " * depth
        lines.append(f"{indent}  {Path(p).name}")
    return "\n".join(lines)


def pick_relevant_files(query: str, files: list[dict], root: Path, max_files: int = 8) -> list[dict]:
    """
    Simple keyword-based relevance scoring.
    Picks files most likely relevant to the user's query.
    """
    query_lower = query.lower()
    query_words = set(query_lower.replace(".", " ").split())

    scored = []
    for f in files:
        score = 0
        rel_lower = f["relative"].lower()
        name_lower = Path(f["relative"]).stem.lower()

        # Direct name match gets highest score
        for word in query_words:
            if word in name_lower:
                score += 10
            elif word in rel_lower:
                score += 5

        # Boost common important files
        name = Path(f["relative"]).name.lower()
        if name in {"main.py", "app.py", "index.js", "index.ts", "main.rs", "main.go"}:
            score += 2
        if name in {"readme.md", "requirements.txt", "package.json"}:
            score += 1

        scored.append((score, f))

    # Sort by score desc, then by file size asc (prefer smaller files)
    scored.sort(key=lambda x: (-x[0], x[1]["size"]))

    return [f for _, f in scored[:max_files]]


def build_context(query: str, files: list[dict], root: Path) -> str:
    """Build the full context string to send to the model."""
    cfg = load_config()
    relevant = pick_relevant_files(query, files, root, cfg["max_context_files"])

    parts = []
    parts.append(f"Project root: {root}\n")
    parts.append("=== PROJECT STRUCTURE ===")
    parts.append(build_file_tree(files, root))
    parts.append("\n=== RELEVANT FILES ===")

    for f in relevant:
        content = read_file(f["path"])
        if content is None:
            continue
        parts.append(f"\n--- {f['relative']} ---")
        parts.append(content)

    return "\n".join(parts)