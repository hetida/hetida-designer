"""Documentation for Resample Time Series

# Resample Time Series

## Description
Aggregates the values of a time series in regular intervals, e.g. hourly means of 5-minute values
or daily sums.

## Inputs
- **timeseries** (Pandas Series):
    Numeric values with a datetime index.
- **target_frequency** (String):
    Length of the intervals: a fixed duration like "15min", "1h" or "6h", or days like "1D" or "7D".
- **aggregation_method** (Enum, default value: "mean"):
    How the values of an interval are aggregated: "mean", "median", "min", "max", "sum", "first"
    or "last".
- **interval_type** (Enum, default value: "left_closed"):
    Which boundary of an interval belongs to it: "left_closed" for its start (e.g. 00:00 to before
    01:00), "right_closed" for its end (e.g. after 00:00 to 01:00).
- **label_position** (Enum, default value: "left"):
    Where the result of an interval is: "left" at its start, "right" at its end.

## Outputs
- **resampled_timeseries** (Pandas Series):
    The aggregated values, one per interval.

## Details
- Intervals shorter than a day are aligned to 1970-01-01 00:00 UTC, e.g. full hours or quarter
  hours, also for durations like "36h".
- Days follow the calendar of the time zone of the metadata (`default_timezone`), otherwise of UTC:
  they start at local midnight and have 23 or 25 hours on days with a change of daylight saving
  time. Multiple days like "7D" start at the local midnight of the first value's day. For calendar
  weeks or months use the Formula Calculator.
- The result has the intervals from the one of the first value to the one of the last value.
  Intervals without values in between have no value (NaN), also for "sum".
- Missing values (NaN) are ignored. Values with the same timestamp are aggregated like the others.
- An empty **timeseries** gives an empty result.

The metadata of the **timeseries** is kept, see
[metadata conventions](https://hetida.github.io/hetida-designer/user_guide/attached_metadata/).

## Examples
5-minute values to quarter-hour means:
```json
{
    "timeseries": {
        "2026-03-01T00:00:00Z": 1.0,
        "2026-03-01T00:05:00Z": 2.0,
        "2026-03-01T00:10:00Z": 3.0,
        "2026-03-01T00:15:00Z": 4.0,
        "2026-03-01T00:20:00Z": 5.0,
        "2026-03-01T00:25:00Z": 6.0,
        "2026-03-01T00:30:00Z": 7.0
    },
    "target_frequency": "15min",
    "aggregation_method": "mean",
    "interval_type": "left_closed",
    "label_position": "left"
}
```
gives
```json
{
    "resampled_timeseries": {
        "2026-03-01T00:00:00Z": 2.0,
        "2026-03-01T00:15:00Z": 5.0,
        "2026-03-01T00:30:00Z": 7.0
    }
}
```
With "right_closed" and "right" instead, the means are 1.0 at 00:00, 3.0 at 00:15 and 6.0 at 00:30.
"""

import pandas as pd
from hdhelpers.metadata import get_series_default_timezone

from hdutils import ComponentInputValidationException


def invalid_input(message, input_name):
    return ComponentInputValidationException(
        message, error_code=422, invalid_component_inputs=[input_name]
    )


def parse_frequency(target_frequency):
    """The frequency as fixed duration (Tick) or as days (Day) offset"""
    try:
        offset = pd.tseries.frequencies.to_offset(target_frequency)
    except (TypeError, ValueError) as error:
        raise invalid_input(
            f'"{target_frequency}" is no frequency like "15min", "1h" or "1D"', "target_frequency"
        ) from error
    if not isinstance(offset, pd.offsets.Tick | pd.offsets.Day):
        raise invalid_input(
            f'"{target_frequency}" is neither a fixed duration like "15min" or "1h" nor days like'
            ' "1D". For calendar weeks or months use the Formula Calculator.',
            "target_frequency",
        )
    if offset.n <= 0:
        raise invalid_input("target_frequency must be longer than zero", "target_frequency")
    return offset


def numeric_values(timeseries):
    if not isinstance(timeseries.index, pd.DatetimeIndex):
        raise invalid_input("The index of timeseries must contain timestamps", "timeseries")
    if not pd.api.types.is_numeric_dtype(timeseries) or pd.api.types.is_bool_dtype(timeseries):
        raise invalid_input("The values of timeseries must be numeric", "timeseries")
    values = timeseries.astype("float64").sort_index(kind="stable")
    if values.index.tz is None:
        values = values.tz_localize("UTC")
    return values


def resampled(values, offset, aggregation_method, interval_type, label_position, time_zone):
    closed = "left" if interval_type == "left_closed" else "right"
    if isinstance(offset, pd.offsets.Day):
        # days of the local calendar, see the documentation
        resampler = values.tz_convert(time_zone).resample(
            offset, closed=closed, label=label_position
        )
    else:
        resampler = values.resample(offset, closed=closed, label=label_position, origin="epoch")
    if aggregation_method == "sum":
        result = resampler.sum(min_count=1)
    else:
        result = resampler.agg(aggregation_method)
    # pandas may add intervals without points in time before the first and after the last one
    with_points_in_time = (resampler.size() > 0).to_numpy().nonzero()[0]
    result = result.iloc[with_points_in_time[0] : with_points_in_time[-1] + 1]
    return result.tz_convert("UTC")


# ***** DO NOT EDIT LINES BELOW *****
# These lines may be overwritten if component details or inputs/outputs change.
COMPONENT_INFO = {
    "inputs": {
        "timeseries": {"data_type": "SERIES"},
        "target_frequency": {"data_type": "STRING"},
        "aggregation_method": {
            "data_type": "ENUM",
            "enum_values": ["mean", "median", "min", "max", "sum", "first", "last"],
            "default_value": "mean",
        },
        "interval_type": {
            "data_type": "ENUM",
            "enum_values": ["left_closed", "right_closed"],
            "default_value": "left_closed",
        },
        "label_position": {
            "data_type": "ENUM",
            "enum_values": ["left", "right"],
            "default_value": "left",
        },
    },
    "outputs": {
        "resampled_timeseries": {"data_type": "SERIES"},
    },
    "name": "Resample Time Series",
    "category": "Time length operations",
    "description": "Aggregates the values of a time series in regular intervals",
    "version_tag": "1.0.0",
    "tags": ["base"],
    "id": "8d9180a9-9b95-4390-aeff-8a36f25f5d7b",
    "revision_group_id": "b4aa144e-cdfe-4ff5-8337-a5b8e35c1f15",
    "state": "RELEASED",
    "released_timestamp": "2026-12-14T12:00:00+00:00",
}

from hdutils import parse_default_value  # noqa: E402, F401


def main(
    *,
    timeseries,
    target_frequency,
    aggregation_method="mean",
    interval_type="left_closed",
    label_position="left",
):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    # write your function code here.
    offset = parse_frequency(target_frequency)
    if len(timeseries) == 0:
        result = pd.Series(dtype="float64", index=pd.DatetimeIndex([], tz="UTC"))
        result.attrs = dict(timeseries.attrs)
        return {"resampled_timeseries": result}

    values = numeric_values(timeseries)
    time_zone = get_series_default_timezone(timeseries) or "UTC"
    result = resampled(values, offset, aggregation_method, interval_type, label_position, time_zone)
    result.attrs = dict(timeseries.attrs)
    return {"resampled_timeseries": result}


TEST_WIRING_FROM_PY_FILE_IMPORT = {
    "input_wirings": [
        {
            "workflow_input_name": "timeseries",
            "filters": {
                "value": '{\n    "2026-03-01T00:00:00Z": 1.0,\n    "2026-03-01T00:05:00Z": 2.0,\n    "2026-03-01T00:10:00Z": 3.0,\n    "2026-03-01T00:15:00Z": 4.0,\n    "2026-03-01T00:20:00Z": 5.0,\n    "2026-03-01T00:25:00Z": 6.0,\n    "2026-03-01T00:30:00Z": 7.0\n}'
            },
        },
        {"workflow_input_name": "target_frequency", "filters": {"value": "15min"}},
        {
            "workflow_input_name": "aggregation_method",
            "use_default_value": True,
            "filters": {"value": "mean"},
        },
        {
            "workflow_input_name": "interval_type",
            "use_default_value": True,
            "filters": {"value": "left_closed"},
        },
        {
            "workflow_input_name": "label_position",
            "use_default_value": True,
            "filters": {"value": "left"},
        },
    ]
}
RELEASE_WIRING = {
    "input_wirings": [
        {
            "workflow_input_name": "timeseries",
            "filters": {
                "value": '{\n    "2026-03-01T00:00:00Z": 1.0,\n    "2026-03-01T00:05:00Z": 2.0,\n    "2026-03-01T00:10:00Z": 3.0,\n    "2026-03-01T00:15:00Z": 4.0,\n    "2026-03-01T00:20:00Z": 5.0,\n    "2026-03-01T00:25:00Z": 6.0,\n    "2026-03-01T00:30:00Z": 7.0\n}'
            },
        },
        {"workflow_input_name": "target_frequency", "filters": {"value": "15min"}},
        {
            "workflow_input_name": "aggregation_method",
            "use_default_value": True,
            "filters": {"value": "mean"},
        },
        {
            "workflow_input_name": "interval_type",
            "use_default_value": True,
            "filters": {"value": "left_closed"},
        },
        {
            "workflow_input_name": "label_position",
            "use_default_value": True,
            "filters": {"value": "left"},
        },
    ]
}

# Unit tests, see https://hetida.github.io/hetida-designer/user_guide/component_writing/unit_testing/
# ruff: noqa: S101
import numpy as np  # noqa: E402
import pytest  # noqa: E402
from hdhelpers.metadata import read_metadata  # noqa: E402

from hdutils import parse_value  # noqa: E402


def series_from(values, start, freq):
    return pd.Series(
        values, index=pd.date_range(start, periods=len(values), freq=freq), dtype="float64"
    )


def at(points_in_time, values):
    return pd.Series(values, index=pd.DatetimeIndex(points_in_time).as_unit("us"), dtype="float64")


def with_time_zone(series, time_zone):
    series.attrs = {
        "dataset_metadata": {
            "metric_key": "id",
            "single_metric": "power",
            "queried_metrics": ["power"],
            "ref_interval_start_timestamp": "2026-03-27T23:00:00+00:00",
            "ref_interval_end_timestamp": "2026-03-31T22:00:00+00:00",
            "ref_interval_type": "right_open",
            "default_timezone": time_zone,
        },
        "metrics": [
            {
                "id": "power",
                "name": "Leistung",
                "value_dimensions": [{"column": "value", "unit": "kW", "measurement": "power"}],
            }
        ],
    }
    return series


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
    )["resampled_timeseries"]

    pd.testing.assert_series_equal(
        result,
        at(["2026-03-01T00:00Z", "2026-03-01T00:15Z", "2026-03-01T00:30Z"], [2.0, 5.0, 7.0]),
        check_freq=False,
        check_index_type=False,
    )


@pytest.mark.parametrize(
    ("aggregation_method", "interval_type", "label_position", "expected"),
    [
        ("mean", "left_closed", "left", {"00:00": 2.0, "00:15": 5.0, "00:30": 7.0}),
        ("mean", "right_closed", "right", {"00:00": 1.0, "00:15": 3.0, "00:30": 6.0}),
        ("mean", "right_closed", "left", {"23:45": 1.0, "00:00": 3.0, "00:15": 6.0}),
        ("sum", "left_closed", "right", {"00:15": 6.0, "00:30": 15.0, "00:45": 7.0}),
        ("max", "left_closed", "left", {"00:00": 3.0, "00:15": 6.0, "00:30": 7.0}),
        ("first", "left_closed", "left", {"00:00": 1.0, "00:15": 4.0, "00:30": 7.0}),
        ("last", "left_closed", "left", {"00:00": 3.0, "00:15": 6.0, "00:30": 7.0}),
    ],
)
def test_example_of_the_documentation(aggregation_method, interval_type, label_position, expected):
    result = main(
        timeseries=series_from([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0], "2026-03-01T00:00Z", "5min"),
        target_frequency="15min",
        aggregation_method=aggregation_method,
        interval_type=interval_type,
        label_position=label_position,
    )["resampled_timeseries"]

    day = {time: "2026-02-28" if time == "23:45" else "2026-03-01" for time in expected}
    pd.testing.assert_series_equal(
        result,
        at([f"{day[time]}T{time}Z" for time in expected], list(expected.values())),
        check_freq=False,
        check_index_type=False,
    )


def test_intervals_without_values_have_none_also_for_sums():
    series = at(["2026-03-01T00:10Z", "2026-03-01T03:10Z", "2026-03-01T03:20Z"], [1.0, 2.0, 2.5])

    result = main(timeseries=series, target_frequency="1h", aggregation_method="sum")[
        "resampled_timeseries"
    ]

    np.testing.assert_array_equal(result.to_numpy(), [1.0, np.nan, np.nan, 4.5])


def test_duplicate_timestamps_and_missing_values():
    series = at(
        ["2026-03-01T00:20Z", "2026-03-01T00:10Z", "2026-03-01T00:10Z", "2026-03-01T00:30Z"],
        [3.0, 1.0, 2.0, np.nan],
    )

    result = main(timeseries=series, target_frequency="1h", aggregation_method="sum")[
        "resampled_timeseries"
    ]

    pd.testing.assert_series_equal(
        result, at(["2026-03-01T00:00Z"], [6.0]), check_freq=False, check_index_type=False
    )


def test_days_follow_the_local_calendar_of_the_metadata():
    # hourly from midnight 28 March in German time, the next day has 23 hours
    series = with_time_zone(
        series_from(np.ones(72), "2026-03-27T23:00Z", "h"), time_zone="Europe/Berlin"
    )

    result = main(timeseries=series, target_frequency="1D", aggregation_method="sum")[
        "resampled_timeseries"
    ]

    pd.testing.assert_series_equal(
        result,
        at(
            ["2026-03-27T23:00Z", "2026-03-28T23:00Z", "2026-03-29T22:00Z", "2026-03-30T22:00Z"],
            [24.0, 23.0, 24.0, 1.0],
        ),
        check_freq=False,
        check_index_type=False,
    )
    assert read_metadata(result, "SERIES", required=True) == read_metadata(series, "SERIES")


def test_days_without_metadata_are_utc_days():
    series = series_from(np.ones(48), "2026-03-28T00:00Z", "h")

    result = main(timeseries=series, target_frequency="1D", aggregation_method="sum")[
        "resampled_timeseries"
    ]

    pd.testing.assert_series_equal(
        result,
        at(["2026-03-28T00:00Z", "2026-03-29T00:00Z"], [24.0, 24.0]),
        check_freq=False,
        check_index_type=False,
    )


@pytest.mark.parametrize("target_frequency", ["1W", "1ME", "month", "0h"])
def test_invalid_target_frequencies(target_frequency):
    with pytest.raises(ComponentInputValidationException) as error:
        main(
            timeseries=series_from([1.0], "2026-03-01T00:00Z", "h"),
            target_frequency=target_frequency,
        )
    assert error.value.extra_information == {"invalid_component_inputs": ["target_frequency"]}


def test_empty_timeseries_gives_an_empty_result():
    result = main(timeseries=pd.Series(dtype="float64"), target_frequency="1h")[
        "resampled_timeseries"
    ]

    assert len(result) == 0
    assert isinstance(result.index, pd.DatetimeIndex)
