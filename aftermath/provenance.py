import hashlib
import importlib.metadata
import platform
from pathlib import Path


def source_receipt():
    root = Path(__file__).resolve().parents[1]
    files = [path for path in (root / "aftermath").rglob("*") if path.suffix in {
        ".py", ".js", ".css", ".html", ".sql", ".ttf", ".svg"} and path.is_file()]
    files += [root / "pyproject.toml", root / "uv.lock"]
    hashes = {str(path.relative_to(root)).replace("\\", "/"): hashlib.sha256(path.read_bytes()).hexdigest()
              for path in sorted(files) if path.exists()}
    combined = hashlib.sha256("\n".join(f"{name}:{value}" for name, value in hashes.items()).encode()).hexdigest()
    return {"source_digest": combined, "files": hashes, "python": platform.python_version(),
            "packages": {name: importlib.metadata.version(name) for name in (
                "mcp", "fastapi", "httpx", "cryptography", "playwright")}}
