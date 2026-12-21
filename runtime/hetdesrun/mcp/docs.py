"""Search and read the designer documentation of the running version

The markdown documentation (docs/ of the repository, without images and diagrams) is copied into
the runtime image at /app/docs. In a development checkout it is found next to the runtime
directory.
"""

import re
from functools import lru_cache
from pathlib import Path

MAX_LINES_PER_READ = 1000


class DocsError(Exception):
    pass


def docs_root() -> Path | None:
    import hetdesrun  # noqa: PLC0415 # only used to locate the runtime dir

    runtime_dir = Path(hetdesrun.__file__).resolve().parent.parent
    for candidate in (runtime_dir / "docs", runtime_dir.parent / "docs"):
        if candidate.is_dir():
            return candidate
    return None


@lru_cache(maxsize=1)
def doc_files() -> dict[str, Path]:
    root = docs_root()
    if root is None:
        return {}
    return {
        path.relative_to(root).as_posix(): path
        for path in sorted(root.rglob("*.md"))
        if path.resolve().is_relative_to(root.resolve())
    }


def title_of(lines: list[str], fallback: str) -> str:
    for line in lines:
        if line.startswith("#"):
            return line.lstrip("#").strip()
    return fallback


def search_docs(query: str, max_results: int = 10) -> list[tuple[str, str, list[str]]]:
    """(path, title, matching lines) of the pages matching most words of the query"""
    words = [w for w in re.findall(r"\w+", query.lower()) if len(w) > 1]
    if not words:
        raise DocsError("The query needs at least one word.")
    hits: list[tuple[int, str, str, list[str]]] = []
    for doc_path, path in doc_files().items():
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        text = "\n".join(lines).lower()
        found = [w for w in words if w in text]
        if not found:
            continue
        score = len(found) * 100 + sum(text.count(w) for w in found)
        score += 50 * sum(1 for w in found if w in doc_path.lower())
        matching = [
            f"{index + 1}: {line.strip()}"
            for index, line in enumerate(lines)
            if any(w in line.lower() for w in found) and line.strip()
        ]
        hits.append((score, doc_path, title_of(lines, doc_path), matching[:5]))
    hits.sort(key=lambda hit: -hit[0])
    return [(doc_path, title, matching) for _, doc_path, title, matching in hits[:max_results]]


def read_doc(doc_path: str, start_line: int = 1, end_line: int | None = None) -> tuple[str, int]:
    """The lines of a page with line numbers, and its total number of lines"""
    files = doc_files()
    normalized = doc_path.strip().removeprefix("docs/").lstrip("/")
    if normalized not in files:
        raise DocsError(
            f"There is no documentation page {doc_path}. search_docs finds pages, e.g."
            " user_guide/component_writing/index.md."
        )
    lines = files[normalized].read_text(encoding="utf-8", errors="replace").splitlines()
    start = max(start_line, 1)
    end = min(end_line or len(lines), len(lines), start + MAX_LINES_PER_READ - 1)
    numbered = "\n".join(f"{i:5d}  {lines[i - 1]}" for i in range(start, end + 1))
    return numbered, len(lines)
