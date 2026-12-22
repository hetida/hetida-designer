import json
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from hetdesrun.persistence.dbservice.revision import (
    read_single_transformation_revision,
    select_multiple_transformation_revision_stubs,
)
from hetdesrun.utils import State
from tests.mcp.helpers import call_error, call_ok, store_base_component
from tests.mcp.test_workflow_tools import second_derivative_workflow


def component_json(**changes: object) -> dict:
    data: dict = {
        "type": "COMPONENT",
        "name": "Pass Through Test",
        "category": "Test",
        "io_interface": {
            "inputs": [{"id": str(uuid4()), "name": "x", "data_type": "INT"}],
            "outputs": [{"id": str(uuid4()), "name": "y", "data_type": "INT"}],
        },
        "content": "",
    }
    data.update(changes)
    return data


@pytest.mark.asyncio
async def test_release_and_deprecate_a_component(mcp_client: AsyncClient) -> None:
    created = await call_ok(mcp_client, "create_transformation", transformation=component_json())

    released = await call_ok(mcp_client, "release_transformation", id=created.trafo_id)
    assert released.text.startswith("Released: COMPONENT 'Pass Through Test' (1.0.0) [Test]")
    stored = read_single_transformation_revision(created.trafo_id)
    assert stored.state is State.RELEASED
    assert '"state": "RELEASED"' in stored.content  # header regenerated as in the UI
    assert stored.release_wiring == stored.test_wiring

    result = await call_error(mcp_client, "release_transformation", id=created.trafo_id)
    assert "is not a DRAFT" in result.text
    result = await call_error(mcp_client, "delete_transformation", id=created.trafo_id)
    assert "cannot be deleted" in result.text

    deprecated = await call_ok(mcp_client, "deprecate_transformation", id=created.trafo_id)
    assert deprecated.text.startswith("Deprecated:")
    assert read_single_transformation_revision(created.trafo_id).state is State.DISABLED
    result = await call_error(mcp_client, "deprecate_transformation", id=created.trafo_id)
    assert "is not RELEASED" in result.text


@pytest.mark.asyncio
async def test_release_checks_as_in_the_ui(mcp_client: AsyncClient) -> None:
    created = await call_ok(
        mcp_client,
        "create_transformation",
        transformation=component_json(io_interface={"inputs": [], "outputs": []}),
    )
    result = await call_error(mcp_client, "release_transformation", id=created.trafo_id)
    assert "neither inputs nor outputs" in result.text

    empty = await call_ok(
        mcp_client,
        "create_transformation",
        transformation={"type": "WORKFLOW", "name": "Empty", "category": "Test"},
    )
    result = await call_error(mcp_client, "release_transformation", id=empty.trafo_id)
    assert "the workflow has no operators" in result.text


@pytest.mark.asyncio
async def test_release_refuses_workflows_with_draft_operators(mcp_client: AsyncClient) -> None:
    draft = await call_ok(mcp_client, "create_transformation", transformation=component_json())
    template = json.loads(
        (await call_ok(mcp_client, "get_operator_template", transformation_id=draft.trafo_id)).text
    )
    workflow_input = template["inputs"]["x"]["as_workflow_input"]
    workflow_output = template["outputs"]["y"]["as_workflow_output"]
    workflow = await call_ok(
        mcp_client,
        "create_transformation",
        transformation={
            "type": "WORKFLOW",
            "name": "With Draft",
            "category": "Test",
            "content": {
                "operators": [template["operator"]],
                "links": [workflow_input["link"], workflow_output["link"]],
                "inputs": [workflow_input["input"]],
                "outputs": [workflow_output["output"]],
            },
        },
    )
    # the template names the operator of a draft as the backend does
    assert template["operator"]["name"] == "(DRAFT) Pass Through Test"
    assert "The workflow was stored as submitted." in workflow.text
    result = await call_error(mcp_client, "release_transformation", id=workflow.trafo_id)
    assert "it contains DRAFT operators ((DRAFT) Pass Through Test)" in result.text
    assert "upgrade_workflow_operators" in result.text

    # release the component and upgrade the operator, then the workflow can be released
    await call_ok(mcp_client, "release_transformation", id=draft.trafo_id)
    current = (await call_ok(mcp_client, "get_transformation", id=workflow.trafo_id)).revision_hash
    upgraded = await call_ok(
        mcp_client,
        "upgrade_workflow_operators",
        id=workflow.trafo_id,
        expected_revision_hash=current,
    )
    assert "Pass Through Test: 1.0.0 (RELEASED)" in upgraded.text
    await call_ok(mcp_client, "release_transformation", id=workflow.trafo_id)


@pytest.mark.asyncio
async def test_new_revision_release_deprecates_the_other_revisions(
    mcp_client: AsyncClient,
) -> None:
    base = store_base_component(tags=["Report"])
    result = await call_error(mcp_client, "create_new_revision", id=str(uuid4()))
    assert "There is no transformation" in result.text

    revision = await call_ok(mcp_client, "create_new_revision", id=str(base.id))
    assert revision.text.startswith("Created: COMPONENT 'Differentiate Time Series' (1.0.1)")
    new = read_single_transformation_revision(revision.trafo_id)
    assert new.revision_group_id == base.revision_group_id
    assert new.state is State.DRAFT
    assert new.release_wiring is None
    assert new.tags == ["Report"]
    assert {inp.id for inp in new.io_interface.inputs}.isdisjoint(
        {inp.id for inp in base.io_interface.inputs}
    )

    result = await call_error(mcp_client, "create_new_revision", id=revision.trafo_id)
    assert "is a DRAFT" in result.text

    released = await call_ok(mcp_client, "release_transformation", id=revision.trafo_id)
    assert "Deprecated: COMPONENT 'Differentiate Time Series' (1.0.0)" in released.text
    assert read_single_transformation_revision(base.id).state is State.DISABLED


@pytest.mark.asyncio
async def test_copy_and_delete(mcp_client: AsyncClient) -> None:
    base = store_base_component()
    copy = await call_ok(
        mcp_client, "copy_transformation", id=str(base.id), name="My Differentiate"
    )
    assert copy.text.startswith("Created: COMPONENT 'My Differentiate' (1.0.0 Copy)")
    copied = read_single_transformation_revision(copy.trafo_id)
    assert copied.revision_group_id != base.revision_group_id
    assert copied.state is State.DRAFT

    deleted = await call_ok(mcp_client, "delete_transformation", id=copy.trafo_id)
    assert deleted.text.startswith("Deleted: COMPONENT 'My Differentiate'")
    assert UUID(copy.trafo_id) not in {
        stub.id for stub in select_multiple_transformation_revision_stubs()
    }


@pytest.mark.asyncio
async def test_upgrade_single_operator_to_a_new_revision(mcp_client: AsyncClient) -> None:
    _, _, content = await second_derivative_workflow(mcp_client)
    workflow = await call_ok(
        mcp_client,
        "create_transformation",
        transformation={
            "type": "WORKFLOW",
            "name": "Twice",
            "category": "Test",
            "content": content,
        },
    )
    base_id = content["operators"][0]["transformation_id"]
    revision = await call_ok(mcp_client, "create_new_revision", id=base_id)
    await call_ok(mcp_client, "release_transformation", id=revision.trafo_id)

    result = await call_error(
        mcp_client,
        "upgrade_workflow_operators",
        id=workflow.trafo_id,
        expected_revision_hash=workflow.revision_hash,
        operator_id=content["operators"][0]["id"],
    )
    assert "Pass both" in result.text

    upgraded = await call_ok(
        mcp_client,
        "upgrade_workflow_operators",
        id=workflow.trafo_id,
        expected_revision_hash=workflow.revision_hash,
        operator_id=content["operators"][0]["id"],
        new_transformation_id=revision.trafo_id,
    )
    assert "Differentiate Time Series: 1.0.1 (RELEASED)" in upgraded.text
    assert "Differentiate Time Series (2): 1.0.0 (DISABLED)" in upgraded.text


@pytest.mark.asyncio
async def test_base_components_can_only_be_copied(mcp_client: AsyncClient) -> None:
    base = store_base_component(tags=["base", "Report"])
    result = await call_error(mcp_client, "create_new_revision", id=str(base.id))
    assert "cannot get new revisions" in result.text
    assert "copy_transformation" in result.text
    assert len(select_multiple_transformation_revision_stubs()) == 1

    copy = await call_ok(mcp_client, "copy_transformation", id=str(base.id))
    stored = read_single_transformation_revision(copy.trafo_id)
    assert stored.tags == ["Report"]
    assert '"tags": ["Report"],' in stored.content
    assert stored.revision_group_id != base.revision_group_id
