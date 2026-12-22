"""Tools for the lifecycle of transformations: release, deprecate, delete, revisions, copies

They mirror the actions of the designer UI, including its checks before releasing.
"""

import datetime
import keyword
import re
from uuid import UUID, uuid4

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from hetdesrun.backend.service.transformation_router import (
    create_transformation_revision as create_endpoint,
)
from hetdesrun.backend.service.transformation_router import (
    delete_transformation_revision as delete_endpoint,
)
from hetdesrun.backend.service.transformation_router import (
    upgrade_workflow_operator_with_new_rev as upgrade_operator_endpoint,
)
from hetdesrun.backend.service.transformation_router import (
    upgrade_workflow_operators as upgrade_operators_endpoint,
)
from hetdesrun.mcp.revisions import (
    check_expected_hash,
    parse_uuid,
    read_revision,
    revision_hash,
)
from hetdesrun.mcp.summaries import revision_line, workflow_adjustments
from hetdesrun.mcp.tools.common import (
    call_endpoint,
    designer_tool,
    require_type,
    stored_state_text,
)
from hetdesrun.mcp.tools.write import store_update, trafo_from_json
from hetdesrun.models.tags import BASE_TAG
from hetdesrun.persistence.dbservice.revision import (
    flag_deprecated_operators,
    select_multiple_transformation_revision_stubs,
)
from hetdesrun.persistence.models.io import IOInterface
from hetdesrun.persistence.models.transformation import TrafoUpdateState, TransformationRevision
from hetdesrun.persistence.models.workflow import WorkflowContent
from hetdesrun.utils import State, Type

SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def valid_io_name(name: str | None) -> bool:
    return name is not None and name.isidentifier() and not keyword.iskeyword(name)


def release_problems(trafo: TransformationRevision) -> list[str]:
    """The reasons why the designer UI would not release this transformation"""
    if trafo.type is Type.COMPONENT:
        if not trafo.io_interface.inputs and not trafo.io_interface.outputs:
            return ["the component has neither inputs nor outputs"]
        return []
    content = trafo.content
    assert isinstance(content, WorkflowContent)  # noqa: S101
    problems: list[str] = []
    if not content.operators:
        problems.append("the workflow has no operators")
    drafts = [op.name for op in content.operators if op.state is State.DRAFT]
    if drafts:
        problems.append(
            "it contains DRAFT operators ("
            + ", ".join(drafts)
            + "): release their transformations, then upgrade the operators"
            " (upgrade_workflow_operators)"
        )
    linked_ids = {link.start.connector.id for link in content.links} | {
        link.end.connector.id for link in content.links
    }
    constants = {(c.operator_id, c.connector_id) for c in content.constants}
    operator_inputs = {(op.id, inp.id): inp for op in content.operators for inp in op.inputs}
    for wf_input in content.inputs:
        key = (wf_input.operator_id, wf_input.connector_id)
        operator_input = operator_inputs.get(key)
        if key in constants or operator_input is None or not operator_input.exposed:
            continue
        if not valid_io_name(wf_input.name) or wf_input.id not in linked_ids:
            problems.append(
                f"the input {wf_input.connector_name} of operator {wf_input.operator_name} needs a"
                " workflow input with a valid Python name and a link, or a constant"
            )
    for wf_output in content.outputs:
        if (wf_output.operator_id, wf_output.connector_id) in constants:
            continue
        if not valid_io_name(wf_output.name) or wf_output.id not in linked_ids:
            problems.append(
                f"the output {wf_output.connector_name} of operator {wf_output.operator_name}"
                " needs a workflow output with a valid Python name and a link"
            )
    return problems


def with_state(trafo: TransformationRevision, state: State) -> TransformationRevision:
    now = datetime.datetime.now(datetime.UTC)
    data = trafo.model_dump()
    data["state"] = state
    if state is State.RELEASED:
        data["released_timestamp"] = now
    if state is State.DISABLED:
        data["disabled_timestamp"] = now
    return TransformationRevision(**data)


def next_version_tag(version_tag: str, suffix: str, increase: bool) -> str:
    """As the designer UI: increase the patch of semantic versions, else append the suffix"""
    match = SEMVER.match(version_tag)
    if increase and match:
        return f"{match.group(1)}.{match.group(2)}.{int(match.group(3)) + 1}"
    return f"{version_tag} {suffix}"


def copied(
    trafo: TransformationRevision,
    revision_group_id: UUID,
    version_tag: str,
    name: str | None = None,
    category: str | None = None,
    description: str | None = None,
) -> TransformationRevision:
    """A DRAFT copy with a new id, as the designer UI creates copies and new revisions"""
    data = trafo.model_dump()
    data.update(
        {
            "id": uuid4(),
            "revision_group_id": revision_group_id,
            "version_tag": version_tag,
            "state": State.DRAFT,
            "released_timestamp": None,
            "disabled_timestamp": None,
            "release_wiring": None,
            # copies are no base transformations
            "tags": [tag for tag in trafo.tags if tag != BASE_TAG],
        }
    )
    for key, value in (("name", name), ("category", category), ("description", description)):
        if value is not None:
            data[key] = value
    if trafo.type is Type.COMPONENT:
        # new ids for the inputs and outputs, as the designer UI does
        io_interface = IOInterface(**data["io_interface"])
        for io in io_interface.inputs + io_interface.outputs:
            io.id = uuid4()
        data["io_interface"] = io_interface.model_dump()
    else:
        # derived from the workflow content in the backend
        data["io_interface"] = {"inputs": [], "outputs": []}
    return trafo_from_json(data)


async def create_copy(copy: TransformationRevision) -> str:
    await call_endpoint(create_endpoint(copy))
    stored = read_revision(str(copy.id))
    return f"Created: {revision_line(stored)}\nrevision_hash: {revision_hash(stored)}"


def register(server: MCPServer) -> None:  # noqa: PLR0915
    @designer_tool(server, destructive=True)
    async def release_transformation(
        id: str,  # noqa: A002
        deprecate_other_revisions: bool = True,
    ) -> str:
        """Release a DRAFT transformation, as "Publish" in the designer UI. Only when asked.

        A released transformation cannot be changed anymore (only deprecated) and can be used in
        released workflows; its test wiring becomes its release wiring. The same checks as in the
        UI apply: components need inputs or outputs, workflows need operators, no DRAFT
        operators, and a named workflow input (or constant) and output with links for every
        operator input and output. Released components may only import released components.
        deprecate_other_revisions (default true, as in the UI) deprecates the other released
        revisions of its revision group.
        """
        trafo = read_revision(id)
        if trafo.state is not State.DRAFT:
            raise ToolError(f"{revision_line(trafo)} is not a DRAFT and cannot be released.")
        problems = release_problems(trafo)
        if problems:
            raise ToolError(
                f"{trafo.name} ({trafo.version_tag}) cannot be released:\n"
                + "\n".join(f"- {problem}" for problem in problems)
            )
        stored = await store_update(
            trafo.id, with_state(trafo, State.RELEASED), False, update_component_code=True
        )
        result = f"Released: {revision_line(stored)}\nrevision_hash: {revision_hash(stored)}"
        if deprecate_other_revisions:
            others = [
                stub
                for stub in select_multiple_transformation_revision_stubs(
                    revision_group_id=stored.revision_group_id, state=State.RELEASED
                )
                if stub.id != stored.id
            ]
            for stub in others:
                other = read_revision(str(stub.id))
                await store_update(
                    other.id, with_state(other, State.DISABLED), False, update_component_code=True
                )
                result += f"\nDeprecated: {revision_line(other)}"
        return result

    @designer_tool(server, destructive=True)
    async def deprecate_transformation(id: str) -> str:  # noqa: A002
        """Deprecate a RELEASED transformation, as in the designer UI. Only when asked.

        Deprecated transformations stay executable, also as operators of workflows, but are
        not offered for new work anymore; workflows should upgrade such operators.
        """
        trafo = read_revision(id)
        if trafo.state is not State.RELEASED:
            raise ToolError(f"{revision_line(trafo)} is not RELEASED and cannot be deprecated.")
        stored = await store_update(
            trafo.id, with_state(trafo, State.DISABLED), False, update_component_code=True
        )
        return f"Deprecated: {revision_line(stored)}"

    @designer_tool(server, destructive=True)
    async def delete_transformation(id: str) -> str:  # noqa: A002
        """Delete a DRAFT transformation permanently, as in the designer UI. Only when asked.

        Released and deprecated transformations cannot be deleted.
        """
        trafo = read_revision(id)
        await call_endpoint(delete_endpoint(trafo.id, ignore_state=False))
        return f"Deleted: {revision_line(trafo)}"

    @designer_tool(server)
    async def create_new_revision(
        id: str,  # noqa: A002
        version_tag: str | None = None,
    ) -> str:
        """Create a new DRAFT revision of a released or deprecated transformation.

        The way to change a released transformation without overwriting it, as "New revision"
        in the designer UI: a copy with a new id in the same revision group. version_tag
        defaults to the next patch version (e.g. 1.0.1 for 1.0.0) or "<version> Draft"; it
        must be unique within the revision group. Not possible for the components and
        workflows shipped with hetida designer (tag "base"): use copy_transformation.
        """
        trafo = read_revision(id)
        if trafo.state is State.DRAFT:
            raise ToolError(
                f"{revision_line(trafo)} is a DRAFT: change it directly with update_transformation."
            )
        if BASE_TAG in trafo.tags:
            raise ToolError(
                f"{revision_line(trafo)} is shipped with hetida designer and cannot get new"
                " revisions, they could conflict with those of later versions. Use"
                " copy_transformation to create an own transformation from it."
            )
        new_tag = version_tag or next_version_tag(trafo.version_tag, "Draft", increase=True)
        return await create_copy(copied(trafo, trafo.revision_group_id, new_tag))

    @designer_tool(server)
    async def copy_transformation(
        id: str,  # noqa: A002
        name: str | None = None,
        category: str | None = None,
        version_tag: str | None = None,
        description: str | None = None,
    ) -> str:
        """Copy a transformation into a new revision group (a new, independent transformation).

        As "Copy" in the designer UI: a DRAFT with a new id; version_tag defaults to
        "<version> Copy". Use create_new_revision instead for a new version of the same
        transformation.
        """
        trafo = read_revision(id)
        new_tag = version_tag or next_version_tag(trafo.version_tag, "Copy", increase=False)
        return await create_copy(
            copied(trafo, uuid4(), new_tag, name=name, category=category, description=description)
        )

    @designer_tool(server, destructive=True)
    async def upgrade_workflow_operators(
        id: str,  # noqa: A002
        expected_revision_hash: str,
        operator_id: str | None = None,
        new_transformation_id: str | None = None,
    ) -> str:
        """Upgrade operators of a DRAFT workflow to newer revisions of their transformations.

        Without operator_id, as the toolbar button in the designer: operators of DRAFT
        transformations are updated to their current state, operators of released or
        deprecated ones to the latest released revision of their revision group. With
        operator_id and new_transformation_id: that operator is upgraded to the given revision
        (of the same revision group). Links of inputs and outputs whose names and types stay
        are kept. expected_revision_hash as for update_transformation.
        """
        trafo = read_revision(id)
        require_type(trafo, Type.WORKFLOW, "upgrading operators")
        check_expected_hash(trafo, expected_revision_hash)
        submitted = trafo.model_dump(mode="json")["content"]
        if (operator_id is None) != (new_transformation_id is None):
            raise ToolError("Pass both operator_id and new_transformation_id, or neither.")
        if operator_id is not None and new_transformation_id is not None:
            awaitable = upgrade_operator_endpoint(
                trafo.id,
                parse_uuid(operator_id, "operator_id"),
                trafo,
                new_operator_transformation_revision_id=parse_uuid(
                    new_transformation_id, "new_transformation_id"
                ),
                allow_overwrite_released=False,
                update_component_code=True,
                expand_component_code=False,
                strip_wiring=False,
            )
        else:
            awaitable = upgrade_operators_endpoint(
                trafo.id,
                trafo,
                allow_overwrite_released=False,
                update_component_code=True,
                expand_component_code=False,
                strip_wiring=False,
            )
        try:
            result = await call_endpoint(awaitable)
        except ToolError as e:
            raise ToolError(str(e) + stored_state_text(trafo.id)) from e
        if result.update_state is not TrafoUpdateState.SUCCESS:
            raise ToolError(f"Not upgraded: {result.update_state}" + stored_state_text(trafo.id))
        stored = read_revision(id)
        stored_hash = revision_hash(stored)
        assert isinstance(stored.content, WorkflowContent)  # noqa: S101
        notes = workflow_adjustments(submitted, stored.content)
        # as the REST API does: operators of deprecated transformations are marked
        flag_deprecated_operators([stored])
        upgraded = [f"{op.name}: {op.version_tag} ({op.state})" for op in stored.content.operators]
        return (
            f"Upgraded: {revision_line(stored)}\nrevision_hash: {stored_hash}\n"
            "Operators now: "
            + "; ".join(upgraded)
            + ("\nChanges:\n" + "\n".join(f"- {note}" for note in notes) if notes else "")
        )
