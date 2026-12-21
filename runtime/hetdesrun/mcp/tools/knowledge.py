"""Tools for knowledge: guides, documentation, Python source and workflow templates"""

from pathlib import Path
from typing import Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from hetdesrun.mcp import docs, python_source
from hetdesrun.mcp.revisions import read_revision
from hetdesrun.mcp.summaries import json_text, truncate
from hetdesrun.mcp.tools.common import designer_tool
from hetdesrun.mcp.workflow_templates import operator_template
from hetdesrun.webservice.config import get_config

GUIDES_DIR = Path(__file__).resolve().parent.parent / "guides"
GuideTopic = Literal["component", "workflow", "wiring", "lifecycle"]


def guide_text(topic: str) -> str:
    path = GUIDES_DIR / f"{topic}.md"
    if not path.is_file():
        raise ToolError(f"There is no guide {topic!r}.")
    return path.read_text(encoding="utf-8")


def register(server: MCPServer) -> None:
    @designer_tool(server, read_only=True, idempotent=True)
    async def get_guide(topic: GuideTopic) -> str:
        """Guide for working with this designer version. Read it once per session before
        writing or changing such things:
        "component": the component code format (COMPONENT_INFO, main, data types, unit tests,
        logging, errors, plots) and JSON vs. code mode;
        "workflow": the workflow JSON (operators, links, workflow inputs/outputs, constants,
        positions);
        "wiring": test wirings (manual input values, adapters, defaults);
        "lifecycle": DRAFT/RELEASED/deprecated, revisions, copies, operator upgrades.
        """
        return guide_text(topic)

    @designer_tool(server, read_only=True, idempotent=True)
    async def get_operator_template(
        transformation_id: str,
        x: float = 0,
        y: float = 0,
        name: str | None = None,
    ) -> str:
        """Ready workflow JSON parts for using a transformation as operator in a workflow.

        Returns the operator entry (new operator id, inputs and outputs with the connector ids
        of the transformation, position x/y) and, per input, a named workflow input with its
        link and a constant with its link, and per output a named workflow output with its link
        and the start of a link to another operator. Take the parts you need into the workflow
        content, rename workflow inputs/outputs as needed (names unique, valid Python
        identifiers) and fill in constant values. See get_guide("workflow").
        """
        return json_text(operator_template(read_revision(transformation_id), x, y, name))

    @designer_tool(server, read_only=True, idempotent=True)
    async def search_docs(query: str) -> str:
        """Search the hetida designer documentation of this designer's version.

        Returns the best matching pages with their path, title and matching lines; read a page
        with read_doc.
        """
        try:
            hits = docs.search_docs(query)
        except docs.DocsError as e:
            raise ToolError(str(e)) from e
        if not hits:
            return "No matching documentation pages."
        return "\n\n".join(
            f"{path} - {title}\n" + "\n".join(f"  {line}" for line in matching)
            for path, title, matching in hits
        )

    @designer_tool(server, read_only=True, idempotent=True)
    async def read_doc(path: str, start_line: int = 1, end_line: int | None = None) -> str:
        """Read a page of the hetida designer documentation of this designer's version, with
        line numbers, e.g. user_guide/component_writing/index.md."""
        try:
            text, total = docs.read_doc(path, start_line, end_line)
        except docs.DocsError as e:
            raise ToolError(str(e)) from e
        return truncate(f"{path} ({total} lines)\n{text}", 60000)

    if not get_config().python_source_access_enabled:
        return

    @designer_tool(server, read_only=True, idempotent=True)
    async def list_python_packages(name_filter: str | None = None) -> str:
        """List the installed Python packages of this designer's runtime with their versions.

        Their source can be read with list_package_files, search_package_code and
        read_package_file. "hetida-designer" is the designer's own source (hdutils, hetdesrun)
        with its base transformations (transformations/).
        """
        packages = python_source.list_packages(name_filter)
        return "\n".join(
            f"{p.name} {p.version} - {p.summary}"
            + (f" (modules: {', '.join(p.top_level)})" if p.top_level else "")
            for p in packages
        )

    @designer_tool(server, read_only=True, idempotent=True)
    async def list_package_files(package: str, glob: str | None = None) -> str:
        """List the text files (.py, .pyi, .md, ...) of an installed Python package.

        glob filters them: with a slash it is matched against the whole path (e.g.
        "pandas/core/*.py", "**/plotting/*.py"), otherwise against the file name ("*.py").
        """
        try:
            files = python_source.list_files(package, glob)
        except python_source.PythonSourceError as e:
            raise ToolError(str(e)) from e
        return truncate("\n".join(f"{path} ({size} bytes)" for path, size in files), 30000)

    @designer_tool(server, read_only=True, idempotent=True)
    async def search_package_code(
        pattern: str,
        packages: list[str],
        glob: str | None = None,
        max_results: int = 50,
        context: int = 2,
    ) -> str:
        """Search the source of installed Python packages with a regular expression per line.

        packages e.g. ["pandas"], ["hetida-designer"]; glob as in list_package_files. Returns
        the matching lines with their path, line number and context lines.
        """
        try:
            result = python_source.search(
                pattern, packages, glob, max_results, max(0, min(context, 10))
            )
        except python_source.PythonSourceError as e:
            raise ToolError(str(e)) from e
        parts = []
        for match in result.matches:
            first = match.line_number - len(match.context_before)
            lines = [*match.context_before, match.line, *match.context_after]
            parts.append(
                f"{match.package}: {match.path}:{match.line_number}\n"
                + "\n".join(
                    f"{first + i:5d}{'>' if first + i == match.line_number else ' '} {line}"
                    for i, line in enumerate(lines)
                )
            )
        footer = f"\n\n{len(result.matches)} matches in {result.searched_files} files"
        if result.truncated:
            footer += f", truncated: {result.truncation_reason}"
        return truncate("\n\n".join(parts) + footer, 30000)

    @designer_tool(server, read_only=True, idempotent=True)
    async def read_package_file(
        package: str, path: str, start_line: int = 1, end_line: int | None = None
    ) -> str:
        """Read a source file of an installed Python package with line numbers (at most 2000
        lines per call)."""
        try:
            content = python_source.read_file(package, path, start_line, end_line)
        except python_source.PythonSourceError as e:
            raise ToolError(str(e)) from e
        numbered = "\n".join(
            f"{content.start_line + i:5d}  {line}" for i, line in enumerate(content.lines)
        )
        return truncate(
            f"{package}: {path} (lines {content.start_line}-{content.end_line} of"
            f" {content.total_lines})\n{numbered}",
            60000,
        )
