"""Tests for the connections of an upgraded operator

Links into operator inputs and out of operator outputs which are removed or replaced
due to a changed data type must be removed by the upgrade. All other links are kept.

Operator inputs and outputs, also of other operators, which lose their connections this way
get unnamed workflow inputs and outputs, and named workflow inputs whose link was removed are
removed, together with their test wiring.

The upgraded workflow must need no fixing when it is validated again, e.g. when it is read
from the database. Such fixes are logged as warnings.
"""

import logging
from uuid import uuid4

import pytest

from hetdesrun.component.code import update_code
from hetdesrun.models.wiring import InputWiring, WorkflowWiring
from hetdesrun.persistence.models.io import (
    IOInterface,
    TransformationInput,
    TransformationOutput,
)
from hetdesrun.persistence.models.link import Vertex
from hetdesrun.persistence.models.transformation import TransformationRevision
from hetdesrun.persistence.models.workflow import WorkflowContent
from hetdesrun.trafoutils.trafo_collection import TrafoCollection
from hetdesrun.trafoutils.upgrade_operators import upgrade_workflow_operator_in_place
from hetdesrun.trafoutils.workflow_construction import WorkflowConstructor
from hetdesrun.utils import State, Type


def component(
    name: str,
    inputs: dict[str, str],
    outputs: dict[str, str],
) -> TransformationRevision:
    tr = TransformationRevision(
        id=uuid4(),
        revision_group_id=uuid4(),
        name=name,
        version_tag="1.0.0",
        state=State.DRAFT,
        type=Type.COMPONENT,
        io_interface=IOInterface(
            inputs=[
                TransformationInput(name=inp_name, data_type=data_type)
                for inp_name, data_type in inputs.items()
            ],
            outputs=[
                TransformationOutput(name=outp_name, data_type=data_type)
                for outp_name, data_type in outputs.items()
            ],
        ),
        content="",
        test_wiring=WorkflowWiring(),
    )
    tr.content = update_code(tr)
    tr.release()
    return tr


def workflow_with_target_operator(
    source_output_type: str = "STRING",
    target_input_type: str = "STRING",
    target_output_type: str = "FLOAT",
) -> TransformationRevision:
    """Workflow with the operator "Target" to be upgraded

    workflow input a -> Source.a, Source.result -> Target.x, workflow input w -> Target.w,
    Target.y -> Consumer.z, Consumer.out -> workflow output out
    """
    source = component("Source", {"a": "STRING"}, {"result": source_output_type})
    target = component("Target", {"x": target_input_type, "w": "INT"}, {"y": target_output_type})
    consumer = component("Consumer", {"z": target_output_type}, {"out": "STRING"})

    with WorkflowConstructor(TrafoCollection(), name="Upgrade Links WF") as wf:
        source_op = wf.op(source)
        target_op = wf.op(target)
        consumer_op = wf.op(consumer)
        wf.input("a", source_op.i.a)
        wf.input("w", target_op.i.w)
        wf.link(source_op.o.result, target_op.i.x)
        wf.link(target_op.o.y, consumer_op.i.z)
        wf.output("out", consumer_op.o.out)
    assert wf.result is not None
    workflow = wf.result
    workflow.test_wiring = WorkflowWiring(
        input_wirings=[
            InputWiring(
                workflow_input_name=input_name,
                adapter_id="direct_provisioning",
                filters={"value": "1"},
            )
            for input_name in ("a", "w")
        ]
    )
    return workflow


def upgrade_target_without_fixes(
    workflow: TransformationRevision,
    inputs: dict[str, str],
    outputs: dict[str, str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Upgrade the operator "Target", neither upgrade nor validation afterwards may fix anything"""
    assert isinstance(workflow.content, WorkflowContent)
    [target_operator] = [op for op in workflow.content.operators if op.name == "Target"]
    new_target = component("Target", inputs, outputs)

    caplog.clear()
    with caplog.at_level(logging.WARNING):
        upgrade_workflow_operator_in_place(
            workflow, target_operator.id, target_operator, new_target
        )
        revalidated = TransformationRevision(**workflow.model_dump())
    assert [record.getMessage() for record in caplog.records] == []
    assert revalidated.model_dump() == workflow.model_dump()


def links(workflow: TransformationRevision) -> set[tuple[str, str]]:
    assert isinstance(workflow.content, WorkflowContent)
    operator_names_by_id = {op.id: op.name for op in workflow.content.operators}

    def vertex_name(vertex: Vertex) -> str:
        return f"{operator_names_by_id.get(vertex.operator, 'workflow')}.{vertex.connector.name}"

    return {(vertex_name(lnk.start), vertex_name(lnk.end)) for lnk in workflow.content.links}


def unnamed_workflow_ios(workflow: TransformationRevision) -> tuple[set[str], set[str]]:
    """Operator inputs and outputs with unnamed workflow inputs and outputs"""
    assert isinstance(workflow.content, WorkflowContent)
    return (
        {
            f"{inp.operator_name}.{inp.connector_name}"
            for inp in workflow.content.inputs
            if inp.name is None
        },
        {
            f"{outp.operator_name}.{outp.connector_name}"
            for outp in workflow.content.outputs
            if outp.name is None
        },
    )


LINKS_BEFORE = {
    ("workflow.a", "Source.a"),
    ("Source.result", "Target.x"),
    ("workflow.w", "Target.w"),
    ("Target.y", "Consumer.z"),
    ("Consumer.out", "workflow.out"),
}


def test_connections_are_kept_if_operator_ios_do_not_change(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # links from ANY outputs to inputs of other data types are kept as well
    workflow = workflow_with_target_operator("ANY", "FLOAT", "FLOAT")
    assert links(workflow) == LINKS_BEFORE

    upgrade_target_without_fixes(workflow, {"x": "FLOAT", "w": "INT"}, {"y": "FLOAT"}, caplog)

    assert links(workflow) == LINKS_BEFORE
    assert unnamed_workflow_ios(workflow) == (set(), set())
    assert [inp.name for inp in workflow.io_interface.inputs] == ["a", "w"]
    assert [
        inp_wiring.workflow_input_name for inp_wiring in workflow.test_wiring.input_wirings
    ] == ["a", "w"]


@pytest.mark.parametrize(
    ("new_inputs", "new_outputs", "removed_links", "unnamed_inputs", "unnamed_outputs"),
    [
        pytest.param(
            {"x": "INT", "w": "INT"},
            {"y": "FLOAT"},
            {("Source.result", "Target.x")},
            {"Target.x"},
            {"Source.result"},
            id="input data type changed",
        ),
        pytest.param(
            {"w": "INT"},
            {"y": "FLOAT"},
            {("Source.result", "Target.x")},
            set(),
            {"Source.result"},
            id="input removed",
        ),
        pytest.param(
            # the operator input is kept, but the link is not edited to fit
            {"x": "ANY", "w": "INT"},
            {"y": "FLOAT"},
            {("Source.result", "Target.x")},
            {"Target.x"},
            {"Source.result"},
            id="input data type changed to ANY",
        ),
        pytest.param(
            {"x": "STRING", "w": "INT"},
            {"y": "INT"},
            {("Target.y", "Consumer.z")},
            {"Consumer.z"},
            {"Target.y"},
            id="output data type changed",
        ),
        pytest.param(
            {"x": "STRING", "w": "INT"},
            {"other": "FLOAT"},
            {("Target.y", "Consumer.z")},
            {"Consumer.z"},
            {"Target.other"},
            id="output removed",
        ),
    ],
)
def test_links_of_changed_or_removed_operator_ios_are_removed(
    new_inputs: dict[str, str],
    new_outputs: dict[str, str],
    removed_links: set[tuple[str, str]],
    unnamed_inputs: set[str],
    unnamed_outputs: set[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    workflow = workflow_with_target_operator()

    upgrade_target_without_fixes(workflow, new_inputs, new_outputs, caplog)

    assert links(workflow) == LINKS_BEFORE - removed_links
    # the operator inputs and outputs without connections get unnamed workflow inputs and outputs
    assert unnamed_workflow_ios(workflow) == (unnamed_inputs, unnamed_outputs)
    assert [inp.name for inp in workflow.io_interface.inputs if inp.name is not None] == [
        "a",
        "w",
    ]


@pytest.mark.parametrize(
    ("new_inputs", "unnamed_inputs"),
    [
        pytest.param({"x": "STRING", "w": "FLOAT"}, {"Target.w"}, id="data type changed"),
        pytest.param({"x": "STRING", "w": "ANY"}, {"Target.w"}, id="data type changed to ANY"),
        pytest.param({"x": "STRING"}, set(), id="removed"),
    ],
)
def test_workflow_inputs_of_changed_or_removed_operator_inputs_are_removed(
    new_inputs: dict[str, str],
    unnamed_inputs: set[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    workflow = workflow_with_target_operator()

    upgrade_target_without_fixes(workflow, new_inputs, {"y": "FLOAT"}, caplog)

    assert links(workflow) == LINKS_BEFORE - {("workflow.w", "Target.w")}
    assert unnamed_workflow_ios(workflow) == (unnamed_inputs, set())
    assert [inp.name for inp in workflow.io_interface.inputs if inp.name is not None] == ["a"]
    assert [
        inp_wiring.workflow_input_name for inp_wiring in workflow.test_wiring.input_wirings
    ] == ["a"]
