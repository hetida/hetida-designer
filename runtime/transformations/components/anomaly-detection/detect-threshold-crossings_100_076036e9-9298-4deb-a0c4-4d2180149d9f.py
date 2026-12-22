"""Documentation for Detect Threshold Crossings

# Detect Threshold Crossings

## Description
Marks the points in time at which a time series crosses a threshold, upwards, downwards or both.

## Inputs
- **timeseries** (Pandas Series):
    Numeric values with a datetime index.
- **threshold** (Float):
    The threshold.
- **crossing_type** (Enum, default value: "both"):
    "upward" for crossings from below the threshold to above it, "downward" for crossings from
    above to below, "both" for both.
- **inclusiveness** (Enum, default value: "strict"):
    "strict" counts a crossing when the values get to the other side of the threshold, "inclusive"
    already when they reach the threshold.

## Outputs
- **crossing_mask** (Pandas Series):
    Boolean series on the timestamps of **timeseries**, true where a crossing is completed.

## Details
- With "strict" a crossing is marked at the first value on the other side of the threshold. Values
  exactly on the threshold in between do not count, e.g. 9, 10, 11 with threshold 10 is an upward
  crossing at 11, while 9, 10, 9 is none.
- With "inclusive" a crossing is marked at the first value which reaches the threshold, e.g. at 10
  in 9, 10, 11, and also in 9, 10, 9. Leaving the threshold again, e.g. 10 after 9 in 9, 10, 9, is
  not counted as a crossing in the other direction.
- A missing value (NaN) interrupts the series: no crossing is marked at it and none is detected
  across it.
- The values are compared in the order of time. Values with the same timestamp are replaced by
  their mean, and the mask has the same value at all of them. The first value is never a crossing.
- The result has the order of **timeseries**. An empty **timeseries** gives an empty result.

Metadata following the
[conventions](https://hetida.github.io/hetida-designer/user_guide/attached_metadata/) is kept, but
the values are booleans without unit, measurement and the fields describing how the original values
were recorded.

## Examples
Hourly values crossing 10:
```json
{
    "timeseries": {
        "2026-03-01T00:00:00Z": 8.0,
        "2026-03-01T01:00:00Z": 9.5,
        "2026-03-01T02:00:00Z": 10.5,
        "2026-03-01T03:00:00Z": 11.0,
        "2026-03-01T04:00:00Z": 9.0
    },
    "threshold": 10.0,
    "crossing_type": "both",
    "inclusiveness": "strict"
}
```
gives
```json
{
    "crossing_mask": {
        "2026-03-01T00:00:00Z": false,
        "2026-03-01T01:00:00Z": false,
        "2026-03-01T02:00:00Z": true,
        "2026-03-01T03:00:00Z": false,
        "2026-03-01T04:00:00Z": true
    }
}
```
With "upward" instead of "both" only 02:00 is true.
"""

import numpy as np
import pandas as pd
from hdhelpers.metadata import read_metadata, set_metadata

from hdutils import ComponentInputValidationException

# The fields of a metric and its value dimensions which describe the original values and how they
# were recorded, which do not apply to the mask
FIELDS_OF_THE_VALUES = (
    "measurement",
    "deadband",
    "decimals",
    "default_aggregation_method",
    "recording_mode",
    "data_frequency",
    "data_frequency_offset",
    "data_frequency_timezone",
    "recording_aggregation_method",
)

# The fields of the dataset metadata on how the values were recorded
RECORDING_OF_THE_DATASET = (
    "ref_data_frequency",
    "ref_data_frequency_offset",
    "ref_data_frequency_timezone",
)


def invalid_input(message, input_name):
    return ComponentInputValidationException(
        message, error_code=422, invalid_component_inputs=[input_name]
    )


def numeric_values(timeseries):
    """The values sorted by time, with the mean for duplicate timestamps"""
    if not isinstance(timeseries.index, pd.DatetimeIndex):
        raise invalid_input("The index of timeseries must contain timestamps", "timeseries")
    if not pd.api.types.is_numeric_dtype(timeseries) or pd.api.types.is_bool_dtype(timeseries):
        raise invalid_input("The values of timeseries must be numeric", "timeseries")
    values = timeseries.astype("float64").sort_index()
    if not values.index.is_unique:
        values = values.groupby(level=0).mean()
    return values


def crossings(values, threshold, crossing_type, inclusiveness):
    """True at the values which complete a crossing, see the documentation"""
    # -1 below, 0 on, 1 above the threshold, NaN for missing values
    side = np.sign(values - threshold)
    if inclusiveness == "strict":
        # the side before a value, ignoring values on the threshold, not across missing values
        segments = values.isna().cumsum()
        off_threshold = side.where(side != 0)
        before = off_threshold.groupby(segments).ffill().groupby(segments).shift(1)
        upward = (side == 1) & (before == -1)
        downward = (side == -1) & (before == 1)
    else:
        before = side.shift(1)
        upward = (side >= 0) & (before == -1)
        downward = (side <= 0) & (before == 1)
    if crossing_type == "upward":
        return upward
    if crossing_type == "downward":
        return downward
    return upward | downward


def with_metadata_of_mask(mask, timeseries):
    """The mask with the metadata of the timeseries for boolean values, see the documentation"""
    meta = read_metadata(timeseries, "SERIES")
    mask.attrs = dict(timeseries.attrs)
    if meta is None:
        return mask

    def unknown(model, *fields):
        """The given fields and the ones of FIELDS_OF_THE_VALUES the model has, set to None"""
        given = model.model_dump()
        return {
            field: None
            for field in (*FIELDS_OF_THE_VALUES, *fields)
            if given.get(field) is not None
        }

    # missing fields of the value dimension fall back to the metric and to
    # value_dimensions_shared, and the recording of the metric to the dataset metadata
    meta = meta.with_metric(None, **unknown(meta.metric(), "unit", "value_data_type"))
    if meta.dataset_metadata.ref_data_frequency is not None:
        meta = meta.with_dataset_metadata(**dict.fromkeys(RECORDING_OF_THE_DATASET))
    shared = meta.value_dimensions_shared or ()
    if any(dimension.column == "value" for dimension in shared):
        meta = meta.model_copy(
            update={
                "value_dimensions_shared": tuple(
                    type(dimension).model_validate(
                        dimension.model_dump() | unknown(dimension, "unit", "value_data_type")
                    )
                    if dimension.column == "value"
                    else dimension
                    for dimension in shared
                )
            }
        )
    value = next(
        dimension for dimension in meta.metric().value_dimensions if dimension.column == "value"
    )
    meta = meta.with_value_dimension(
        None, "value", **unknown(value), unit=None, value_data_type="boolean"
    )
    set_metadata(mask, meta)
    return mask


# ***** DO NOT EDIT LINES BELOW *****
# These lines may be overwritten if component details or inputs/outputs change.
COMPONENT_INFO = {
    "inputs": {
        "timeseries": {"data_type": "SERIES"},
        "threshold": {"data_type": "FLOAT"},
        "crossing_type": {
            "data_type": "ENUM",
            "enum_values": ["both", "upward", "downward"],
            "default_value": "both",
        },
        "inclusiveness": {
            "data_type": "ENUM",
            "enum_values": ["strict", "inclusive"],
            "default_value": "strict",
        },
    },
    "outputs": {
        "crossing_mask": {"data_type": "SERIES"},
    },
    "name": "Detect Threshold Crossings",
    "category": "Anomaly Detection",
    "description": "Marks where a time series crosses a threshold",
    "version_tag": "1.0.0",
    "tags": ["base"],
    "id": "076036e9-9298-4deb-a0c4-4d2180149d9f",
    "revision_group_id": "cd3d8d41-05ae-4bb4-9266-6350981d08fd",
    "state": "RELEASED",
    "released_timestamp": "2026-12-14T12:00:00+00:00",
}

from hdutils import parse_default_value  # noqa: E402, F401


def main(*, timeseries, threshold, crossing_type="both", inclusiveness="strict"):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    # write your function code here.
    if threshold is None or not np.isfinite(threshold):
        raise invalid_input("threshold must be a finite number", "threshold")
    if len(timeseries) == 0:
        mask = pd.Series(dtype="bool", index=pd.DatetimeIndex([], tz="UTC"))
        return {"crossing_mask": with_metadata_of_mask(mask, timeseries)}

    mask = crossings(numeric_values(timeseries), threshold, crossing_type, inclusiveness)
    # in the order of the timeseries, at all timestamps, also duplicate ones
    mask = mask.reindex(timeseries.index).astype("bool")
    return {"crossing_mask": with_metadata_of_mask(mask, timeseries)}


TEST_WIRING_FROM_PY_FILE_IMPORT = {
    "input_wirings": [
        {
            "workflow_input_name": "timeseries",
            "filters": {
                "value": '{\n    "2026-03-01T00:00:00Z": 8.2,\n    "2026-03-01T01:00:00Z": 8.9,\n    "2026-03-01T02:00:00Z": 9.7,\n    "2026-03-01T03:00:00Z": 10.4,\n    "2026-03-01T04:00:00Z": 11.1,\n    "2026-03-01T05:00:00Z": 10.6,\n    "2026-03-01T06:00:00Z": 9.8,\n    "2026-03-01T07:00:00Z": 9.1,\n    "2026-03-01T08:00:00Z": 8.7,\n    "2026-03-01T09:00:00Z": 9.4,\n    "2026-03-01T10:00:00Z": 9.8,\n    "2026-03-01T11:00:00Z": 10.2,\n    "2026-03-01T12:00:00Z": 10.9,\n    "2026-03-01T13:00:00Z": 10.1,\n    "2026-03-01T14:00:00Z": 9.6,\n    "2026-03-01T15:00:00Z": 9.0,\n    "2026-03-01T16:00:00Z": 9.4,\n    "2026-03-01T17:00:00Z": 9.7,\n    "2026-03-01T18:00:00Z": 9.9,\n    "2026-03-01T19:00:00Z": 9.2,\n    "2026-03-01T20:00:00Z": 8.8\n}'
            },
        },
        {"workflow_input_name": "threshold", "filters": {"value": "10.0"}},
        {
            "workflow_input_name": "crossing_type",
            "use_default_value": True,
            "filters": {"value": "both"},
        },
        {
            "workflow_input_name": "inclusiveness",
            "use_default_value": True,
            "filters": {"value": "strict"},
        },
    ]
}
RELEASE_WIRING = {
    "input_wirings": [
        {
            "workflow_input_name": "timeseries",
            "filters": {
                "value": '{\n    "2026-03-01T00:00:00Z": 8.2,\n    "2026-03-01T01:00:00Z": 8.9,\n    "2026-03-01T02:00:00Z": 9.7,\n    "2026-03-01T03:00:00Z": 10.4,\n    "2026-03-01T04:00:00Z": 11.1,\n    "2026-03-01T05:00:00Z": 10.6,\n    "2026-03-01T06:00:00Z": 9.8,\n    "2026-03-01T07:00:00Z": 9.1,\n    "2026-03-01T08:00:00Z": 8.7,\n    "2026-03-01T09:00:00Z": 9.4,\n    "2026-03-01T10:00:00Z": 9.8,\n    "2026-03-01T11:00:00Z": 10.2,\n    "2026-03-01T12:00:00Z": 10.9,\n    "2026-03-01T13:00:00Z": 10.1,\n    "2026-03-01T14:00:00Z": 9.6,\n    "2026-03-01T15:00:00Z": 9.0,\n    "2026-03-01T16:00:00Z": 9.4,\n    "2026-03-01T17:00:00Z": 9.7,\n    "2026-03-01T18:00:00Z": 9.9,\n    "2026-03-01T19:00:00Z": 9.2,\n    "2026-03-01T20:00:00Z": 8.8\n}'
            },
        },
        {"workflow_input_name": "threshold", "filters": {"value": "10.0"}},
        {
            "workflow_input_name": "crossing_type",
            "use_default_value": True,
            "filters": {"value": "both"},
        },
        {
            "workflow_input_name": "inclusiveness",
            "use_default_value": True,
            "filters": {"value": "strict"},
        },
    ]
}

# Unit tests, see https://hetida.github.io/hetida-designer/user_guide/component_writing/unit_testing/
# ruff: noqa: S101
import pytest  # noqa: E402

from hdutils import parse_value  # noqa: E402


def hourly(values, start="2026-03-01T00:00:00Z"):
    return pd.Series(
        values, index=pd.date_range(start, periods=len(values), freq="h"), dtype="float64"
    )


def crossing_hours(timeseries, **inputs):
    """The hours of the crossings"""
    mask = main(timeseries=timeseries, **({"threshold": 10.0} | inputs))["crossing_mask"]
    assert mask.dtype == bool
    pd.testing.assert_index_equal(mask.index, timeseries.index)
    return [timestamp.hour for timestamp in mask.index[mask.to_numpy()]]


def test_run_with_test_wiring():
    result = main(
        **{
            inp_wiring["workflow_input_name"]: parse_value(
                inp_wiring["filters"]["value"],
                COMPONENT_INFO["inputs"][inp_wiring["workflow_input_name"]]["data_type"],
                nullable=True,
            )
            for inp_wiring in TEST_WIRING_FROM_PY_FILE_IMPORT["input_wirings"]
        }
    )["crossing_mask"]

    assert len(result) == 21
    assert [timestamp.hour for timestamp in result.index[result.to_numpy()]] == [3, 6, 11, 14]


@pytest.mark.parametrize(
    ("crossing_type", "expected"), [("both", [2, 4]), ("upward", [2]), ("downward", [4])]
)
def test_example_of_the_documentation(crossing_type, expected):
    series = hourly([8.0, 9.5, 10.5, 11.0, 9.0])

    assert crossing_hours(series, crossing_type=crossing_type) == expected


@pytest.mark.parametrize(
    ("values", "strict", "inclusive"),
    [
        ([9.0, 10.0, 11.0], [2], [1]),
        ([11.0, 10.0, 9.0], [2], [1]),
        ([9.0, 10.0, 9.0], [], [1]),
        ([9.0, 10.0, 10.0, 11.0, 10.0, 9.0], [3, 5], [1, 4]),
        ([9.0, np.nan, 11.0], [], []),
        ([9.0, 10.0, np.nan, 11.0], [], [1]),
        ([np.nan, 9.0, 11.0], [2], [2]),
    ],
)
def test_values_on_the_threshold_and_missing_values(values, strict, inclusive):
    series = hourly(values)

    assert crossing_hours(series, inclusiveness="strict") == strict
    assert crossing_hours(series, inclusiveness="inclusive") == inclusive


def test_the_mask_has_the_order_and_all_timestamps_of_the_timeseries():
    series = pd.Series(
        [11.0, 9.0, 12.0, 10.5],
        index=pd.DatetimeIndex(
            [
                "2026-03-01T02:00:00Z",
                "2026-03-01T00:00:00Z",
                "2026-03-01T02:00:00Z",
                "2026-03-01T01:00:00Z",
            ]
        ),
    )

    mask = main(timeseries=series, threshold=10.0)["crossing_mask"]

    pd.testing.assert_series_equal(mask, pd.Series([False, False, False, True], index=series.index))


def test_empty_timeseries_gives_an_empty_mask():
    mask = main(timeseries=pd.Series(dtype="float64"), threshold=10.0)["crossing_mask"]

    assert len(mask) == 0
    assert mask.dtype == bool


@pytest.mark.parametrize("threshold", [None, np.nan, np.inf])
def test_invalid_threshold(threshold):
    with pytest.raises(ComponentInputValidationException, match="finite"):
        main(timeseries=hourly([1.0, 2.0]), threshold=threshold)


def test_the_mask_has_boolean_values_in_the_metadata():
    series = hourly([9.0, 11.0])
    series.attrs = {
        "dataset_metadata": {
            "metric_key": "id",
            "single_metric": "level",
            "queried_metrics": ["level"],
            "ref_interval_start_timestamp": "2026-03-01T00:00:00+00:00",
            "ref_interval_end_timestamp": "2026-03-02T00:00:00+00:00",
            "ref_interval_type": "right_open",
            "default_timezone": "Europe/Berlin",
        },
        "metrics": [
            {
                "id": "level",
                "name": "Füllstand",
                "value_dimensions": [{"column": "value", "unit": "m", "measurement": "level"}],
                "recording_mode": "periodic",
                "data_frequency": "1h",
            }
        ],
    }

    mask = main(timeseries=series, threshold=10.0)["crossing_mask"]

    meta = read_metadata(mask, "SERIES", required=True)
    value = meta.metric().value_dimensions[0]
    assert (value.unit, value.measurement, value.value_data_type) == (None, None, "boolean")
    assert meta.metric().recording_mode is None
    assert meta.metric().name == "Füllstand"
    assert meta.dataset_metadata.default_timezone == "Europe/Berlin"


def test_without_metadata_the_mask_has_none():
    mask = main(timeseries=hourly([9.0, 11.0]), threshold=10.0)["crossing_mask"]

    assert read_metadata(mask, "SERIES") is None
