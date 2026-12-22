"""Documentation for Align and Merge Two Time Series

# Align and Merge Two Time Series

## Description
Aligns the values of two time series in time, exactly or to the nearest or the previous value, and
combines them into one time series, e.g. their sum or difference.

## Inputs
- **timeseries_1** (Pandas Series):
    Numeric values with a datetime index.
- **timeseries_2** (Pandas Series):
    Numeric values with a datetime index.
- **align_strategy** (Enum, default value: "exact"):
    Which value of the other time series belongs to a timestamp: "exact" the one at the same
    timestamp, "nearest" the one nearest in time, "forward_fill" the last one at or before it.
- **join_type** (Enum, default value: "inner"):
    The timestamps of the result: "left" those of **timeseries_1**, "right" those of
    **timeseries_2**, "inner" those of **timeseries_1** to which a value of **timeseries_2**
    belongs (for "exact" the timestamps both have), "outer" those of both.
- **tolerance** (String, default value: null):
    Largest time between a timestamp and the value belonging to it for "nearest" and
    "forward_fill", e.g. "30s" or "5min". null for no limit. No effect for "exact".
- **missing_policy** (Enum, default value: "keep_nan"):
    "keep_nan" keeps the timestamps at which one of the values is missing, the result is then
    missing (NaN) for the operations combining both values. "drop_if_any_missing" leaves them out.
- **merge_operation** (Enum, default value: "sum"):
    How the two values at a timestamp are combined: "sum", "difference" (the value of
    **timeseries_1** minus that of **timeseries_2**), "mean", "min", "max", or only the value of
    "timeseries_1" or of "timeseries_2".

## Outputs
- **combined_series** (Pandas Series):
    The combined values.

## Details
- The time series are sorted by time, values with the same timestamp are replaced by their mean,
  and missing values (NaN) are left out, so that "nearest" and "forward_fill" find present values.
- With "nearest" or "forward_fill" the values of the other time series are aligned to the
  timestamps of the result: for "left" and "inner" **timeseries_2** to those of **timeseries_1**,
  for "right" **timeseries_1** to those of **timeseries_2**, for "outer" both to all timestamps.
- Timestamps are compared in UTC, also if the time series have different time zones or
  resolutions. Timestamps without time zone are taken as UTC.
- The result is in UTC. It has the metadata of **timeseries_1**, for "timeseries_2" that of
  **timeseries_2**, see
  [metadata conventions](https://hetida.github.io/hetida-designer/user_guide/attached_metadata/).
- To combine time series on a regular time grid, use "Resample Time Series" before.

## Examples
Values about every 5 minutes, those of timeseries_2 a few seconds later:
```json
{
    "timeseries_1": {
        "2026-03-01T10:00:00Z": 100.0,
        "2026-03-01T10:05:00Z": 105.0,
        "2026-03-01T10:10:00Z": 110.0
    },
    "timeseries_2": {
        "2026-03-01T10:00:20Z": 20.0,
        "2026-03-01T10:05:15Z": 22.0,
        "2026-03-01T10:11:00Z": 24.0
    },
    "align_strategy": "nearest",
    "join_type": "left",
    "tolerance": "30s",
    "missing_policy": "drop_if_any_missing",
    "merge_operation": "sum"
}
```
gives
```json
{
    "combined_series": {
        "2026-03-01T10:00:00Z": 120.0,
        "2026-03-01T10:05:00Z": 127.0
    }
}
```
since the value at 10:11 is more than 30 seconds away from 10:10. With "keep_nan" instead, the
result is NaN at 10:10, with tolerance null it is 134.0 there. With "exact" and "inner" the result
is empty, since the time series have no timestamps in common.
"""

import numpy as np
import pandas as pd

from hdutils import ComponentInputValidationException

MERGE_OPERATIONS = {
    "sum": lambda value_1, value_2: value_1 + value_2,
    "difference": lambda value_1, value_2: value_1 - value_2,
    "mean": lambda value_1, value_2: (value_1 + value_2) / 2,
    "min": lambda value_1, value_2: np.fmin(value_1, value_2).where(
        value_1.notna() & value_2.notna()
    ),
    "max": lambda value_1, value_2: np.fmax(value_1, value_2).where(
        value_1.notna() & value_2.notna()
    ),
    "timeseries_1": lambda value_1, value_2: value_1,  # noqa: ARG005
    "timeseries_2": lambda value_1, value_2: value_2,  # noqa: ARG005
}


def invalid_input(message, input_name):
    return ComponentInputValidationException(
        message, error_code=422, invalid_component_inputs=[input_name]
    )


def parse_tolerance(tolerance):
    try:
        offset = pd.tseries.frequencies.to_offset(tolerance)
        if not isinstance(offset, pd.offsets.Tick | pd.offsets.Day):
            raise ValueError
        duration = pd.Timedelta(offset)
    except (TypeError, ValueError) as error:
        raise invalid_input(
            f'"{tolerance}" is no fixed duration like "30s" or "5min"', "tolerance"
        ) from error
    if duration <= pd.Timedelta(0):
        raise invalid_input("tolerance must be longer than zero", "tolerance")
    return duration


def prepared(series, input_name):
    """The present values sorted by time in UTC, with the mean for duplicate timestamps"""
    if len(series) == 0:
        return pd.Series(dtype="float64", index=pd.DatetimeIndex([], tz="UTC").as_unit("ns"))
    if not isinstance(series.index, pd.DatetimeIndex):
        raise invalid_input(f"The index of {input_name} must contain timestamps", input_name)
    if not pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
        raise invalid_input(f"The values of {input_name} must be numeric", input_name)
    index = series.index if series.index.tz is not None else series.index.tz_localize("UTC")
    # the same time zone and resolution for both, which merge_asof needs
    values = pd.Series(
        series.to_numpy(dtype="float64"), index=index.tz_convert("UTC").as_unit("ns")
    )
    values = values.dropna().sort_index(kind="stable")
    if not values.index.is_unique:
        values = values.groupby(level=0).mean()
    return values


def aligned_to(index, values, align_strategy, tolerance):
    """The values belonging to the timestamps of the index, NaN where none belongs to it"""
    if align_strategy == "exact" or len(values) == 0 or len(index) == 0:
        return values.reindex(index)
    merged = pd.merge_asof(
        pd.DataFrame({"timestamp": index}),
        pd.DataFrame({"timestamp": values.index, "aligned": values.to_numpy()}),
        on="timestamp",
        direction="nearest" if align_strategy == "nearest" else "backward",
        tolerance=tolerance,
    )
    return pd.Series(merged["aligned"].to_numpy(), index=index)


def aligned_values(values_1, values_2, align_strategy, join_type, tolerance):
    if join_type == "right":
        return aligned_to(values_2.index, values_1, align_strategy, tolerance), values_2
    if join_type == "outer":
        index = values_1.index.union(values_2.index)
        return (
            aligned_to(index, values_1, align_strategy, tolerance),
            aligned_to(index, values_2, align_strategy, tolerance),
        )
    aligned_2 = aligned_to(values_1.index, values_2, align_strategy, tolerance)
    if join_type == "inner":
        return values_1[aligned_2.notna()], aligned_2[aligned_2.notna()]
    return values_1, aligned_2


# ***** DO NOT EDIT LINES BELOW *****
# These lines may be overwritten if component details or inputs/outputs change.
COMPONENT_INFO = {
    "inputs": {
        "timeseries_1": {"data_type": "SERIES"},
        "timeseries_2": {"data_type": "SERIES"},
        "align_strategy": {
            "data_type": "ENUM",
            "enum_values": ["exact", "nearest", "forward_fill"],
            "default_value": "exact",
        },
        "join_type": {
            "data_type": "ENUM",
            "enum_values": ["inner", "left", "right", "outer"],
            "default_value": "inner",
        },
        "tolerance": {"data_type": "STRING", "default_value": None},
        "missing_policy": {
            "data_type": "ENUM",
            "enum_values": ["keep_nan", "drop_if_any_missing"],
            "default_value": "keep_nan",
        },
        "merge_operation": {
            "data_type": "ENUM",
            "enum_values": [
                "sum",
                "difference",
                "mean",
                "min",
                "max",
                "timeseries_1",
                "timeseries_2",
            ],
            "default_value": "sum",
        },
    },
    "outputs": {
        "combined_series": {"data_type": "SERIES"},
    },
    "name": "Align and Merge Two Time Series",
    "category": "Connectors",
    "description": "Aligns two time series in time and combines their values",
    "version_tag": "1.0.0",
    "tags": ["base"],
    "id": "79ffe3ff-346f-4dad-ab38-ecb7b477325d",
    "revision_group_id": "212ead20-b2e7-4ca7-9eb5-c38c6f32e23b",
    "state": "RELEASED",
    "released_timestamp": "2026-12-14T12:00:00+00:00",
}

from hdutils import parse_default_value  # noqa: E402, F401


def main(
    *,
    timeseries_1,
    timeseries_2,
    align_strategy="exact",
    join_type="inner",
    tolerance=None,
    missing_policy="keep_nan",
    merge_operation="sum",
):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    # write your function code here.
    parsed_tolerance = None if tolerance is None else parse_tolerance(tolerance)
    value_1, value_2 = aligned_values(
        prepared(timeseries_1, "timeseries_1"),
        prepared(timeseries_2, "timeseries_2"),
        align_strategy,
        join_type,
        parsed_tolerance,
    )
    if missing_policy == "drop_if_any_missing":
        both = value_1.notna() & value_2.notna()
        value_1, value_2 = value_1[both], value_2[both]
    combined = MERGE_OPERATIONS[merge_operation](value_1, value_2).astype("float64")
    source = timeseries_2 if merge_operation == "timeseries_2" else timeseries_1
    combined.attrs = dict(source.attrs)
    return {"combined_series": combined}


TEST_WIRING_FROM_PY_FILE_IMPORT = {
    "input_wirings": [
        {
            "workflow_input_name": "timeseries_1",
            "filters": {
                "value": '{\n    "2026-03-01T10:00:00Z": 100.0,\n    "2026-03-01T10:05:00Z": 105.0,\n    "2026-03-01T10:10:00Z": 110.0\n}'
            },
        },
        {
            "workflow_input_name": "timeseries_2",
            "filters": {
                "value": '{\n    "2026-03-01T10:00:20Z": 20.0,\n    "2026-03-01T10:05:15Z": 22.0,\n    "2026-03-01T10:11:00Z": 24.0\n}'
            },
        },
        {"workflow_input_name": "align_strategy", "filters": {"value": "nearest"}},
        {"workflow_input_name": "join_type", "filters": {"value": "left"}},
        {"workflow_input_name": "tolerance", "filters": {"value": "30s"}},
        {"workflow_input_name": "missing_policy", "filters": {"value": "drop_if_any_missing"}},
        {
            "workflow_input_name": "merge_operation",
            "use_default_value": True,
            "filters": {"value": "sum"},
        },
    ]
}
RELEASE_WIRING = {
    "input_wirings": [
        {
            "workflow_input_name": "timeseries_1",
            "filters": {
                "value": '{\n    "2026-03-01T10:00:00Z": 100.0,\n    "2026-03-01T10:05:00Z": 105.0,\n    "2026-03-01T10:10:00Z": 110.0\n}'
            },
        },
        {
            "workflow_input_name": "timeseries_2",
            "filters": {
                "value": '{\n    "2026-03-01T10:00:20Z": 20.0,\n    "2026-03-01T10:05:15Z": 22.0,\n    "2026-03-01T10:11:00Z": 24.0\n}'
            },
        },
        {"workflow_input_name": "align_strategy", "filters": {"value": "nearest"}},
        {"workflow_input_name": "join_type", "filters": {"value": "left"}},
        {"workflow_input_name": "tolerance", "filters": {"value": "30s"}},
        {"workflow_input_name": "missing_policy", "filters": {"value": "drop_if_any_missing"}},
        {
            "workflow_input_name": "merge_operation",
            "use_default_value": True,
            "filters": {"value": "sum"},
        },
    ]
}

# Unit tests, see https://hetida.github.io/hetida-designer/user_guide/component_writing/unit_testing/
# ruff: noqa: S101
import pytest  # noqa: E402

from hdutils import parse_value  # noqa: E402


def at(times, values, tz="UTC", unit="us"):
    index = pd.DatetimeIndex([f"2026-03-01T{time}" for time in times]).tz_localize(tz)
    return pd.Series(values, index=index.as_unit(unit), dtype="float64")


def series_1():
    return at(["10:00:00", "10:05:00", "10:10:00"], [100.0, 105.0, 110.0])


def series_2():
    return at(["10:00:20", "10:05:15", "10:11:00"], [20.0, 22.0, 24.0])


def combined(**inputs):
    result = main(**({"timeseries_1": series_1(), "timeseries_2": series_2()} | inputs))
    return {
        str(timestamp.time()): (None if np.isnan(value) else value)
        for timestamp, value in result["combined_series"].items()
    }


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
    )["combined_series"]

    assert result.to_dict() == {
        pd.Timestamp("2026-03-01T10:00:00Z"): 120.0,
        pd.Timestamp("2026-03-01T10:05:00Z"): 127.0,
    }


@pytest.mark.parametrize(
    ("inputs", "expected"),
    [
        (
            {"align_strategy": "nearest", "join_type": "left", "tolerance": "30s"},
            {"10:00:00": 120.0, "10:05:00": 127.0, "10:10:00": None},
        ),
        (
            {"align_strategy": "nearest", "join_type": "left"},
            {"10:00:00": 120.0, "10:05:00": 127.0, "10:10:00": 134.0},
        ),
        (
            {"align_strategy": "nearest", "join_type": "inner", "tolerance": "30s"},
            {"10:00:00": 120.0, "10:05:00": 127.0},
        ),
        ({"align_strategy": "exact", "join_type": "inner"}, {}),
        (
            {"align_strategy": "forward_fill", "join_type": "left"},
            {"10:00:00": None, "10:05:00": 125.0, "10:10:00": 132.0},
        ),
        (
            {"align_strategy": "forward_fill", "join_type": "right"},
            {"10:00:20": 120.0, "10:05:15": 127.0, "10:11:00": 134.0},
        ),
        (
            {"align_strategy": "nearest", "join_type": "outer", "merge_operation": "difference"},
            {
                "10:00:00": 80.0,
                "10:00:20": 80.0,
                "10:05:00": 83.0,
                "10:05:15": 83.0,
                "10:10:00": 86.0,
                "10:11:00": 86.0,
            },
        ),
        (
            {"align_strategy": "nearest", "join_type": "left", "merge_operation": "max"},
            {"10:00:00": 100.0, "10:05:00": 105.0, "10:10:00": 110.0},
        ),
        (
            {"align_strategy": "nearest", "join_type": "left", "merge_operation": "timeseries_2"},
            {"10:00:00": 20.0, "10:05:00": 22.0, "10:10:00": 24.0},
        ),
    ],
)
def test_strategies_joins_and_operations(inputs, expected):
    assert combined(**inputs) == expected


def test_missing_values_are_left_out_before_aligning():
    with_missing = at(["10:00:20", "10:04:50", "10:05:15"], [20.0, np.nan, 22.0])

    result = combined(
        timeseries_2=with_missing, align_strategy="nearest", join_type="left", tolerance="30s"
    )

    assert result == {"10:00:00": 120.0, "10:05:00": 127.0, "10:10:00": None}


def test_different_time_zones_and_resolutions():
    in_german_time = at(["11:00:20", "11:05:15", "11:11:00"], [20.0, 22.0, 24.0], "Europe/Berlin")
    in_nanoseconds = series_1().set_axis(series_1().index.as_unit("ns"))

    result = combined(
        timeseries_1=in_nanoseconds,
        timeseries_2=in_german_time,
        align_strategy="nearest",
        join_type="left",
        tolerance="30s",
    )

    assert result == {"10:00:00": 120.0, "10:05:00": 127.0, "10:10:00": None}


def test_metadata_of_the_first_or_second_time_series():
    first, second = series_1(), series_2()
    first.attrs, second.attrs = {"from": 1}, {"from": 2}

    def attrs(merge_operation):
        return main(
            timeseries_1=first,
            timeseries_2=second,
            align_strategy="nearest",
            join_type="left",
            merge_operation=merge_operation,
        )["combined_series"].attrs

    assert attrs("sum") == {"from": 1}
    assert attrs("timeseries_2") == {"from": 2}


def test_empty_time_series():
    empty = pd.Series(dtype="float64")

    assert combined(timeseries_1=empty, join_type="left") == {}
    assert combined(timeseries_2=empty, align_strategy="nearest", join_type="left") == {
        "10:00:00": None,
        "10:05:00": None,
        "10:10:00": None,
    }


def test_invalid_tolerance():
    with pytest.raises(ComponentInputValidationException, match="fixed duration"):
        combined(align_strategy="nearest", tolerance="1ME")
