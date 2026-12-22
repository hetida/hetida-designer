"""Reading, hashing and converting transformation revisions for the MCP tools

Components can be passed to and read from the tools as Python code in the designer's file format
(module docstring = documentation, COMPONENT_INFO, main, TEST_WIRING_FROM_PY_FILE_IMPORT,
RELEASE_WIRING, unit tests), the format of the base transformations and of hdctl exports. Parsing
uses the existing import path (transformation_revision_from_python_code) and intercepts its
pitfalls for working on stored revisions: it assumes RELEASED without a state, takes ids from the
code, derives the ids of inputs and outputs from their names and only logs unparsable wirings.
"""

import ast
import hashlib
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID, uuid4

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import ValidationError

from hetdesrun.component.code import expand_code, generate_function_header
from hetdesrun.component.code_utils import (
    CodeParsingException,
    get_global_from_code,
    get_module_doc_string,
    update_module_level_variable,
)
from hetdesrun.component.load import ComponentCodeImportError
from hetdesrun.models.tags import BASE_TAG
from hetdesrun.models.wiring import WorkflowWiring
from hetdesrun.persistence.dbservice.exceptions import DBNotFoundError
from hetdesrun.persistence.dbservice.revision import read_single_transformation_revision
from hetdesrun.persistence.models.io import IOInterface
from hetdesrun.persistence.models.transformation import TransformationRevision
from hetdesrun.trafoutils.io.load import transformation_revision_from_python_code
from hetdesrun.utils import State, Type

HEADER_START = "# ***** DO NOT EDIT LINES BELOW *****"
HEADER_END = "    # ***** DO NOT EDIT LINES ABOVE *****\n"
DOCSTRING_PREFIX = "Documentation for "


def revision_hash(trafo: TransformationRevision) -> str:
    """Hash of a stored revision, to detect changes between reading and writing it

    Computed from a revision as read from the database (not from one changed afterwards, e.g. by
    flag_deprecated_operators), so reading an unchanged revision twice gives the same hash.
    """
    return hashlib.sha256(trafo.model_dump_json().encode()).hexdigest()[:16]


def parse_uuid(value: str, what: str = "id") -> UUID:
    try:
        return UUID(str(value))
    except ValueError as e:
        raise ToolError(f"{what} {value!r} is not a valid UUID.") from e


def read_revision(id: str) -> TransformationRevision:  # noqa: A002
    try:
        return read_single_transformation_revision(parse_uuid(id))
    except DBNotFoundError as e:
        raise ToolError(f"There is no transformation with id {id}.") from e


def read_revision_or_none(id: UUID) -> TransformationRevision | None:  # noqa: A002
    try:
        return read_single_transformation_revision(id)
    except DBNotFoundError:
        return None


def check_expected_hash(stored: TransformationRevision, expected_revision_hash: str | None) -> None:
    if not expected_revision_hash:
        raise ToolError(
            f"expected_revision_hash is required for changing the existing transformation"
            f" {stored.id}: pass the revision_hash returned by your last read or write of it."
        )
    current = revision_hash(stored)
    if expected_revision_hash != current:
        raise ToolError(
            f"The transformation {stored.name} ({stored.version_tag}) with id {stored.id} was"
            f" changed since you read it (expected revision_hash {expected_revision_hash},"
            f" current {current}), e.g. by the user in the designer UI. Nothing was written. Read"
            " it again, apply your change to the current state and tell the user."
        )


def is_base_tag(tag: str) -> bool:
    """Whether the tag is the reserved tag in any spelling, e.g. Base"""
    return tag.casefold() == BASE_TAG


def without_base_tag(trafo: TransformationRevision) -> list[str]:
    """Remove the reserved tag from a transformation to create, returning warnings

    E.g. if the code of a base component is the starting point of a new component.
    """
    if not any(is_base_tag(tag) for tag in trafo.tags):
        return []
    trafo.tags = [tag for tag in trafo.tags if not is_base_tag(tag)]
    return [
        (
            f'The tag "{BASE_TAG}" was removed, it is reserved for the components and workflows'
            " shipped with hetida designer."
        )
    ]


def check_base_tag_unchanged(
    trafo: TransformationRevision, existing: TransformationRevision
) -> None:
    """As in the designer UI, the reserved tag can neither be added nor removed"""
    if "tags" not in trafo.model_fields_set:
        # the stored tags are kept
        return
    if [tag for tag in trafo.tags if is_base_tag(tag)] != [
        tag for tag in existing.tags if is_base_tag(tag)
    ]:
        raise ToolError(
            f'The tag "{BASE_TAG}" is reserved for the components and workflows shipped with'
            " hetida designer. It can neither be added nor removed."
        )


def validation_error_text(error: ValidationError) -> str:
    return "\n".join(
        f"- {'.'.join(str(part) for part in err['loc']) or '(root)'}: {err['msg']}"
        for err in error.errors(include_url=False)
    )


def strip_module_docstring(code: str) -> str:
    """The code without its module docstring (and the blank lines after it)"""
    try:
        module = ast.parse(code)
    except SyntaxError:
        return code
    if not (
        module.body
        and isinstance(module.body[0], ast.Expr)
        and isinstance(module.body[0].value, ast.Constant)
        and isinstance(module.body[0].value.value, str)
    ):
        return code
    docstring = module.body[0]
    lines = code.splitlines(keepends=True)
    remaining = lines[docstring.end_lineno or docstring.lineno :]
    while remaining and remaining[0].strip() == "":
        remaining = remaining[1:]
    return "".join(lines[: docstring.lineno - 1] + remaining)


def code_for_reading(trafo: TransformationRevision) -> str:
    """The complete module of a component in the designer's file format

    Like "Update and expand code" in the designer, without storing: the documentation as module
    docstring, the test wiring and the release wiring are written into the code. A module
    docstring already in the stored code is replaced by the current documentation, which may
    have been changed in the designer since.
    """
    assert isinstance(trafo.content, str)  # noqa: S101
    current = trafo.model_copy(update={"content": strip_module_docstring(trafo.content)})
    return expand_code(current)


def documentation_from_docstring(docstring: str) -> str:
    """The documentation part of a module docstring

    Docstrings of designer components start with a summary line like "Documentation for <name>"
    and a blank line, which the import path drops. A docstring starting with a markdown heading
    is the documentation as a whole: models often write it that way, and the import path would
    lose the heading.
    """
    lines = docstring.splitlines()
    if lines and lines[0].startswith(DOCSTRING_PREFIX):
        lines = lines[2:] if len(lines) > 1 and lines[1].strip() == "" else lines[1:]
    elif len(lines) > 1 and not lines[0].lstrip().startswith("#") and lines[1].strip() == "":
        lines = lines[2:]
    return "\n".join(lines).strip() + "\n"


@dataclass
class ParsedComponentCode:
    trafo: TransformationRevision
    component_info: dict
    has_docstring: bool
    has_test_wiring: bool
    has_release_wiring: bool
    warnings: list[str] = field(default_factory=list)


def optional_global(code: str, name: str) -> tuple[bool, Any]:
    """Whether the module assigns the global and its literal value"""
    marker = object()
    value = get_global_from_code(code, name, default_value=marker)
    if value is marker:
        return False, None
    return True, value


def parse_component_code(code: str) -> ParsedComponentCode:
    """Parse a component module via the designer's import path, raising ToolErrors

    Raises ToolError for code which cannot be parsed, without COMPONENT_INFO or without the
    generated header around COMPONENT_INFO and main.
    """
    warnings: list[str] = []
    try:
        has_component_info, component_info = optional_global(code, "COMPONENT_INFO")
        docstring = get_module_doc_string(code)
        has_test_wiring, test_wiring = optional_global(code, "TEST_WIRING_FROM_PY_FILE_IMPORT")
        has_release_wiring, release_wiring = optional_global(code, "RELEASE_WIRING")
        parsable_code = code
        if isinstance(component_info, dict) and "id" not in component_info:
            # the import path requires an id, new components may come without one
            parsable_code = update_module_level_variable(
                code, "COMPONENT_INFO", component_info | {"id": str(uuid4())}
            )
        trafo = transformation_revision_from_python_code(parsable_code)
    except (CodeParsingException, ComponentCodeImportError) as e:
        raise ToolError(f"The component code cannot be parsed:\n{str(e)}") from e
    except ValidationError as e:
        raise ToolError(
            "COMPONENT_INFO of the component code is invalid:\n" + validation_error_text(e)
        ) from e

    if not has_component_info or not isinstance(component_info, dict):
        raise ToolError(
            "The component code has no COMPONENT_INFO dictionary. It defines inputs, outputs,"
            ' name, category, description and version_tag, see get_guide("component").'
        )

    if HEADER_START not in code or HEADER_END not in code:
        raise ToolError(
            "The component code lacks the generated header around COMPONENT_INFO and main, which"
            " the designer keeps up to date. Use exactly this block (generated from your"
            " COMPONENT_INFO) in place of your COMPONENT_INFO and the def line of main, followed"
            " by the body of main:\n\n" + generate_function_header(trafo)
        )

    if has_test_wiring and test_wiring is not None:
        try:
            WorkflowWiring(**test_wiring)
        except (TypeError, ValueError) as e:
            has_test_wiring = False
            warnings.append(
                "TEST_WIRING_FROM_PY_FILE_IMPORT is no valid wiring and was ignored, the stored"
                f" test wiring is kept:\n{str(e)}"
            )
    if has_release_wiring and release_wiring is not None:
        try:
            WorkflowWiring(**release_wiring)
        except (TypeError, ValueError) as e:
            has_release_wiring = False
            warnings.append(
                "RELEASE_WIRING is no valid wiring and was ignored, the stored release wiring is"
                f" kept:\n{str(e)}"
            )

    if docstring is not None:
        trafo.documentation = documentation_from_docstring(docstring)

    return ParsedComponentCode(
        trafo=trafo,
        component_info=component_info,
        has_docstring=docstring is not None,
        has_test_wiring=has_test_wiring,
        has_release_wiring=has_release_wiring,
        warnings=warnings,
    )


def keep_io_ids_of_same_names(io_interface: IOInterface, existing: IOInterface) -> None:
    """Keep the ids of inputs and outputs whose names did not change

    The import path derives the ids from the names, while components created in the designer
    have random ids. Workflows refer to them, so they must not change.
    """
    input_ids = {inp.name: inp.id for inp in existing.inputs}
    output_ids = {out.name: out.id for out in existing.outputs}
    for inp in io_interface.inputs:
        if inp.name in input_ids:
            inp.id = input_ids[inp.name]
    for out in io_interface.outputs:
        if out.name in output_ids:
            out.id = output_ids[out.name]


def component_for_update_from_code(
    parsed: ParsedComponentCode,
    id: UUID,  # noqa: A002
    existing: TransformationRevision | None,
) -> tuple[TransformationRevision, list[str]]:
    """The revision to store when updating (or creating, if not existing) via code mode

    id, revision group, state and timestamps come from the stored revision; documentation,
    wirings and tags missing in the code are kept.
    """
    warnings = list(parsed.warnings)
    info = parsed.component_info
    trafo = parsed.trafo
    if "id" in info and str(info["id"]) != str(id):
        raise ToolError(
            f"The id in COMPONENT_INFO ({info['id']}) differs from the id {id} to update. Use"
            " the id of the transformation you update in COMPONENT_INFO (or leave it out), or"
            " create_transformation for a new one."
        )
    if existing is None:
        return component_for_create_from_code(parsed, id=id)

    if existing.type is not Type.COMPONENT:
        raise ToolError(f"The transformation {id} is a workflow, component code is not possible.")
    if "revision_group_id" in info and str(info["revision_group_id"]) != str(
        existing.revision_group_id
    ):
        warnings.append(
            "revision_group_id in COMPONENT_INFO differs from the stored one and was ignored."
        )
    if "state" in info and str(info["state"]) != str(existing.state):
        warnings.append(
            f"state {info['state']} in COMPONENT_INFO was ignored, the state stays"
            f" {existing.state}: use release_transformation or deprecate_transformation."
        )
    keep_io_ids_of_same_names(trafo.io_interface, existing.io_interface)
    update: dict[str, Any] = {
        "id": existing.id,
        "revision_group_id": existing.revision_group_id,
        "state": existing.state,
        "released_timestamp": existing.released_timestamp,
        "disabled_timestamp": existing.disabled_timestamp,
    }
    if "tags" not in info:
        update["tags"] = existing.tags
    if not parsed.has_docstring:
        update["documentation"] = existing.documentation
    if not parsed.has_test_wiring:
        update["test_wiring"] = existing.test_wiring
    if not parsed.has_release_wiring:
        update["release_wiring"] = existing.release_wiring
    return revalidated(trafo, update), warnings


def component_for_create_from_code(
    parsed: ParsedComponentCode,
    id: UUID | None = None,  # noqa: A002
) -> tuple[TransformationRevision, list[str]]:
    """The revision to store when creating via code mode: always a DRAFT"""
    warnings = list(parsed.warnings)
    info = parsed.component_info
    if "state" in info and str(info["state"]) != str(State.DRAFT):
        warnings.append(
            f"state {info['state']} in COMPONENT_INFO was ignored, new transformations are"
            " DRAFTs: use release_transformation to release it."
        )
    update: dict[str, Any] = {
        "id": id or (parsed.trafo.id if "id" in info else uuid4()),
        "revision_group_id": (
            parsed.trafo.revision_group_id if "revision_group_id" in info else uuid4()
        ),
        "state": State.DRAFT,
        "released_timestamp": None,
        "disabled_timestamp": None,
    }
    if not parsed.has_docstring:
        update["documentation"] = ""
    return revalidated(parsed.trafo, update), warnings


def revalidated(trafo: TransformationRevision, update: dict[str, Any]) -> TransformationRevision:
    data = trafo.model_dump()
    data.update(update)
    try:
        return TransformationRevision(**data)
    except ValidationError as e:
        raise ToolError("The component is invalid:\n" + validation_error_text(e)) from e
