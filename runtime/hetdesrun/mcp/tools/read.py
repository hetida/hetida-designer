"""Tools for finding and reading transformations"""

from typing import Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from hetdesrun.mcp.revisions import code_for_reading, parse_uuid, read_revision, revision_hash
from hetdesrun.mcp.summaries import (
    io_signature,
    json_text,
    revision_header,
    revision_line,
    truncate,
    with_line_numbers,
)
from hetdesrun.mcp.tools.common import designer_tool, require_type
from hetdesrun.models.tags import Tag, TagConjunction
from hetdesrun.persistence.dbservice.exceptions import DBNotFoundError
from hetdesrun.persistence.dbservice.revision import (
    flag_deprecated_operators,
    select_containing_workflows,
    select_multiple_transformation_revision_stubs,
)
from hetdesrun.utils import State, Type


def register(server: MCPServer) -> None:
    @designer_tool(server, read_only=True)
    async def search_transformations(
        query: str = "",
        type: Literal["COMPONENT", "WORKFLOW"] | None = None,  # noqa: A002
        category: str | None = None,
        include_drafts: bool = True,
        include_deprecated: bool = False,
        max_results: int = 30,
        tags: list[Tag] | None = None,
        tag_conjunction: Literal["or", "and"] = "or",
    ) -> str:
        """Search the components and workflows of this designer instance.

        Matches the words of the query (case-insensitive) in name, category, description and
        input/output names; an empty query lists everything (filtered by type/category/tags).
        tags filters for transformations with at least one of the tags, or with all of them if
        tag_conjunction is "and"; upper and lower case are distinguished.
        Deprecated transformations are left out unless include_deprecated is true; never suggest
        them for new work. Each hit: TYPE 'name' (version) [category] STATE tags (if it has
        any) id revision_group_id, description, inputs and outputs. Read one with
        get_transformation.
        """
        # words of one or two letters (e.g. "of", "to") match almost everything
        words = [w for w in query.lower().split() if len(w) > 2] or query.lower().split()
        stubs = select_multiple_transformation_revision_stubs(
            type=Type(type) if type else None,
            include_deprecated=include_deprecated,
            tags=tags,
            tag_conjunction=TagConjunction(tag_conjunction),
        )
        hits = []
        for stub in stubs:
            if stub.state is State.DRAFT and not include_drafts:
                continue
            if category and stub.category.lower() != category.lower():
                continue
            haystack = " ".join(
                [stub.name, stub.category, stub.description]
                + [io.name or "" for io in stub.io_interface.inputs + stub.io_interface.outputs]
            ).lower()
            score = sum(3 if w in stub.name.lower() else 1 for w in words if w in haystack)
            if score > 0 or not words:
                hits.append((score, stub))
        hits.sort(key=lambda hit: (-hit[0], hit[1].category, hit[1].name, hit[1].version_tag))
        if not hits:
            return "No matching transformations."
        lines = [
            f"{revision_line(stub)}\n  {stub.description}\n  {io_signature(stub.io_interface)}"
            for _, stub in hits[: max(max_results, 1)]
        ]
        more = len(hits) - len(lines)
        return "\n".join(lines) + (f"\n... {more} more hits, refine the query" if more > 0 else "")

    @designer_tool(server, read_only=True)
    async def get_transformation(
        id: str,  # noqa: A002
        format: Literal["json", "code"] = "json",  # noqa: A002
    ) -> str:
        """Read a transformation (component or workflow) with its revision_hash.

        format "json": the complete transformation as the REST API returns it (GET
        /transformations/{id}): metadata, io_interface, documentation, test_wiring,
        release_wiring and content (component code or workflow content). Change it and pass it
        to update_transformation as transformation.

        format "code" (components only): the complete Python module in the designer's file
        format, as "Update and expand code" in the designer produces it: documentation as
        module docstring, COMPONENT_INFO, main, TEST_WIRING_FROM_PY_FILE_IMPORT, RELEASE_WIRING
        and unit tests. Change it and pass it to update_transformation as component_code.

        Pass the revision_hash to the next update_transformation or edit_component_code.
        """
        trafo = read_revision(id)
        current_hash = revision_hash(trafo)
        if format == "code":
            require_type(trafo, Type.COMPONENT, 'format "code"')
            return (
                f"{revision_header(trafo, current_hash)}\n\nModule in the designer's file format"
                " (pass it back changed as component_code of update_transformation):\n\n"
                + code_for_reading(trafo)
            )
        # as the REST API does: operators of deprecated transformations are marked
        flag_deprecated_operators([trafo])
        return f"{revision_line(trafo)}\nrevision_hash: {current_hash}\n\n" + json_text(
            trafo.model_dump(mode="json", exclude_none=True)
        )

    @designer_tool(server, read_only=True)
    async def get_component_code(
        id: str,  # noqa: A002
        start_line: int = 1,
        end_line: int | None = None,
    ) -> str:
        """Read the stored code of a component with line numbers, and its revision_hash.

        This is the code as stored (not expanded with documentation and wirings like
        get_transformation with format "code"); old_text of edit_component_code must match it.
        Use start_line/end_line for parts of large components.
        """
        trafo = read_revision(id)
        require_type(trafo, Type.COMPONENT, "reading code")
        assert isinstance(trafo.content, str)  # noqa: S101
        total = len(trafo.content.split("\n"))
        return truncate(
            f"{revision_line(trafo)}\nrevision_hash: {revision_hash(trafo)}\n"
            f"{total} lines\n\n" + with_line_numbers(trafo.content, start_line, end_line),
            60000,
        )

    @designer_tool(server, read_only=True)
    async def get_containing_workflows(id: str) -> str:  # noqa: A002
        """List the workflows which contain a transformation as operator, directly or nested.

        Imports of components in the code of other components (import_comp) are not included.
        """
        try:
            workflows = select_containing_workflows(parse_uuid(id))
        except DBNotFoundError as e:
            raise ToolError(f"There is no transformation with id {id}.") from e
        if not workflows:
            return "No workflow contains this transformation."
        return "\n".join(json_text(wf.model_dump(mode="json")) for wf in workflows)
