"""Base component files can be created via code mode and read back without loss"""

from pathlib import Path

import pytest
from httpx import AsyncClient

from hetdesrun.persistence.dbservice.revision import read_single_transformation_revision
from hetdesrun.trafoutils.io.load import transformation_revision_from_python_code
from hetdesrun.utils import State
from tests.mcp.helpers import BASE_COMPONENTS, DIFFERENTIATE, call_ok

BASE_COMPONENT_FILES = sorted(BASE_COMPONENTS.rglob("*.py"))

# diverse examples: designer docstring, docstring with another summary line, trailing whitespace
# in the documentation, a plot component
SAMPLE_FILES = [
    DIFFERENTIATE,
    BASE_COMPONENTS
    / "data-quality/fixed-replacement-value_100_82024fd1-b1a0-409d-a337-1db4330aa268.py",
    BASE_COMPONENTS / "data-sources/single_timeseries_from_csv_or_json.py",
    BASE_COMPONENTS
    / "time-series-analysis"
    / "seasonal-decomposition-plot_101_cc783af6-3bad-4578-9b3e-59913f803e04.py",
]
CODE_PART_START = "(pass it back changed as component_code of update_transformation):\n\n"


def normalized(documentation: str) -> str:
    """Without trailing whitespace: black removes it from docstrings when expanding code"""
    return "\n".join(line.rstrip() for line in documentation.strip().splitlines())


async def check_code_mode(client: AsyncClient, path: Path) -> None:
    code = path.read_text()
    original = transformation_revision_from_python_code(code)

    created = await call_ok(client, "create_transformation", component_code=code)
    stored = read_single_transformation_revision(original.id)
    assert stored.state is State.DRAFT, path
    assert stored.released_timestamp is None, path
    assert stored.io_interface == original.io_interface, path
    assert stored.test_wiring == original.test_wiring, path
    assert stored.release_wiring == original.release_wiring, path
    assert normalized(stored.documentation) == normalized(original.documentation), path

    # round trip: read as code, write back unchanged
    read = await call_ok(client, "get_transformation", id=str(original.id), format="code")
    assert read.revision_hash == created.revision_hash, path
    await call_ok(
        client,
        "update_transformation",
        id=str(original.id),
        expected_revision_hash=read.revision_hash,
        component_code=read.text.split(CODE_PART_START)[1],
    )
    after = read_single_transformation_revision(original.id)
    for attribute in ("io_interface", "test_wiring", "release_wiring", "state", "name"):
        assert getattr(after, attribute) == getattr(stored, attribute), (path, attribute)
    assert normalized(after.documentation) == normalized(stored.documentation), path


def test_sample_files_exist() -> None:
    assert len(BASE_COMPONENT_FILES) > 50
    assert all(path in BASE_COMPONENT_FILES for path in SAMPLE_FILES)


@pytest.mark.asyncio
@pytest.mark.parametrize("path", SAMPLE_FILES, ids=lambda path: path.stem[:40])
async def test_base_components_via_code_mode(mcp_client: AsyncClient, path: Path) -> None:
    await check_code_mode(mcp_client, path)


@pytest.mark.asyncio
@pytest.mark.base_trafo_execution
async def test_all_base_components_via_code_mode(mcp_client: AsyncClient) -> None:
    for path in BASE_COMPONENT_FILES:
        await check_code_mode(mcp_client, path)
