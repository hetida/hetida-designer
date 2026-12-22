"""Documentation for Moving Time Window Aggregation

# Moving Time Window Aggregation

## Description
Aggregates the values of a time series in time windows of a fixed size which move in a regular
rhythm, e.g. the mean of the last 15 minutes every 5 minutes.

## Inputs
- **timeseries** (Pandas Series):
    Numeric values with a datetime index.
- **window_size** (String):
    Duration of each window, e.g. "15min", "1h" or "1D" (24 hours).
- **window_frequency** (String):
    Duration between the starts of two consecutive windows, e.g. "5min". For consecutive windows
    without overlap set it to **window_size**.
- **aggregator** (Enum, default value: "mean"):
    How the values of a window are aggregated: "mean", "median", "min", "max", "sum" or "std"
    (standard deviation).
- **frequency_offset** (String, default value: "0min"):
    Shift of the window starts against 1970-01-01 00:00 UTC, e.g. "4min" for windows starting at
    :04, :09, :14 and so on with a **window_frequency** of "5min".
- **interval_type** (Enum, default value: "left_closed"):
    Which boundaries of a window belong to it: "left_closed" or "right_open" its start, but not its
    end, "right_closed" or "left_open" its end, but not its start, "closed" both, "open" none.
- **label_position** (Enum, default value: "left"):
    Where the result of a window is: "left" at its start, "center" in its middle, "right" at its
    end.
- **min_periods** (Integer, default value: 1):
    Minimum number of values in a window for a result. Windows with fewer values have no value
    (NaN).

## Outputs
- **window_values** (Pandas Series):
    The aggregated values, one per window.

## Details
- Durations are fixed: a day is 24 hours, also on days with a change of daylight saving time. For
  days of the local calendar use "Resample Time Series" or the Formula Calculator. Calendar
  frequencies like weeks or months are not possible.
- The windows start at 1970-01-01 00:00 UTC shifted by **frequency_offset** plus multiples of
  **window_frequency**. The result has all windows from the first one containing the first value to
  the last one containing the last value.
- Missing values (NaN) are ignored. Values with the same timestamp are all aggregated.
- For "mean" and "median" the results are the same as of the components "Moving Time Window Mean"
  and "Moving Time Window Median".
- An empty **timeseries** gives an empty result.

The metadata of the **timeseries** is kept, see
[metadata conventions](https://hetida.github.io/hetida-designer/user_guide/attached_metadata/).

## Examples
Minute values aggregated in 15-minute windows every 5 minutes, the result of each window at its
start:
```json
{
    "timeseries": {
        "2025-12-06T23:17:14Z": 14.360453,
        "2025-12-06T23:18:14Z": 14.872439,
        "2025-12-06T23:19:14Z": 15.803046,
        "2025-12-06T23:20:14Z": 13.661063,
        "2025-12-06T23:21:14Z": 14.969653,
        "2025-12-06T23:22:14Z": 13.53046,
        "2025-12-06T23:23:14Z": 14.009814,
        "2025-12-06T23:24:14Z": 13.708907,
        "2025-12-06T23:25:14Z": 15.119281,
        "2025-12-06T23:26:14Z": 15.666053,
        "2025-12-06T23:27:14Z": 15.488811,
        "2025-12-06T23:28:14Z": 15.515572,
        "2025-12-06T23:29:14Z": 14.767891,
        "2025-12-06T23:30:14Z": 13.726783,
        "2025-12-06T23:31:14Z": 14.997352,
        "2025-12-06T23:32:14Z": 13.015161,
        "2025-12-06T23:33:14Z": 15.079884,
        "2025-12-06T23:34:14Z": 15.001638,
        "2025-12-06T23:35:14Z": 16.035476,
        "2025-12-06T23:36:14Z": 14.545874,
        "2025-12-06T23:37:14Z": 13.97026,
        "2025-12-06T23:38:14Z": 15.045999,
        "2025-12-06T23:39:14Z": 13.824304,
        "2025-12-06T23:40:14Z": 13.620449,
        "2025-12-06T23:41:14Z": 15.146005,
        "2025-12-06T23:42:14Z": 14.796941,
        "2025-12-06T23:43:14Z": 17.036046,
        "2025-12-06T23:44:14Z": 14.976151,
        "2025-12-06T23:45:14Z": 14.637615,
        "2025-12-06T23:46:14Z": 15.195011,
        "2025-12-06T23:47:14Z": 14.082022,
        "2025-12-06T23:48:14Z": 15.311653,
        "2025-12-06T23:49:14Z": 15.534084,
        "2025-12-06T23:50:14Z": 15.020099,
        "2025-12-06T23:51:14Z": 14.020416,
        "2025-12-06T23:52:14Z": 13.779699,
        "2025-12-06T23:53:14Z": 14.407253,
        "2025-12-06T23:54:14Z": 15.180839,
        "2025-12-06T23:55:14Z": 14.618573,
        "2025-12-06T23:56:14Z": 14.194774,
        "2025-12-06T23:57:14Z": 14.653221,
        "2025-12-06T23:58:14Z": 14.911146,
        "2025-12-06T23:59:14Z": 14.951289,
        "2025-12-07T00:00:14Z": 15.005731,
        "2025-12-07T00:01:14Z": 15.708401,
        "2025-12-07T00:02:14Z": 13.605439,
        "2025-12-07T00:03:14Z": 14.620927,
        "2025-12-07T00:04:14Z": 15.18125,
        "2025-12-07T00:05:14Z": 13.912724,
        "2025-12-07T00:06:14Z": 14.060204
    },
    "aggregator": "mean",
    "window_size": "15min",
    "window_frequency": "5min",
    "frequency_offset": "0min",
    "interval_type": "left_closed",
    "label_position": "left",
    "min_periods": 1
}
```
gives
```json
{
    "window_values": {
        "2025-12-06T23:05:00Z": 15.0119793333,
        "2025-12-06T23:10:00Z": 14.364479375,
        "2025-12-06T23:15:00Z": 14.7287263846,
        "2025-12-06T23:20:00Z": 14.5505548667,
        "2025-12-06T23:25:00Z": 14.7866892667,
        "2025-12-06T23:30:00Z": 14.7212215333,
        "2025-12-06T23:35:00Z": 14.9171926667,
        "2025-12-06T23:40:00Z": 14.8496188667,
        "2025-12-06T23:45:00Z": 14.6998462667,
        "2025-12-06T23:50:00Z": 14.6572704667,
        "2025-12-06T23:55:00Z": 14.6186399167,
        "2025-12-07T00:00:00Z": 14.5849537143,
        "2025-12-07T00:05:00Z": 13.986464
    }
}
```
"""

import numpy as np
import pandas as pd

from hdutils import ComponentInputValidationException

# the pandas names of the boundaries which belong to the windows
INCLUSIVE = {
    "left_closed": "left",
    "right_open": "left",
    "right_closed": "right",
    "left_open": "right",
    "closed": "both",
    "open": "neither",
}


def invalid_input(message, input_name):
    return ComponentInputValidationException(
        message, error_code=422, invalid_component_inputs=[input_name]
    )


def fixed_duration(value, input_name, allow_zero=False):
    """The duration of a frequency string like "15min" or "1D" (24 hours) or like 00:15:00"""
    try:
        offset = pd.tseries.frequencies.to_offset(value)
    except TypeError, ValueError:
        offset = None
    if offset is not None and not isinstance(offset, pd.offsets.Tick | pd.offsets.Day):
        raise invalid_input(
            f'"{value}" is a calendar frequency like weeks or months, which is not possible here.'
            ' Use fixed durations like "15min", "1h" or "1D".',
            input_name,
        )
    try:
        duration = pd.Timedelta(value) if offset is None else pd.Timedelta(offset)
    except (TypeError, ValueError) as error:
        raise invalid_input(
            f'"{value}" is no fixed duration like "15min", "1h" or "1D"', input_name
        ) from error
    if duration < pd.Timedelta(0) or (duration == pd.Timedelta(0) and not allow_zero):
        raise invalid_input(f"{input_name} must be longer than zero", input_name)
    return duration


def numeric_values(timeseries):
    if not isinstance(timeseries.index, pd.DatetimeIndex):
        raise invalid_input("The index of timeseries must contain timestamps", "timeseries")
    if not pd.api.types.is_numeric_dtype(timeseries) or pd.api.types.is_bool_dtype(timeseries):
        raise invalid_input("The values of timeseries must be numeric", "timeseries")
    values = timeseries.astype("float64").sort_index(kind="stable")
    if values.index.tz is None:
        values = values.tz_localize("UTC")
    return values


def window_starts(first, last, window_size, window_frequency, frequency_offset):
    """The starts of the windows from the first containing first to the last containing last

    The starts are frequency_offset plus multiples of window_frequency after the epoch.
    """
    epoch = pd.Timestamp(0, tz=first.tz)
    origin = epoch + frequency_offset
    # the first start after first - window_size and the last start at or before last
    earliest = -((origin - (first - window_size)) // window_frequency)
    latest = (last - origin) // window_frequency
    return pd.date_range(
        origin + earliest * window_frequency,
        origin + latest * window_frequency,
        freq=window_frequency,
    )


def aggregated_in_windows(values, aggregator, window_size, starts, inclusive):
    """The aggregates and numbers of values of the windows, at their ends"""
    ends = starts + window_size
    # the values with NaN at the ends of the windows, which stay after values at the same time, so
    # that the window of an end contains all of them
    with_ends = pd.concat([values, pd.Series(np.nan, index=ends)])
    order = np.argsort(with_ends.index.to_numpy(), kind="stable")
    with_ends = with_ends.iloc[order]
    at_ends = order >= len(values)
    rolling = with_ends.rolling(window_size, closed=inclusive)
    aggregates = getattr(rolling, aggregator)()[at_ends]
    counts = rolling.count()[at_ends]
    return aggregates, counts


def moving_time_window_aggregation(
    values,
    aggregator,
    window_size,
    window_frequency,
    frequency_offset,
    inclusive,
    label_position,
    min_periods,
):
    starts = window_starts(
        values.index[0], values.index[-1], window_size, window_frequency, frequency_offset
    )
    aggregates, counts = aggregated_in_windows(values, aggregator, window_size, starts, inclusive)
    result = aggregates.where(counts >= min_periods)
    shift = {"left": window_size, "center": window_size / 2, "right": pd.Timedelta(0)}
    result.index = result.index - shift[label_position]
    return result


# ***** DO NOT EDIT LINES BELOW *****
# These lines may be overwritten if component details or inputs/outputs change.
COMPONENT_INFO = {
    "inputs": {
        "timeseries": {"data_type": "SERIES"},
        "window_size": {"data_type": "STRING"},
        "window_frequency": {"data_type": "STRING"},
        "aggregator": {
            "data_type": "ENUM",
            "enum_values": ["mean", "median", "min", "max", "sum", "std"],
            "default_value": "mean",
        },
        "frequency_offset": {"data_type": "STRING", "default_value": "0min"},
        "interval_type": {
            "data_type": "ENUM",
            "enum_values": [
                "left_closed",
                "right_open",
                "right_closed",
                "left_open",
                "closed",
                "open",
            ],
            "default_value": "left_closed",
        },
        "label_position": {
            "data_type": "ENUM",
            "enum_values": ["left", "center", "right"],
            "default_value": "left",
        },
        "min_periods": {"data_type": "INT", "default_value": 1},
    },
    "outputs": {
        "window_values": {"data_type": "SERIES"},
    },
    "name": "Moving Time Window Aggregation",
    "category": "Statistic",
    "description": "Aggregates values in time windows moving in a regular rhythm",
    "version_tag": "1.0.0",
    "tags": ["base"],
    "id": "12bb2c56-2adc-4c5d-bdaf-9c39ea247cd7",
    "revision_group_id": "f1642f90-cc86-48f9-8feb-50e750204d40",
    "state": "RELEASED",
    "released_timestamp": "2026-12-14T12:00:00+00:00",
}

from hdutils import parse_default_value  # noqa: E402, F401


def main(
    *,
    timeseries,
    window_size,
    window_frequency,
    aggregator="mean",
    frequency_offset="0min",
    interval_type="left_closed",
    label_position="left",
    min_periods=1,
):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    # write your function code here.
    size = fixed_duration(window_size, "window_size")
    frequency = fixed_duration(window_frequency, "window_frequency")
    offset = fixed_duration(frequency_offset, "frequency_offset", allow_zero=True) % frequency
    if min_periods is None or min_periods < 1:
        raise invalid_input("min_periods must be at least 1", "min_periods")
    if len(timeseries) == 0:
        result = pd.Series(dtype="float64", index=pd.DatetimeIndex([], tz="UTC"))
    else:
        result = moving_time_window_aggregation(
            numeric_values(timeseries),
            aggregator,
            size,
            frequency,
            offset,
            INCLUSIVE[interval_type],
            label_position,
            min_periods,
        )
    result.attrs = dict(timeseries.attrs)
    return {"window_values": result}


TEST_WIRING_FROM_PY_FILE_IMPORT = {
    "input_wirings": [
        {
            "workflow_input_name": "timeseries",
            "filters": {
                "value": '{\n    "2025-12-06T23:17:14Z": 14.360453,\n    "2025-12-06T23:18:14Z": 14.872439,\n    "2025-12-06T23:19:14Z": 15.803046,\n    "2025-12-06T23:20:14Z": 13.661063,\n    "2025-12-06T23:21:14Z": 14.969653,\n    "2025-12-06T23:22:14Z": 13.53046,\n    "2025-12-06T23:23:14Z": 14.009814,\n    "2025-12-06T23:24:14Z": 13.708907,\n    "2025-12-06T23:25:14Z": 15.119281,\n    "2025-12-06T23:26:14Z": 15.666053,\n    "2025-12-06T23:27:14Z": 15.488811,\n    "2025-12-06T23:28:14Z": 15.515572,\n    "2025-12-06T23:29:14Z": 14.767891,\n    "2025-12-06T23:30:14Z": 13.726783,\n    "2025-12-06T23:31:14Z": 14.997352,\n    "2025-12-06T23:32:14Z": 13.015161,\n    "2025-12-06T23:33:14Z": 15.079884,\n    "2025-12-06T23:34:14Z": 15.001638,\n    "2025-12-06T23:35:14Z": 16.035476,\n    "2025-12-06T23:36:14Z": 14.545874,\n    "2025-12-06T23:37:14Z": 13.97026,\n    "2025-12-06T23:38:14Z": 15.045999,\n    "2025-12-06T23:39:14Z": 13.824304,\n    "2025-12-06T23:40:14Z": 13.620449,\n    "2025-12-06T23:41:14Z": 15.146005,\n    "2025-12-06T23:42:14Z": 14.796941,\n    "2025-12-06T23:43:14Z": 17.036046,\n    "2025-12-06T23:44:14Z": 14.976151,\n    "2025-12-06T23:45:14Z": 14.637615,\n    "2025-12-06T23:46:14Z": 15.195011,\n    "2025-12-06T23:47:14Z": 14.082022,\n    "2025-12-06T23:48:14Z": 15.311653,\n    "2025-12-06T23:49:14Z": 15.534084,\n    "2025-12-06T23:50:14Z": 15.020099,\n    "2025-12-06T23:51:14Z": 14.020416,\n    "2025-12-06T23:52:14Z": 13.779699,\n    "2025-12-06T23:53:14Z": 14.407253,\n    "2025-12-06T23:54:14Z": 15.180839,\n    "2025-12-06T23:55:14Z": 14.618573,\n    "2025-12-06T23:56:14Z": 14.194774,\n    "2025-12-06T23:57:14Z": 14.653221,\n    "2025-12-06T23:58:14Z": 14.911146,\n    "2025-12-06T23:59:14Z": 14.951289,\n    "2025-12-07T00:00:14Z": 15.005731,\n    "2025-12-07T00:01:14Z": 15.708401,\n    "2025-12-07T00:02:14Z": 13.605439,\n    "2025-12-07T00:03:14Z": 14.620927,\n    "2025-12-07T00:04:14Z": 15.18125,\n    "2025-12-07T00:05:14Z": 13.912724,\n    "2025-12-07T00:06:14Z": 14.060204\n}'
            },
        },
        {
            "workflow_input_name": "aggregator",
            "use_default_value": True,
            "filters": {"value": "mean"},
        },
        {"workflow_input_name": "window_size", "filters": {"value": "15min"}},
        {"workflow_input_name": "window_frequency", "filters": {"value": "5min"}},
        {
            "workflow_input_name": "frequency_offset",
            "use_default_value": True,
            "filters": {"value": "0min"},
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
        {
            "workflow_input_name": "min_periods",
            "use_default_value": True,
            "filters": {"value": "1"},
        },
    ]
}
RELEASE_WIRING = {
    "input_wirings": [
        {
            "workflow_input_name": "timeseries",
            "filters": {
                "value": '{\n    "2025-12-06T23:17:14Z": 14.360453,\n    "2025-12-06T23:18:14Z": 14.872439,\n    "2025-12-06T23:19:14Z": 15.803046,\n    "2025-12-06T23:20:14Z": 13.661063,\n    "2025-12-06T23:21:14Z": 14.969653,\n    "2025-12-06T23:22:14Z": 13.53046,\n    "2025-12-06T23:23:14Z": 14.009814,\n    "2025-12-06T23:24:14Z": 13.708907,\n    "2025-12-06T23:25:14Z": 15.119281,\n    "2025-12-06T23:26:14Z": 15.666053,\n    "2025-12-06T23:27:14Z": 15.488811,\n    "2025-12-06T23:28:14Z": 15.515572,\n    "2025-12-06T23:29:14Z": 14.767891,\n    "2025-12-06T23:30:14Z": 13.726783,\n    "2025-12-06T23:31:14Z": 14.997352,\n    "2025-12-06T23:32:14Z": 13.015161,\n    "2025-12-06T23:33:14Z": 15.079884,\n    "2025-12-06T23:34:14Z": 15.001638,\n    "2025-12-06T23:35:14Z": 16.035476,\n    "2025-12-06T23:36:14Z": 14.545874,\n    "2025-12-06T23:37:14Z": 13.97026,\n    "2025-12-06T23:38:14Z": 15.045999,\n    "2025-12-06T23:39:14Z": 13.824304,\n    "2025-12-06T23:40:14Z": 13.620449,\n    "2025-12-06T23:41:14Z": 15.146005,\n    "2025-12-06T23:42:14Z": 14.796941,\n    "2025-12-06T23:43:14Z": 17.036046,\n    "2025-12-06T23:44:14Z": 14.976151,\n    "2025-12-06T23:45:14Z": 14.637615,\n    "2025-12-06T23:46:14Z": 15.195011,\n    "2025-12-06T23:47:14Z": 14.082022,\n    "2025-12-06T23:48:14Z": 15.311653,\n    "2025-12-06T23:49:14Z": 15.534084,\n    "2025-12-06T23:50:14Z": 15.020099,\n    "2025-12-06T23:51:14Z": 14.020416,\n    "2025-12-06T23:52:14Z": 13.779699,\n    "2025-12-06T23:53:14Z": 14.407253,\n    "2025-12-06T23:54:14Z": 15.180839,\n    "2025-12-06T23:55:14Z": 14.618573,\n    "2025-12-06T23:56:14Z": 14.194774,\n    "2025-12-06T23:57:14Z": 14.653221,\n    "2025-12-06T23:58:14Z": 14.911146,\n    "2025-12-06T23:59:14Z": 14.951289,\n    "2025-12-07T00:00:14Z": 15.005731,\n    "2025-12-07T00:01:14Z": 15.708401,\n    "2025-12-07T00:02:14Z": 13.605439,\n    "2025-12-07T00:03:14Z": 14.620927,\n    "2025-12-07T00:04:14Z": 15.18125,\n    "2025-12-07T00:05:14Z": 13.912724,\n    "2025-12-07T00:06:14Z": 14.060204\n}'
            },
        },
        {
            "workflow_input_name": "aggregator",
            "use_default_value": True,
            "filters": {"value": "mean"},
        },
        {"workflow_input_name": "window_size", "filters": {"value": "15min"}},
        {"workflow_input_name": "window_frequency", "filters": {"value": "5min"}},
        {
            "workflow_input_name": "frequency_offset",
            "use_default_value": True,
            "filters": {"value": "0min"},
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
        {
            "workflow_input_name": "min_periods",
            "use_default_value": True,
            "filters": {"value": "1"},
        },
    ]
}

# Unit tests, see https://hetida.github.io/hetida-designer/user_guide/component_writing/unit_testing/
# ruff: noqa: S101
import itertools  # noqa: E402

import pytest  # noqa: E402
from hdhelpers.metadata import read_metadata  # noqa: E402

from hdutils import parse_value  # noqa: E402


def inputs_of_the_test_wiring():
    return {
        inp_wiring["workflow_input_name"]: parse_value(
            inp_wiring["filters"]["value"],
            COMPONENT_INFO["inputs"][inp_wiring["workflow_input_name"]]["data_type"],
            nullable=True,
        )
        for inp_wiring in TEST_WIRING_FROM_PY_FILE_IMPORT["input_wirings"]
    }


def test_run_with_test_wiring():
    result = main(**inputs_of_the_test_wiring())["window_values"]

    # the expected output of the documentation
    expected = [15.0119793333, 14.364479375, 14.7287263846, 14.5505548667, 14.7866892667]
    assert result.index[0] == pd.Timestamp("2025-12-06T23:05:00Z")
    assert result.index[-1] == pd.Timestamp("2025-12-07T00:05:00Z")
    assert len(result) == 13
    np.testing.assert_allclose(result.to_numpy()[:5], expected)
    np.testing.assert_allclose(result.iloc[-1], 13.986464)


def reference(values, aggregator, window_size, window_frequency, offset, interval_type, label):
    """The aggregation of each window computed directly from its definition"""
    values = values.sort_index()
    starts = window_starts(values.index[0], values.index[-1], window_size, window_frequency, offset)
    left_in, right_in = {
        "left": (True, False),
        "right": (False, True),
        "both": (True, True),
        "neither": (False, False),
    }[INCLUSIVE[interval_type]]
    results = {}
    for start in starts:
        end = start + window_size
        times = values.index
        in_window = ((times > start) | (left_in & (times == start))) & (
            (times < end) | (right_in & (times == end))
        )
        window = values[in_window].dropna()
        label_at = {"left": start, "center": start + window_size / 2, "right": end}[label]
        results[label_at] = np.nan if len(window) == 0 else getattr(window, aggregator)()
    return pd.Series(results, dtype="float64")


def irregular_values_with_duplicates_and_gaps():
    rng = np.random.default_rng(7)
    seconds = np.sort(rng.integers(0, 3 * 3600, 300))
    # whole minutes on the boundaries of the windows and duplicates
    seconds[::10] = (seconds[::10] // 300) * 300
    seconds[1::25] = seconds[::25]
    values = rng.normal(size=len(seconds))
    values[::17] = np.nan
    index = pd.Timestamp("2026-01-01", tz="UTC") + pd.to_timedelta(seconds, unit="s")
    return pd.Series(values, index=index).sort_index(kind="stable")


@pytest.mark.parametrize(
    ("window_size", "window_frequency"),
    [("15min", "5min"), ("10min", "10min"), ("5min", "15min"), ("1h", "20min")],
)
@pytest.mark.parametrize("aggregator", ["mean", "median", "min", "max", "sum", "std"])
def test_agrees_with_the_definition_of_the_windows(window_size, window_frequency, aggregator):
    values = irregular_values_with_duplicates_and_gaps()
    size, frequency = pd.Timedelta(window_size), pd.Timedelta(window_frequency)
    for interval_type, label, offset in itertools.product(
        INCLUSIVE, ["left", "center", "right"], ["0min", "2min"]
    ):
        result = main(
            timeseries=values,
            aggregator=aggregator,
            window_size=window_size,
            window_frequency=window_frequency,
            frequency_offset=offset,
            interval_type=interval_type,
            label_position=label,
        )["window_values"]
        expected = reference(
            values, aggregator, size, frequency, pd.Timedelta(offset), interval_type, label
        )
        pd.testing.assert_series_equal(
            result, expected, check_freq=False, check_index_type=False, check_names=False
        )


def test_days_are_24_hours():
    values = irregular_values_with_duplicates_and_gaps()
    values.index = values.index + (values.index - values.index[0]) * 40

    def window_values(duration):
        return main(
            timeseries=values, window_size=duration, window_frequency=duration, aggregator="sum"
        )["window_values"]

    pd.testing.assert_series_equal(window_values("1D"), window_values("24h"), check_freq=False)


def test_min_periods():
    values = pd.Series(
        [1.0, 2.0, 3.0, np.nan],
        index=pd.DatetimeIndex(
            ["2026-01-01T00:01Z", "2026-01-01T00:02Z", "2026-01-01T00:11Z", "2026-01-01T00:12Z"]
        ),
    )

    result = main(timeseries=values, window_size="10min", window_frequency="10min", min_periods=2)[
        "window_values"
    ]

    np.testing.assert_array_equal(result.to_numpy(), [1.5, np.nan])


@pytest.mark.parametrize(
    ("input_name", "value"),
    [
        ("window_size", "1W"),
        ("window_frequency", "1ME"),
        ("window_size", "1MS"),
        ("window_size", "0min"),
        ("frequency_offset", "x"),
        ("min_periods", 0),
    ],
)
def test_invalid_inputs(input_name, value):
    inputs = inputs_of_the_test_wiring() | {input_name: value}
    with pytest.raises(ComponentInputValidationException) as error:
        main(**inputs)
    assert error.value.extra_information == {"invalid_component_inputs": [input_name]}


def test_empty_timeseries_gives_an_empty_result():
    result = main(timeseries=pd.Series(dtype="float64"), window_size="1h", window_frequency="1h")[
        "window_values"
    ]

    assert len(result) == 0
    assert isinstance(result.index, pd.DatetimeIndex)


def test_the_metadata_is_kept():
    values = irregular_values_with_duplicates_and_gaps()
    values.attrs = {
        "dataset_metadata": {
            "metric_key": "id",
            "single_metric": "flow",
            "queried_metrics": ["flow"],
            "ref_interval_start_timestamp": "2026-01-01T00:00:00+00:00",
            "ref_interval_end_timestamp": "2026-01-02T00:00:00+00:00",
            "ref_interval_type": "right_open",
        },
        "metrics": [
            {
                "id": "flow",
                "name": "Durchfluss",
                "value_dimensions": [{"column": "value", "unit": "m³/h", "measurement": "flow"}],
            }
        ],
    }

    result = main(timeseries=values, window_size="15min", window_frequency="5min")["window_values"]

    assert read_metadata(result, "SERIES", required=True) == read_metadata(values, "SERIES")
