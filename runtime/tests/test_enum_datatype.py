"""Tests for the data type ENUM: strings from a fixed list of allowed values

The allowed values are stored as enum_values of an input. ENUM is only available for inputs.
In workflows, the allowed values of ENUM inputs are always taken from the operator input
the workflow input belongs to, so they are passed through nested workflows.
"""

import logging
import re
from typing import Any
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from hdutils import DataType, parse_default_value, parse_value
from hetdesrun.adapters.component_adapter.structure import get_source_by_id
from hetdesrun.backend.execution import execute_transformation_revision
from hetdesrun.backend.service.dashboarding import (
    generate_config_panel_div,
    input_value_gridstack_div,
)
from hetdesrun.component.code import update_code
from hetdesrun.models.component import ComponentInput, ComponentOutput
from hetdesrun.models.execution import ExecByIdInput
from hetdesrun.models.wiring import (
    GridstackItemPositioning,
    GridstackPositioningType,
    InputWiring,
    WorkflowWiring,
)
from hetdesrun.persistence.dbservice.revision import (
    update_or_create_single_transformation_revision,
)
from hetdesrun.persistence.models.io import (
    InputType,
    IOInterface,
    OperatorInput,
    Position,
    TransformationInput,
    TransformationOutput,
)
from hetdesrun.persistence.models.link import Link
from hetdesrun.persistence.models.operator import Operator
from hetdesrun.persistence.models.transformation import TransformationRevision
from hetdesrun.persistence.models.workflow import WorkflowContent
from hetdesrun.trafoutils.io.load import transformation_revision_from_python_code
from hetdesrun.trafoutils.trafo_collection import TrafoCollection
from hetdesrun.trafoutils.upgrade_operators import upgrade_workflow_operator_in_place
from hetdesrun.trafoutils.workflow_construction import WorkflowConstructor
from hetdesrun.utils import State, Type

ENUM_ECHO_ID = "6c7ce2a1-1a9b-4b6e-9bb3-8f2b7c1e1001"
ENUM_ECHO_GROUP_ID = "6c7ce2a1-1a9b-4b6e-9bb3-8f2b7c1e1000"

ENUM_ECHO_CODE = f"""
# ***** DO NOT EDIT LINES BELOW *****
# These lines may be overwritten if component details or inputs/outputs change.
COMPONENT_INFO = {{
    "inputs": {{
        "mode": {{"data_type": "ENUM", "enum_values": ["a", "b"]}},
        "method": {{
            "data_type": "ENUM",
            "enum_values": ["sum", "mean", "max"],
            "default_value": "mean",
        }},
    }},
    "outputs": {{
        "result": {{"data_type": "STRING"}},
    }},
    "name": "Enum Echo",
    "category": "Test",
    "description": "Concatenates its ENUM inputs",
    "version_tag": "1.0.0",
    "id": "{ENUM_ECHO_ID}",
    "revision_group_id": "{ENUM_ECHO_GROUP_ID}",
    "state": "RELEASED",
    "released_timestamp": "2026-12-09T00:00:00+00:00",
}}

from hdutils import parse_default_value  # noqa: E402, F401


def main(*, mode, method=parse_default_value(COMPONENT_INFO, "method")):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    return {{"result": mode + "-" + method}}
"""

STRING_IDENTITY_CODE = """
# ***** DO NOT EDIT LINES BELOW *****
# These lines may be overwritten if component details or inputs/outputs change.
COMPONENT_INFO = {
    "inputs": {
        "text": {"data_type": "STRING"},
    },
    "outputs": {
        "text": {"data_type": "STRING"},
    },
    "name": "String Identity",
    "category": "Test",
    "description": "Passes its input through",
    "version_tag": "1.0.0",
    "id": "6c7ce2a1-1a9b-4b6e-9bb3-8f2b7c1e2001",
    "revision_group_id": "6c7ce2a1-1a9b-4b6e-9bb3-8f2b7c1e2000",
    "state": "RELEASED",
    "released_timestamp": "2026-12-09T00:00:00+00:00",
}


def main(*, text):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    return {"text": text}
"""


def manual_input_wiring(values_by_input_name: dict[str, str]) -> WorkflowWiring:
    return WorkflowWiring(
        input_wirings=[
            InputWiring(
                workflow_input_name=input_name,
                adapter_id="direct_provisioning",
                filters={"value": value},
            )
            for input_name, value in values_by_input_name.items()
        ]
    )


async def execute(trafo_id: UUID, values_by_input_name: dict[str, str]) -> Any:
    return await execute_transformation_revision(
        ExecByIdInput(id=trafo_id, wiring=manual_input_wiring(values_by_input_name))
    )


def component_with_inputs(
    inputs: list[TransformationInput], state: State = State.DRAFT
) -> TransformationRevision:
    tr = TransformationRevision(
        id=uuid4(),
        revision_group_id=uuid4(),
        name="Enum Component",
        version_tag="1.0.0",
        state=State.DRAFT,
        type=Type.COMPONENT,
        io_interface=IOInterface(
            inputs=inputs, outputs=[TransformationOutput(name="result", data_type="STRING")]
        ),
        content="",
        test_wiring=WorkflowWiring(),
    )
    tr.content = update_code(tr)
    if state is State.RELEASED:
        tr.release()
    return tr


# Parsing


def test_parse_enum_values() -> None:
    assert parse_value("b", "ENUM", False, ["a", "b"]) == "b"
    assert parse_value("null", "ENUM", True, ["a", "b"]) is None
    assert parse_value(None, "ENUM", True, ["a", "b"]) is None

    with pytest.raises(ValidationError, match="'c' is not one of the allowed values: 'a', 'b'"):
        parse_value("c", "ENUM", False, ["a", "b"])
    with pytest.raises(ValidationError):
        parse_value(None, "ENUM", False, ["a", "b"])

    # without known allowed values ENUM values are parsed like strings
    assert parse_value("c", "ENUM", False) == "c"


def test_parse_default_value_with_enum_values() -> None:
    component_info = {
        "inputs": {
            "method": {"data_type": "ENUM", "enum_values": ["sum", "mean"], "default_value": "sum"},
            "wrong": {"data_type": "ENUM", "enum_values": ["sum", "mean"], "default_value": "x"},
        }
    }
    assert parse_default_value(component_info, "method") == "sum"
    with pytest.raises(ValidationError):
        parse_default_value(component_info, "wrong")


# Models


@pytest.mark.parametrize(
    "enum_values",
    [[], ["a", "a"], ["a", ""], ["a", "null"]],
)
def test_invalid_enum_values_rejected(enum_values: list[str]) -> None:
    with pytest.raises(ValidationError, match="allowed values of an ENUM input"):
        TransformationInput(name="mode", data_type="ENUM", enum_values=enum_values)
    with pytest.raises(ValidationError, match="allowed values of an ENUM input"):
        ComponentInput(id=uuid4(), name="mode", type="ENUM", enum_values=enum_values)


def test_enum_values_only_for_enum_inputs() -> None:
    with pytest.raises(ValidationError, match="only be set for ENUM"):
        TransformationInput(name="text", data_type="STRING", enum_values=["a"])
    with pytest.raises(ValidationError, match="require a list of allowed values"):
        ComponentInput(id=uuid4(), name="mode", type="ENUM")
    with pytest.raises(ValidationError, match="require a list of allowed values"):
        OperatorInput(name="mode", data_type="ENUM", position=Position(x=0, y=0))
    with pytest.raises(ValidationError, match="require a list of allowed values"):
        component_with_inputs([TransformationInput(name="mode", data_type="ENUM")])


def test_enum_not_available_for_outputs() -> None:
    with pytest.raises(ValidationError, match="only available for inputs"):
        TransformationOutput(name="result", data_type="ENUM")
    with pytest.raises(ValidationError, match="only available for inputs"):
        ComponentOutput(id=uuid4(), name="result", type="ENUM")


def test_enum_default_value_must_be_allowed_value() -> None:
    for valid_default in ["b", None, "null"]:
        TransformationInput(
            name="mode",
            data_type="ENUM",
            enum_values=["a", "b"],
            type=InputType.OPTIONAL,
            value=valid_default,
        )
    with pytest.raises(ValidationError, match="not one of its allowed values"):
        TransformationInput(
            name="mode",
            data_type="ENUM",
            enum_values=["a", "b"],
            type=InputType.OPTIONAL,
            value="c",
        )


def test_enum_values_only_serialized_for_enum() -> None:
    assert "enum_values" not in TransformationInput(name="t", data_type="STRING").model_dump()
    assert TransformationInput(name="m", data_type="ENUM", enum_values=["a"]).model_dump()[
        "enum_values"
    ] == ["a"]


def link_dict(start_data_type: str, end_data_type: str) -> dict:
    return {
        "start": {
            "operator": str(uuid4()),
            "connector": {
                "name": "out",
                "data_type": start_data_type,
                "position": {"x": 0, "y": 0},
            },
        },
        "end": {
            "operator": str(uuid4()),
            "connector": {"name": "inp", "data_type": end_data_type, "position": {"x": 0, "y": 0}},
        },
    }


def test_link_data_types() -> None:
    for start, end in [("STRING", "ENUM"), ("ANY", "ENUM"), ("ENUM", "ENUM"), ("STRING", "ANY")]:
        Link(**link_dict(start, end))
    for start, end in [("FLOAT", "ENUM"), ("ENUM", "STRING"), ("INT", "STRING")]:
        with pytest.raises(ValidationError, match="data types of both link ends"):
            Link(**link_dict(start, end))


# Component code


def test_component_code_round_trip() -> None:
    component = component_with_inputs(
        [
            TransformationInput(name="mode", data_type="ENUM", enum_values=["a", "it's"]),
            TransformationInput(
                name="method",
                data_type="ENUM",
                enum_values=["sum", "mean"],
                type=InputType.OPTIONAL,
                value="mean",
            ),
            TransformationInput(
                name="nullable",
                data_type="ENUM",
                enum_values=["x"],
                type=InputType.OPTIONAL,
                value=None,
            ),
        ]
    )
    code = component.content
    assert isinstance(code, str)
    assert '"enum_values": ["a", "it\'s"]' in code
    assert '"enum_values": ["sum", "mean"],' in code
    assert 'def main(*, mode, method="mean", nullable=None):' in code

    reimported = transformation_revision_from_python_code(code)
    inputs_by_name = {inp.name: inp for inp in reimported.io_interface.inputs}
    assert inputs_by_name["mode"].data_type is DataType.Enum
    assert inputs_by_name["mode"].enum_values == ["a", "it's"]
    assert inputs_by_name["mode"].type is InputType.REQUIRED
    assert inputs_by_name["method"].enum_values == ["sum", "mean"]
    assert inputs_by_name["method"].value == "mean"
    assert inputs_by_name["nullable"].type is InputType.OPTIONAL
    assert inputs_by_name["nullable"].value is None


# Workflows


def test_workflow_inputs_get_enum_values_from_operator_inputs() -> None:
    enum_echo = transformation_revision_from_python_code(ENUM_ECHO_CODE)
    with WorkflowConstructor(TrafoCollection(), name="Enum WF") as wf:
        op = wf.op(enum_echo)
        wf.input("wf_mode", op.i.mode)
        wf.input("wf_method", op.i.method, optional=True, default_value="max")
        wf.output("result", op.o.result)

    workflow = wf.result
    assert workflow is not None
    io_inputs_by_name = {inp.name: inp for inp in workflow.io_interface.inputs}
    assert io_inputs_by_name["wf_mode"].enum_values == ["a", "b"]
    assert io_inputs_by_name["wf_method"].enum_values == ["sum", "mean", "max"]
    assert io_inputs_by_name["wf_method"].value == "max"

    # the allowed values need not be provided for workflow content inputs and the
    # io_interface, they are always taken from the operator inputs
    workflow_dict = workflow.model_dump(mode="json")
    for wf_input in workflow_dict["content"]["inputs"]:
        wf_input.pop("enum_values", None)
    for io_input in workflow_dict["io_interface"]["inputs"]:
        io_input.pop("enum_values", None)
    revalidated = TransformationRevision(**workflow_dict)
    assert {inp.name: inp.enum_values for inp in revalidated.io_interface.inputs} == {
        "wf_mode": ["a", "b"],
        "wf_method": ["sum", "mean", "max"],
    }

    # and they cannot deviate from them
    workflow_dict["content"]["inputs"][0]["enum_values"] = ["a", "b", "c"]
    assert TransformationRevision(**workflow_dict).io_interface.inputs[0].enum_values == [
        "a",
        "b",
    ]

    # default values must be allowed values
    wf_method_input = next(
        inp for inp in workflow_dict["content"]["inputs"] if inp["name"] == "wf_method"
    )
    wf_method_input["value"] = "median"
    with pytest.raises(ValidationError, match="not one of its allowed values"):
        WorkflowContent(**workflow_dict["content"])


def test_workflow_constants_for_enum_inputs() -> None:
    enum_echo = transformation_revision_from_python_code(ENUM_ECHO_CODE)
    with WorkflowConstructor(TrafoCollection(), name="Enum WF") as wf:
        op = wf.op(enum_echo)
        with pytest.raises(ValueError, match="not one of its allowed values"):
            wf.constant(op.i.mode, "c")
        wf.constant(op.i.mode, "b")
        wf.output("result", op.o.result)

    workflow = wf.result
    assert workflow is not None
    assert isinstance(workflow.content, WorkflowContent)
    assert workflow.content.constants[0].enum_values == ["a", "b"]

    content_dict = workflow.content.model_dump(mode="json")
    content_dict["constants"][0]["value"] = "c"
    with pytest.raises(ValidationError, match="The constant value 'c' for the ENUM input"):
        WorkflowContent(**content_dict)


# Execution


@pytest.mark.asyncio
async def test_execute_component_with_enum_inputs(mocked_clean_test_db_session) -> None:
    with TrafoCollection(save_to_db=True) as tc:
        enum_echo = tc.add_from_code(ENUM_ECHO_CODE)

    response = await execute(enum_echo.id, {"mode": "b"})
    assert response.result == "ok"
    assert response.output_results_by_output_name["result"] == "b-mean"

    response = await execute(enum_echo.id, {"mode": "a", "method": "max"})
    assert response.result == "ok"
    assert response.output_results_by_output_name["result"] == "a-max"

    response = await execute(enum_echo.id, {"mode": "c"})
    assert response.result == "failure"
    assert response.error.type == "WorkflowInputDataValidationError"
    assert "'c' is not one of the allowed values: 'a', 'b'" in response.error.message


@pytest.mark.asyncio
async def test_execute_workflow_with_string_output_linked_to_enum_input(
    mocked_clean_test_db_session,
) -> None:
    with TrafoCollection(save_to_db=True) as tc:
        enum_echo = tc.add_from_code(ENUM_ECHO_CODE)
        string_identity = tc.add_from_code(STRING_IDENTITY_CODE)
        with WorkflowConstructor(tc, name="String To Enum WF") as wf:
            identity_op = wf.op(string_identity)
            echo_op = wf.op(enum_echo)
            wf.link(identity_op.o.text, echo_op.i.mode)
            wf.input("text", identity_op.i.text)
            wf.constant(echo_op.i.method, "max")
            wf.output("result", echo_op.o.result)

    assert wf.result is not None

    response = await execute(wf.result.id, {"text": "a"})
    assert response.result == "ok"
    assert response.output_results_by_output_name["result"] == "a-max"

    # values from STRING outputs are checked before the component code is run
    response = await execute(wf.result.id, {"text": "c"})
    assert response.result == "failure"
    assert response.error.type == "ComponentInputValidationException"
    assert "'c' for input 'mode' is not one of the allowed values 'a', 'b'" in (
        response.error.message
    )
    assert response.error.extra_information == {"invalid_component_inputs": ["mode"]}
    assert response.error.operator_info.transformation_info.name == "Enum Echo"


ANY_SOURCE_CODE = """
# ***** DO NOT EDIT LINES BELOW *****
# These lines may be overwritten if component details or inputs/outputs change.
COMPONENT_INFO = {
    "inputs": {
        "kind": {"data_type": "STRING"},
    },
    "outputs": {
        "value": {"data_type": "ANY"},
    },
    "name": "Any Source",
    "category": "Test",
    "description": "Returns values of different types",
    "version_tag": "1.0.0",
    "id": "6c7ce2a1-1a9b-4b6e-9bb3-8f2b7c1e3001",
    "revision_group_id": "6c7ce2a1-1a9b-4b6e-9bb3-8f2b7c1e3000",
    "state": "RELEASED",
    "released_timestamp": "2026-12-10T00:00:00+00:00",
}


def main(*, kind):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    import pandas as pd

    values = {"series": pd.Series(["a", "b"]), "int": 1, "list": ["a"], "none": None}
    return {"value": values.get(kind, kind)}
"""


@pytest.mark.asyncio
async def test_execute_workflow_with_any_output_linked_to_enum_input(
    mocked_clean_test_db_session,
) -> None:
    with TrafoCollection(save_to_db=True) as tc:
        enum_echo = tc.add_from_code(ENUM_ECHO_CODE)
        any_source = tc.add_from_code(ANY_SOURCE_CODE)
        with WorkflowConstructor(tc, name="Any To Enum WF") as wf:
            source_op = wf.op(any_source)
            echo_op = wf.op(enum_echo)
            wf.link(source_op.o.value, echo_op.i.mode)
            wf.input("kind", source_op.i.kind)
            wf.constant(echo_op.i.method, "max")
            wf.output("result", echo_op.o.result)

    assert wf.result is not None

    response = await execute(wf.result.id, {"kind": "b"})
    assert response.result == "ok"
    assert response.output_results_by_output_name["result"] == "b-max"

    # values of other types than str are no allowed values, even if they are array-like
    for kind, description in (
        ("series", "a value of type Series"),
        ("int", "1"),
        ("list", "a value of type list"),
    ):
        response = await execute(wf.result.id, {"kind": kind})
        assert response.result == "failure", kind
        assert response.error.type == "ComponentInputValidationException"
        assert f"{description} for input 'mode' is not one of the allowed values 'a', 'b'" in (
            response.error.message
        )
        assert response.error.extra_information == {"invalid_component_inputs": ["mode"]}


@pytest.mark.asyncio
async def test_execute_nested_workflow_passing_enum_input_through(
    mocked_clean_test_db_session,
) -> None:
    with TrafoCollection(save_to_db=True) as tc:
        enum_echo = tc.add_from_code(ENUM_ECHO_CODE)
        with WorkflowConstructor(tc, name="Inner WF", auto_release=True) as inner_wf:
            echo_op = inner_wf.op(enum_echo)
            inner_wf.input("inner_mode", echo_op.i.mode)
            inner_wf.input("inner_method", echo_op.i.method, optional=True, default_value="sum")
            inner_wf.output("result", echo_op.o.result)
        assert inner_wf.result is not None
        with WorkflowConstructor(tc, name="Outer WF") as outer_wf:
            inner_op = outer_wf.op(inner_wf.result)
            outer_wf.input("outer_mode", inner_op.i.inner_mode)
            outer_wf.input("outer_method", inner_op.i.inner_method, optional=True)
            outer_wf.output("result", inner_op.o.result)

    outer = outer_wf.result
    assert outer is not None
    assert {inp.name: inp.enum_values for inp in outer.io_interface.inputs} == {
        "outer_mode": ["a", "b"],
        "outer_method": ["sum", "mean", "max"],
    }

    response = await execute(outer.id, {"outer_mode": "b", "outer_method": "max"})
    assert response.result == "ok"
    assert response.output_results_by_output_name["result"] == "b-max"

    response = await execute(outer.id, {"outer_mode": "b", "outer_method": "median"})
    assert response.result == "failure"
    assert "'median' is not one of the allowed values" in response.error.message


# Upgrading operators


def upgrade_without_fixes(
    workflow: TransformationRevision,
    operator: Operator,
    new_trafo: TransformationRevision,
    caplog: pytest.LogCaptureFixture,
) -> TransformationRevision:
    """Upgrade the operator, neither upgrade nor validation afterwards may fix anything

    Such fixes are logged as warnings. Returns the upgraded workflow validated again.
    """
    caplog.clear()
    with caplog.at_level(logging.WARNING):
        upgrade_workflow_operator_in_place(workflow, operator.id, operator, new_trafo)
        upgraded = TransformationRevision(**workflow.model_dump())
    assert [record.getMessage() for record in caplog.records] == []
    assert upgraded.model_dump() == workflow.model_dump()
    return upgraded


def test_upgrade_operator_with_changed_enum_values(caplog: pytest.LogCaptureFixture) -> None:
    old_component = component_with_inputs(
        [
            TransformationInput(name="mode", data_type="ENUM", enum_values=["a", "b", "c"]),
            TransformationInput(
                name="method",
                data_type="ENUM",
                enum_values=["sum", "mean", "max"],
                type=InputType.OPTIONAL,
                value="max",
            ),
            TransformationInput(name="kind", data_type="ENUM", enum_values=["x", "y"]),
            TransformationInput(name="unit", data_type="ENUM", enum_values=["s", "h"]),
        ],
        state=State.RELEASED,
    )
    with WorkflowConstructor(TrafoCollection(), name="Upgrade WF") as wf:
        op = wf.op(old_component)
        wf.input("wf_mode", op.i.mode)
        wf.input("wf_method", op.i.method, optional=True, default_value="max")
        wf.constant(op.i.kind, "y")
        wf.constant(op.i.unit, "h")
        wf.output("result", op.o.result)
    workflow = wf.result
    assert workflow is not None
    workflow.test_wiring = manual_input_wiring({"wf_mode": "c", "wf_method": "sum"})

    new_component = component_with_inputs(
        [
            TransformationInput(name="mode", data_type="ENUM", enum_values=["a", "b", "d"]),
            TransformationInput(
                name="method",
                data_type="ENUM",
                enum_values=["sum", "mean"],
                type=InputType.OPTIONAL,
                value="mean",
            ),
            TransformationInput(name="kind", data_type="ENUM", enum_values=["x", "z"]),
            TransformationInput(name="unit", data_type="ENUM", enum_values=["s", "h", "d"]),
        ],
        state=State.RELEASED,
    )

    assert isinstance(workflow.content, WorkflowContent)
    operator = workflow.content.operators[0]
    upgraded = upgrade_without_fixes(workflow, operator, new_component, caplog)
    assert isinstance(upgraded.content, WorkflowContent)

    operator_inputs_by_name = {inp.name: inp for inp in upgraded.content.operators[0].inputs}
    assert operator_inputs_by_name["mode"].enum_values == ["a", "b", "d"]
    assert operator_inputs_by_name["method"].enum_values == ["sum", "mean"]
    # the operator default value is no longer allowed, so it is taken from the new revision
    assert operator_inputs_by_name["method"].value == "mean"

    io_inputs_by_name = {inp.name: inp for inp in upgraded.io_interface.inputs}
    assert io_inputs_by_name["wf_mode"].enum_values == ["a", "b", "d"]
    assert io_inputs_by_name["wf_method"].enum_values == ["sum", "mean"]
    # the workflow default value "max" is no longer allowed
    assert io_inputs_by_name["wf_method"].value == "mean"

    # the constant "y" is no longer allowed and removed, "h" still is and kept
    constants_by_connector_name = {cst.connector_name: cst for cst in upgraded.content.constants}
    assert "kind" not in constants_by_connector_name
    assert constants_by_connector_name["unit"].value == "h"
    assert constants_by_connector_name["unit"].enum_values == ["s", "h", "d"]
    # instead of the removed constant, the input gets an unnamed workflow input
    [unnamed_input] = [inp for inp in upgraded.content.inputs if inp.name is None]
    assert (unnamed_input.connector_name, unnamed_input.enum_values) == ("kind", ["x", "z"])

    # manual input "c" is no longer allowed and removed, "sum" still is and kept
    assert [
        (inp_wiring.workflow_input_name, inp_wiring.filters["value"])
        for inp_wiring in upgraded.test_wiring.input_wirings
    ] == [("wf_method", "sum")]


def test_upgrade_operator_replaces_workflow_default_by_operator_default(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A workflow default value which is no longer allowed gets the operator input's default

    That is the previous default value of the operator input if it is still allowed, like the
    default values of operator inputs of all data types are kept on upgrades.
    """

    def component(enum_values: list[str], default_value: str) -> TransformationRevision:
        return component_with_inputs(
            [
                TransformationInput(
                    name="method",
                    data_type="ENUM",
                    enum_values=enum_values,
                    type=InputType.OPTIONAL,
                    value=default_value,
                )
            ],
            state=State.RELEASED,
        )

    with WorkflowConstructor(TrafoCollection(), name="Upgrade WF") as wf:
        op = wf.op(component(["sum", "mean", "max"], "mean"))
        wf.input("wf_method", op.i.method, optional=True, default_value="max")
        wf.output("result", op.o.result)
    workflow = wf.result
    assert workflow is not None
    assert isinstance(workflow.content, WorkflowContent)

    upgraded = upgrade_without_fixes(
        workflow, workflow.content.operators[0], component(["sum", "mean"], "sum"), caplog
    )
    assert isinstance(upgraded.content, WorkflowContent)
    assert upgraded.content.operators[0].inputs[0].value == "mean"
    [wf_method] = upgraded.io_interface.inputs
    assert (wf_method.enum_values, wf_method.value) == (["sum", "mean"], "mean")


def links_into_operator(workflow: TransformationRevision, operator_id: UUID) -> dict[str, Link]:
    assert isinstance(workflow.content, WorkflowContent)
    return {
        lnk.end.connector.name: lnk
        for lnk in workflow.content.links
        if lnk.end.operator == operator_id and lnk.end.connector.name is not None
    }


def io_interface_inputs_info(workflow: TransformationRevision) -> dict[str | None, tuple]:
    return {
        inp.name: (inp.data_type, inp.enum_values, inp.value)
        for inp in workflow.io_interface.inputs
    }


def test_upgrade_operator_from_string_to_enum_inputs_keeps_connections(
    caplog: pytest.LogCaptureFixture,
) -> None:
    source = component_with_inputs(
        [TransformationInput(name="text", data_type="STRING")], state=State.RELEASED
    )
    old_component = component_with_inputs(
        [
            TransformationInput(name="mode", data_type="STRING"),
            TransformationInput(
                name="method", data_type="STRING", type=InputType.OPTIONAL, value="mean"
            ),
            TransformationInput(name="level", data_type="STRING"),
            TransformationInput(name="kind", data_type="STRING"),
        ],
        state=State.RELEASED,
    )
    with WorkflowConstructor(TrafoCollection(), name="Upgrade WF") as wf:
        source_op = wf.op(source, name="source")
        op = wf.op(old_component, name="operator")
        wf.input("text", source_op.i.text)
        wf.link(source_op.o.result, op.i.mode)
        wf.input("wf_method", op.i.method, optional=True, default_value="sum")
        wf.input("wf_level", op.i.level)
        wf.constant(op.i.kind, "x")
        wf.output("result", op.o.result)
    workflow = wf.result
    assert workflow is not None
    workflow.test_wiring = manual_input_wiring(
        {"text": "a", "wf_method": "mean", "wf_level": "low"}
    )

    new_component = component_with_inputs(
        [
            TransformationInput(name="mode", data_type="ENUM", enum_values=["a", "b"]),
            TransformationInput(
                name="method",
                data_type="ENUM",
                enum_values=["sum", "mean"],
                type=InputType.OPTIONAL,
                value="mean",
            ),
            TransformationInput(name="level", data_type="ENUM", enum_values=["low", "high"]),
            TransformationInput(name="kind", data_type="ENUM", enum_values=["x", "y"]),
        ],
        state=State.RELEASED,
    )

    assert isinstance(workflow.content, WorkflowContent)
    [operator] = [op for op in workflow.content.operators if op.name == "operator"]
    upgraded = upgrade_without_fixes(workflow, operator, new_component, caplog)
    assert isinstance(upgraded.content, WorkflowContent)

    links = links_into_operator(upgraded, operator.id)
    assert set(links) == {"mode", "method", "level", "kind"}
    for input_name, enum_values in [
        ("mode", ["a", "b"]),
        ("method", ["sum", "mean"]),
        ("level", ["low", "high"]),
        ("kind", ["x", "y"]),
    ]:
        assert links[input_name].end.connector.data_type is DataType.Enum
        assert links[input_name].end.connector.enum_values == enum_values
    # the STRING output stays linked to the now ENUM input
    assert links["mode"].start.connector.data_type is DataType.String
    # the workflow inputs and the constant become ENUM inputs
    for input_name in ("method", "level", "kind"):
        assert links[input_name].start.connector.data_type is DataType.Enum
        assert (
            links[input_name].start.connector.enum_values
            == links[input_name].end.connector.enum_values
        )

    assert io_interface_inputs_info(upgraded) == {
        "text": (DataType.String, None, None),
        "wf_method": (DataType.Enum, ["sum", "mean"], "sum"),
        "wf_level": (DataType.Enum, ["low", "high"], None),
    }

    [constant] = upgraded.content.constants
    assert (constant.data_type, constant.enum_values, constant.value) == (
        DataType.Enum,
        ["x", "y"],
        "x",
    )

    assert [
        (inp_wiring.workflow_input_name, inp_wiring.filters["value"])
        for inp_wiring in upgraded.test_wiring.input_wirings
    ] == [("text", "a"), ("wf_method", "mean"), ("wf_level", "low")]


def test_upgrade_operator_from_string_to_enum_inputs_removes_values_not_allowed(
    caplog: pytest.LogCaptureFixture,
) -> None:
    old_component = component_with_inputs(
        [
            TransformationInput(
                name="method", data_type="STRING", type=InputType.OPTIONAL, value="max"
            ),
            TransformationInput(name="level", data_type="STRING"),
            TransformationInput(name="unit", data_type="STRING"),
        ],
        state=State.RELEASED,
    )
    with WorkflowConstructor(TrafoCollection(), name="Upgrade WF") as wf:
        op = wf.op(old_component, name="operator")
        wf.input("wf_method", op.i.method, optional=True, default_value="max")
        wf.input("wf_level", op.i.level)
        wf.constant(op.i.unit, "minutes")
        wf.output("result", op.o.result)
    workflow = wf.result
    assert workflow is not None
    workflow.test_wiring = manual_input_wiring({"wf_method": "median", "wf_level": "low"})

    new_component = component_with_inputs(
        [
            TransformationInput(
                name="method",
                data_type="ENUM",
                enum_values=["sum", "mean"],
                type=InputType.OPTIONAL,
                value="mean",
            ),
            TransformationInput(name="level", data_type="ENUM", enum_values=["low", "high"]),
            TransformationInput(name="unit", data_type="ENUM", enum_values=["s", "h"]),
        ],
        state=State.RELEASED,
    )

    assert isinstance(workflow.content, WorkflowContent)
    [operator] = workflow.content.operators
    upgraded = upgrade_without_fixes(workflow, operator, new_component, caplog)
    assert isinstance(upgraded.content, WorkflowContent)

    assert set(links_into_operator(upgraded, operator.id)) == {"method", "level"}

    # default values which are not allowed are replaced by the default of the new revision
    [operator_method] = [
        inp for inp in upgraded.content.operators[0].inputs if inp.name == "method"
    ]
    assert operator_method.value == "mean"
    assert io_interface_inputs_info(upgraded)["wf_method"] == (
        DataType.Enum,
        ["sum", "mean"],
        "mean",
    )

    # constants and manual inputs which are not allowed are removed
    assert upgraded.content.constants == []
    # instead of the removed constant, the input gets an unnamed workflow input
    [unnamed_input] = [inp for inp in upgraded.content.inputs if inp.name is None]
    assert (unnamed_input.connector_name, unnamed_input.enum_values) == ("unit", ["s", "h"])
    assert [
        (inp_wiring.workflow_input_name, inp_wiring.filters["value"])
        for inp_wiring in upgraded.test_wiring.input_wirings
    ] == [("wf_level", "low")]


def test_upgrade_operator_from_enum_to_string_inputs_keeps_connections(
    caplog: pytest.LogCaptureFixture,
) -> None:
    source = component_with_inputs(
        [TransformationInput(name="text", data_type="STRING")], state=State.RELEASED
    )
    old_component = component_with_inputs(
        [
            TransformationInput(name="mode", data_type="ENUM", enum_values=["a", "b"]),
            TransformationInput(
                name="method",
                data_type="ENUM",
                enum_values=["sum", "mean"],
                type=InputType.OPTIONAL,
                value="mean",
            ),
            TransformationInput(name="kind", data_type="ENUM", enum_values=["x", "y"]),
        ],
        state=State.RELEASED,
    )
    with WorkflowConstructor(TrafoCollection(), name="Upgrade WF") as wf:
        source_op = wf.op(source, name="source")
        op = wf.op(old_component, name="operator")
        wf.input("text", source_op.i.text)
        wf.link(source_op.o.result, op.i.mode)
        wf.input("wf_method", op.i.method, optional=True, default_value="sum")
        wf.constant(op.i.kind, "y")
        wf.output("result", op.o.result)
    workflow = wf.result
    assert workflow is not None
    workflow.test_wiring = manual_input_wiring({"text": "a", "wf_method": "mean"})

    new_component = component_with_inputs(
        [
            TransformationInput(name="mode", data_type="STRING"),
            TransformationInput(
                name="method", data_type="STRING", type=InputType.OPTIONAL, value="mean"
            ),
            TransformationInput(name="kind", data_type="STRING"),
        ],
        state=State.RELEASED,
    )

    assert isinstance(workflow.content, WorkflowContent)
    [operator] = [op for op in workflow.content.operators if op.name == "operator"]
    upgraded = upgrade_without_fixes(workflow, operator, new_component, caplog)
    assert isinstance(upgraded.content, WorkflowContent)

    links = links_into_operator(upgraded, operator.id)
    assert set(links) == {"mode", "method", "kind"}
    for lnk in links.values():
        assert lnk.start.connector.data_type is DataType.String
        assert lnk.start.connector.enum_values is None
        assert lnk.end.connector.data_type is DataType.String
        assert lnk.end.connector.enum_values is None

    assert io_interface_inputs_info(upgraded) == {
        "text": (DataType.String, None, None),
        "wf_method": (DataType.String, None, "sum"),
    }
    [constant] = upgraded.content.constants
    assert (constant.data_type, constant.enum_values, constant.value) == (
        DataType.String,
        None,
        "y",
    )
    assert [
        inp_wiring.workflow_input_name for inp_wiring in upgraded.test_wiring.input_wirings
    ] == ["text", "wf_method"]


STRING_ECHO_ID = "6c7ce2a1-1a9b-4b6e-9bb3-8f2b7c1e0901"

# previous revision of Enum Echo with STRING instead of ENUM inputs
STRING_ECHO_CODE = f"""
# ***** DO NOT EDIT LINES BELOW *****
# These lines may be overwritten if component details or inputs/outputs change.
COMPONENT_INFO = {{
    "inputs": {{
        "mode": {{"data_type": "STRING"}},
        "method": {{"data_type": "STRING", "default_value": "mean"}},
    }},
    "outputs": {{
        "result": {{"data_type": "STRING"}},
    }},
    "name": "Enum Echo",
    "category": "Test",
    "description": "Concatenates its inputs",
    "version_tag": "0.9.0",
    "id": "{STRING_ECHO_ID}",
    "revision_group_id": "{ENUM_ECHO_GROUP_ID}",
    "state": "RELEASED",
    "released_timestamp": "2026-12-08T00:00:00+00:00",
}}

from hdutils import parse_default_value  # noqa: E402, F401


def main(*, mode, method=parse_default_value(COMPONENT_INFO, "method")):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    return {{"result": mode + "-" + method}}
"""


@pytest.mark.asyncio
async def test_execute_workflow_after_upgrade_from_string_to_enum_inputs(
    mocked_clean_test_db_session,
) -> None:
    with TrafoCollection(save_to_db=True) as tc:
        string_echo = tc.add_from_code(STRING_ECHO_CODE)
        enum_echo = tc.add_from_code(ENUM_ECHO_CODE)
        string_identity = tc.add_from_code(STRING_IDENTITY_CODE)
        with WorkflowConstructor(tc, name="Upgrade To Enum WF") as wf:
            identity_op = wf.op(string_identity)
            echo_op = wf.op(string_echo)
            wf.input("text", identity_op.i.text)
            wf.link(identity_op.o.text, echo_op.i.mode)
            wf.input("wf_method", echo_op.i.method, optional=True, default_value="max")
            wf.output("result", echo_op.o.result)
    workflow = wf.result
    assert workflow is not None
    assert isinstance(workflow.content, WorkflowContent)

    [operator] = [op for op in workflow.content.operators if op.transformation_id == string_echo.id]
    upgrade_workflow_operator_in_place(workflow, operator.id, operator, enum_echo)
    update_or_create_single_transformation_revision(workflow)

    response = await execute(workflow.id, {"text": "b"})
    assert response.result == "ok"
    assert response.output_results_by_output_name["result"] == "b-max"

    # the STRING output linked to the now ENUM input is checked at runtime
    response = await execute(workflow.id, {"text": "c"})
    assert response.result == "failure"
    assert response.error.type == "ComponentInputValidationException"

    response = await execute(workflow.id, {"text": "a", "wf_method": "median"})
    assert response.result == "failure"
    assert "'median' is not one of the allowed values" in response.error.message


# Dashboarding


def options_of_exposed_input(html: str, input_name: str) -> list[str]:
    """The values offered by the dropdown of an exposed input, the selected one marked by *"""
    [options] = re.findall(
        r'<select[^>]* id="input-i\.' + input_name + r'"[^>]*>(.*?)</select>', html, re.DOTALL
    )
    return [
        value + ("*" if selected else "")
        for value, selected in re.findall(r'<option value="([^"]*)"( selected)?>', options)
    ]


@pytest.mark.asyncio
async def test_dashboard_offers_values_of_exposed_enum_inputs(
    mocked_clean_test_db_session, async_test_client
) -> None:
    with TrafoCollection(save_to_db=True) as tc:
        enum_echo = tc.add_from_code(ENUM_ECHO_CODE)

    async with async_test_client as client:
        response = await client.get(
            f"/api/transformations/{enum_echo.id}/dashboard",
            params={"exposed_inputs": "mode,method", "i.mode.v": "b"},
        )
        assert response.status_code == 200
        assert "b-mean" in response.text
        assert options_of_exposed_input(response.text, "mode") == ["a", "b*"]
        # the default value is selected, optional inputs offer "null" as well
        assert options_of_exposed_input(response.text, "method") == ["null", "sum", "mean*", "max"]
        assert 'placeholder="null,sum,mean,max"' in response.text

        response = await client.get(
            f"/api/transformations/{enum_echo.id}/dashboard",
            params={"exposed_inputs": "mode,method", "i.mode.v": "a", "i.method.v": "max"},
        )
        assert response.status_code == 200
        assert "a-max" in response.text
        assert options_of_exposed_input(response.text, "mode") == ["a*", "b"]
        assert options_of_exposed_input(response.text, "method") == ["null", "sum", "mean", "max*"]


def exposed_input_html(
    inp: TransformationInput,
    allowed_input_values: list[str] | None = None,
    inp_wiring: InputWiring | None = None,
) -> str:
    assert inp.name is not None
    return str(
        input_value_gridstack_div(
            "i." + inp.name,
            GridstackItemPositioning(
                id=inp.name,
                type=GridstackPositioningType.INPUT,
                allowed_input_values=allowed_input_values or [],
            ),
            {} if inp_wiring is None else {inp.name: inp_wiring},
            transformation_input=inp,
        )
    )


def test_dashboard_restricts_values_of_enum_inputs_to_allowed_input_values() -> None:
    method = TransformationInput(
        name="method", data_type="ENUM", enum_values=["sum", "mean", "max"]
    )
    wiring_with_mean = InputWiring(
        workflow_input_name="method", adapter_id="direct_provisioning", filters={"value": "mean"}
    )

    assert options_of_exposed_input(exposed_input_html(method), "method") == [
        "sum*",
        "mean",
        "max",
    ]
    assert options_of_exposed_input(
        exposed_input_html(method, inp_wiring=wiring_with_mean), "method"
    ) == ["sum", "mean*", "max"]

    # values which are not allowed for the ENUM input are left out
    assert options_of_exposed_input(
        exposed_input_html(method, ["max", "median", "sum"], wiring_with_mean), "method"
    ) == ["max*", "sum"]

    # if no allowed value remains, all values are offered
    assert options_of_exposed_input(exposed_input_html(method, ["median"]), "method") == [
        "sum*",
        "mean",
        "max",
    ]

    optional_method = TransformationInput(
        name="method",
        data_type="ENUM",
        enum_values=["sum", "mean", "max"],
        type=InputType.OPTIONAL,
        value=None,
    )
    assert options_of_exposed_input(
        exposed_input_html(
            optional_method,
            inp_wiring=InputWiring(workflow_input_name="method", use_default_value=True),
        ),
        "method",
    ) == ["null*", "sum", "mean", "max"]


def test_dashboard_keeps_text_input_for_exposed_string_inputs() -> None:
    text = TransformationInput(name="text", data_type="STRING")
    html = exposed_input_html(
        text,
        inp_wiring=InputWiring(
            workflow_input_name="text", adapter_id="direct_provisioning", filters={"value": "abc"}
        ),
    )
    assert "<select" not in html
    assert re.search(r'<textarea[^>]* id="input-i\.text"[^>]*>abc</textarea>', html)

    assert options_of_exposed_input(exposed_input_html(text, ["x", "y"]), "text") == ["x*", "y"]


def test_dashboard_config_panel_shows_values_of_enum_inputs() -> None:
    enum_echo = transformation_revision_from_python_code(ENUM_ECHO_CODE)
    html = str(generate_config_panel_div(enum_echo, WorkflowWiring(), use_release_wiring=False))
    assert 'id="allowed-input-values-mode" name="Allowed input values (comma-separated): mode"' in (
        html
    )
    assert 'placeholder="a,b"' in html
    assert 'placeholder="null,sum,mean,max"' in html
    assert "comma-separated list of values of this ENUM input" in html


# Component adapter


def test_component_adapter_filters_offer_values_of_enum_inputs(
    mocked_clean_test_db_session,
) -> None:
    with TrafoCollection(save_to_db=True) as tc:
        enum_echo = tc.add_from_code(ENUM_ECHO_CODE)
        string_identity = tc.add_from_code(STRING_IDENTITY_CODE)

    enum_echo_source = get_source_by_id(str(enum_echo.id))
    assert enum_echo_source is not None
    assert enum_echo_source.filters == {
        "mode": {
            "name": "mode",
            "type": "free_text",
            "required": True,
            "default_value": None,
            "enum_values": ["a", "b"],
        },
        # "null" is offered for optional inputs like their default value None
        "method": {
            "name": "method",
            "type": "free_text",
            "required": False,
            "default_value": "mean",
            "enum_values": ["null", "sum", "mean", "max"],
        },
    }

    # filters of other inputs stay free text filters
    string_identity_source = get_source_by_id(str(string_identity.id))
    assert string_identity_source is not None
    assert string_identity_source.filters is not None
    assert "enum_values" not in string_identity_source.filters["text"]


def component_adapter_wiring(source_id: UUID, filters: dict[str, str]) -> WorkflowWiring:
    return WorkflowWiring(
        input_wirings=[
            InputWiring(
                workflow_input_name="text",
                adapter_id="component-adapter",
                ref_id=str(source_id),
                filters=filters,
            )
        ]
    )


@pytest.mark.asyncio
async def test_execute_with_component_adapter_source_with_enum_filters(
    mocked_clean_test_db_session,
) -> None:
    with TrafoCollection(save_to_db=True) as tc:
        enum_echo = tc.add_from_code(ENUM_ECHO_CODE)
        string_identity = tc.add_from_code(STRING_IDENTITY_CODE)

    response = await execute_transformation_revision(
        ExecByIdInput(
            id=string_identity.id,
            wiring=component_adapter_wiring(enum_echo.id, {"mode": "b", "method": "max"}),
        )
    )
    assert response.result == "ok"
    assert response.output_results_by_output_name["text"] == "b-max"

    # values of filters are checked like all values of ENUM inputs
    response = await execute_transformation_revision(
        ExecByIdInput(
            id=string_identity.id,
            wiring=component_adapter_wiring(enum_echo.id, {"mode": "b", "method": "median"}),
        )
    )
    assert response.result == "failure"
    assert response.error is not None
    assert "'median' is not one of the allowed values" in response.error.message
