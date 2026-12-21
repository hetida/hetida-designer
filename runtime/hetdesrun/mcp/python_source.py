"""Read-only access to the source of the installed Python packages and of the designer

Lets AI assistants look up the actual API of the libraries component code runs against (pandas,
plotly, hdhelpers, ...) in the versions installed in this designer, and the designer's own
modules (hdutils, hetdesrun) and base transformations.

Design constraints:
* Only files are read, modules are never imported: no side effects, no code execution.
* Only files belonging to an installed distribution according to its file list (RECORD) are
  served, and only if they still lie below the distribution's location after resolving symlinks.
  For the pseudo package "hetida-designer" an explicit allow-list of the runtime directory is used.
* Only text files, size and time limits for reading and searching.
"""

import importlib.metadata
import re
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path, PurePosixPath

from hetdesrun import VERSION

TEXT_SUFFIXES = {".py", ".pyi", ".md", ".rst", ".txt", ".toml", ".cfg", ".json"}
DESIGNER_PACKAGE = "hetida-designer"
MAX_LINES_PER_READ = 2000
MAX_FILE_BYTES = 3 * 1024 * 1024
MAX_SEARCH_RESULTS = 1000
SEARCH_TIME_LIMIT_SECONDS = 5.0


class PythonSourceError(Exception):
    pass


@dataclass
class PackageInfo:
    name: str
    version: str
    summary: str
    top_level: list[str]


@dataclass
class FileContent:
    package: str
    path: str
    start_line: int
    end_line: int
    total_lines: int
    lines: list[str]


@dataclass
class SearchMatch:
    package: str
    path: str
    line_number: int
    line: str
    context_before: list[str]
    context_after: list[str]


@dataclass
class SearchResult:
    matches: list[SearchMatch]
    searched_files: int
    truncated: bool
    truncation_reason: str | None = None


def designer_root() -> Path:
    import hetdesrun  # noqa: PLC0415 # already imported, only used to locate the runtime dir

    return Path(hetdesrun.__file__).resolve().parent.parent


@lru_cache(maxsize=1)
def designer_files() -> dict[str, Path]:
    root = designer_root()
    files: dict[str, Path] = {}
    for name in ("hdutils.py", "hetdesrun_config.py"):
        if (root / name).is_file():
            files[name] = root / name
    candidates = sorted((root / "hetdesrun").rglob("*.py")) + sorted(
        path for path in (root / "transformations").rglob("*") if path.suffix in {".py", ".json"}
    )
    for path in candidates:
        resolved = path.resolve()
        if resolved.is_relative_to(root) and resolved.is_file():
            files[path.relative_to(root).as_posix()] = resolved
    return files


@lru_cache(maxsize=512)
def distribution_files(name: str) -> dict[str, Path]:
    """Text files of an installed distribution, keyed by their path from its RECORD"""
    if name == DESIGNER_PACKAGE:
        return designer_files()
    try:
        dist = importlib.metadata.distribution(name)
    except importlib.metadata.PackageNotFoundError as e:
        raise PythonSourceError(
            f"No installed package named {name}. list_python_packages shows the installed ones."
        ) from e
    base = Path(str(dist.locate_file(""))).resolve()
    files: dict[str, Path] = {}
    for file in dist.files or []:
        if Path(str(file)).suffix not in TEXT_SUFFIXES:
            continue
        resolved = Path(str(dist.locate_file(file))).resolve()
        if resolved.is_relative_to(base) and resolved.is_file():
            files[Path(str(file)).as_posix()] = resolved
    return files


def list_packages(name_filter: str | None) -> list[PackageInfo]:
    packages: dict[str, PackageInfo] = {}
    for dist in importlib.metadata.distributions():
        name = dist.metadata["Name"]
        if name is None or (name_filter and name_filter.lower() not in name.lower()):
            continue
        top_level_text = dist.read_text("top_level.txt") or ""
        packages[name.lower()] = PackageInfo(
            name=name,
            version=dist.version,
            summary=dist.metadata.get("Summary") or "",
            top_level=[line for line in top_level_text.split() if line],
        )
    if not name_filter or name_filter.lower() in DESIGNER_PACKAGE:
        packages[DESIGNER_PACKAGE] = PackageInfo(
            name=DESIGNER_PACKAGE,
            version=VERSION,
            summary=(
                "Source of the designer runtime (hdutils, hetdesrun) and its base"
                " transformations (transformations/)"
            ),
            top_level=["hdutils", "hetdesrun", "hetdesrun_config", "transformations"],
        )
    return sorted(packages.values(), key=lambda p: p.name.lower())


def matches_glob(file_path: str, glob: str | None) -> bool:
    """A glob with a slash is matched against the whole path, otherwise against the file name"""
    if glob is None:
        return True
    if "/" in glob:
        return PurePosixPath(file_path).full_match(glob)
    return PurePosixPath(file_path).match(glob)


def list_files(package: str, glob: str | None) -> list[tuple[str, int]]:
    return [
        (file_path, path.stat().st_size)
        for file_path, path in sorted(distribution_files(package).items())
        if matches_glob(file_path, glob)
    ]


def read_lines(path: Path) -> list[str]:
    if path.stat().st_size > MAX_FILE_BYTES:
        raise PythonSourceError(f"File larger than {MAX_FILE_BYTES} bytes")
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def read_file(package: str, file_path: str, start_line: int, end_line: int | None) -> FileContent:
    files = distribution_files(package)
    if file_path not in files:
        raise PythonSourceError(
            f"{file_path} is no text file of package {package}, see list_package_files."
        )
    lines = read_lines(files[file_path])
    start = max(start_line, 1)
    end = min(end_line or len(lines), len(lines), start + MAX_LINES_PER_READ - 1)
    return FileContent(
        package=package,
        path=file_path,
        start_line=start,
        end_line=end,
        total_lines=len(lines),
        lines=lines[start - 1 : end],
    )


def search(
    pattern: str, packages: list[str], glob: str | None, max_results: int, context: int
) -> SearchResult:
    try:
        regex = re.compile(pattern)
    except re.error as e:
        raise PythonSourceError(f"Invalid regular expression: {e}") from e
    max_results = min(max(max_results, 1), MAX_SEARCH_RESULTS)
    deadline = time.monotonic() + SEARCH_TIME_LIMIT_SECONDS
    matches: list[SearchMatch] = []
    searched_files = 0
    for package in packages:
        for file_path, path in distribution_files(package).items():
            if not matches_glob(file_path, glob):
                continue
            if time.monotonic() > deadline:
                return SearchResult(
                    matches=matches,
                    searched_files=searched_files,
                    truncated=True,
                    truncation_reason=f"time limit of {SEARCH_TIME_LIMIT_SECONDS} s reached",
                )
            if path.stat().st_size > MAX_FILE_BYTES:
                continue
            searched_files += 1
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            for index, line in enumerate(lines):
                if regex.search(line) is None:
                    continue
                matches.append(
                    SearchMatch(
                        package=package,
                        path=file_path,
                        line_number=index + 1,
                        line=line,
                        context_before=lines[max(index - context, 0) : index],
                        context_after=lines[index + 1 : index + 1 + context],
                    )
                )
                if len(matches) >= max_results:
                    return SearchResult(
                        matches=matches,
                        searched_files=searched_files,
                        truncated=True,
                        truncation_reason=f"{max_results} matches reached",
                    )
    return SearchResult(matches=matches, searched_files=searched_files, truncated=False)
