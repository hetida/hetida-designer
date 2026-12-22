"""Tools for creating and changing transformations"""

from typing import Any
from uuid import UUID, uuid4

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import ValidationError

from hetdesrun.backend.service.transformation_router import (
    create_transformation_revision as create_endpoint,
)
from hetdesrun.backend.service.transformation_router import (
    update_transformation_revision as update_endpoint,
)
from hetdesrun.mcp.revisions import (
    HEADER_END,
    HEADER_START,
    check_base_tag_unchanged,
    check_expected_hash,
    component_for_create_from_code,
    component_for_update_from_code,
    parse_component_code,
    parse_uuid,
    read_revision,
    read_revision_or_none,
    revision_hash,
    validation_error_text,
    without_base_tag,
)
from hetdesrun.mcp.summaries import (
    io_signature,
    revision_line,
    truncate,
    with_line_numbers,
    workflow_adjustments,
)
from hetdesrun.mcp.tools.common import (
    call_endpoint,
    designer_tool,
    require_type,
    stored_state_text,
)
from hetdesrun.persistence.models.transformation import (
    TrafoUpdateState,
    TransformationRevision,
)
from hetdesrun.utils import State, Type

UPDATE_STATE_EXPLANATIONS = {
    TrafoUpdateState.RESETTED_FROM_DB_BECAUSE_CHANGES_INTRODUCING_CYCLES_NOT_ALLOWED: (
        "The change was not stored: it would introduce a cycle of workflows containing each other."
    ),
    TrafoUpdateState.UNALLOWED_COMPONENT_IMPORTS: (
        "The change was not stored: the component imports other components (import_comp) which"
        " do not exist or, for a released component, are not released."
    ),
}


def exactly_one(transformation: dict | None, component_code: str | None) -> None:
    if (transformation is None) == (component_code is None):
        raise ToolError("Pass exactly one of transformation (JSON) and component_code (Python).")


def header_block(code: str) -> str | None:
    start = code.find(HEADER_START)
    end = code.find(HEADER_END)
    if start == -1 or end == -1:
        return None
    return code[start : end + len(HEADER_END)]


def outside_header(code: str) -> str | None:
    block = header_block(code)
    return None if block is None else code.replace(block, "", 1)


def check_header_present(trafo: TransformationRevision) -> None:
    """Code without the generated header would get a second main appended by update_code"""
    if (
        trafo.type is Type.COMPONENT
        and isinstance(trafo.content, str)
        and trafo.content.strip() != ""
        and header_block(trafo.content) is None
    ):
        raise ToolError(
            "The component code lacks the generated header (the lines from"
            f" '{HEADER_START}' to '{HEADER_END.strip()}' around COMPONENT_INFO and the def line"
            " of main). Keep it as it is in the stored code; the designer regenerates it from"
            ' io_interface. For a new component pass content "" to get the generated stub, or'
            " use component_code."
        )


def code_feedback(submitted: str | None, stored: str) -> str:
    if submitted == stored:
        return "The code was stored as submitted."
    if submitted:
        submitted_rest = outside_header(submitted)
        if submitted_rest is not None and submitted_rest == outside_header(stored):
            return "The code was stored with the generated header regenerated:\n" + (
                header_block(stored) or ""
            )
    return "Stored code:\n" + truncate(with_line_numbers(stored), 30000)


def write_result(
    action: str,
    stored: TransformationRevision,
    warnings: list[str],
    submitted_code: str | None = None,
    submitted_content: Any = None,
) -> str:
    lines = [
        f"{action}: {revision_line(stored)}",
        f"revision_hash: {revision_hash(stored)}",
        io_signature(stored.io_interface),
    ]
    if warnings:
        lines.append("Warnings:\n" + "\n".join(f"- {warning}" for warning in warnings))
    if stored.type is Type.WORKFLOW:
        assert not isinstance(stored.content, str)  # noqa: S101
        adjustments = workflow_adjustments(submitted_content, stored.content)
        lines.append(
            "The backend changed the submitted workflow:\n"
            + "\n".join(f"- {note}" for note in adjustments)
            if adjustments
            else "The workflow was stored as submitted."
        )
    else:
        assert isinstance(stored.content, str)  # noqa: S101
        lines.append(code_feedback(submitted_code, stored.content))
    return "\n".join(lines)


REQUIRED_FIELDS = ("type", "name", "version_tag", "state", "io_interface", "content")


def check_complete(transformation: dict[str, Any]) -> None:
    """update_transformation replaces the revision as a whole, partial updates are a mistake"""
    missing = [field for field in REQUIRED_FIELDS if field not in transformation]
    if missing:
        raise ToolError(
            "transformation must be the complete transformation as get_transformation returns"
            " it, with your changes applied: update_transformation replaces the stored revision"
            f" as a whole. Missing: {', '.join(missing)}."
        )


def trafo_from_json(data: dict[str, Any]) -> TransformationRevision:
    try:
        return TransformationRevision(**data)
    except ValidationError as e:
        raise ToolError("The transformation is invalid:\n" + validation_error_text(e)) from e
    except (TypeError, ValueError) as e:
        raise ToolError(f"The transformation is invalid: {str(e)}") from e


def trafo_for_create_from_json(
    transformation: dict[str, Any],
) -> tuple[TransformationRevision, list[str]]:
    data = dict(transformation)
    warnings: list[str] = []
    type_ = str(data.get("type", "")).upper()
    if type_ not in (Type.COMPONENT, Type.WORKFLOW):
        raise ToolError('transformation needs "type": "COMPONENT" or "WORKFLOW".')
    data["type"] = type_
    data.setdefault("id", str(uuid4()))
    data.setdefault("revision_group_id", str(uuid4()))
    if str(data.get("state", State.DRAFT)).upper() != State.DRAFT:
        warnings.append(
            f"state {data['state']} was ignored, new transformations are DRAFTs: use"
            " release_transformation to release it."
        )
    data.update({"state": State.DRAFT, "released_timestamp": None, "disabled_timestamp": None})
    data.setdefault("description", "")
    data.setdefault("version_tag", "1.0.0")
    data.setdefault("test_wiring", {})
    data.setdefault("io_interface", {"inputs": [], "outputs": []})
    data.setdefault("content", "" if type_ == Type.COMPONENT else {})
    return trafo_from_json(data), warnings


async def store_update(
    trafo_id: UUID,
    trafo: TransformationRevision,
    allow_overwrite_released: bool,
    update_component_code: bool,
    expand_component_code: bool = False,
    strip_wiring: bool = False,
) -> TransformationRevision:
    """Store via the update endpoint function and read the stored revision back"""
    try:
        result = await call_endpoint(
            update_endpoint(
                trafo_id,
                trafo,
                allow_overwrite_released=allow_overwrite_released,
                update_component_code=update_component_code,
                expand_component_code=expand_component_code,
                strip_wiring=strip_wiring,
            )
        )
    except ToolError as e:
        message = str(e)
        if "released" in message or "deprecated" in message:
            message += (
                "\nReleased and deprecated transformations can only be changed with"
                " allow_overwrite_released=true, which you may only set when the user explicitly"
                " asked to change it. Otherwise create a new revision (create_new_revision)."
            )
        raise ToolError(message + stored_state_text(trafo_id)) from e
    if result.update_state is not TrafoUpdateState.SUCCESS:
        raise ToolError(
            UPDATE_STATE_EXPLANATIONS.get(result.update_state, str(result.update_state))
            + stored_state_text(trafo_id)
        )
    return read_revision(str(trafo_id))


def register(server: MCPServer) -> None:  # noqa: PLR0915
    @designer_tool(server)
    async def create_transformation(
        transformation: dict[str, Any] | None = None,
        component_code: str | None = None,
    ) -> str:
        """Create a new component or workflow, always as DRAFT.

        Pass exactly one of:
        - transformation: the transformation as JSON, as get_transformation returns it. Needed:
          "type" ("COMPONENT" or "WORKFLOW") and "name"; "category", "version_tag" (default
          "1.0.0"), "description", "documentation" (markdown), "tags" (list of strings without
          spaces), "io_interface", "test_wiring" and "content" are optional, missing ids are
          generated. For a component, content "" gives
          the generated code stub for its io_interface; workflow content see
          get_guide("workflow").
        - component_code: a component as Python module in the designer's file format, see
          get_guide("component"). Inputs and outputs come from COMPONENT_INFO; leave out "id"
          and "revision_group_id" (or use new UUIDs), the state is always DRAFT.

        Returns the stored transformation's summary and revision_hash, and what the backend
        changed: the regenerated code header, or for workflows removed links and added
        workflow inputs/outputs.
        """
        exactly_one(transformation, component_code)
        submitted_content: Any = None
        submitted_code: str | None = None
        if component_code is not None:
            trafo, warnings = component_for_create_from_code(parse_component_code(component_code))
            submitted_code = component_code
        else:
            assert transformation is not None  # noqa: S101
            trafo, warnings = trafo_for_create_from_json(transformation)
            check_header_present(trafo)
            submitted_content = transformation.get("content")
            if isinstance(submitted_content, str) and submitted_content.strip():
                submitted_code = submitted_content
        existing = read_revision_or_none(trafo.id)
        if existing is not None:
            raise ToolError(
                f"A transformation with id {trafo.id} exists already ({revision_line(existing)})."
                " Use update_transformation to change it, or leave out the id for a new one."
            )
        warnings += without_base_tag(trafo)
        await call_endpoint(create_endpoint(trafo))
        stored = read_revision(str(trafo.id))
        return write_result("Created", stored, warnings, submitted_code, submitted_content)

    @designer_tool(server, destructive=True)
    async def update_transformation(
        id: str,  # noqa: A002
        expected_revision_hash: str | None = None,
        transformation: dict[str, Any] | None = None,
        component_code: str | None = None,
        allow_overwrite_released: bool = False,
        update_component_code: bool = True,
        expand_component_code: bool = False,
        strip_wiring: bool = False,
    ) -> str:
        """Replace a transformation revision as a whole, like PUT /transformations/{id}.

        The central tool for changing components and workflows. Pass exactly one of:
        - transformation: the complete transformation as JSON (as get_transformation returns
          it, changed). For components the io_interface is the source of inputs and outputs:
          with update_component_code (default true) the generated header with COMPONENT_INFO
          and the def line of main is regenerated from it. Workflows: see get_guide("workflow").
          A state change from DRAFT to RELEASED releases it (prefer release_transformation).
        - component_code (components only): the complete module in the designer's file format
          (as get_transformation with format "code" returns it, changed). COMPONENT_INFO is the
          source of inputs and outputs. id, revision group, state and timestamps are kept from
          the stored revision; a docstring, TEST_WIRING_FROM_PY_FILE_IMPORT or RELEASE_WIRING
          missing in the code keeps the stored documentation or wiring.
        In both cases missing "tags" keep the stored tags, an empty list removes them.

        expected_revision_hash: the revision_hash of your last read or write of this
        transformation, required if it exists. If the stored revision changed since (e.g. the
        user edited it in the designer), nothing is written.

        If no transformation with the id exists, it is created (as the endpoint does).
        Only DRAFTs can be changed; released and deprecated ones only with
        allow_overwrite_released=true, which you may only set when the user explicitly asked to
        change that released transformation. expand_component_code writes documentation and
        wirings into the stored code, strip_wiring discards the test wiring.

        Returns the new revision_hash and what the backend changed: the regenerated code header,
        or for workflows removed links and added workflow inputs/outputs.
        """
        trafo_id = parse_uuid(id)
        exactly_one(transformation, component_code)
        existing = read_revision_or_none(trafo_id)
        if existing is not None:
            check_expected_hash(existing, expected_revision_hash)
        submitted_content: Any = None
        submitted_code: str | None = None
        if component_code is not None:
            trafo, warnings = component_for_update_from_code(
                parse_component_code(component_code), trafo_id, existing
            )
            submitted_code = component_code
        else:
            assert transformation is not None  # noqa: S101
            if existing is not None:
                check_complete(transformation)
            data = dict(transformation)
            data.setdefault("id", id)
            trafo = trafo_from_json(data)
            if update_component_code:
                check_header_present(trafo)
            warnings = []
            submitted_content = transformation.get("content")
            if isinstance(submitted_content, str):
                submitted_code = submitted_content
        if existing is None:
            warnings += without_base_tag(trafo)
        else:
            check_base_tag_unchanged(trafo, existing)
        stored = await store_update(
            trafo_id,
            trafo,
            allow_overwrite_released=allow_overwrite_released,
            update_component_code=update_component_code,
            expand_component_code=expand_component_code,
            strip_wiring=strip_wiring,
        )
        action = "Updated" if existing is not None else "Created"
        return write_result(action, stored, warnings, submitted_code, submitted_content)

    @designer_tool(server, destructive=True)
    async def edit_component_code(
        id: str,  # noqa: A002
        expected_revision_hash: str,
        old_text: str,
        new_text: str,
        replace_all: bool = False,
        allow_overwrite_released: bool = False,
    ) -> str:
        """Replace an exact text in the stored code of a component, without sending it all.

        old_text must occur exactly once in the stored code as get_component_code returns it
        (without the line numbers), unless replace_all is true. It must not touch the generated
        header around COMPONENT_INFO and the def line of main: change inputs and outputs with
        update_transformation (io_interface in JSON or COMPONENT_INFO in component_code).
        expected_revision_hash and allow_overwrite_released as for update_transformation.
        """
        existing = read_revision(id)
        require_type(existing, Type.COMPONENT, "editing code")
        check_expected_hash(existing, expected_revision_hash)
        code = existing.content
        assert isinstance(code, str)  # noqa: S101
        if old_text == "":
            raise ToolError("old_text must not be empty.")
        count = code.count(old_text)
        if count == 0:
            raise ToolError(
                "old_text does not occur in the stored code. It must match the code as"
                " get_component_code returns it (without line numbers), not the expanded module"
                ' of get_transformation with format "code".'
            )
        if count > 1 and not replace_all:
            raise ToolError(
                f"old_text occurs {count} times in the stored code. Add surrounding lines to make"
                " it unique or set replace_all."
            )
        block = header_block(code)
        if block is not None:
            header_start = code.find(block)
            header_end = header_start + len(block)
            position = code.find(old_text)
            while position != -1:
                if position < header_end and position + len(old_text) > header_start:
                    raise ToolError(
                        "old_text touches the generated header around COMPONENT_INFO and the def"
                        " line of main, which the designer regenerates. Change inputs and outputs"
                        " with update_transformation (io_interface in JSON or COMPONENT_INFO in"
                        " component_code)."
                    )
                position = code.find(old_text, position + 1)
        new_code = code.replace(old_text, new_text, -1 if replace_all else 1)
        trafo = existing.model_copy(update={"content": new_code})
        stored = await store_update(
            existing.id,
            trafo,
            allow_overwrite_released=allow_overwrite_released,
            update_component_code=True,
        )
        assert isinstance(stored.content, str)  # noqa: S101
        replaced = "all occurrences" if replace_all and count > 1 else "1 occurrence"
        result = (
            f"Updated ({replaced} replaced): {revision_line(stored)}\n"
            f"revision_hash: {revision_hash(stored)}"
        )
        if stored.content != new_code:
            result += "\n" + code_feedback(new_code, stored.content)
        else:
            first_line = code[: code.find(old_text)].count("\n") + 1
            last_line = first_line + new_text.count("\n")
            result += "\nEdited lines:\n" + with_line_numbers(
                stored.content, max(first_line - 2, 1), last_line + 2
            )
        return result
