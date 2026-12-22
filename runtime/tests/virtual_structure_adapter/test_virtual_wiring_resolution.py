import uuid

import pytest

from hetdesrun.adapters.exceptions import AdapterHandlingException
from hetdesrun.adapters.generic_rest.external_types import ExternalType
from hetdesrun.adapters.virtual_structure_adapter.models import (
    VirtualStructureAdapterSink,
    VirtualStructureAdapterSource,
)
from hetdesrun.adapters.virtual_structure_adapter.resolve_wirings import (
    resolve_virtual_structure_wirings,
)
from hetdesrun.models.wiring import InputWiring, OutputWiring, WorkflowWiring
from hetdesrun.structure.db.source_sink_service import (
    fetch_all_sinks_from_db,
    fetch_all_sources_from_db,
    fetch_sources_by_substring_match,
)
from hetdesrun.structure.models import (
    Filter,
    FilterType,
    StructureServiceSink,
    StructureServiceSource,
)


@pytest.mark.usefixtures("_fill_db")
def test_virtual_wiring_resolution_with_one_source_and_sink():
    # Create Input- and OutputWiring for the source and sink from the test json
    sources = fetch_all_sources_from_db()
    sinks = fetch_all_sinks_from_db()
    struct_src = VirtualStructureAdapterSource.from_structure_service_source(sources[0])
    struct_sink = VirtualStructureAdapterSink.from_structure_service_sink(sinks[0])
    example_filters = {
        "timestampFrom": "2024-07-10T09:36:00.000000000Z",
        "timestampTo": "2024-07-11T09:36:00.000000000Z",
    }
    input_wiring = InputWiring(
        workflow_input_name="nf",
        adapter_id="virtual-structure-adapter",
        ref_id=str(struct_src.id),
        type=struct_src.type,
        filters=example_filters,
    )
    output_wiring = OutputWiring(
        workflow_output_name="nf2",
        adapter_id="virtual-structure-adapter",
        ref_id=str(struct_sink.id),
        type=struct_sink.type,
        filters=example_filters,
    )

    wf_wiring = WorkflowWiring(input_wirings=[input_wiring], output_wirings=[output_wiring])

    # Replace wirings
    resolve_virtual_structure_wirings(wf_wiring)

    # Check if the wiring was correctly replaced
    assert (
        wf_wiring.input_wirings[0].adapter_id == sources[0].adapter_key
    )  # Should replace virtual-structure-adapter
    assert (
        wf_wiring.output_wirings[0].adapter_id == sinks[0].adapter_key
    )  # Should replace virtual-structure-adapter

    assert wf_wiring.input_wirings[0].workflow_input_name == "nf"  # Should keep the original name
    assert (
        wf_wiring.output_wirings[0].workflow_output_name == "nf2"
    )  # Should keep the original name

    assert (
        wf_wiring.input_wirings[0].filters == sources[0].preset_filters | example_filters
    )  # Should be a combination of preset and passthrough filters
    assert (
        wf_wiring.output_wirings[0].filters == sinks[0].preset_filters | example_filters
    )  # Should be a combination of preset and passthrough filters


@pytest.mark.usefixtures("_fill_db")
def test_virtual_wiring_resolution_with_one_source_with_metadata():
    """Test that meta_data field at structure sources reaches the VSt adapter wiring as attrs.

    Together with a test for the component adapter
        test_component_source_wiring_with_attrs_metadata_in_input_wiring
    this guarantees, that this metadat will be attached to objects provided by
    the target adapter.
    """
    sources = fetch_all_sources_from_db()
    struct_src = VirtualStructureAdapterSource.from_structure_service_source(sources[0])

    example_filters = {
        "timestampFrom": "2024-07-10T09:36:00.000000000Z",
        "timestampTo": "2024-07-11T09:36:00.000000000Z",
    }
    input_wiring = InputWiring(
        workflow_input_name="nf",
        adapter_id="virtual-structure-adapter",
        ref_id=str(struct_src.id),
        type=struct_src.type,
        filters=example_filters,
    )
    wf_wiring = WorkflowWiring(input_wirings=[input_wiring])

    # Replace wirings
    resolve_virtual_structure_wirings(wf_wiring)

    # Check if the wiring was correctly replaced
    assert (
        wf_wiring.input_wirings[0].adapter_id == sources[0].adapter_key
    )  # Should replace virtual-structure-adapter
    assert wf_wiring.input_wirings[0].workflow_input_name == "nf"  # Should keep the original name
    assert (
        wf_wiring.input_wirings[0].filters == sources[0].preset_filters | example_filters
    )  # Should be a combination of preset and passthrough filters

    assert wf_wiring.input_wirings[0].attrs == {"Influx": {"nf": 23}}


@pytest.mark.usefixtures("_fill_db")
def test_virtual_wiring_resolution_with_empty_workflow_wiring():
    wf_wiring = WorkflowWiring()
    original_wiring_id = id(wf_wiring)

    resolve_virtual_structure_wirings(wf_wiring)

    # Verify that object did not change
    assert id(wf_wiring) == original_wiring_id
    assert wf_wiring.input_wirings == wf_wiring.output_wirings == []


@pytest.mark.usefixtures("_fill_db")
def test_virtual_wiring_resolution_with_other_adapter_key():
    # Create example InputWiring
    sources = fetch_all_sources_from_db()
    struct_src = VirtualStructureAdapterSource.from_structure_service_source(sources[0])

    input_wiring = InputWiring(
        workflow_input_name="nf",
        adapter_id="sql-adapter",
        ref_id=str(struct_src.id),
        type=struct_src.type,
        filters={},
    )

    wf_wiring = WorkflowWiring(input_wirings=[input_wiring])
    original_wiring_id = id(wf_wiring)

    resolve_virtual_structure_wirings(wf_wiring)

    # Verify that object did not change
    assert id(wf_wiring) == original_wiring_id
    assert len(wf_wiring.input_wirings) == 1
    assert wf_wiring.input_wirings[0] == input_wiring


@pytest.mark.usefixtures("_fill_db")
def test_virtual_wiring_resolution_with_non_existent_source_or_sink_id():
    # Create example InputWiring, process would be analogous for OutputWiring
    input_wiring = InputWiring(
        workflow_input_name="nf",
        adapter_id="virtual-structure-adapter",
        ref_id=str(uuid.uuid4()),  # Non-existent ID
        type="timeseries(float)",
        filters={},
    )

    wf_wiring = WorkflowWiring(input_wirings=[input_wiring])

    with pytest.raises(
        AdapterHandlingException,
        match="Atleast one source or sink referenced in the wirings was not found",
    ):
        resolve_virtual_structure_wirings(wf_wiring)


@pytest.mark.usefixtures("_fill_db")
def test_virtual_wiring_resolution_with_metadata_any_source():
    # Create example InputWiring
    sources = fetch_sources_by_substring_match("Test source for type metadata(any)")
    struct_src = VirtualStructureAdapterSource.from_structure_service_source(sources[0])

    input_wiring = InputWiring(
        workflow_input_name="nf",
        adapter_id="virtual-structure-adapter",
        ref_id=str(struct_src.thingNodeId),
        ref_id_type="THINGNODE",
        ref_key="Location",
        type=struct_src.type,
        filters={},
    )

    wf_wiring = WorkflowWiring(input_wirings=[input_wiring])
    resolve_virtual_structure_wirings(wf_wiring)

    assert wf_wiring.input_wirings[0].adapter_id == sources[0].adapter_key
    assert wf_wiring.input_wirings[0].ref_id == sources[0].ref_id


@pytest.mark.usefixtures("_fill_db")
def test_virtual_wiring_resolution_of_uri_wirings_without_type():
    """The type of the referenced source or sink is taken from the structure

    The adapter a virtual source or sink refers to may need it, e.g. a generic rest adapter.
    """
    source = fetch_all_sources_from_db()[0]
    sink = fetch_all_sinks_from_db()[0]

    wf_wiring = WorkflowWiring(
        input_wirings=[
            InputWiring(
                workflow_input_name="nf",
                uri=f"hd://virtual-structure-adapter/{source.id}",
            )
        ],
        output_wirings=[
            OutputWiring(
                workflow_output_name="nf2",
                uri=f"hd://virtual-structure-adapter/{sink.id}",
            )
        ],
    )
    assert wf_wiring.input_wirings[0].type is None
    assert wf_wiring.output_wirings[0].type is None

    resolve_virtual_structure_wirings(wf_wiring)

    assert wf_wiring.input_wirings[0].adapter_id == source.adapter_key
    assert wf_wiring.input_wirings[0].ref_id == source.source_id
    assert wf_wiring.input_wirings[0].type == source.type
    assert wf_wiring.output_wirings[0].adapter_id == sink.adapter_key
    assert wf_wiring.output_wirings[0].ref_id == sink.sink_id
    assert wf_wiring.output_wirings[0].type == sink.type


@pytest.mark.usefixtures("_fill_db")
def test_virtual_wiring_resolution_of_uri_wiring_without_type_to_metadata_any_source():
    source = fetch_sources_by_substring_match("Test source for type metadata(any)")[0]
    assert source.ref_key is not None
    assert source.ref_id != ""

    wf_wiring = WorkflowWiring(
        input_wirings=[
            InputWiring(
                workflow_input_name="nf",
                uri=f"hd://virtual-structure-adapter/{source.id}",
            )
        ]
    )
    resolve_virtual_structure_wirings(wf_wiring)

    resolved_wiring = wf_wiring.input_wirings[0]
    assert resolved_wiring.adapter_id == source.adapter_key
    assert resolved_wiring.type == ExternalType.METADATA_ANY
    assert resolved_wiring.ref_id == source.ref_id
    assert resolved_wiring.ref_id_type == "THINGNODE"
    assert resolved_wiring.ref_key == source.ref_key


@pytest.mark.usefixtures("_fill_db")
def test_virtual_wiring_resolution_keeps_type_of_wiring():
    source = fetch_all_sources_from_db()[0]
    assert source.type != ExternalType.DATAFRAME

    wf_wiring = WorkflowWiring(
        input_wirings=[
            InputWiring(
                workflow_input_name="nf",
                adapter_id="virtual-structure-adapter",
                ref_id=str(source.id),
                type=ExternalType.DATAFRAME,
            )
        ]
    )
    resolve_virtual_structure_wirings(wf_wiring)

    assert wf_wiring.input_wirings[0].type == ExternalType.DATAFRAME


def test_virtual_structure_adapter_source_and_sink_serialize_passthrough_filters():
    """Passthrough filters must be plain dicts in the adapter structure models.

    Handing over the Filter model itself is rejected by pydantic, since the filters
    attribute is typed as dict[str, dict].
    """
    passthrough_filter = Filter(
        name="frequency",
        internal_name="frequency",
        type=FilterType.free_text,
        required=False,
    )

    source = StructureServiceSource(
        external_id="src",
        stakeholder_key="stk",
        name="a source",
        type=ExternalType.TIMESERIES_FLOAT,
        adapter_key="demo-adapter-python",
        source_id="src_id",
        passthrough_filters=[passthrough_filter],
    )
    sink = StructureServiceSink(
        external_id="snk",
        stakeholder_key="stk",
        name="a sink",
        type=ExternalType.TIMESERIES_FLOAT,
        adapter_key="demo-adapter-python",
        sink_id="sink_id",
        passthrough_filters=[passthrough_filter],
    )

    struct_src = VirtualStructureAdapterSource.from_structure_service_source(source)
    struct_sink = VirtualStructureAdapterSink.from_structure_service_sink(sink)

    assert struct_src.filters is not None
    assert struct_sink.filters is not None
    assert struct_src.filters["frequency"]["name"] == "frequency"
    assert struct_sink.filters["frequency"]["name"] == "frequency"
    assert isinstance(struct_sink.filters["frequency"], dict)
