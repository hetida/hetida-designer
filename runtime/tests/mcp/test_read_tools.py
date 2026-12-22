import pytest
from httpx import AsyncClient

from hetdesrun.mcp.revisions import revision_hash
from hetdesrun.persistence.dbservice.revision import read_single_transformation_revision
from tests.mcp.helpers import call_error, call_ok, store_base_component


@pytest.mark.asyncio
async def test_search_transformations(mcp_client: AsyncClient) -> None:
    trafo = store_base_component()

    result = await call_ok(mcp_client, "search_transformations", query="differentiate")
    assert "'Differentiate Time Series' (1.0.0) [Arithmetic] RELEASED" in result.text
    assert str(trafo.id) in result.text
    assert "timeseries (SERIES)" in result.text
    assert 'output_mode (ENUM, values ["rate", "difference"], default "rate")' in result.text

    result = await call_ok(mcp_client, "search_transformations", query="nothing like xyzzy")
    assert result.text == "No matching transformations."

    result = await call_ok(mcp_client, "search_transformations", type="WORKFLOW")
    assert result.text == "No matching transformations."

    result = await call_ok(mcp_client, "search_transformations", category="arithmetic")
    assert str(trafo.id) in result.text


@pytest.mark.asyncio
async def test_search_transformations_by_tags(mcp_client: AsyncClient) -> None:
    trafo = store_base_component(tags=["Report", "wastewater"])

    async def found(**arguments: object) -> bool:
        result = await call_ok(mcp_client, "search_transformations", **arguments)
        assert (str(trafo.id) in result.text) != (result.text == "No matching transformations.")
        return str(trafo.id) in result.text

    assert await found(tags=["Report", "other"])
    assert not await found(tags=["Report", "other"], tag_conjunction="and")
    assert await found(tags=["Report", "wastewater"], tag_conjunction="and")
    assert not await found(tags=["report"])
    assert not await found(tags=["Report"], query="xyzzy")
    result = await call_ok(mcp_client, "search_transformations")
    assert "[Arithmetic] RELEASED tags=Report,wastewater id=" in result.text


@pytest.mark.asyncio
async def test_get_transformation_json_and_code(mcp_client: AsyncClient) -> None:
    trafo = store_base_component()
    stored_hash = revision_hash(read_single_transformation_revision(trafo.id))

    result = await call_ok(mcp_client, "get_transformation", id=str(trafo.id))
    assert result.revision_hash == stored_hash
    data = result.json_part()
    assert data["id"] == str(trafo.id)
    assert data["type"] == "COMPONENT"
    assert data["content"] == trafo.content

    result = await call_ok(mcp_client, "get_transformation", id=str(trafo.id), format="code")
    assert result.revision_hash == stored_hash
    assert '"""Documentation for Differentiate Time Series' in result.text
    assert "TEST_WIRING_FROM_PY_FILE_IMPORT = {" in result.text
    # the docstring is generated from the current documentation once, not duplicated
    assert result.text.count('"""Documentation for') == 1


@pytest.mark.asyncio
async def test_get_component_code_with_line_numbers(mcp_client: AsyncClient) -> None:
    trafo = store_base_component()
    result = await call_ok(
        mcp_client, "get_component_code", id=str(trafo.id), start_line=1, end_line=3
    )
    assert '    1  """Documentation for Differentiate Time Series' in result.text
    assert "    4  " not in result.text


@pytest.mark.asyncio
async def test_unknown_and_invalid_ids(mcp_client: AsyncClient) -> None:
    result = await call_error(
        mcp_client, "get_transformation", id="a9f00000-0000-0000-0000-000000000000"
    )
    assert "There is no transformation with id" in result.text
    result = await call_error(mcp_client, "get_transformation", id="nonsense")
    assert "not a valid UUID" in result.text


@pytest.mark.asyncio
async def test_code_format_only_for_components(mcp_client: AsyncClient) -> None:
    workflow = await call_ok(
        mcp_client,
        "create_transformation",
        transformation={"type": "WORKFLOW", "name": "Empty", "category": "Test"},
    )
    result = await call_error(mcp_client, "get_transformation", id=workflow.trafo_id, format="code")
    assert "only possible for a component" in result.text


@pytest.mark.asyncio
async def test_get_containing_workflows_without_workflows(mcp_client: AsyncClient) -> None:
    trafo = store_base_component()
    result = await call_ok(mcp_client, "get_containing_workflows", id=str(trafo.id))
    assert result.text == "No workflow contains this transformation."
