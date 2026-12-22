"""Inference of unset wiring types from the data types of workflow inputs and outputs"""

from unittest import mock

import pandas as pd
import pytest

from hdutils import DataType
from hetdesrun.adapters.exceptions import AdapterClientWiringInvalidError
from hetdesrun.adapters.generic_rest import infer_unset_types, load_data, send_data
from hetdesrun.adapters.generic_rest.external_types import (
    ExternalType,
    infer_external_type,
    infer_timeseries_type_of_series,
)
from hetdesrun.models.data_selection import FilteredSink, FilteredSource

TS_INDEX = pd.to_datetime(["2020-01-15T00:00:00.000Z", "2020-01-15T01:00:00.000Z"])


@pytest.mark.parametrize(
    ("data_type", "metadata", "expected_type"),
    [
        (DataType.Integer, True, ExternalType.METADATA_INT),
        (DataType.Float, True, ExternalType.METADATA_FLOAT),
        (DataType.String, True, ExternalType.METADATA_STR),
        (DataType.Boolean, True, ExternalType.METADATA_BOOLEAN),
        (DataType.Enum, True, ExternalType.METADATA_STR),
        (DataType.Any, True, ExternalType.METADATA_ANY),
        (DataType.Series, False, ExternalType.TIMESERIES_NUMERIC),
        (DataType.DataFrame, False, ExternalType.DATAFRAME),
        (DataType.MultiTSFrame, False, ExternalType.MULTITSFRAME),
        (DataType.SingleTSFrame, False, ExternalType.SINGLETSFRAME),
        # metadata need a ref_key
        (DataType.Integer, False, None),
        (DataType.Float, False, None),
        (DataType.String, False, None),
        (DataType.Boolean, False, None),
        (DataType.Enum, False, None),
        (DataType.Any, False, None),
        # a ref_key refers to metadata, which these data types do not fit
        (DataType.Series, True, None),
        (DataType.DataFrame, True, None),
        (DataType.MultiTSFrame, True, None),
        (DataType.SingleTSFrame, True, None),
        # generic rest adapters have no plotlyjson sinks
        (DataType.PlotlyJson, False, None),
        (DataType.PlotlyJson, True, None),
    ],
)
def test_infer_external_type(
    data_type: DataType, metadata: bool, expected_type: ExternalType | None
) -> None:
    assert infer_external_type(data_type, metadata=metadata) is expected_type


@pytest.mark.parametrize(
    ("series", "expected_type"),
    [
        (pd.Series([1.2, 3.4], index=TS_INDEX), ExternalType.TIMESERIES_FLOAT),
        (pd.Series([1.2, None], index=TS_INDEX), ExternalType.TIMESERIES_FLOAT),
        (pd.Series([1, 2], index=TS_INDEX), ExternalType.TIMESERIES_INT),
        (pd.Series([1, 2], index=TS_INDEX, dtype="Int64"), ExternalType.TIMESERIES_INT),
        (pd.Series([True, False], index=TS_INDEX), ExternalType.TIMESERIES_BOOLEAN),
        (pd.Series(["a", "b"], index=TS_INDEX), ExternalType.TIMESERIES_STR),
        (pd.Series([], dtype=float), ExternalType.TIMESERIES_FLOAT),
        (pd.Series([], dtype=object), ExternalType.TIMESERIES_STR),
        (pd.Series(["a", 1], index=TS_INDEX), None),
        (pd.Series([{"a": 1}, {"b": 2}], index=TS_INDEX), None),
        ("not a series", None),
        (None, None),
    ],
)
def test_infer_timeseries_type_of_series(series: object, expected_type: ExternalType | None):
    assert infer_timeseries_type_of_series(series) is expected_type


@pytest.mark.parametrize(
    ("requested_type", "provided_type", "accepted"),
    [
        (ExternalType.TIMESERIES_FLOAT, ExternalType.TIMESERIES_FLOAT, True),
        (ExternalType.TIMESERIES_NUMERIC, ExternalType.TIMESERIES_FLOAT, True),
        (ExternalType.TIMESERIES_NUMERIC, ExternalType.TIMESERIES_INT, True),
        (ExternalType.TIMESERIES_NUMERIC, ExternalType.TIMESERIES_NUMERIC, True),
        (ExternalType.TIMESERIES_NUMERIC, ExternalType.TIMESERIES_BOOLEAN, False),
        (ExternalType.TIMESERIES_NUMERIC, ExternalType.TIMESERIES_STR, False),
        (ExternalType.TIMESERIES_NUMERIC, ExternalType.TIMESERIES_ANY, False),
        (ExternalType.TIMESERIES_ANY, ExternalType.TIMESERIES_BOOLEAN, True),
        (ExternalType.TIMESERIES_FLOAT, ExternalType.TIMESERIES_NUMERIC, False),
        (ExternalType.TIMESERIES_FLOAT, ExternalType.TIMESERIES_INT, False),
        (ExternalType.TIMESERIES_FLOAT, ExternalType.SERIES_FLOAT, False),
        (ExternalType.TIMESERIES_NUMERIC, ExternalType.METADATA_FLOAT, False),
        (ExternalType.METADATA_ANY, ExternalType.METADATA_FLOAT, True),
        (ExternalType.METADATA_ANY, ExternalType.TIMESERIES_FLOAT, False),
        (ExternalType.METADATA_NUMERIC, ExternalType.METADATA_INT, True),
        (ExternalType.METADATA_INT, ExternalType.METADATA_FLOAT, False),
        (ExternalType.DATAFRAME, ExternalType.DATAFRAME, True),
        (ExternalType.DATAFRAME, ExternalType.MULTITSFRAME, False),
    ],
)
def test_external_type_accepts(
    requested_type: ExternalType, provided_type: ExternalType, accepted: bool
) -> None:
    assert requested_type.accepts(provided_type) is accepted


def test_infer_unset_types_of_sources() -> None:
    filtered_sources = {
        "series": FilteredSource(ref_id="ts_id", io_data_type=DataType.Series),
        "frame": FilteredSource(ref_id="df_id", io_data_type=DataType.DataFrame),
        "number": FilteredSource(
            ref_id="tn_id", ref_id_type="THINGNODE", ref_key="max", io_data_type=DataType.Float
        ),
        "anything": FilteredSource(
            ref_id="tn_id", ref_id_type="THINGNODE", ref_key="config", io_data_type=DataType.Any
        ),
        "with_type": FilteredSource(
            ref_id="ts_id_2", type="timeseries(boolean)", io_data_type=DataType.Series
        ),
        "any_without_ref_key": FilteredSource(ref_id="tn_id", io_data_type=DataType.Any),
        "without_data_type": FilteredSource(ref_id="ts_id_3"),
    }

    infer_unset_types(filtered_sources)

    assert filtered_sources["series"].type is ExternalType.TIMESERIES_NUMERIC
    assert filtered_sources["frame"].type is ExternalType.DATAFRAME
    assert filtered_sources["number"].type is ExternalType.METADATA_FLOAT
    assert filtered_sources["anything"].type is ExternalType.METADATA_ANY
    # a provided type is kept
    assert filtered_sources["with_type"].type == "timeseries(boolean)"
    assert filtered_sources["any_without_ref_key"].type is None
    assert filtered_sources["without_data_type"].type is None


def test_infer_unset_types_of_sinks_takes_series_value_type_from_data() -> None:
    filtered_sinks = {
        "floats": FilteredSink(ref_id="sink_1", io_data_type=DataType.Series),
        "strings": FilteredSink(ref_id="sink_2", io_data_type=DataType.Series),
        "mixed": FilteredSink(ref_id="sink_3", io_data_type=DataType.Series),
        "series_with_ref_key": FilteredSink(
            ref_id="sink_4", ref_id_type="SINK", ref_key="key", io_data_type=DataType.Series
        ),
        "anything": FilteredSink(
            ref_id="sink_5", ref_id_type="SINK", ref_key="key", io_data_type=DataType.Any
        ),
    }

    infer_unset_types(
        filtered_sinks,
        {
            "floats": pd.Series([1.2, 3.4], index=TS_INDEX),
            "strings": pd.Series(["a", "b"], index=TS_INDEX),
            "mixed": pd.Series(["a", 1], index=TS_INDEX),
            "series_with_ref_key": pd.Series([1.2, 3.4], index=TS_INDEX),
            "anything": {"a": 1},
        },
    )

    assert filtered_sinks["floats"].type is ExternalType.TIMESERIES_FLOAT
    assert filtered_sinks["strings"].type is ExternalType.TIMESERIES_STR
    assert filtered_sinks["mixed"].type is None
    assert filtered_sinks["series_with_ref_key"].type is None
    assert filtered_sinks["anything"].type is ExternalType.METADATA_ANY


@pytest.mark.asyncio
async def test_load_data_infers_timeseries_type_of_series_input() -> None:
    loaded_series = pd.Series(["a", "b"], index=TS_INDEX)
    load_ts_mock = mock.AsyncMock(return_value={"inp": loaded_series})
    with mock.patch(
        "hetdesrun.adapters.generic_rest.load_grouped_timeseries_data_together",
        new=load_ts_mock,
    ):
        loaded_data = await load_data(
            {"inp": FilteredSource(ref_id="ts_id", io_data_type=DataType.Series)},
            adapter_key="test_infer_types_adapter_key",
        )

    assert loaded_data["inp"] is loaded_series
    _, args, _ = load_ts_mock.mock_calls[0]
    assert args[0]["inp"].type is ExternalType.TIMESERIES_NUMERIC


@pytest.mark.asyncio
async def test_load_data_without_inferable_type_fails() -> None:
    with pytest.raises(
        AdapterClientWiringInvalidError,
        match=(
            r'Unset type in the wirings of "anything" \(ANY\), "unknown" using generic rest'
            r" adapter\. It could not be inferred .* e\.g\. #type=timeseries\(float\)\."
        ),
    ):
        await load_data(
            {
                "anything": FilteredSource(ref_id="tn_id", io_data_type=DataType.Any),
                "series": FilteredSource(ref_id="ts_id", io_data_type=DataType.Series),
                "unknown": FilteredSource(ref_id="ts_id_2"),
            },
            adapter_key="test_infer_types_adapter_key",
        )


@pytest.mark.asyncio
async def test_send_data_infers_timeseries_type_from_series_output() -> None:
    response = mock.Mock()
    response.status_code = 200
    post_mock = mock.AsyncMock(return_value=response)
    with (
        mock.patch(
            "hetdesrun.adapters.generic_rest.send_framelike.get_generic_rest_adapter_base_url",
            return_value="https://hetida.de",
        ),
        mock.patch("hetdesrun.adapters.generic_rest.send_ts_data.AsyncClient.post", new=post_mock),
    ):
        # timeseries(numeric) would reject strings
        await send_data(
            {"outp": FilteredSink(ref_id="sink_id", io_data_type=DataType.Series)},
            {"outp": pd.Series(["first", "second"], index=TS_INDEX)},
            adapter_key="test_infer_types_adapter_key",
        )

    _, _, kwargs = post_mock.mock_calls[0]
    assert kwargs["params"] == [("timeseriesId", "sink_id")]
    assert [record["value"] for record in kwargs["json"]] == ["first", "second"]


@pytest.mark.asyncio
async def test_send_data_infers_metadata_any_type_of_any_output_with_ref_key() -> None:
    response = mock.Mock()
    response.status_code = 200
    post_mock = mock.AsyncMock(return_value=response)
    with (
        mock.patch(
            "hetdesrun.adapters.generic_rest.send_metadata.get_generic_rest_adapter_base_url",
            return_value="https://hetida.de",
        ),
        mock.patch(
            "hetdesrun.adapters.generic_rest.send_metadata.httpx.AsyncClient.post", new=post_mock
        ),
    ):
        await send_data(
            {
                "outp": FilteredSink(
                    ref_id="tn_id",
                    ref_id_type="THINGNODE",
                    ref_key="config",
                    io_data_type=DataType.Any,
                )
            },
            {"outp": {"mode": "prod"}},
            adapter_key="test_infer_types_adapter_key",
        )

    _, args, kwargs = post_mock.mock_calls[0]
    assert args[0] == "https://hetida.de/thingNodes/tn_id/metadata/config"
    assert kwargs["json"] == {"key": "config", "value": {"mode": "prod"}, "dataType": "any"}
