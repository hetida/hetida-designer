import os
from copy import deepcopy
from unittest import mock
from uuid import UUID, uuid4

import pytest

from hetdesrun.component.code import update_code
from hetdesrun.datatypes import DataType
from hetdesrun.models.wiring import InputWiring, WorkflowWiring
from hetdesrun.persistence.db_engine_and_session import get_session
from hetdesrun.persistence.dbservice.exceptions import DBIntegrityError, DBNotFoundError
from hetdesrun.persistence.dbservice.revision import (
    delete_single_transformation_revision,
    filter_unused_transformation_ids,
    flag_deprecated_operators,
    get_all_nested_transformation_revisions,
    get_distinct_categories,
    get_multiple_transformation_revisions,
    is_modifiable,
    is_unused,
    read_multiple_transformation_revisions_by_id,
    read_single_transformation_revision,
    select_containing_workflows,
    store_single_transformation_revision,
    update_or_create_single_transformation_revision,
)
from hetdesrun.persistence.models.exceptions import StateConflict, TypeConflict
from hetdesrun.persistence.models.io import (
    IOInterface,
    TransformationInput,
    TransformationOutput,
    WorkflowContentOutput,
)
from hetdesrun.persistence.models.link import Link, Vertex
from hetdesrun.persistence.models.transformation import TransformationRevision
from hetdesrun.persistence.models.workflow import WorkflowContent
from hetdesrun.trafoutils.filter.params import FilterParams
from hetdesrun.trafoutils.trafo_collection import TrafoCollection
from hetdesrun.trafoutils.upgrade_operators import upgrade_workflow_operator_in_place
from hetdesrun.trafoutils.workflow_construction import WorkflowConstructor
from hetdesrun.utils import State, Type, get_uuid_from_seed
from tests.persistence.nesting_world import NestingWorld

# Note: foreign key enforcement for sqlite is enabled centrally in
# hetdesrun.persistence.db_engine_and_session.get_db_engine, so the tests below that rely
# on foreign key constraints need no test-local pragma setup.


def test_storing_and_receiving(mocked_clean_test_db_session):
    tr_uuid = get_uuid_from_seed("test_storing_and_receiving")

    tr_object = TransformationRevision(
        id=tr_uuid,
        revision_group_id=tr_uuid,
        name="Test",
        description="Test description",
        version_tag="1.0.0",
        category="Test category",
        state=State.DRAFT,
        type=Type.COMPONENT,
        content="code",
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
        documentation="",
    )

    store_single_transformation_revision(tr_object)

    received_tr_object = read_single_transformation_revision(tr_uuid)

    assert tr_object == received_tr_object

    # non-existent object
    wrong_tr_uuid = get_uuid_from_seed("wrong id")
    with pytest.raises(DBNotFoundError):
        received_tr_object = read_single_transformation_revision(wrong_tr_uuid)


def test_read_multiple_transformation_revisions_by_id(mocked_clean_test_db_session):
    stored = []
    for i in range(3):
        tr = TransformationRevision(
            id=uuid4(),
            revision_group_id=uuid4(),
            name=f"comp {i}",
            category="category",
            version_tag="1.0.0",
            type=Type.COMPONENT,
            documentation="",
            state=State.DRAFT,
            content="",
            io_interface=IOInterface(),
            test_wiring=WorkflowWiring(),
        )
        store_single_transformation_revision(tr)
        stored.append(tr)

    ids = tuple(tr.id for tr in stored)
    result = read_multiple_transformation_revisions_by_id(ids)
    assert set(result.keys()) == set(ids)
    for tr in stored:
        assert result[tr.id].id == tr.id

    # missing id must raise DBNotFoundError (contract relied on by check_direct_component_imports)
    with pytest.raises(DBNotFoundError):
        read_multiple_transformation_revisions_by_id((*ids, uuid4()))


def test_storing_duplicate_transformation_revision_raises_db_integrity_error(
    mocked_clean_test_db_session,
):
    tr_uuid = get_uuid_from_seed("test_storing_duplicate")
    tr_object = TransformationRevision(
        id=tr_uuid,
        revision_group_id=tr_uuid,
        name="Test",
        description="Test description",
        version_tag="1.0.0",
        category="Test category",
        state=State.DRAFT,
        type=Type.COMPONENT,
        content="code",
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
        documentation="",
    )

    store_single_transformation_revision(tr_object)

    # storing the same id again violates the primary key constraint; this must surface as
    # the mapped DBIntegrityError, not as a raw sqlalchemy IntegrityError
    with pytest.raises(DBIntegrityError):
        store_single_transformation_revision(tr_object)


def test_distinct_categories(mocked_clean_test_db_session):
    tr_uuid_1 = get_uuid_from_seed("test_getting_categories_1")

    tr_object_1 = TransformationRevision(
        id=tr_uuid_1,
        revision_group_id=tr_uuid_1,
        name="Test",
        description="Test description",
        version_tag="1.0.0",
        category="Test category",
        state=State.DRAFT,
        type=Type.COMPONENT,
        content="code",
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
        documentation="",
    )

    tr_uuid_2 = get_uuid_from_seed("test_getting_categories_2")

    tr_object_2 = TransformationRevision(
        id=tr_uuid_2,
        revision_group_id=tr_uuid_2,
        name="Test 2",
        description="Test description",
        version_tag="1.0.0",
        category="Test category",
        state=State.DRAFT,
        type=Type.COMPONENT,
        content="code",
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
        documentation="",
    )

    tr_uuid_3 = get_uuid_from_seed("test_getting_categories_3")

    tr_object_3 = TransformationRevision(
        id=tr_uuid_3,
        revision_group_id=tr_uuid_3,
        name="Test 3",
        description="Test description",
        version_tag="1.0.0",
        category="Another category",
        state=State.DRAFT,
        type=Type.COMPONENT,
        content="code",
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
        documentation="",
    )

    store_single_transformation_revision(tr_object_1)
    store_single_transformation_revision(tr_object_2)
    store_single_transformation_revision(tr_object_3)

    categories = get_distinct_categories()  # allow all types

    assert len(categories) == 2
    assert "Test category" in categories
    assert "Another category" in categories

    categories = get_distinct_categories(types={Type.COMPONENT})
    assert len(categories) == 2
    assert "Test category" in categories
    assert "Another category" in categories

    categories = get_distinct_categories(types={Type.WORKFLOW})
    assert len(categories) == 0

    categories = get_distinct_categories(types={Type.COMPONENT, Type.WORKFLOW})
    assert len(categories) == 2
    assert "Test category" in categories
    assert "Another category" in categories


def test_is_modifiable():
    tr_uuid = get_uuid_from_seed("test_updating")

    tr_object = TransformationRevision(
        id=tr_uuid,
        revision_group_id=tr_uuid,
        name="Test",
        description="Test description",
        version_tag="1.0.0",
        category="Test category",
        state=State.DRAFT,
        type=Type.COMPONENT,
        content="code",
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
        documentation="",
    )

    changed_type_tr = tr_object.model_copy(
        update={"type": Type.WORKFLOW, "content": WorkflowContent()}
    )

    assert (
        is_modifiable(
            existing_transformation_revision=tr_object,
            updated_transformation_revision=changed_type_tr,
        )[0]
        is False
    )

    changed_name_tr = deepcopy(tr_object)
    changed_name_tr.name = "Name"
    assert (
        is_modifiable(
            existing_transformation_revision=tr_object,
            updated_transformation_revision=changed_name_tr,
        )[0]
        is True
    )

    tr_object.release()
    changed_name_released_tr = deepcopy(tr_object)
    changed_name_released_tr.name = "Other name"
    assert (
        is_modifiable(
            existing_transformation_revision=tr_object,
            updated_transformation_revision=changed_name_released_tr,
        )[0]
        is False
    )
    assert (
        is_modifiable(
            existing_transformation_revision=tr_object,
            updated_transformation_revision=changed_name_released_tr,
            allow_overwrite_released=True,
        )[0]
        is True
    )

    deprecated_tr = deepcopy(tr_object)
    deprecated_tr.deprecate()
    assert (
        is_modifiable(
            existing_transformation_revision=tr_object,
            updated_transformation_revision=deprecated_tr,
        )[0]
        is True
    )
    assert (
        is_modifiable(
            existing_transformation_revision=deprecated_tr,
            updated_transformation_revision=tr_object,
        )[0]
        is False
    )
    assert (
        is_modifiable(
            existing_transformation_revision=deprecated_tr,
            updated_transformation_revision=tr_object,
            allow_overwrite_released=True,
        )[0]
        is True
    )


def test_updating(mocked_clean_test_db_session):
    tr_uuid = get_uuid_from_seed("test_updating")

    tr_object = TransformationRevision(
        id=tr_uuid,
        revision_group_id=tr_uuid,
        name="Test",
        description="Test description",
        version_tag="1.0.0",
        category="Test category",
        state=State.DRAFT,
        type=Type.COMPONENT,
        content="code",
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
        documentation="",
    )

    store_single_transformation_revision(tr_object)

    tr_object.name = "Test Update"

    received_tr_object = update_or_create_single_transformation_revision(
        tr_object, update_component_code=False
    )
    assert received_tr_object.content == "code"
    assert tr_object == received_tr_object

    tr_object.io_interface = IOInterface(
        inputs=[TransformationInput(name="input", data_type=DataType.Integer)]
    )
    tr_object.test_wiring = WorkflowWiring(
        input_wirings=[
            InputWiring(
                workflow_input_name="input",
                adapter_id="direct_provisioning",
                filters={"value": 5},
            )
        ]
    )
    received_tr_object = update_or_create_single_transformation_revision(tr_object)
    assert "COMPONENT_INFO" in received_tr_object.content
    assert len(received_tr_object.test_wiring.input_wirings) == 1


def draft_component(code_body: str = "pass") -> TransformationRevision:
    component = TransformationRevision(
        id=uuid4(),
        revision_group_id=uuid4(),
        name="Component",
        category="Test",
        version_tag="1.0.0",
        state=State.DRAFT,
        type=Type.COMPONENT,
        documentation="documentation",
        content="",
        io_interface=IOInterface(
            inputs=[TransformationInput(id=uuid4(), name="x", data_type=DataType.Float)],
            outputs=[TransformationOutput(id=uuid4(), name="y", data_type=DataType.Float)],
        ),
        test_wiring=WorkflowWiring(),
    )
    component.content = update_code(component).replace("    pass", "    " + code_body)
    return component


def with_other_changes(component: TransformationRevision) -> TransformationRevision:
    """Copy with changes of the code body, the inputs, the name and the documentation"""
    changed = component.model_copy(deep=True)
    changed.content = changed.content.replace("    pass", '    return {"y": x + z}')
    changed.io_interface.inputs.append(
        TransformationInput(id=uuid4(), name="z", data_type=DataType.Float)
    )
    changed.name = "Changed"
    changed.documentation = "changed documentation"
    return changed


def test_releasing_stores_all_changes_of_a_component(mocked_clean_test_db_session):
    component = update_or_create_single_transformation_revision(draft_component())

    changed = with_other_changes(component)
    changed.release()
    stored = update_or_create_single_transformation_revision(changed)

    assert stored.state is State.RELEASED
    assert stored.name == "Changed"
    assert stored.documentation == "changed documentation"
    assert [inp.name for inp in stored.io_interface.inputs] == ["x", "z"]
    # signature and body fit together
    assert "def main(*, x, z):" in stored.content
    assert 'return {"y": x + z}' in stored.content
    assert '"state": "RELEASED"' in stored.content


def test_releasing_stores_all_changes_of_a_workflow(world):
    first, second = world.component(), world.component()
    workflow = world.workflow([first])

    changed = world.get(workflow)
    changed.content = WorkflowContent(operators=[world.operator(second)])
    changed.release()
    stored = update_or_create_single_transformation_revision(changed)

    assert stored.state is State.RELEASED
    assert [operator.transformation_id for operator in stored.content.operators] == [second.id]
    # the nestings as well
    assert select_containing_workflows(first.id) == []
    assert [containing.id for containing in select_containing_workflows(second.id)] == [workflow.id]


@pytest.mark.parametrize("allow_overwrite_released", [False, True])
def test_deprecating_stores_other_changes_only_if_allowed(
    mocked_clean_test_db_session, allow_overwrite_released
):
    component = draft_component()
    component.release()
    component = update_or_create_single_transformation_revision(component)

    changed = with_other_changes(component)
    changed.deprecate()
    stored = update_or_create_single_transformation_revision(
        changed, allow_overwrite_released=allow_overwrite_released
    )

    assert stored.state is State.DISABLED
    assert stored.disabled_timestamp is not None
    assert stored.released_timestamp == component.released_timestamp
    assert '"state": "DISABLED"' in stored.content
    if allow_overwrite_released:
        assert stored.name == "Changed"
        assert stored.documentation == "changed documentation"
        assert "def main(*, x, z):" in stored.content
        assert 'return {"y": x + z}' in stored.content
    else:
        assert stored.name == component.name
        assert stored.documentation == component.documentation
        assert stored.io_interface == component.io_interface
        assert "def main(*, x):" in stored.content
        assert "x + z" not in stored.content


def test_strip_wirings_and_keep_only_wirings(mocked_clean_test_db_session):
    tr_uuid = get_uuid_from_seed("test_strip_wirings_and_keep_only_wirings")

    tr_object = TransformationRevision(
        id=tr_uuid,
        revision_group_id=tr_uuid,
        name="Test",
        description="Test description",
        version_tag="1.0.0",
        category="Test category",
        state=State.DRAFT,
        type=Type.COMPONENT,
        content="code",
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
        documentation="",
    )

    store_single_transformation_revision(tr_object)

    tr_object.name = "Test Update"

    tr_object.io_interface = IOInterface(
        inputs=[
            TransformationInput(name="input", data_type=DataType.Integer),
            TransformationInput(name="input2", data_type=DataType.Integer),
        ]
    )
    tr_object.test_wiring = WorkflowWiring(
        input_wirings=[
            InputWiring(
                workflow_input_name="input",
                adapter_id="direct_provisioning",
                filters={"value": 5},
            ),
            InputWiring(
                ref_id="some_ref_id",
                workflow_input_name="input2",
                adapter_id="blah",
                filters={"value": 5},
            ),
        ]
    )

    # Test strip_wiring
    received_tr_object = update_or_create_single_transformation_revision(
        tr_object.model_copy(deep=True), strip_wiring=True
    )
    assert len(received_tr_object.test_wiring.input_wirings) == 0

    # Test strip_wirings_with_adapter_ids
    received_tr_object = update_or_create_single_transformation_revision(
        tr_object.model_copy(deep=True),
        strip_wiring=False,
        strip_wirings_with_adapter_ids={"blubb", "blah"},
    )
    assert len(received_tr_object.test_wiring.input_wirings) == 1
    assert received_tr_object.test_wiring.input_wirings[0].adapter_id == "direct_provisioning"

    # Test keep_only_wirings_with_adapter_ids

    received_tr_object = update_or_create_single_transformation_revision(
        tr_object.model_copy(deep=True),
        strip_wiring=False,
        keep_only_wirings_with_adapter_ids={"blubb", "blah"},
    )
    assert len(received_tr_object.test_wiring.input_wirings) == 1
    assert received_tr_object.test_wiring.input_wirings[0].adapter_id == "blah"


def test_strip_release_wirings_and_keep_only_release_wirings(mocked_clean_test_db_session):
    tr_uuid = get_uuid_from_seed("test_strip_release_wirings_and_keep_only_release_wirings")

    tr_object = TransformationRevision(
        id=tr_uuid,
        revision_group_id=tr_uuid,
        name="Test",
        description="Test description",
        version_tag="1.0.0",
        category="Test category",
        state=State.RELEASED,
        type=Type.COMPONENT,
        content="code",
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
        release_wiring=WorkflowWiring(),
        released_timestamp="2024-09-05T11:56:00+00:00",
        documentation="",
    )

    store_single_transformation_revision(tr_object)

    tr_object.name = "Test Update"

    tr_object.io_interface = IOInterface(
        inputs=[
            TransformationInput(name="input", data_type=DataType.Integer),
            TransformationInput(name="input2", data_type=DataType.Integer),
        ]
    )
    tr_object.release_wiring = WorkflowWiring(
        input_wirings=[
            InputWiring(
                workflow_input_name="input",
                adapter_id="direct_provisioning",
                filters={"value": 5},
            ),
            InputWiring(
                ref_id="some_ref_id",
                workflow_input_name="input2",
                adapter_id="blah",
                filters={"value": 5},
            ),
        ]
    )

    # Test strip_wiring
    received_tr_object = update_or_create_single_transformation_revision(
        tr_object.model_copy(deep=True), strip_release_wiring=True, allow_overwrite_released=True
    )
    assert received_tr_object.release_wiring is None

    # Test strip_wirings_with_adapter_ids
    received_tr_object = update_or_create_single_transformation_revision(
        tr_object.model_copy(deep=True),
        strip_release_wiring=False,
        strip_release_wirings_with_adapter_ids={"blubb", "blah"},
        allow_overwrite_released=True,
    )
    assert len(received_tr_object.release_wiring.input_wirings) == 1
    assert received_tr_object.release_wiring.input_wirings[0].adapter_id == "direct_provisioning"

    # Test keep_only_wirings_with_adapter_ids

    received_tr_object = update_or_create_single_transformation_revision(
        tr_object.model_copy(deep=True),
        strip_release_wiring=False,
        keep_only_release_wirings_with_adapter_ids={"blubb", "blah"},
        allow_overwrite_released=True,
    )
    assert len(received_tr_object.release_wiring.input_wirings) == 1
    assert received_tr_object.release_wiring.input_wirings[0].adapter_id == "blah"


def test_creating(mocked_clean_test_db_session):
    tr_uuid = get_uuid_from_seed("test_creating")

    tr_object = TransformationRevision(
        id=tr_uuid,
        revision_group_id=tr_uuid,
        name="Test",
        description="Test description",
        version_tag="1.0.0",
        category="Test category",
        state=State.DRAFT,
        type=Type.COMPONENT,
        content="code",
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
        documentation="",
    )

    update_or_create_single_transformation_revision(tr_object)

    received_tr_object = read_single_transformation_revision(tr_uuid)

    assert tr_object == received_tr_object


def test_deleting(mocked_clean_test_db_session):
    tr_draft_uuid = get_uuid_from_seed("draft")

    tr_draft_object = TransformationRevision(
        id=tr_draft_uuid,
        revision_group_id=tr_draft_uuid,
        name="Test",
        description="Test description",
        version_tag="1.0.0",
        category="Test category",
        state=State.DRAFT,
        type=Type.COMPONENT,
        content="code",
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
        documentation="",
    )

    tr_released_uuid = get_uuid_from_seed("released")

    tr_released_object = TransformationRevision(
        id=tr_released_uuid,
        revision_group_id=tr_released_uuid,
        name="Test",
        description="Test description",
        version_tag="1.0.0",
        category="Test category",
        released_timestamp="2021-12-24 00:00",
        state=State.RELEASED,
        type=Type.COMPONENT,
        content="code",
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
        documentation="",
    )

    tr_workflow_uuid = get_uuid_from_seed("workflow")

    tr_workflow = TransformationRevision(
        id=tr_workflow_uuid,
        revision_group_id=tr_workflow_uuid,
        name="Test",
        description="Test description",
        version_tag="1.0.0",
        category="Test category",
        state=State.DRAFT,
        type=Type.WORKFLOW,
        content=WorkflowContent(operators=[tr_released_object.to_operator()]),
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
        documentation="",
    )

    store_single_transformation_revision(tr_draft_object)
    store_single_transformation_revision(tr_released_object)
    update_or_create_single_transformation_revision(tr_workflow)

    delete_single_transformation_revision(tr_draft_uuid)

    with pytest.raises(DBNotFoundError):
        read_single_transformation_revision(tr_draft_uuid)

    with pytest.raises(StateConflict):
        delete_single_transformation_revision(tr_released_uuid)

    with pytest.raises(TypeConflict):
        delete_single_transformation_revision(tr_workflow_uuid, type=Type.COMPONENT)

    with pytest.raises(DBIntegrityError):
        delete_single_transformation_revision(tr_released_uuid, ignore_state=True)

    delete_single_transformation_revision(tr_workflow_uuid, ignore_state=True)
    delete_single_transformation_revision(tr_released_uuid, ignore_state=True)


def test_multiple_select(mocked_clean_test_db_session):  # noqa: PLR0915
    # TODO: restructure this test to properly solve too many statements issue
    tr_template_id = get_uuid_from_seed("object_template")
    tr_object_template = TransformationRevision(
        id=tr_template_id,
        revision_group_id=tr_template_id,
        name="Test",
        description="Test description",
        version_tag="1.0.0",
        category="Test category",
        state=State.DRAFT,
        type=Type.COMPONENT,
        content="code",
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
        documentation="",
    )

    tr_uuid_1 = get_uuid_from_seed("test_multiple_select_1")
    tr_object_1 = tr_object_template.model_copy()
    tr_object_1.id = tr_uuid_1
    tr_object_1.revision_group_id = tr_uuid_1
    store_single_transformation_revision(tr_object_1)

    tr_uuid_2 = get_uuid_from_seed("test_multiple_select_2")
    tr_object_2 = tr_object_1.model_copy()
    tr_object_2.category = "Another category"
    tr_object_2.id = tr_uuid_2
    tr_object_2.version_tag = "1.0.1"
    tr_object_2.name = "Test 2"
    store_single_transformation_revision(tr_object_2)

    tr_uuid_3 = get_uuid_from_seed("test_multiple_select_3")
    tr_object_3 = tr_object_template.model_copy()
    tr_object_3.id = tr_uuid_3
    tr_object_3.revision_group_id = tr_uuid_3
    tr_object_3.release()
    store_single_transformation_revision(tr_object_3)

    results = get_multiple_transformation_revisions(FilterParams())
    assert len(results) == 3

    results = get_multiple_transformation_revisions(FilterParams(state=State.DRAFT))
    assert len(results) == 2

    results = get_multiple_transformation_revisions(
        FilterParams(state=State.RELEASED, include_dependencies=False)
    )
    assert len(results) == 1

    results = get_multiple_transformation_revisions(
        FilterParams(revision_group_id=tr_uuid_1, include_dependencies=False)
    )
    assert len(results) == 2

    results = get_multiple_transformation_revisions(
        FilterParams(type=Type.COMPONENT, include_dependencies=False)
    )
    assert len(results) == 3

    results = get_multiple_transformation_revisions(
        FilterParams(type=Type.WORKFLOW, include_dependencies=False)
    )
    assert len(results) == 0

    results = get_multiple_transformation_revisions(
        FilterParams(categories=["Test category"], include_dependencies=False)
    )
    assert len(results) == 2

    results = get_multiple_transformation_revisions(
        FilterParams(category_prefix="Test cat", include_dependencies=False)
    )
    assert len(results) == 2

    results = get_multiple_transformation_revisions(
        FilterParams(names=["Test"], include_dependencies=False)
    )
    assert len(results) == 2

    results = get_multiple_transformation_revisions(
        FilterParams(ids=[tr_uuid_3, tr_uuid_2], include_dependencies=False)
    )
    assert len(results) == 2

    results = get_multiple_transformation_revisions(
        FilterParams(ids=[], include_dependencies=False)
    )
    assert len(results) == 0

    results = get_multiple_transformation_revisions(
        FilterParams(ids=[tr_uuid_3, tr_uuid_2], names=["Test"], include_dependencies=False)
    )
    assert len(results) == 1

    results = get_multiple_transformation_revisions(
        FilterParams(
            categories=["Test category"],
            state=State.RELEASED,
            include_dependencies=False,
        )
    )
    assert len(results) == 1

    tr_object_3.deprecate()
    update_or_create_single_transformation_revision(tr_object_3)
    results = get_multiple_transformation_revisions(
        FilterParams(include_deprecated=False, include_dependencies=False)
    )
    assert len(results) == 2


def test_multiple_select_unused(mocked_clean_test_db_session):
    tr_component_not_contained = TransformationRevision(
        id=uuid4(),
        revision_group_id=uuid4(),
        name="name",
        category="category",
        version_tag="1.0.0",
        type=Type.COMPONENT,
        documentation="",
        state=State.DRAFT,
        content="",
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
    )

    tr_component_contained_only_in_deprecated = deepcopy(tr_component_not_contained)
    tr_component_contained_only_in_deprecated.id = uuid4()
    tr_component_contained_only_in_deprecated.revision_group_id = uuid4()
    tr_component_contained_only_in_deprecated.io_interface = IOInterface(
        outputs=[TransformationOutput(id=uuid4(), name="o", data_type=DataType.Any)]
    )
    tr_component_contained_only_in_deprecated.release()

    tr_component_contained_not_only_in_deprecated = deepcopy(
        tr_component_contained_only_in_deprecated
    )
    tr_component_contained_not_only_in_deprecated.id = uuid4()
    tr_component_contained_not_only_in_deprecated.revision_group_id = uuid4()

    update_or_create_single_transformation_revision(tr_component_not_contained)
    update_or_create_single_transformation_revision(tr_component_contained_only_in_deprecated)
    update_or_create_single_transformation_revision(tr_component_contained_not_only_in_deprecated)

    operator_in_deprecated = tr_component_contained_only_in_deprecated.to_operator()
    assert isinstance(operator_in_deprecated.id, UUID)
    output_connector_deprecated = WorkflowContentOutput(
        id=uuid4(),
        name=operator_in_deprecated.outputs[0].name,
        operator_id=operator_in_deprecated.id,
        connector_id=operator_in_deprecated.outputs[0].id,
        operator_name=operator_in_deprecated.name,
        connector_name=operator_in_deprecated.outputs[0].name,
        data_type=operator_in_deprecated.outputs[0].data_type,
    )
    tr_workflow_deprecated = TransformationRevision(
        id=uuid4(),
        revision_group_id=uuid4(),
        name="name",
        category="category",
        version_tag="1.0.0",
        type=Type.WORKFLOW,
        documentation="",
        state=State.DRAFT,
        content=WorkflowContent(
            operators=[operator_in_deprecated],
            outputs=[output_connector_deprecated],
            links=[
                Link(
                    id=uuid4(),
                    start=Vertex(
                        operator=operator_in_deprecated.id,
                        connector=operator_in_deprecated.outputs[0],
                    ),
                    end=Vertex(operator=None, connector=output_connector_deprecated),
                )
            ],
        ),
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
    )

    operator_in_not_deprecated = tr_component_contained_not_only_in_deprecated.to_operator()
    output_connector_not_deprecated = WorkflowContentOutput(
        id=uuid4(),
        name=operator_in_not_deprecated.outputs[0].name,
        operator_id=operator_in_not_deprecated.id,
        connector_id=operator_in_not_deprecated.outputs[0].id,
        operator_name=operator_in_not_deprecated.name,
        connector_name=operator_in_not_deprecated.outputs[0].name,
        data_type=operator_in_not_deprecated.outputs[0].data_type,
    )
    tr_workflow_not_deprecated = TransformationRevision(
        id=uuid4(),
        revision_group_id=uuid4(),
        name="name",
        category="category",
        version_tag="1.0.0",
        type=Type.WORKFLOW,
        documentation="",
        state=State.DRAFT,
        content=WorkflowContent(
            operators=[operator_in_not_deprecated],
            outputs=[output_connector_not_deprecated],
            links=[
                Link(
                    id=uuid4(),
                    start=Vertex(
                        operator=operator_in_not_deprecated.id,
                        connector=operator_in_not_deprecated.outputs[0],
                    ),
                    end=Vertex(operator=None, connector=output_connector_not_deprecated),
                )
            ],
        ),
        io_interface=IOInterface(
            outputs=[TransformationOutput(**output_connector_not_deprecated.model_dump())]
        ),
        test_wiring=WorkflowWiring(),
    )

    tr_workflow_deprecated.release()
    tr_workflow_deprecated.deprecate()
    update_or_create_single_transformation_revision(tr_workflow_deprecated)

    tr_workflow_not_deprecated.release()
    update_or_create_single_transformation_revision(tr_workflow_not_deprecated)

    assert is_unused(tr_component_not_contained.id) is True
    assert is_unused(tr_component_contained_only_in_deprecated.id) is True
    assert is_unused(tr_component_contained_not_only_in_deprecated.id) is False

    # the batched variant returns the same unused set for all ids at once ...
    all_ids = [
        tr_component_not_contained.id,
        tr_component_contained_only_in_deprecated.id,
        tr_component_contained_not_only_in_deprecated.id,
    ]
    with mock.patch(
        "hetdesrun.persistence.dbservice.revision.get_session", wraps=get_session
    ) as get_session_spy:
        unused_ids = filter_unused_transformation_ids(all_ids)
    assert unused_ids == {
        tr_component_not_contained.id,
        tr_component_contained_only_in_deprecated.id,
    }
    # ... using a single session/transaction rather than one per id
    assert get_session_spy.call_count == 1

    results = get_multiple_transformation_revisions(
        FilterParams(
            ids=[tr_component_not_contained.id],
            unused=True,
            include_dependencies=False,
        )
    )
    assert len(results) == 1

    results = get_multiple_transformation_revisions(
        FilterParams(
            ids=[tr_component_contained_only_in_deprecated.id],
            unused=True,
            include_dependencies=False,
        )
    )
    assert len(results) == 1

    results = get_multiple_transformation_revisions(
        FilterParams(
            ids=[tr_component_contained_not_only_in_deprecated.id],
            unused=True,
            include_dependencies=False,
        )
    )
    assert len(results) == 0


def test_create_disabled_workflow_populates_nesting(mocked_clean_test_db_session):
    # A workflow can enter the db already in DISABLED state (e.g. importing a
    # pre-deprecated workflow). Its nesting must still be populated, otherwise its
    # operators cannot be resolved at execution time.
    tr_component = TransformationRevision(
        id=uuid4(),
        revision_group_id=uuid4(),
        name="comp",
        category="category",
        version_tag="1.0.0",
        type=Type.COMPONENT,
        documentation="",
        state=State.DRAFT,
        content="",
        io_interface=IOInterface(
            outputs=[TransformationOutput(id=uuid4(), name="o", data_type=DataType.Any)]
        ),
        test_wiring=WorkflowWiring(),
    )
    tr_component.release()
    update_or_create_single_transformation_revision(tr_component)

    operator = tr_component.to_operator()
    output_connector = WorkflowContentOutput(
        id=uuid4(),
        name=operator.outputs[0].name,
        operator_id=operator.id,
        connector_id=operator.outputs[0].id,
        operator_name=operator.name,
        connector_name=operator.outputs[0].name,
        data_type=operator.outputs[0].data_type,
    )
    tr_workflow = TransformationRevision(
        id=uuid4(),
        revision_group_id=uuid4(),
        name="wf",
        category="category",
        version_tag="1.0.0",
        type=Type.WORKFLOW,
        documentation="",
        state=State.DRAFT,
        content=WorkflowContent(
            operators=[operator],
            outputs=[output_connector],
            links=[
                Link(
                    id=uuid4(),
                    start=Vertex(operator=operator.id, connector=operator.outputs[0]),
                    end=Vertex(operator=None, connector=output_connector),
                )
            ],
        ),
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
    )
    # store the workflow directly in DISABLED state
    tr_workflow.release()
    tr_workflow.deprecate()
    stored_workflow = update_or_create_single_transformation_revision(tr_workflow)
    assert stored_workflow.state == State.DISABLED

    # nesting must be populated even though the workflow is disabled, so that its
    # operators (here the component) can be resolved when executing it
    nested_trafos = get_all_nested_transformation_revisions(stored_workflow)
    assert tr_component.id in nested_trafos


def test_storing_workflow_stores_no_deprecation_flags(
    mocked_clean_test_db_session,
):
    # a component that ends up deprecated in the db
    tr_component = TransformationRevision(
        id=uuid4(),
        revision_group_id=uuid4(),
        name="comp",
        category="category",
        version_tag="1.0.0",
        type=Type.COMPONENT,
        documentation="",
        state=State.DRAFT,
        content="",
        io_interface=IOInterface(
            outputs=[TransformationOutput(id=uuid4(), name="o", data_type=DataType.Any)]
        ),
        test_wiring=WorkflowWiring(),
    )
    tr_component.release()
    update_or_create_single_transformation_revision(tr_component)

    # snapshot the operator while the component is still RELEASED, then deprecate it
    operator = tr_component.to_operator()
    operator.state = State.RELEASED
    tr_component.deprecate()
    update_or_create_single_transformation_revision(tr_component)

    output_connector = WorkflowContentOutput(
        id=uuid4(),
        name=operator.outputs[0].name,
        operator_id=operator.id,
        connector_id=operator.outputs[0].id,
        operator_name=operator.name,
        connector_name=operator.outputs[0].name,
        data_type=operator.outputs[0].data_type,
    )
    tr_workflow = TransformationRevision(
        id=uuid4(),
        revision_group_id=uuid4(),
        name="wf",
        category="category",
        version_tag="1.0.0",
        type=Type.WORKFLOW,
        documentation="",
        state=State.DRAFT,
        content=WorkflowContent(
            operators=[operator],
            outputs=[output_connector],
            links=[
                Link(
                    id=uuid4(),
                    start=Vertex(operator=operator.id, connector=operator.outputs[0]),
                    end=Vertex(operator=None, connector=output_connector),
                )
            ],
        ),
        io_interface=IOInterface(),
        test_wiring=WorkflowWiring(),
    )

    # when storing the workflow (as when importing it), the operator referencing the
    # now-deprecated component keeps the state of the component when instantiating it, but
    # is flagged when providing the workflow
    stored_workflow = update_or_create_single_transformation_revision(tr_workflow)
    assert isinstance(stored_workflow.content, WorkflowContent)
    stored_operator = stored_workflow.content.operators[0]
    assert stored_operator.transformation_id == tr_component.id
    assert stored_operator.state == State.RELEASED

    flag_deprecated_operators([stored_workflow])
    assert stored_workflow.content.operators[0].state == State.DISABLED

    # flags provided e.g. by the frontend are not stored either
    stored_workflow = update_or_create_single_transformation_revision(stored_workflow)
    assert isinstance(stored_workflow.content, WorkflowContent)
    assert stored_workflow.content.operators[0].state == State.RELEASED


def test_select_containing_workflows(mocked_clean_test_db_session):
    connectors_dir = os.path.join("transformations", "components", "connectors")
    with TrafoCollection(save_to_db=True) as tc:
        pt_string = tc.add_from_json_file(
            os.path.join(
                connectors_dir, "pass-through-string_100_2b1b474f-ddf5-1f4d-fec4-17ef9122112b.json"
            )
        )
        pt_integer = tc.add_from_json_file(
            os.path.join(
                connectors_dir,
                "pass-through-integer_100_57eea09f-d28e-89af-4e81-2027697a3f0f.json",
            )
        )
        with WorkflowConstructor(trafo_collector=tc, name="Inner", version_tag="1.0.0") as inner:
            inner_op_1 = inner.op(pt_string, "first")
            inner_op_2 = inner.op(pt_string, "second")
        with WorkflowConstructor(trafo_collector=tc, name="Outer", version_tag="1.0.0") as outer:
            outer.op(inner.result)
            outer_op = outer.op(pt_string)
        with WorkflowConstructor(trafo_collector=tc, name="Top", version_tag="1.0.0") as top:
            top.op(outer.result)
        with WorkflowConstructor(trafo_collector=tc, name="Int", version_tag="1.0.0") as integer:
            integer.op(pt_integer)

    containing_pt_string = select_containing_workflows(pt_string.id)
    # ordered by name
    assert [cw.name for cw in containing_pt_string] == ["Inner", "Outer", "Top"]
    containing_inner, containing_outer, containing_top = containing_pt_string

    assert containing_inner.id == inner.result.id
    assert containing_inner.version_tag == "1.0.0"
    assert containing_inner.state is State.DRAFT
    assert set(containing_inner.direct_operator_ids) == {
        inner_op_1.operator.id,
        inner_op_2.operator.id,
    }
    assert containing_inner.via_workflow_ids == []

    # contained directly and nested, with two nestings via the same workflow
    assert containing_outer.direct_operator_ids == [outer_op.operator.id]
    assert containing_outer.via_workflow_ids == [inner.result.id]

    assert containing_top.direct_operator_ids == []
    assert containing_top.via_workflow_ids == [outer.result.id]

    assert [cw.name for cw in select_containing_workflows(inner.result.id)] == ["Outer", "Top"]
    assert [cw.name for cw in select_containing_workflows(pt_integer.id)] == ["Int"]
    assert select_containing_workflows(top.result.id) == []

    with pytest.raises(DBNotFoundError):
        select_containing_workflows(get_uuid_from_seed("inexistent transformation revision"))


def test_storing_workflow_with_repeated_sub_workflow_two_levels_down(
    mocked_clean_test_db_session,
):
    # Top contains Middle, which contains Inner twice. The operators of both Inner
    # instances have the same ids, so seen from Top they are the same nested operator via
    # the same Middle operator at the same depth, i.e. nestings with identical primary keys.
    connectors_dir = os.path.join("transformations", "components", "connectors")
    with TrafoCollection(save_to_db=True) as tc:
        pt_string = tc.add_from_json_file(
            os.path.join(
                connectors_dir, "pass-through-string_100_2b1b474f-ddf5-1f4d-fec4-17ef9122112b.json"
            )
        )
        with WorkflowConstructor(trafo_collector=tc, name="Inner", version_tag="1.0.0") as inner:
            inner.op(pt_string)
        with WorkflowConstructor(trafo_collector=tc, name="Middle", version_tag="1.0.0") as middle:
            middle.op(inner.result, "first")
            middle.op(inner.result, "second")
        with WorkflowConstructor(trafo_collector=tc, name="Top", version_tag="1.0.0") as top:
            top.op(middle.result)

    assert set(get_all_nested_transformation_revisions(top.result)) == {
        middle.result.id,
        inner.result.id,
        pt_string.id,
    }
    assert [cw.name for cw in select_containing_workflows(pt_string.id)] == [
        "Inner",
        "Middle",
        "Top",
    ]


def test_storing_workflow_with_two_revisions_of_a_sub_workflow_two_levels_down(
    mocked_clean_test_db_session,
):
    # Top contains Middle, which contains Inner and its new revision, in which the operator
    # is upgraded. New revisions keep the operator ids and upgrading an operator keeps its
    # id, so seen from Top both operators are nested via the same Middle operator at the
    # same depth with the same operator id, but with different transformation revisions.
    connectors_dir = os.path.join("transformations", "components", "connectors")
    with TrafoCollection(save_to_db=True) as tc:
        pt_string = tc.add_from_json_file(
            os.path.join(
                connectors_dir, "pass-through-string_100_2b1b474f-ddf5-1f4d-fec4-17ef9122112b.json"
            )
        )
        pt_string_new = tc.add(
            pt_string.model_copy(update={"id": uuid4(), "version_tag": "1.0.1"}, deep=True)
        )
        with WorkflowConstructor(trafo_collector=tc, name="Inner", version_tag="1.0.0") as inner:
            inner_op = inner.op(pt_string)
        inner_new = inner.result.model_copy(
            update={"id": uuid4(), "version_tag": "1.0.1"}, deep=True
        )
        assert isinstance(inner_new.content, WorkflowContent)
        upgrade_workflow_operator_in_place(
            inner_new, inner_op.operator.id, inner_new.content.operators[0], pt_string_new
        )
        tc.add(inner_new)
        with WorkflowConstructor(trafo_collector=tc, name="Middle", version_tag="1.0.0") as middle:
            middle.op(inner.result)
            middle.op(inner_new)
        with WorkflowConstructor(trafo_collector=tc, name="Top", version_tag="1.0.0") as top:
            top.op(middle.result)

    assert set(get_all_nested_transformation_revisions(top.result)) == {
        middle.result.id,
        inner.result.id,
        inner_new.id,
        pt_string.id,
        pt_string_new.id,
    }
    for pt_string_id in (pt_string.id, pt_string_new.id):
        assert [cw.name for cw in select_containing_workflows(pt_string_id)] == [
            "Inner",
            "Middle",
            "Top",
        ]


# The following tests check the nestings and everything relying on them after each
# operation via NestingWorld.check, see also test_nesting_combinations.py.


@pytest.fixture()
def world(mocked_clean_test_db_session) -> NestingWorld:
    return NestingWorld()


# scenarios with a DRAFT workflow changed after a workflow containing it was stored


def test_changing_nested_draft_updates_containing_workflows(world):
    middle = world.workflow([world.component()])
    world.workflow([world.workflow([middle])])
    world.add_operator(middle, world.component())
    world.check()


def test_overwriting_released_workflow_updates_containing_workflows(world):
    # like the deployment of the base trafos
    inner = world.release(world.workflow([world.component()]))
    world.workflow([world.release(world.workflow([inner]))])
    world.add_operator(inner, world.component(), allow_overwrite_released=True)
    world.check()


def test_cycle_via_changed_nested_drafts_is_rejected(world):
    component = world.component()
    first, second = world.workflow([component]), world.workflow([component])
    outer = world.workflow([first])
    world.add_operator(first, second)
    last = world.workflow([component])
    world.add_operator(second, last)
    # closes the cycle outer > first > second > last > outer
    assert world.add_operator(last, outer) is None
    world.check()


def test_deleting_component_removed_from_nested_draft(world):
    component = world.component(released=False)
    middle = world.workflow([component, world.component()])
    world.workflow([world.workflow([middle])])
    world.remove_operator(middle, component)
    world.delete(component)
    world.check()


def test_deprecation_is_passed_on_via_changed_nested_draft(world):
    middle = world.workflow([world.component()])
    world.workflow([world.workflow([middle])])
    component = world.component()
    world.add_operator(middle, component)
    world.deprecate(component)
    world.check()


# scenarios with operators instantiating workflows which contain deprecated transformations


def test_new_workflow_containing_deprecated_is_flagged(world):
    component = world.component()
    inner = world.release(world.workflow([component]))
    world.deprecate(component)
    # e.g. imported or created via the API with its operators
    world.workflow([inner])
    world.check()


def test_upgrade_to_revision_containing_deprecated_is_flagged(world):
    first, second = world.component(), world.component()
    inner = world.release(world.workflow([first]))
    inner_new = world.new_revision(inner)
    world.upgrade_operator(inner_new, first, world.new_revision(first))
    world.add_operator(inner_new, second)
    world.deprecate(second)
    outer = world.workflow([inner])
    world.upgrade_operator(outer, inner, inner_new)
    world.check()


def test_nested_draft_gaining_deprecated_is_flagged(world):
    component = world.component()
    inner = world.release(world.workflow([component]))
    world.deprecate(component)
    middle = world.workflow([world.component()])
    world.workflow([middle])
    world.add_operator(middle, inner)
    world.check()


def test_flags_of_operators_no_longer_containing_deprecated_are_removed(world):
    component = world.component()
    middle = world.workflow([component, world.component()])
    world.workflow([world.workflow([middle])])
    world.deprecate(component)
    world.check()
    world.remove_operator(middle, component)
    world.check()


def test_deprecating_does_not_change_released_workflows(world):
    component = world.component()
    inner = world.release(world.workflow([component]))
    outer = world.release(world.workflow([inner, inner]))
    stored_before = world.get(outer)
    world.deprecate(component)
    assert world.get(outer) == stored_before
    world.check()

    # so importing a released workflow provided with flags, e.g. exported, which is otherwise
    # unchanged, does not fail as a forbidden modification
    provided = world.get(outer)
    flag_deprecated_operators([provided])
    assert isinstance(provided.content, WorkflowContent)
    assert {operator.state for operator in provided.content.operators} == {State.DISABLED}
    assert update_or_create_single_transformation_revision(provided) == stored_before
