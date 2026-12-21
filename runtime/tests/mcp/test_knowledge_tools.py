import time

import pytest
from httpx import AsyncClient

from hetdesrun.mcp import python_source
from tests.mcp.helpers import call_error, call_ok


@pytest.mark.asyncio
@pytest.mark.parametrize("topic", ["component", "workflow", "wiring", "lifecycle"])
async def test_guides(mcp_client: AsyncClient, topic: str) -> None:
    result = await call_ok(mcp_client, "get_guide", topic=topic)
    assert result.text.startswith("# ")
    assert len(result.text) > 1000


@pytest.mark.asyncio
async def test_unknown_guide_is_rejected_by_the_schema(mcp_client: AsyncClient) -> None:
    await call_error(mcp_client, "get_guide", topic="secrets")


@pytest.mark.asyncio
async def test_search_and_read_docs(mcp_client: AsyncClient) -> None:
    result = await call_ok(mcp_client, "search_docs", query="unit tests doctest")
    assert "user_guide/component_writing/unit_testing.md - Unit Testing" in result.text

    result = await call_ok(
        mcp_client, "read_doc", path="user_guide/component_writing/unit_testing.md", end_line=3
    )
    assert "    1  # Unit Testing" in result.text
    assert "    4  " not in result.text

    result = await call_error(mcp_client, "read_doc", path="../runtime/local_dev.env")
    assert "There is no documentation page" in result.text


@pytest.mark.asyncio
async def test_python_source_tools(mcp_client: AsyncClient) -> None:
    result = await call_ok(mcp_client, "list_python_packages", name_filter="plot")
    assert "plotly " in result.text
    assert "pandas" not in result.text

    result = await call_ok(
        mcp_client, "list_package_files", package="pandas", glob="pandas/core/*.py"
    )
    assert "pandas/core/frame.py" in result.text

    result = await call_ok(
        mcp_client, "read_package_file", package="pandas", path="pandas/core/frame.py", end_line=3
    )
    assert "(lines 1-3 of" in result.text

    result = await call_ok(
        mcp_client,
        "search_package_code",
        pattern=r"^def read_metadata\b",
        packages=["hdhelpers"],
    )
    assert "hdhelpers: hdhelpers/metadata/" in result.text
    assert "matches in" in result.text

    result = await call_error(mcp_client, "search_package_code", pattern="(", packages=["pandas"])
    assert "Invalid regular expression" in result.text

    result = await call_error(mcp_client, "list_package_files", package="no-such-package-xyz")
    assert "No installed package named no-such-package-xyz" in result.text


def test_designer_pseudo_package_contains_source_and_base_transformations() -> None:
    files = python_source.distribution_files(python_source.DESIGNER_PACKAGE)
    assert "hdutils.py" in files
    assert "hetdesrun/datatypes.py" in files
    assert any(path.startswith("transformations/components/") for path in files)
    for path in ("local_dev.env", "main.py", "pipt_config.env", "../VERSION"):
        assert path not in files


@pytest.mark.parametrize(
    "file_path",
    [
        "../../../../etc/passwd",
        "pandas/../../../../../etc/passwd",
        "/etc/passwd",
        "pandas/_libs/lib.cpython-314-x86_64-linux-gnu.so",  # binary
    ],
)
def test_no_files_outside_the_distribution(file_path: str) -> None:
    with pytest.raises(python_source.PythonSourceError):
        python_source.read_file("pandas", file_path, 1, None)


def test_search_of_large_packages_is_limited_in_time() -> None:
    started = time.monotonic()
    python_source.search(
        r"class \w+Error\(", ["pandas", "plotly", "scikit-learn", "numpy"], None, 1000, 0
    )
    assert time.monotonic() - started < 8
