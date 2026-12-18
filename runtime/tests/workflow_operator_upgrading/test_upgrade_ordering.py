"""Tests for the order of the inputs and outputs of an upgraded operator

The inputs and outputs of an operator are in the order of the io interface of its
transformation, which the user sets e.g. in the io dialog of the frontend. Optional inputs
are not moved to the end. Upgrading an operator takes over the order of the new revision.
"""

from uuid import uuid4

from hetdesrun.component.code import update_code
from hetdesrun.models.wiring import WorkflowWiring
from hetdesrun.persistence.models.io import (
    InputType,
    IOInterface,
    Position,
    TransformationInput,
    TransformationOutput,
)
from hetdesrun.persistence.models.link import Link
from hetdesrun.persistence.models.operator import Operator
from hetdesrun.persistence.models.transformation import TransformationRevision
from hetdesrun.persistence.models.workflow import WorkflowContent
from hetdesrun.trafoutils.trafo_collection import TrafoCollection
from hetdesrun.trafoutils.upgrade_operators import (
    get_connector_end_y_positioning_by_operator_input_name,
    get_connector_start_y_positioning_by_operator_output_name,
    upgrade_workflow_operator_in_place,
)
from hetdesrun.trafoutils.workflow_construction import WorkflowConstructor
from hetdesrun.utils import State, Type


def component(
    inputs: list[str], outputs: list[str], revision_group_id: str | None = None
) -> TransformationRevision:
    """Component with INT inputs and outputs, inputs whose names start with "opt" are optional"""
    tr = TransformationRevision(
        id=uuid4(),
        revision_group_id=revision_group_id or uuid4(),
        name="Target",
        version_tag=str(uuid4())[:8],
        state=State.DRAFT,
        type=Type.COMPONENT,
        io_interface=IOInterface(
            inputs=[
                TransformationInput(name=name, data_type="INT", type=InputType.OPTIONAL, value="1")
                if name.startswith("opt")
                else TransformationInput(name=name, data_type="INT")
                for name in inputs
            ],
            outputs=[TransformationOutput(name=name, data_type="INT") for name in outputs],
        ),
        content="",
        test_wiring=WorkflowWiring(),
    )
    tr.content = update_code(tr)
    tr.release()
    return tr


def source_component(name: str) -> TransformationRevision:
    tr = TransformationRevision(
        id=uuid4(),
        revision_group_id=uuid4(),
        name=name,
        version_tag="1.0.0",
        state=State.DRAFT,
        type=Type.COMPONENT,
        io_interface=IOInterface(outputs=[TransformationOutput(name="result", data_type="INT")]),
        content="",
        test_wiring=WorkflowWiring(),
    )
    tr.content = update_code(tr)
    tr.release()
    return tr


def workflow_with_target_operator(target: TransformationRevision) -> TransformationRevision:
    """Workflow with links from operators "A" and "B" into the inputs a and b of "Target"

    Target.x and Target.y are workflow outputs.
    """
    with WorkflowConstructor(TrafoCollection(), name="Upgrade Ordering WF") as wf:
        source_a = wf.op(source_component("A"))
        source_b = wf.op(source_component("B"))
        target_op = wf.op(target)
        wf.link(source_a.o.result, target_op.i.a)
        wf.link(source_b.o.result, target_op.i.b)
        wf.output("x", target_op.o.x)
        wf.output("y", target_op.o.y)
    assert wf.result is not None
    return wf.result


def target_operator(workflow: TransformationRevision) -> Operator:
    assert isinstance(workflow.content, WorkflowContent)
    [operator] = [op for op in workflow.content.operators if op.name == "Target"]
    return operator


def operator_io_names(operator: Operator) -> tuple[list[str | None], list[str | None]]:
    return [inp.name for inp in operator.inputs], [outp.name for outp in operator.outputs]


def upgrade_target(workflow: TransformationRevision, new_target: TransformationRevision) -> None:
    operator = target_operator(workflow)
    upgrade_workflow_operator_in_place(workflow, operator.id, operator, new_target)


def test_operator_inputs_and_outputs_are_in_the_order_of_the_io_interface() -> None:
    target = component(["a", "opt", "b"], ["x", "y"])
    workflow = workflow_with_target_operator(target)
    assert operator_io_names(target_operator(workflow)) == (["a", "opt", "b"], ["x", "y"])

    # upgrading to the same revision, e.g. with "Upgrade workflow operators" in the frontend,
    # keeps the optional input at its position
    upgrade_target(workflow, target)
    assert operator_io_names(target_operator(workflow)) == (["a", "opt", "b"], ["x", "y"])


def test_upgrade_takes_over_the_order_of_the_new_revision() -> None:
    target = component(["a", "opt", "b"], ["x", "y"])
    workflow = workflow_with_target_operator(target)

    new_target = component(["b", "opt_new", "opt", "a"], ["y", "x"], target.revision_group_id)
    upgrade_target(workflow, new_target)

    assert operator_io_names(target_operator(workflow)) == (
        ["b", "opt_new", "opt", "a"],
        ["y", "x"],
    )
    assert isinstance(workflow.content, WorkflowContent)
    assert len(workflow.content.links) == 4  # links into a and b, out of x and y
    assert [outp.name for outp in workflow.io_interface.outputs] == ["x", "y"]


def test_link_paths_follow_the_new_order() -> None:
    """Links with vertices set by the user end and start at the moved inputs and outputs"""
    target = component(["a", "opt", "b"], ["x", "y"])
    workflow = workflow_with_target_operator(target)
    operator = target_operator(workflow)
    assert isinstance(workflow.content, WorkflowContent)
    links_into_operator = [lnk for lnk in workflow.content.links if lnk.end.operator == operator.id]
    links_outof_operator = [
        lnk for lnk in workflow.content.links if lnk.start.operator == operator.id
    ]
    for lnk in links_into_operator + links_outof_operator:
        lnk.path = [Position(x=0, y=0), Position(x=50, y=50), Position(x=100, y=0)]

    new_target = component(["b", "opt", "a"], ["y", "x"], target.revision_group_id)
    upgrade_target(workflow, new_target)

    operator = target_operator(workflow)
    end_y_by_input_name = {
        name: y_pos
        for name, (y_pos, _) in get_connector_end_y_positioning_by_operator_input_name(
            operator
        ).items()
    }
    start_y_by_output_name = {
        name: y_pos
        for name, (y_pos, _) in get_connector_start_y_positioning_by_operator_output_name(
            operator
        ).items()
    }

    def link_by_id(lnk: Link) -> Link:
        assert isinstance(workflow.content, WorkflowContent)
        [upgraded_lnk] = [
            upgraded_lnk for upgraded_lnk in workflow.content.links if upgraded_lnk.id == lnk.id
        ]
        return upgraded_lnk

    for lnk in links_into_operator:
        upgraded_lnk = link_by_id(lnk)
        assert upgraded_lnk.path[-1].y == end_y_by_input_name[upgraded_lnk.end.connector.name]
    for lnk in links_outof_operator:
        upgraded_lnk = link_by_id(lnk)
        assert upgraded_lnk.path[0].y == start_y_by_output_name[upgraded_lnk.start.connector.name]
    # b is now the first input, a the third one, behind the exposed optional input
    assert end_y_by_input_name["b"] < end_y_by_input_name["opt"] < end_y_by_input_name["a"]
