import json
from typing import Any

import pytest
from httpx import AsyncClient

from hetdesrun.persistence.dbservice.revision import read_single_transformation_revision
from tests.mcp.helpers import call_error, call_ok, store_base_component

SERIES_VALUES = json.dumps(
    {
        "2026-03-01T00:00:00Z": 1.0,
        "2026-03-01T01:00:00Z": 2.0,
        "2026-03-01T02:00:00Z": 4.0,
        "2026-03-01T03:00:00Z": 8.0,
    }
)


def operator_link(start: dict, end: dict, output: str, input_: str) -> dict:
    """A link from an output of one operator template to an input of another"""
    out = next(o for o in start["outputs"] if o["name"] == output)
    inp = next(i for i in end["inputs"] if i["name"] == input_)
    return {
        "start": {
            "operator": start["id"],
            "connector": {
                "id": out["id"],
                "name": out["name"],
                "data_type": out["data_type"],
                "position": {"x": 0, "y": 0},
            },
        },
        "end": {
            "operator": end["id"],
            "connector": {
                "id": inp["id"],
                "name": inp["name"],
                "data_type": inp["data_type"],
                "position": {"x": 0, "y": 0},
            },
        },
        "path": [],
    }


async def second_derivative_workflow(client: AsyncClient) -> tuple[dict, dict, dict]:
    """A workflow differentiating twice, built from operator templates as a model would"""
    component = store_base_component(tags=[])
    first = json.loads(
        (await call_ok(client, "get_operator_template", transformation_id=str(component.id))).text
    )
    second = json.loads(
        (
            await call_ok(
                client,
                "get_operator_template",
                transformation_id=str(component.id),
                x=500,
                name="Differentiate Time Series (2)",
            )
        ).text
    )
    workflow_input = first["inputs"]["timeseries"]["as_workflow_input"]
    workflow_output = second["outputs"]["result_series"]["as_workflow_output"]
    content = {
        "operators": [first["operator"], second["operator"]],
        "links": [
            workflow_input["link"],
            operator_link(first["operator"], second["operator"], "result_series", "timeseries"),
            workflow_output["link"],
        ],
        "inputs": [workflow_input["input"]],
        "outputs": [workflow_output["output"]],
        "constants": [],
    }
    return first, second, content


@pytest.mark.asyncio
async def test_operator_template_fits_the_transformation(mcp_client: AsyncClient) -> None:
    component = store_base_component()
    template = json.loads(
        (
            await call_ok(
                mcp_client, "get_operator_template", transformation_id=str(component.id), x=100
            )
        ).text
    )
    operator = template["operator"]
    assert operator["transformation_id"] == str(component.id)
    assert [i["id"] for i in operator["inputs"]] == [
        str(i.id) for i in component.io_interface.inputs
    ]
    exposed = {i["name"]: i["exposed"] for i in operator["inputs"]}
    assert exposed["timeseries"] is True
    assert exposed["output_mode"] is False
    assert "note" in template["inputs"]["output_mode"]
    workflow_input = template["inputs"]["timeseries"]["as_workflow_input"]
    assert workflow_input["input"]["position"] == {"x": -150, "y": 60}
    assert workflow_input["link"]["end"]["connector"]["id"] == operator["inputs"][0]["id"]
    assert template["outputs"]["result_series"]["as_workflow_output"]["output"]["position"] == {
        "x": 550,
        "y": 60,
    }


@pytest.mark.asyncio
async def test_create_and_execute_workflow_from_templates(mcp_client: AsyncClient) -> None:
    _, _, content = await second_derivative_workflow(mcp_client)
    result = await call_ok(
        mcp_client,
        "create_transformation",
        transformation={
            "type": "WORKFLOW",
            "name": "Second Derivative",
            "category": "Test",
            "content": content,
            "test_wiring": {
                "input_wirings": [
                    {"workflow_input_name": "timeseries", "filters": {"value": SERIES_VALUES}}
                ]
            },
        },
    )
    assert "The workflow was stored as submitted." in result.text, result.text
    assert "inputs: timeseries (SERIES); outputs: result_series (SERIES)" in result.text

    executed = await call_ok(mcp_client, "execute", id=result.trafo_id)
    assert "Execution of WORKFLOW Second Derivative (1.0.0): ok" in executed.text
    assert "- result_series (SERIES): Series, 2 values" in executed.text

    read = await call_ok(mcp_client, "get_transformation", id=result.trafo_id)
    assert read.revision_hash == result.revision_hash
    assert len(read.json_part()["content"]["operators"]) == 2


@pytest.mark.asyncio
async def test_invalid_links_and_inputs_are_reported(mcp_client: AsyncClient) -> None:
    _, _, content = await second_derivative_workflow(mcp_client)
    broken: dict[str, Any] = json.loads(json.dumps(content))
    # a link to a connector id the second operator does not have
    broken["links"][1]["end"]["connector"]["id"] = "00000000-0000-0000-0000-000000000001"
    # a workflow input referring to a connector id the first operator does not have
    broken["inputs"][0]["connector_id"] = "00000000-0000-0000-0000-000000000002"
    result = await call_ok(
        mcp_client,
        "create_transformation",
        transformation={
            "type": "WORKFLOW",
            "name": "Broken",
            "category": "Test",
            "content": broken,
        },
    )
    assert (
        "- link from Differentiate Time Series.result_series to Differentiate Time Series (2)"
        ".timeseries was removed"
    ) in result.text
    assert (
        "- link from workflow input or constant timeseries to Differentiate Time Series.timeseries"
        " was removed"
    ) in result.text
    assert "- workflow input timeseries at Differentiate Time Series.timeseries was removed" in (
        result.text
    )
    assert "inputs: (unnamed) (SERIES), (unnamed) (SERIES)" in result.text


@pytest.mark.asyncio
async def test_removed_links_and_added_inputs_are_reported(mcp_client: AsyncClient) -> None:
    first, second, content = await second_derivative_workflow(mcp_client)
    # without the link between the operators: the backend adds an unnamed workflow input for the
    # second operator's input and an unnamed output for the first operator's output
    content["links"] = [content["links"][0], content["links"][2]]
    content["operators"][1]["name"] = "Differentiate Time Series"
    result = await call_ok(
        mcp_client,
        "create_transformation",
        transformation={
            "type": "WORKFLOW",
            "name": "Unlinked",
            "category": "Test",
            "content": content,
        },
    )
    assert "The backend changed the submitted workflow:" in result.text
    assert (
        "renamed from 'Differentiate Time Series' to 'Differentiate Time Series (2)'" in result.text
    )
    assert "unnamed workflow input added at Differentiate Time Series (2).timeseries" in result.text
    assert "unnamed workflow output added at Differentiate Time Series.result_series" in result.text

    released = await call_error(mcp_client, "release_transformation", id=result.trafo_id)
    assert "needs a workflow input with a valid Python name and a link" in released.text


@pytest.mark.asyncio
async def test_update_workflow_with_hash_and_release(mcp_client: AsyncClient) -> None:
    _, _, content = await second_derivative_workflow(mcp_client)
    created = await call_ok(
        mcp_client,
        "create_transformation",
        transformation={
            "type": "WORKFLOW",
            "name": "Second Derivative",
            "category": "Test",
            "content": content,
        },
    )
    read = await call_ok(mcp_client, "get_transformation", id=created.trafo_id)
    data = read.json_part()
    data["content"]["inputs"][0]["name"] = "values"
    data["content"]["links"][0]["start"]["connector"]["name"] = "values"
    updated = await call_ok(
        mcp_client,
        "update_transformation",
        id=created.trafo_id,
        expected_revision_hash=read.revision_hash,
        transformation=data,
    )
    assert "inputs: values (SERIES)" in updated.text
    assert "The workflow was stored as submitted." in updated.text

    released = await call_ok(mcp_client, "release_transformation", id=created.trafo_id)
    assert released.text.startswith("Released: WORKFLOW 'Second Derivative'")
    assert str(read_single_transformation_revision(created.trafo_id).state) == "RELEASED"
