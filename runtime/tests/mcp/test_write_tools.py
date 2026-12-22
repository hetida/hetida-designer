import re
from collections.abc import Callable
from pathlib import Path
from uuid import uuid4

import pytest
from httpx import AsyncClient

from hetdesrun.persistence.dbservice.revision import read_single_transformation_revision
from hetdesrun.utils import State
from tests.mcp.helpers import (
    DIFFERENTIATE,
    ToolResult,
    call_error,
    call_ok,
    store_base_component,
)


def new_component_json(**changes: object) -> dict:
    data: dict = {
        "type": "COMPONENT",
        "name": "Add Offset",
        "category": "Test",
        "description": "Adds an offset",
        "io_interface": {
            "inputs": [
                {"id": str(uuid4()), "name": "series", "data_type": "SERIES"},
                {
                    "id": str(uuid4()),
                    "name": "offset",
                    "data_type": "FLOAT",
                    "type": "OPTIONAL",
                    "value": "1.0",
                },
            ],
            "outputs": [{"id": str(uuid4()), "name": "result", "data_type": "SERIES"}],
        },
        "content": "",
    }
    data.update(changes)
    return data


def code_without_ids_and_state(path: Path = DIFFERENTIATE) -> str:
    """A base component's code as a new component: without ids, state and timestamps"""
    code = path.read_text()
    return re.sub(
        r'^    "(id|revision_group_id|state|released_timestamp|disabled_timestamp)": .*\n',
        "",
        code,
        flags=re.MULTILINE,
    )


@pytest.mark.asyncio
async def test_create_component_from_json_generates_code_stub(mcp_client: AsyncClient) -> None:
    result = await call_ok(mcp_client, "create_transformation", transformation=new_component_json())
    assert result.text.startswith("Created: COMPONENT 'Add Offset' (1.0.0) [Test] DRAFT")
    assert 'inputs: series (SERIES), offset (FLOAT, default "1.0")' in result.text
    assert "Stored code:" in result.text
    assert "def main(*, series, offset=1.0):" in result.text

    stored = read_single_transformation_revision(result.trafo_id)
    assert stored.state is State.DRAFT
    assert result.revision_hash


@pytest.mark.asyncio
async def test_create_is_always_a_draft(mcp_client: AsyncClient) -> None:
    result = await call_ok(
        mcp_client,
        "create_transformation",
        transformation=new_component_json(state="RELEASED"),
    )
    assert "state RELEASED was ignored" in result.text
    assert read_single_transformation_revision(result.trafo_id).state is State.DRAFT

    result = await call_ok(
        mcp_client,
        "create_transformation",
        component_code=DIFFERENTIATE.read_text().replace(
            '"id": "2da73403-dfc7-4168-bbf4-324c4e6c97db"', f'"id": "{uuid4()}"'
        ),
    )
    assert "state RELEASED in COMPONENT_INFO was ignored" in result.text
    stored = read_single_transformation_revision(result.trafo_id)
    assert stored.state is State.DRAFT
    assert stored.released_timestamp is None


@pytest.mark.asyncio
async def test_create_needs_type_and_exactly_one_input(mcp_client: AsyncClient) -> None:
    result = await call_error(mcp_client, "create_transformation", transformation={"name": "x"})
    assert '"type"' in result.text
    result = await call_error(mcp_client, "create_transformation")
    assert "exactly one of" in result.text
    result = await call_error(
        mcp_client, "create_transformation", transformation={"type": "COMPONENT"}
    )
    assert "name" in result.text


@pytest.mark.asyncio
async def test_create_from_code_with_existing_id_is_an_error(mcp_client: AsyncClient) -> None:
    store_base_component()
    result = await call_error(
        mcp_client, "create_transformation", component_code=DIFFERENTIATE.read_text()
    )
    assert "exists already" in result.text


@pytest.mark.asyncio
async def test_create_from_code(mcp_client: AsyncClient) -> None:
    result = await call_ok(
        mcp_client, "create_transformation", component_code=code_without_ids_and_state()
    )
    assert result.text.count("\n- ") == 1
    assert 'Warnings:\n- The tag "base" was removed' in result.text
    stored = read_single_transformation_revision(result.trafo_id)
    assert stored.tags == []
    assert stored.name == "Differentiate Time Series"
    assert stored.state is State.DRAFT
    assert stored.documentation.startswith("# Differentiate Time Series")
    assert [inp.name for inp in stored.io_interface.inputs][0] == "timeseries"
    assert stored.test_wiring.input_wirings[0].workflow_input_name == "timeseries"
    assert f'"id": "{stored.id}"' in stored.content  # header regenerated with the new id

    run = await call_ok(mcp_client, "run_unit_tests", id=result.trafo_id)
    assert " passed" in run.text.split("\n")[0]
    assert "failed" not in run.text.split("\n")[0]


@pytest.mark.asyncio
async def test_update_needs_the_current_revision_hash(mcp_client: AsyncClient) -> None:
    created = await call_ok(
        mcp_client, "create_transformation", transformation=new_component_json()
    )
    read = await call_ok(mcp_client, "get_transformation", id=created.trafo_id)
    assert read.revision_hash == created.revision_hash
    data = read.json_part()
    data["description"] = "Adds a configurable offset"

    result = await call_error(
        mcp_client, "update_transformation", id=created.trafo_id, transformation=data
    )
    assert "expected_revision_hash is required" in result.text

    # partial updates are a mistake: the revision is replaced as a whole
    result = await call_error(
        mcp_client,
        "update_transformation",
        id=created.trafo_id,
        expected_revision_hash=read.revision_hash,
        transformation={"description": "only this"},
    )
    assert "must be the complete transformation" in result.text
    assert "Missing: type, name, version_tag, state, io_interface, content." in result.text

    result = await call_error(
        mcp_client,
        "update_transformation",
        id=created.trafo_id,
        expected_revision_hash="0000000000000000",
        transformation=data,
    )
    assert "was changed since you read it" in result.text
    assert read_single_transformation_revision(created.trafo_id).description == "Adds an offset"

    result = await call_ok(
        mcp_client,
        "update_transformation",
        id=created.trafo_id,
        expected_revision_hash=read.revision_hash,
        transformation=data,
    )
    assert result.text.startswith("Updated:")
    assert result.revision_hash != read.revision_hash
    # the description is part of COMPONENT_INFO in the generated header
    assert "The code was stored with the generated header regenerated:" in result.text
    assert '"description": "Adds a configurable offset"' in result.text
    assert read_single_transformation_revision(created.trafo_id).description == (
        "Adds a configurable offset"
    )

    # the old hash is outdated now
    result = await call_error(
        mcp_client,
        "update_transformation",
        id=created.trafo_id,
        expected_revision_hash=read.revision_hash,
        transformation=data,
    )
    assert "was changed since you read it" in result.text


@pytest.mark.asyncio
async def test_update_json_regenerates_the_header_from_the_io_interface(
    mcp_client: AsyncClient,
) -> None:
    created = await call_ok(
        mcp_client, "create_transformation", transformation=new_component_json()
    )
    read = await call_ok(mcp_client, "get_transformation", id=created.trafo_id)
    data = read.json_part()
    data["io_interface"]["inputs"].append(
        {"id": str(uuid4()), "name": "factor", "data_type": "INT"}
    )
    result = await call_ok(
        mcp_client,
        "update_transformation",
        id=created.trafo_id,
        expected_revision_hash=read.revision_hash,
        transformation=data,
    )
    assert "The code was stored with the generated header regenerated:" in result.text
    assert "def main(*, series, factor, offset=1.0):" in result.text


@pytest.mark.asyncio
async def test_update_json_component_code_needs_the_header(mcp_client: AsyncClient) -> None:
    created = await call_ok(
        mcp_client, "create_transformation", transformation=new_component_json()
    )
    read = await call_ok(mcp_client, "get_transformation", id=created.trafo_id)
    data = read.json_part()
    data["content"] = "def main(*, series, offset=1.0):\n    return {'result': series + offset}\n"
    result = await call_error(
        mcp_client,
        "update_transformation",
        id=created.trafo_id,
        expected_revision_hash=read.revision_hash,
        transformation=data,
    )
    assert "lacks the generated header" in result.text


@pytest.mark.asyncio
async def test_code_mode_round_trip_without_loss(mcp_client: AsyncClient) -> None:
    created = await call_ok(
        mcp_client, "create_transformation", transformation=new_component_json()
    )
    before = read_single_transformation_revision(created.trafo_id)
    read = await call_ok(mcp_client, "get_transformation", id=created.trafo_id, format="code")
    code = read.text[read.text.index('"""Documentation for') :]

    result = await call_ok(
        mcp_client,
        "update_transformation",
        id=created.trafo_id,
        expected_revision_hash=read.revision_hash,
        component_code=code,
    )
    after = read_single_transformation_revision(created.trafo_id)
    for attribute in (
        "id",
        "revision_group_id",
        "name",
        "category",
        "description",
        "version_tag",
        "state",
        "io_interface",  # including the random ids of the inputs and outputs
        "test_wiring",
        "release_wiring",
    ):
        assert getattr(after, attribute) == getattr(before, attribute), attribute
    assert after.documentation.strip() == before.documentation.strip()
    assert "Warnings" not in result.text


@pytest.mark.asyncio
async def test_code_mode_changes_inputs_via_component_info(mcp_client: AsyncClient) -> None:
    created = await call_ok(
        mcp_client, "create_transformation", component_code=code_without_ids_and_state()
    )
    before = read_single_transformation_revision(created.trafo_id)
    read = await call_ok(mcp_client, "get_transformation", id=created.trafo_id, format="code")
    code = read.text[read.text.index('"""Documentation for') :]
    code = code.replace(
        '"max_gap": {"data_type": "STRING", "default_value": None},',
        '"max_gap": {"data_type": "STRING", "default_value": None},\n'
        '        "scale": {"data_type": "FLOAT", "default_value": 1.0},',
    )
    await call_ok(
        mcp_client,
        "update_transformation",
        id=created.trafo_id,
        expected_revision_hash=read.revision_hash,
        component_code=code,
    )
    after = read_single_transformation_revision(created.trafo_id)
    assert [inp.name for inp in after.io_interface.inputs][-1] == "scale"
    # unchanged inputs keep their ids
    ids_before = {inp.name: inp.id for inp in before.io_interface.inputs}
    assert all(
        inp.id == ids_before[inp.name] for inp in after.io_interface.inputs if inp.name != "scale"
    )
    assert "scale=1.0" in after.content


@pytest.mark.asyncio
async def test_code_mode_pitfalls(mcp_client: AsyncClient) -> None:
    created = await call_ok(
        mcp_client, "create_transformation", component_code=code_without_ids_and_state()
    )
    stored = read_single_transformation_revision(created.trafo_id)
    code = stored.content

    # an id in COMPONENT_INFO differing from the updated one is an error
    other_id_code = code.replace(f'"id": "{stored.id}"', f'"id": "{uuid4()}"')
    result = await call_error(
        mcp_client,
        "update_transformation",
        id=created.trafo_id,
        expected_revision_hash=created.revision_hash,
        component_code=other_id_code,
    )
    assert "differs from the id" in result.text

    # the state in COMPONENT_INFO is ignored, an invalid test wiring keeps the stored one
    released_code = code.replace('"state": "DRAFT"', '"state": "RELEASED"').replace(
        '"workflow_input_name": "timeseries"', '"workflow_input_name": 42'
    )
    updated = await call_ok(
        mcp_client,
        "update_transformation",
        id=created.trafo_id,
        expected_revision_hash=created.revision_hash,
        component_code=released_code,
    )
    assert "state RELEASED in COMPONENT_INFO was ignored" in updated.text
    assert "TEST_WIRING_FROM_PY_FILE_IMPORT is no valid wiring" in updated.text
    after = read_single_transformation_revision(created.trafo_id)
    assert after.state is State.DRAFT
    assert after.test_wiring == stored.test_wiring
    # no docstring in the code: the stored documentation is kept
    assert after.documentation == stored.documentation

    # without the generated header the error shows the header to use
    no_header = code.replace("# ***** DO NOT EDIT LINES BELOW *****", "")
    result = await call_error(
        mcp_client,
        "update_transformation",
        id=created.trafo_id,
        expected_revision_hash=updated.revision_hash,
        component_code=no_header,
    )
    assert "lacks the generated header" in result.text
    assert "COMPONENT_INFO = {" in result.text

    result = await call_error(
        mcp_client,
        "update_transformation",
        id=created.trafo_id,
        expected_revision_hash=updated.revision_hash,
        component_code="def main(:\n",
    )
    assert "cannot be parsed" in result.text


@pytest.mark.asyncio
async def test_documentation_from_docstring_without_designer_prefix(
    mcp_client: AsyncClient,
) -> None:
    code = code_without_ids_and_state()
    code = code.replace('"""Documentation for Differentiate Time Series\n\n', '"""', 1)
    result = await call_ok(mcp_client, "create_transformation", component_code=code)
    stored = read_single_transformation_revision(result.trafo_id)
    assert stored.documentation.startswith("# Differentiate Time Series\n")


@pytest.mark.asyncio
async def test_released_transformations_only_with_allow_overwrite_released(
    mcp_client: AsyncClient,
) -> None:
    trafo = store_base_component()
    read = await call_ok(mcp_client, "get_transformation", id=str(trafo.id))
    data = read.json_part()
    data["description"] = "changed"
    result = await call_error(
        mcp_client,
        "update_transformation",
        id=str(trafo.id),
        expected_revision_hash=read.revision_hash,
        transformation=data,
    )
    assert "Cannot modify released transformation revision" in result.text
    assert "allow_overwrite_released=true" in result.text
    assert f"revision_hash: {read.revision_hash}" in result.text

    result = await call_ok(
        mcp_client,
        "update_transformation",
        id=str(trafo.id),
        expected_revision_hash=read.revision_hash,
        transformation=data,
        allow_overwrite_released=True,
    )
    assert read_single_transformation_revision(trafo.id).description == "changed"


@pytest.mark.asyncio
async def test_update_creates_missing_transformation(mcp_client: AsyncClient) -> None:
    new_id = str(uuid4())
    data = new_component_json(
        id=new_id,
        revision_group_id=str(uuid4()),
        version_tag="1.0.0",
        state="DRAFT",
        test_wiring={},
    )
    result = await call_ok(mcp_client, "update_transformation", id=new_id, transformation=data)
    assert result.text.startswith("Created:")


@pytest.mark.asyncio
async def test_edit_component_code(mcp_client: AsyncClient) -> None:
    created = await call_ok(
        mcp_client, "create_transformation", transformation=new_component_json()
    )
    code_read = await call_ok(mcp_client, "get_component_code", id=created.trafo_id)

    result = await call_ok(
        mcp_client,
        "edit_component_code",
        id=created.trafo_id,
        expected_revision_hash=code_read.revision_hash,
        old_text="    # write your function code here.\n    pass\n",
        new_text='    return {"result": series + offset}\n',
    )
    assert "Edited lines:" in result.text
    assert 'return {"result": series + offset}' in result.text
    stored = read_single_transformation_revision(created.trafo_id)
    assert 'return {"result": series + offset}' in stored.content

    result = await call_error(
        mcp_client,
        "edit_component_code",
        id=created.trafo_id,
        expected_revision_hash=code_read.revision_hash,
        old_text="series",
        new_text="s",
    )
    assert "was changed since you read it" in result.text

    current = (await call_ok(mcp_client, "get_component_code", id=created.trafo_id)).revision_hash
    result = await call_error(
        mcp_client,
        "edit_component_code",
        id=created.trafo_id,
        expected_revision_hash=current,
        old_text="not in the code",
        new_text="x",
    )
    assert "does not occur" in result.text

    result = await call_error(
        mcp_client,
        "edit_component_code",
        id=created.trafo_id,
        expected_revision_hash=current,
        old_text="logging",
        new_text="log",
    )
    assert re.search(r"old_text occurs \d+ times", result.text)

    result = await call_ok(
        mcp_client,
        "edit_component_code",
        id=created.trafo_id,
        expected_revision_hash=current,
        old_text="import logging",
        new_text="import logging as logging",
        replace_all=True,
    )
    assert "    1  import logging as logging" in result.text
    result = await call_ok(
        mcp_client,
        "edit_component_code",
        id=created.trafo_id,
        expected_revision_hash=result.revision_hash,
        old_text="logging",
        new_text="logging",
        replace_all=True,
    )
    assert "all occurrences replaced" in result.text
    current = result.revision_hash

    result = await call_error(
        mcp_client,
        "edit_component_code",
        id=created.trafo_id,
        expected_revision_hash=current,
        old_text='"name": "Add Offset"',
        new_text='"name": "Other"',
    )
    assert "touches the generated header" in result.text


@pytest.mark.asyncio
async def test_tags_in_json_mode(mcp_client: AsyncClient) -> None:
    created = await call_ok(
        mcp_client, "create_transformation", transformation=new_component_json(tags=["Report"])
    )
    assert "[Test] DRAFT tags=Report id=" in created.text
    data = (await call_ok(mcp_client, "get_transformation", id=created.trafo_id)).json_part()

    async def update(current_hash: str, **changes: object) -> str:
        transformation = {
            key: value for key, value in (data | changes).items() if value is not None
        }
        result = await call_ok(
            mcp_client,
            "update_transformation",
            id=created.trafo_id,
            expected_revision_hash=current_hash,
            transformation=transformation,
        )
        return result.revision_hash

    new_hash = await update(created.revision_hash, tags=["Report", "wastewater"])
    assert read_single_transformation_revision(created.trafo_id).tags == ["Report", "wastewater"]
    new_hash = await update(new_hash, tags=None, description="tags left out")
    stored = read_single_transformation_revision(created.trafo_id)
    assert (stored.description, stored.tags) == ("tags left out", ["Report", "wastewater"])

    for tag in ("base", "Base"):
        result = await call_error(
            mcp_client,
            "update_transformation",
            id=created.trafo_id,
            expected_revision_hash=new_hash,
            transformation=data | {"tags": ["Report", tag]},
        )
        assert "can neither be added nor removed" in result.text
    result = await call_error(
        mcp_client,
        "update_transformation",
        id=created.trafo_id,
        expected_revision_hash=new_hash,
        transformation=data | {"tags": ["two words"]},
    )
    assert "tags.0" in result.text

    await update(new_hash, tags=[])
    assert read_single_transformation_revision(created.trafo_id).tags == []


@pytest.mark.asyncio
async def test_tags_in_code_mode(mcp_client: AsyncClient) -> None:
    base = store_base_component(tags=["base", "Report"])
    read = await call_ok(mcp_client, "get_transformation", id=str(base.id), format="code")
    code = read.text.split("component_code of update_transformation):\n\n")[1]
    tags_line = '    "tags": ["base"],\n'
    assert tags_line in code  # the stored code is not regenerated for reading

    async def update(component_code: str, call: Callable = call_ok) -> ToolResult:
        current = await call_ok(mcp_client, "get_transformation", id=str(base.id))
        return await call(
            mcp_client,
            "update_transformation",
            id=str(base.id),
            expected_revision_hash=current.revision_hash,
            component_code=component_code,
            allow_overwrite_released=True,
        )

    await update(code.replace(tags_line, ""))
    assert read_single_transformation_revision(base.id).tags == ["Report", "base"]
    await update(code.replace(tags_line, '    "tags": ["base", "other"],\n'))
    assert read_single_transformation_revision(base.id).tags == ["base", "other"]
    result = await update(code.replace(tags_line, '    "tags": ["other"],\n'), call_error)
    assert "can neither be added nor removed" in result.text
