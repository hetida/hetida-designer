"""Compact text representations of revisions and results for the MCP tools

Tool results go into the model's context, so they are kept short: summaries of execution
outputs instead of the complete data, the relevant part of long pytest outputs, and only the
changes the backend made to a submitted workflow instead of the whole stored workflow.
"""

import json
import logging
import re
from collections.abc import Iterable
from typing import Any

import pandas as pd

from hetdesrun.backend.models.info import ExecutionResponseFrontendDto
from hetdesrun.models.run import UnitTestResults
from hetdesrun.persistence.models.io import IOInterface, TransformationInput
from hetdesrun.persistence.models.transformation import (
    TransformationRevision,
    TransformationRevisionStub,
)
from hetdesrun.persistence.models.workflow import WorkflowContent

logger = logging.getLogger(__name__)

MAX_OUTPUT_CHARS = 12000
MAX_VALUE_CHARS = 1500


def truncate(text: str, max_chars: int = MAX_OUTPUT_CHARS) -> str:
    """Keep the beginning and the (usually more relevant) end of a long text"""
    if len(text) <= max_chars:
        return text
    head = int(max_chars * 0.3)
    return (
        text[:head]
        + f"\n\n[... {len(text) - max_chars} characters omitted ...]\n\n"
        + text[len(text) - (max_chars - head) :]
    )


def with_line_numbers(code: str, start_line: int = 1, end_line: int | None = None) -> str:
    lines = code.split("\n")
    first = max(start_line, 1)
    last = min(end_line or len(lines), len(lines))
    return "\n".join(f"{i:5d}  {lines[i - 1]}" for i in range(first, last + 1))


def name_text(name: str | None) -> str:
    return name if name else "(unnamed)"


def input_text(inp: TransformationInput) -> str:
    details = [str(inp.data_type)]
    if inp.enum_values is not None:
        details.append("values " + json.dumps(inp.enum_values, ensure_ascii=False))
    if inp.type == "OPTIONAL":
        details.append("default " + json.dumps(inp.value, ensure_ascii=False))
    return f"{name_text(inp.name)} ({', '.join(details)})"


def io_signature(io_interface: IOInterface) -> str:
    inputs = ", ".join(input_text(inp) for inp in io_interface.inputs) or "none"
    outputs = (
        ", ".join(f"{name_text(out.name)} ({out.data_type})" for out in io_interface.outputs)
        or "none"
    )
    return f"inputs: {inputs}; outputs: {outputs}"


def revision_line(trafo: TransformationRevision | TransformationRevisionStub) -> str:
    tags = f" tags={','.join(trafo.tags)}" if trafo.tags else ""
    return (
        f"{trafo.type} {trafo.name!r} ({trafo.version_tag}) [{trafo.category}] {trafo.state}"
        f"{tags} id={trafo.id} revision_group_id={trafo.revision_group_id}"
    )


def revision_header(trafo: TransformationRevision, revision_hash: str) -> str:
    return (
        f"{revision_line(trafo)}\nrevision_hash: {revision_hash}\n"
        f"description: {trafo.description}\n{io_signature(trafo.io_interface)}"
    )


def json_text(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False)


# ----- unit tests -----

PYTEST_SUMMARY = re.compile(r"^=+ (.+ in [\d.]+s.*?) =+$", re.MULTILINE)


def unit_test_summary(result: UnitTestResults) -> str:
    stdout = result.pytest_stdout_str
    summaries = PYTEST_SUMMARY.findall(stdout)
    headline = f"pytest result: {summaries[-1]}" if summaries else "pytest result: see output"
    text = f"{headline}\n\n{truncate(stdout)}"
    if result.pytest_stderr_str.strip():
        text += f"\n\nSTDERR:\n{truncate(result.pytest_stderr_str, 4000)}"
    return text


# ----- execution results -----


def series_summary(series: pd.Series) -> str:
    text = f"Series, {len(series)} values, dtype {series.dtype}, name {series.name!r}"
    if len(series) > 0 and isinstance(series.index, pd.DatetimeIndex):
        text += f", index from {series.index.min()} to {series.index.max()}"
    if len(series) > 0:
        shown = series if len(series) <= 10 else pd.concat([series.head(5), series.tail(5)])
        text += "\n" + shown.to_string(max_rows=10)
        if len(series) > 10:
            text += f"\n(first and last 5 of {len(series)} values)"
    return text


def dataframe_summary(frame: pd.DataFrame) -> str:
    dtypes = ", ".join(f"{col}: {dtype}" for col, dtype in frame.dtypes.items())
    text = f"DataFrame, {len(frame)} rows x {len(frame.columns)} columns ({dtypes})"
    if len(frame) > 0:
        text += "\n" + frame.head(5).to_string(max_cols=20)
        if len(frame) > 5:
            text += f"\n(first 5 of {len(frame)} rows)"
    return text


def plotly_summary(figure: dict) -> str:
    traces = figure.get("data") or []
    types = [str(trace.get("type", "scatter")) for trace in traces if isinstance(trace, dict)]
    layout = figure.get("layout") or {}
    title = layout.get("title") if isinstance(layout, dict) else None
    if isinstance(title, dict):
        title = title.get("text")
    counts = ", ".join(f"{types.count(t)} {t}" for t in sorted(set(types))) or "no traces"
    return f"Plotly figure: {len(traces)} traces ({counts}), title {title!r}"


def attrs_text(value: pd.Series | pd.DataFrame) -> str:
    if not value.attrs:
        return ""
    return "\nattrs: " + truncate(json.dumps(value.attrs, default=str), 600)


def value_summary(value: Any, data_type: Any) -> str:
    if isinstance(value, dict) and "__hd_wrapped_data_object__" in value and data_type:
        # transport representation of a separate runtime service
        try:
            from hdutils import parse_value  # noqa: PLC0415

            value = parse_value(json.dumps(value), str(data_type), nullable=True)
        except Exception as e:  # noqa: BLE001 # fall back to the raw representation
            logger.debug("Could not parse output for its summary: %s", str(e))
    if value is None:
        return "None"
    if isinstance(value, pd.Series):
        return series_summary(value) + attrs_text(value)
    if isinstance(value, pd.DataFrame):
        return dataframe_summary(value) + attrs_text(value)
    if hasattr(value, "to_plotly_json"):
        value = value.to_plotly_json()
    if (
        isinstance(value, dict)
        and "data" in value
        and ("layout" in value or str(data_type) == "PLOTLYJSON")
    ):
        return plotly_summary(value)
    try:
        text = json.dumps(value, ensure_ascii=False, default=str)
    except TypeError, ValueError:
        text = repr(value)
    return f"{type(value).__name__}: {truncate(text, MAX_VALUE_CHARS)}"


def logs_text(result: ExecutionResponseFrontendDto) -> str:
    logs = list(result.gathered_component_code_logs)
    if not logs:
        return ""
    lines = [
        f"{log.log_level} {log.tr_name or ''} line {log.lineno}: {log.message}" for log in logs
    ]
    return "\n\nComponent logs:\n" + truncate("\n".join(lines), 4000)


def execution_summary(result: ExecutionResponseFrontendDto, title: str | None = None) -> str:
    text = f"Execution of {title or f'{result.tr_name} ({result.tr_tag})'}: {result.result}"
    if result.error is not None:
        error = result.error
        text += f"\nError {error.type}: {error.message}"
        if error.process_stage is not None:
            text += f"\nprocess stage: {error.process_stage}"
        if error.operator_info is not None:
            text += f"\noperator: {error.operator_info.model_dump_json()}"
        text += (
            f"\nlocation: {error.location.file}, function {error.location.function_name},"
            f" line {error.location.line_number}"
        )
        if error.extra_information:
            text += "\nextra information: " + truncate(
                json.dumps(error.extra_information, default=str), 1500
            )
    if result.traceback:
        text += "\n\nTraceback:\n" + truncate(result.traceback, 5000)
    outputs = result.decoded_output_results_by_output_name()
    if outputs:
        text += "\n\nOutputs:"
        for name, value in outputs.items():
            data_type = result.output_types_by_output_name.get(name)
            text += f"\n- {name} ({data_type}): {value_summary(value, data_type)}"
    return truncate(text + logs_text(result))


# ----- changes the backend made to a submitted workflow -----


def _key(*parts: Any) -> tuple[str, ...]:
    return tuple("" if part is None else str(part) for part in parts)


def _dicts(items: Any) -> Iterable[dict]:
    return [item for item in items or [] if isinstance(item, dict)]


def _link_key_of_dict(link: dict) -> tuple[str, ...]:
    start = link.get("start") or {}
    end = link.get("end") or {}
    return _key(
        start.get("operator"),
        (start.get("connector") or {}).get("id"),
        end.get("operator"),
        (end.get("connector") or {}).get("id"),
    )


def workflow_adjustments(  # noqa: PLR0912
    submitted_content: Any, stored: WorkflowContent
) -> list[str]:
    """What the backend changed in a submitted workflow content while validating and storing

    The workflow validation removes invalid links and workflow inputs/outputs, adds unnamed
    workflow inputs/outputs for unlinked operator inputs/outputs and renames operators, mostly
    only logging it. These notes give that feedback to the model.
    """
    if not isinstance(submitted_content, dict):
        return []
    notes: list[str] = []
    operator_names = {str(op.id): op.name for op in stored.operators}
    connector_names = {
        (str(op.id), str(io.id)): io.name
        for op in stored.operators
        for io in op.inputs + op.outputs
    }

    def connector_text(
        operator_id: str, connector_id: str, connector_name: Any = None, outer: str = "io"
    ) -> str:
        if operator_id == "":
            return f"workflow {outer} {connector_name or connector_id}"
        name = connector_names.get((operator_id, connector_id), connector_name or connector_id)
        return f"{operator_names.get(operator_id, operator_id)}.{name}"

    submitted_names = {
        str(op.get("id")): op.get("name") for op in _dicts(submitted_content.get("operators"))
    }
    for op in stored.operators:
        if str(op.id) in submitted_names and submitted_names[str(op.id)] != op.name:
            notes.append(
                f"operator {op.id} renamed from {submitted_names[str(op.id)]!r} to {op.name!r}"
            )
    for op_id, op_name in submitted_names.items():
        if op_id not in operator_names:
            notes.append(f"operator {op_id} ({op_name!r}) was removed")

    stored_links = {
        _key(link.start.operator, link.start.connector.id, link.end.operator, link.end.connector.id)
        for link in stored.links
    }
    for link in _dicts(submitted_content.get("links")):
        key = _link_key_of_dict(link)
        if key not in stored_links:
            start = (link.get("start") or {}).get("connector") or {}
            end = (link.get("end") or {}).get("connector") or {}
            notes.append(
                "link from "
                + connector_text(key[0], key[1], start.get("name"), "input or constant")
                + " to "
                + connector_text(key[2], key[3], end.get("name"), "output")
                + " was removed: its connectors do not match operators, workflow inputs/outputs"
                " or constants of the workflow"
            )

    for kind, submitted_ios, stored_ios in (
        ("input", submitted_content.get("inputs"), stored.inputs),
        ("output", submitted_content.get("outputs"), stored.outputs),
        ("constant", submitted_content.get("constants"), stored.constants),
    ):
        submitted_by_key = {
            _key(io.get("operator_id"), io.get("connector_id")): io for io in _dicts(submitted_ios)
        }
        stored_by_key = {_key(io.operator_id, io.connector_id): io for io in stored_ios}
        for key, io in submitted_by_key.items():
            stored_io = stored_by_key.get(key)
            label = connector_text(key[0], key[1], io.get("connector_name"))
            if stored_io is None:
                notes.append(
                    f"workflow {kind} {io.get('name') or ''} at {label} was removed".replace(
                        "  ", " "
                    )
                )
            elif kind != "constant" and io.get("name") and not stored_io.name:
                notes.append(
                    f"the name of workflow {kind} {io.get('name')!r} at {label} was removed"
                )
        for key in stored_by_key:
            if key not in submitted_by_key and kind != "constant":
                notes.append(
                    f"unnamed workflow {kind} added at {connector_text(key[0], key[1])}: every"
                    f" operator {kind} without a link needs a named workflow {kind} with a link"
                    + (" or a constant" if kind == "input" else "")
                    + " before releasing"
                )
    return notes
