import json
from uuid import uuid4

import pytest
from httpx import AsyncClient

from tests.mcp.helpers import call_error, call_ok, store_base_component


async def component_with_body(client: AsyncClient, body: str, outputs: list[dict]) -> str:
    """A draft component with one SERIES input "series" and the given main body"""
    created = await call_ok(
        client,
        "create_transformation",
        transformation={
            "type": "COMPONENT",
            "name": f"Test {uuid4().hex[:6]}",
            "category": "Test",
            "io_interface": {
                "inputs": [{"id": str(uuid4()), "name": "series", "data_type": "SERIES"}],
                "outputs": outputs,
            },
            "content": "",
            "test_wiring": {
                "input_wirings": [
                    {
                        "workflow_input_name": "series",
                        "filters": {
                            "value": json.dumps(
                                {"2026-01-01T00:00:00Z": 1.0, "2026-01-01T01:00:00Z": 3.0}
                            )
                        },
                    }
                ]
            },
        },
    )
    await call_ok(
        client,
        "edit_component_code",
        id=created.trafo_id,
        expected_revision_hash=created.revision_hash,
        old_text="    # write your function code here.\n    pass\n",
        new_text=body,
    )
    return created.trafo_id


@pytest.mark.asyncio
async def test_run_unit_tests(mcp_client: AsyncClient) -> None:
    trafo = store_base_component()
    result = await call_ok(mcp_client, "run_unit_tests", id=str(trafo.id))
    first_line = result.text.splitlines()[0]
    assert first_line.startswith("pytest result: ")
    assert " passed" in first_line
    assert "failed" not in first_line


@pytest.mark.asyncio
async def test_run_unit_tests_reports_failures(mcp_client: AsyncClient) -> None:
    trafo_id = await component_with_body(
        mcp_client,
        '    return {"result": series}\n\n\ndef test_fails():\n    assert 1 == 2\n',
        [{"id": str(uuid4()), "name": "result", "data_type": "SERIES"}],
    )
    result = await call_ok(mcp_client, "run_unit_tests", id=trafo_id)
    assert result.text.splitlines()[0].startswith("pytest result: 1 failed")
    assert "assert 1 == 2" in result.text


@pytest.mark.asyncio
async def test_execute_component_summarizes_outputs_and_logs(mcp_client: AsyncClient) -> None:
    trafo_id = await component_with_body(
        mcp_client,
        '    logger.info("got %s values", len(series))\n'
        '    return {"result": series * 2, "count": len(series)}\n',
        [
            {"id": str(uuid4()), "name": "result", "data_type": "SERIES"},
            {"id": str(uuid4()), "name": "count", "data_type": "INT"},
        ],
    )
    result = await call_ok(mcp_client, "execute", id=trafo_id)
    assert result.text.splitlines()[0].startswith("Execution of COMPONENT Test ")
    assert result.text.splitlines()[0].endswith(": ok")
    assert "- result (SERIES): Series, 2 values, dtype" in result.text
    assert "2026-01-01 01:00:00+00:00    6" in result.text
    assert "- count (INT): int: 2" in result.text
    assert "INFO Test " in result.text
    assert "got 2 values" in result.text

    result = await call_ok(
        mcp_client,
        "execute",
        id=trafo_id,
        wiring={
            "input_wirings": [
                {
                    "workflow_input_name": "series",
                    "filters": {"value": '{"2026-01-01T00:00:00Z": 5.0}'},
                }
            ]
        },
    )
    assert "- count (INT): int: 1" in result.text

    result = await call_error(mcp_client, "execute", id=trafo_id, use_release_wiring=True)
    assert "has no release wiring" in result.text


@pytest.mark.asyncio
async def test_execute_reports_errors_with_line(mcp_client: AsyncClient) -> None:
    trafo_id = await component_with_body(
        mcp_client,
        '    raise ValueError("broken on purpose")\n',
        [{"id": str(uuid4()), "name": "result", "data_type": "SERIES"}],
    )
    result = await call_ok(mcp_client, "execute", id=trafo_id)
    assert "Error ValueError: broken on purpose" in result.text
    assert "location: " in result.text
    assert ", line " in result.text
    assert "Traceback:" in result.text


@pytest.mark.asyncio
async def test_execute_summarizes_plots(mcp_client: AsyncClient) -> None:
    trafo_id = await component_with_body(
        mcp_client,
        "    import plotly.graph_objects as go\n"
        "    from hdutils import plotly_fig_to_json_dict\n"
        "    fig = go.Figure(go.Scatter(x=series.index, y=series.values))\n"
        '    fig.update_layout(title="Values")\n'
        '    return {"plot": plotly_fig_to_json_dict(fig)}\n',
        [{"id": str(uuid4()), "name": "plot", "data_type": "PLOTLYJSON"}],
    )
    result = await call_ok(mcp_client, "execute", id=trafo_id)
    assert "- plot (PLOTLYJSON): Plotly figure: 1 traces (1 scatter), title 'Values'" in (
        result.text
    )
