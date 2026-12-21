"""Tools for running unit tests and executions"""

from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import ValidationError

from hetdesrun.backend.service.transformation_router import (
    handle_trafo_revision_execution_request,
    test_transformation_revision,
)
from hetdesrun.mcp.context import inject_runtime_http_client_from_app
from hetdesrun.mcp.revisions import read_revision, validation_error_text
from hetdesrun.mcp.summaries import execution_summary, unit_test_summary
from hetdesrun.mcp.tools.common import call_endpoint, designer_tool, require_type
from hetdesrun.models.execution import ExecByIdInput
from hetdesrun.models.wiring import WorkflowWiring
from hetdesrun.utils import Type


def register(server: MCPServer) -> None:
    @designer_tool(server, read_only=True, idempotent=True)
    async def run_unit_tests(id: str) -> str:  # noqa: A002
        """Run the unit tests of the stored code of a component, as the designer's test button.

        Runs pytest with doctests on the module: test_* functions and doctests in the code.
        Returns the pytest summary line and the (shortened) pytest output.
        """
        trafo = read_revision(id)
        require_type(trafo, Type.COMPONENT, "running unit tests")
        result = await call_endpoint(test_transformation_revision(trafo.id))
        return unit_test_summary(result)

    @designer_tool(server, read_only=True)
    async def execute(
        id: str,  # noqa: A002
        wiring: dict[str, Any] | None = None,
        use_release_wiring: bool = False,
        run_pure_plot_operators: bool = True,
    ) -> str:
        """Execute a stored component or workflow, like a test execution in the designer.

        Uses the stored test wiring, the release wiring (use_release_wiring) or the given
        wiring (format of test_wiring, see get_guide("wiring")); the stored test wiring is not
        changed. Returns the result, errors with type, message, operator, line and traceback,
        a summary of each output (pandas objects: size, dtypes, first and last values, attrs;
        plots: number and types of traces) and the logs of the component code.
        """
        trafo = read_revision(id)
        exec_wiring: WorkflowWiring | None = None
        try:
            if wiring is not None:
                exec_wiring = WorkflowWiring(**wiring)
            elif use_release_wiring:
                if trafo.release_wiring is None:
                    raise ToolError(f"{trafo.name} ({trafo.version_tag}) has no release wiring.")
                exec_wiring = trafo.release_wiring
        except ValidationError as e:
            raise ToolError("The wiring is invalid:\n" + validation_error_text(e)) from e
        exec_by_id = ExecByIdInput(
            id=trafo.id, wiring=exec_wiring, run_pure_plot_operators=run_pure_plot_operators
        )
        inject_runtime_http_client_from_app()
        result = await call_endpoint(handle_trafo_revision_execution_request(exec_by_id))
        return execution_summary(result, f"{trafo.type} {trafo.name} ({trafo.version_tag})")
