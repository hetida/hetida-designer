import logging
from collections import defaultdict
from typing import Any

from hdhelpers.metadata.attached import attrs_to_json

from hdutils import DataType
from hetdesrun.adapters import load_data_from_adapter, send_data_with_adapter
from hetdesrun.adapters.generic_rest.external_types import ExternalType, to_correct_obj
from hetdesrun.models.data_selection import FilteredSink, FilteredSource
from hetdesrun.models.wiring import InputWiring, WorkflowWiring
from hetdesrun.models.workflow import WorkflowInput, WorkflowOutput
from hetdesrun.utils import deep_merge

logger = logging.getLogger(__name__)


def update_with_metadata_from_input_wiring(obj: Any, input_wiring: InputWiring) -> None:
    """Updates an attrs dict attribute if it exists and input wirings has attrs set

    The attrs of the input wiring are merged into the attrs of the object recursively (see
    deep_merge), e.g. a single field of the dataset metadata can be set without losing the other
    fields provided by the adapter. Metadata the adapter attached as model is merged in its JSON
    form, so that the result is parsed again when the metadata of the inputs is attached.

    Warns (logging) if the input wiring has attrs, but the object does not have an "attrs"
    attribute of type dict.
    """
    if input_wiring.attrs is not None:
        if hasattr(obj, "attrs") and isinstance(obj.attrs, dict):
            merged_attrs = deep_merge(attrs_to_json(obj.attrs), input_wiring.attrs)
            obj.attrs.clear()
            obj.attrs.update(merged_attrs)
        else:  # pragma: no cover
            msg = (
                f"Input wiring for input {input_wiring.workflow_input_name} "
                f" for adapter {input_wiring.adapter_id} has attrs set but object provided"
                " by adapter has no .attrs attribute of type dict."
                " Cannot attach metadata from input wiring to object."
            )
            logger.warning(msg)


async def resolve_and_load_data_from_wiring(
    workflow_wiring: WorkflowWiring,
    wf_node_inputs: list[WorkflowInput],
) -> dict[str, Any]:
    """Loads data from sources and provides it as a dict with the workflow input names as keys

    Data is loaded in batches per adapter. The adapters get the data types of the workflow
    inputs, e.g. generic rest adapters infer unset types of wirings from them.
    """

    wf_input_types_by_input_name: dict[str, DataType] = {
        wf_input.name: wf_input.type for wf_input in wf_node_inputs if wf_input.name is not None
    }

    wirings_by_adapter = defaultdict(list)

    for input_wiring in workflow_wiring.input_wirings:
        if input_wiring.use_default_value is False:
            wirings_by_adapter[input_wiring.adapter_id].append(input_wiring)

    loaded_data = {}

    # data is loaded adapter-wise:
    for adapter_key, input_wirings_of_adapter in wirings_by_adapter.items():
        # call adapter with these wirings / sources
        loaded_data_from_adapter: dict = await load_data_from_adapter(
            adapter_key,
            {
                input_wiring.workflow_input_name: FilteredSource(
                    ref_id=input_wiring.ref_id,
                    ref_id_type=input_wiring.ref_id_type,
                    ref_key=input_wiring.ref_key,
                    type=input_wiring.type,
                    io_data_type=wf_input_types_by_input_name.get(input_wiring.workflow_input_name),
                    filters=input_wiring.filters,
                )
                for input_wiring in input_wirings_of_adapter
            },
        )

        # Update objects attrs from input wiring attrs if possible
        for input_wiring in input_wirings_of_adapter:
            # note that this does not work for direct_provisioning, since direct provisioning
            # loads data as string and it is parsed into the adequate object later.
            # However for direct provisioning, you can provide metadata directly as well.
            obj = loaded_data_from_adapter.get(input_wiring.workflow_input_name)
            update_with_metadata_from_input_wiring(obj, input_wiring)

        loaded_data.update(loaded_data_from_adapter)

    return loaded_data


async def resolve_and_send_data_from_wiring(
    workflow_wiring: WorkflowWiring,
    result_data: dict[str, Any],
    wf_node_outputs: list[WorkflowOutput],
) -> dict[str, Any]:
    """Sends data to sinks

    Data that is not send to a sink by the workflow wiring is returned. The adapters get the
    data types of the workflow outputs, e.g. generic rest adapters infer unset types of wirings
    from them.
    """

    wirings_by_adapter = defaultdict(list)

    for output_wiring in workflow_wiring.output_wirings:
        wirings_by_adapter[output_wiring.adapter_id].append(output_wiring)

    wf_output_types_by_output_name: dict[str, DataType] = {
        wf_output.name: wf_output.type for wf_output in wf_node_outputs
    }

    all_data_not_send_by_adapter = {}
    # data is loaded adapter-wise:
    for adapter_key, output_wirings_of_adapter in wirings_by_adapter.items():
        # call adapter with these wirings / sources
        data_not_send_by_adapter: dict[str, Any] | None = await send_data_with_adapter(
            adapter_key,
            {
                output_wiring.workflow_output_name: FilteredSink(
                    ref_id=output_wiring.ref_id,
                    ref_id_type=output_wiring.ref_id_type,
                    ref_key=output_wiring.ref_key,
                    type=output_wiring.type
                    if output_wiring.adapter_id != "plot"
                    # plot adapter needs DataType of output to decide how to plot
                    else wf_output_types_by_output_name[output_wiring.workflow_output_name],
                    io_data_type=wf_output_types_by_output_name.get(
                        output_wiring.workflow_output_name
                    ),
                    filters=output_wiring.filters,
                )
                for output_wiring in output_wirings_of_adapter
            },
            result_data,
        )

        if data_not_send_by_adapter is not None:
            all_data_not_send_by_adapter.update(data_not_send_by_adapter)

    external_type_by_outp_name = {
        output_wiring.workflow_output_name: (
            ExternalType.PLOTLYJSON if output_wiring.adapter_id == "plot" else output_wiring.type
        )
        for output_wiring in workflow_wiring.output_wirings
    }

    return {
        outp_name: to_correct_obj(outp_val, external_type_by_outp_name[outp_name])
        for outp_name, outp_val in all_data_not_send_by_adapter.items()
    }
