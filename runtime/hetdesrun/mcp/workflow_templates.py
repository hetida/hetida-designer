"""Ready-made workflow JSON parts for a transformation used as operator

Workflows are written as complete JSON. The error-prone part are the many ids which must fit
together: the inputs and outputs of an operator have the ids of the inputs and outputs of its
transformation, workflow inputs/outputs and constants refer to operator id and connector id, and
links refer to both. This produces the parts as the designer frontend does when an operator is
added and when inputs, outputs and constants are set in the workflow IO dialog, including the
positions it uses there.
"""

from typing import Any
from uuid import uuid4

from hetdesrun.persistence.models.io import InputType, TransformationInput
from hetdesrun.persistence.models.transformation import TransformationRevision
from hetdesrun.utils import State

DRAFT_PREFIX = "(DRAFT) "
WORKFLOW_INPUT_OFFSET_X = -250
WORKFLOW_OUTPUT_OFFSET_X = 450
FIRST_ROW_OFFSET_Y = 60
ROW_HEIGHT = 30


def position(x: float, y: float) -> dict[str, float]:
    return {"x": x, "y": y}


def connector(id: str, name: str | None, data_type: str, pos: dict) -> dict:  # noqa: A002
    return {"id": id, "name": name, "data_type": data_type, "position": pos}


def operator_input(inp: TransformationInput) -> dict[str, Any]:
    entry = inp.model_dump(mode="json", exclude_none=True)
    entry["position"] = position(0, 0)
    # required inputs are always exposed, optional ones only when shown in the flowchart
    entry["exposed"] = inp.type == InputType.REQUIRED
    return entry


def operator_template(
    trafo: TransformationRevision, x: float = 0, y: float = 0, name: str | None = None
) -> dict[str, Any]:
    """The operator entry and, per input and output, the entries to wire it in a workflow"""
    operator_id = str(uuid4())
    operator_name = name or trafo.name
    if trafo.state is State.DRAFT and not operator_name.startswith(DRAFT_PREFIX):
        # as the backend names operators of drafts
        operator_name = DRAFT_PREFIX + operator_name
    operator: dict[str, Any] = {
        "id": operator_id,
        "revision_group_id": str(trafo.revision_group_id),
        "name": operator_name,
        "type": str(trafo.type),
        "state": str(trafo.state),
        "version_tag": trafo.version_tag,
        "transformation_id": str(trafo.id),
        "inputs": [operator_input(inp) for inp in trafo.io_interface.inputs],
        "outputs": [
            out.model_dump(mode="json", exclude_none=True) | {"position": position(0, 0)}
            for out in trafo.io_interface.outputs
        ],
        "position": position(x, y),
    }

    inputs: dict[str, Any] = {}
    shown_inputs = [
        inp for inp in operator["inputs"] if inp["type"] == InputType.REQUIRED or inp["exposed"]
    ]
    for index, inp in enumerate(operator["inputs"]):
        row = shown_inputs.index(inp) if inp in shown_inputs else index
        pos = position(x + WORKFLOW_INPUT_OFFSET_X, y + FIRST_ROW_OFFSET_Y + row * ROW_HEIGHT)
        operator_end = {
            "operator": operator_id,
            "connector": connector(inp["id"], inp["name"], inp["data_type"], position(0, 0)),
        }
        input_id = str(uuid4())
        workflow_input = {
            "id": input_id,
            "name": inp["name"],
            "data_type": inp["data_type"],
            "type": inp["type"],
            "operator_id": operator_id,
            "connector_id": inp["id"],
            "operator_name": operator_name,
            "connector_name": inp["name"],
            "position": pos,
        }
        for key in ("enum_values", "value"):
            if key in inp:
                workflow_input[key] = inp[key]
        constant_id = str(uuid4())
        inputs[inp["name"]] = {
            "as_workflow_input": {
                "input": workflow_input,
                "link": {
                    "id": str(uuid4()),
                    "start": {"connector": connector(input_id, inp["name"], inp["data_type"], pos)},
                    "end": operator_end,
                    "path": [],
                },
            },
            "as_constant": {
                "constant": {
                    "id": constant_id,
                    "data_type": inp["data_type"],
                    "operator_id": operator_id,
                    "connector_id": inp["id"],
                    "operator_name": operator_name,
                    "connector_name": inp["name"],
                    "position": pos,
                    "value": "<the value as string, as in a wiring>",
                },
                "link": {
                    "id": str(uuid4()),
                    "start": {"connector": connector(constant_id, None, inp["data_type"], pos)},
                    "end": operator_end,
                    "path": [],
                },
            },
        }
        if not inp["exposed"]:
            inputs[inp["name"]]["note"] = (
                "optional input, not exposed: the operator uses its default value. To wire it,"
                ' set "exposed": true in the operator\'s input.'
            )

    outputs: dict[str, Any] = {}
    for row, out in enumerate(operator["outputs"]):
        pos = position(x + WORKFLOW_OUTPUT_OFFSET_X, y + FIRST_ROW_OFFSET_Y + row * ROW_HEIGHT)
        output_id = str(uuid4())
        outputs[out["name"]] = {
            "as_workflow_output": {
                "output": {
                    "id": output_id,
                    "name": out["name"],
                    "data_type": out["data_type"],
                    "operator_id": operator_id,
                    "connector_id": out["id"],
                    "operator_name": operator_name,
                    "connector_name": out["name"],
                    "position": pos,
                },
                "link": {
                    "id": str(uuid4()),
                    "start": {
                        "operator": operator_id,
                        "connector": connector(
                            out["id"], out["name"], out["data_type"], position(0, 0)
                        ),
                    },
                    "end": {"connector": connector(output_id, out["name"], out["data_type"], pos)},
                    "path": [],
                },
            },
            "link_to_another_operator": {
                "start": {
                    "operator": operator_id,
                    "connector": connector(
                        out["id"], out["name"], out["data_type"], position(0, 0)
                    ),
                },
                "end": "<operator id and connector (id, name, data_type, position {x: 0, y: 0})"
                " of the target operator's input>",
            },
        }

    return {"operator": operator, "inputs": inputs, "outputs": outputs}
