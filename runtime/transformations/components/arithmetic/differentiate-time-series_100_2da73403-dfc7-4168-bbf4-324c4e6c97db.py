"""Documentation for Differentiate Time Series

# Differentiate Time Series

## Description
Differences or rates of change between consecutive values of a time series.

## Inputs
- **timeseries** (Pandas Series):
    Numeric values with a datetime index.
- **output_mode** (Enum, default value: "rate"):
    "rate" for the change per **time_unit**, "difference" for the plain difference of consecutive
    values.
- **time_unit** (Enum, default value: "h"):
    "s", "min", "h" or "d" (24 hours), the time unit of the rate. No effect for "difference".
- **gap_handling** (Enum, default value: "break"):
    "break" gives no result for an interval with a missing value (NaN) at one of its ends. "ignore"
    leaves out missing values and connects the values before and after them.
- **max_gap** (String, default value: null):
    Maximum duration between two consecutive values, e.g. "30min", "2h" or "1D". Longer intervals
    give no result. null for no maximum.

## Outputs
- **result_series** (Pandas Series):
    The differences or rates, each at the end of its interval.

## Details
- The values are sorted by time and values with the same timestamp are replaced by their mean.
- The difference of an interval is `y_i - y_(i-1)`, its rate `(y_i - y_(i-1)) / (t_i - t_(i-1))`
  with the duration in the **time_unit**, e.g. in kW for values in kWh with **time_unit** "h".
- Its result is at the end of the interval `t_i`, so there is no result at the first timestamp.
- Use "Resample Time Series" before to differentiate values on a regular time grid.
- Without at least two values the result is empty.

Metadata following the
[conventions](https://hetida.github.io/hetida-designer/user_guide/attached_metadata/) is kept for
differences. For rates the unit becomes the unit per time unit, e.g. "m³/h" for "m³", "kW" for
"kWh" and "1/h" for a dimensionless unit, unknown for units which already contain a "/". The fields
which describe how the original values were recorded, e.g. their measurement and data frequency,
are removed.

## Examples
Hourly values with a gap, rates per hour:
```json
{
    "timeseries": {
        "2026-03-01T00:00:00Z": 10.0,
        "2026-03-01T01:00:00Z": 11.0,
        "2026-03-01T02:00:00Z": 11.5,
        "2026-03-01T03:00:00Z": null,
        "2026-03-01T04:00:00Z": 15.5,
        "2026-03-01T05:00:00Z": 16.0
    },
    "output_mode": "rate",
    "time_unit": "h",
    "gap_handling": "break",
    "max_gap": "2h"
}
```
gives
```json
{
    "result_series": {
        "2026-03-01T01:00:00Z": 1.0,
        "2026-03-01T02:00:00Z": 0.5,
        "2026-03-01T05:00:00Z": 0.5
    }
}
```
With "ignore" instead of "break" the result has additionally 2.0 at 04:00, the rate between 02:00
and 04:00.
"""

import numpy as np
import pandas as pd
from hdhelpers.metadata import read_metadata, set_metadata

from hdutils import ComponentInputValidationException

TIME_UNITS = {"s": "1s", "min": "1min", "h": "1h", "d": "1D"}

# Units which are written directly before the symbol of a unit of time in the unit of their
# integral, e.g. kWh, mAh or kvarh, see the Formula Calculator
UNITS_BEFORE_TIME = ("W", "A", "VA", "var")

# The fields of a metric and its value dimensions which describe the original values and how they
# were recorded, which do not apply to their rates of change
FIELDS_OF_THE_VALUES = (
    "measurement",
    "deadband",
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


def parse_max_gap(max_gap):
    try:
        duration = pd.Timedelta(pd.tseries.frequencies.to_offset(max_gap))
    except (TypeError, ValueError) as error:
        raise invalid_input(
            f'"{max_gap}" is no fixed duration like "30min", "2h" or "1D"', "max_gap"
        ) from error
    if duration <= pd.Timedelta(0):
        raise invalid_input("max_gap must be longer than zero", "max_gap")
    return duration


def numeric_values(timeseries):
    """The values sorted by time, with the mean for duplicate timestamps"""
    if not isinstance(timeseries.index, pd.DatetimeIndex):
        raise invalid_input("The index of timeseries must contain timestamps", "timeseries")
    if not pd.api.types.is_numeric_dtype(timeseries) or pd.api.types.is_bool_dtype(timeseries):
        raise invalid_input("The values of timeseries must be numeric", "timeseries")
    values = timeseries.astype("float64").sort_index()
    if not np.isfinite(values.dropna().to_numpy()).all():
        raise invalid_input("The values of timeseries must not be infinite", "timeseries")
    if not values.index.is_unique:
        values = values.groupby(level=0).mean()
    return values


def differences_or_rates(values, output_mode, time_unit, gap_handling, max_gap):
    if gap_handling == "ignore":
        values = values.dropna()
    differences = values.diff()
    durations = values.index.to_series().diff()
    # NaN for intervals with a missing value at one of its ends
    keep = differences.notna()
    if max_gap is not None:
        keep &= durations <= max_gap
    if output_mode == "difference":
        return differences[keep]
    return differences[keep] / (durations[keep] / pd.Timedelta(TIME_UNITS[time_unit]))


def unit_of_rate(unit, time_unit):
    """The unit of the rate of change of values in the unit per time unit, None if unknown

    >>> unit_of_rate("m³", "h"), unit_of_rate("kWh", "h"), unit_of_rate("°C·h", "h")
    ('m³/h', 'kW', '°C')
    >>> unit_of_rate("", "min"), unit_of_rate("kWh", "s"), unit_of_rate("m/s", "s") is None
    ('1/min', 'kWh/s', True)
    """
    if unit is None or "/" in unit:
        return None
    unit = unit.strip()
    if unit in {"", "1"}:
        return f"1/{time_unit}"
    if unit.endswith(f"·{time_unit}"):
        return unit.removesuffix(f"·{time_unit}")
    if unit.endswith(time_unit) and unit.removesuffix(time_unit).endswith(UNITS_BEFORE_TIME):
        return unit.removesuffix(time_unit)
    return f"{unit}/{time_unit}"


def with_metadata(result, timeseries, output_mode, time_unit):
    """The result with the metadata of the timeseries, for rates in their unit, see the docs"""
    meta = read_metadata(timeseries, "SERIES")
    result.attrs = dict(timeseries.attrs)
    if meta is None or output_mode == "difference":
        return result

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
    unit = unit_of_rate(meta.unit(), time_unit)
    meta = meta.with_metric(None, **unknown(meta.metric(), "unit"))
    if meta.dataset_metadata.ref_data_frequency is not None:
        meta = meta.with_dataset_metadata(**dict.fromkeys(RECORDING_OF_THE_DATASET))
    shared = meta.value_dimensions_shared or ()
    if any(dimension.column == "value" for dimension in shared):
        meta = meta.model_copy(
            update={
                "value_dimensions_shared": tuple(
                    type(dimension).model_validate(
                        dimension.model_dump() | unknown(dimension, "unit")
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
    meta = meta.with_value_dimension(None, "value", **unknown(value), unit=unit)
    set_metadata(result, meta)
    return result


# ***** DO NOT EDIT LINES BELOW *****
# These lines may be overwritten if component details or inputs/outputs change.
COMPONENT_INFO = {
    "inputs": {
        "timeseries": {"data_type": "SERIES"},
        "output_mode": {
            "data_type": "ENUM",
            "enum_values": ["rate", "difference"],
            "default_value": "rate",
        },
        "time_unit": {
            "data_type": "ENUM",
            "enum_values": ["s", "min", "h", "d"],
            "default_value": "h",
        },
        "gap_handling": {
            "data_type": "ENUM",
            "enum_values": ["break", "ignore"],
            "default_value": "break",
        },
        "max_gap": {"data_type": "STRING", "default_value": None},
    },
    "outputs": {
        "result_series": {"data_type": "SERIES"},
    },
    "name": "Differentiate Time Series",
    "category": "Arithmetic",
    "description": "Differences or rates of change between consecutive values",
    "version_tag": "1.0.0",
    "tags": ["base"],
    "id": "2da73403-dfc7-4168-bbf4-324c4e6c97db",
    "revision_group_id": "0bc7b6d3-f607-4c7d-8c96-85188d09bdb1",
    "state": "RELEASED",
    "released_timestamp": "2026-12-14T12:00:00+00:00",
}

from hdutils import parse_default_value  # noqa: E402, F401


def main(*, timeseries, output_mode="rate", time_unit="h", gap_handling="break", max_gap=None):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    # write your function code here.
    parsed_max_gap = None if max_gap is None else parse_max_gap(max_gap)
    if len(timeseries) == 0:
        result = pd.Series(dtype="float64", index=pd.DatetimeIndex([], tz="UTC"))
        return {"result_series": with_metadata(result, timeseries, output_mode, time_unit)}

    result = differences_or_rates(
        numeric_values(timeseries), output_mode, time_unit, gap_handling, parsed_max_gap
    )
    return {"result_series": with_metadata(result, timeseries, output_mode, time_unit)}


TEST_WIRING_FROM_PY_FILE_IMPORT = {
    "input_wirings": [
        {
            "workflow_input_name": "timeseries",
            "filters": {
                "value": '{\n    "2026-03-01T00:00:00Z": 10.0,\n    "2026-03-01T01:00:00Z": 11.0,\n    "2026-03-01T02:00:00Z": 11.5,\n    "2026-03-01T03:00:00Z": null,\n    "2026-03-01T04:00:00Z": 15.5,\n    "2026-03-01T05:00:00Z": 16.0\n}'
            },
        },
        {
            "workflow_input_name": "output_mode",
            "use_default_value": True,
            "filters": {"value": "rate"},
        },
        {
            "workflow_input_name": "time_unit",
            "use_default_value": True,
            "filters": {"value": "h"},
        },
        {
            "workflow_input_name": "gap_handling",
            "use_default_value": True,
            "filters": {"value": "break"},
        },
        {"workflow_input_name": "max_gap", "filters": {"value": "2h"}},
    ]
}
RELEASE_WIRING = {
    "input_wirings": [
        {
            "workflow_input_name": "timeseries",
            "filters": {
                "value": '{\n    "2026-03-01T00:00:00Z": 10.0,\n    "2026-03-01T01:00:00Z": 11.0,\n    "2026-03-01T02:00:00Z": 11.5,\n    "2026-03-01T03:00:00Z": null,\n    "2026-03-01T04:00:00Z": 15.5,\n    "2026-03-01T05:00:00Z": 16.0\n}'
            },
        },
        {
            "workflow_input_name": "output_mode",
            "use_default_value": True,
            "filters": {"value": "rate"},
        },
        {
            "workflow_input_name": "time_unit",
            "use_default_value": True,
            "filters": {"value": "h"},
        },
        {
            "workflow_input_name": "gap_handling",
            "use_default_value": True,
            "filters": {"value": "break"},
        },
        {"workflow_input_name": "max_gap", "filters": {"value": "2h"}},
    ]
}

# Unit tests, see https://hetida.github.io/hetida-designer/user_guide/component_writing/unit_testing/
# ruff: noqa: S101
import pytest  # noqa: E402

from hdutils import parse_value  # noqa: E402


def timeseries_from(values, start="2026-03-01T00:00:00Z", freq="h"):
    return pd.Series(
        values, index=pd.date_range(start, periods=len(values), freq=freq), dtype="float64"
    )


def at(points_in_time, values):
    return pd.Series(values, index=pd.DatetimeIndex(points_in_time), dtype="float64")


def with_conventions_metadata(series, unit):
    series.attrs = {
        "dataset_metadata": {
            "metric_key": "id",
            "single_metric": "energy",
            "queried_metrics": ["energy"],
            "default_timezone": "Europe/Berlin",
            "ref_interval_start_timestamp": "2026-03-01T00:00:00+00:00",
            "ref_interval_end_timestamp": "2026-03-02T00:00:00+00:00",
            "ref_interval_type": "right_open",
            "ref_data_frequency": "1h",
        },
        "metrics": [
            {
                "id": "energy",
                "name": "Energie",
                "value_dimensions": [{"column": "value", "unit": unit, "measurement": "energy"}],
                "recording_mode": "periodic",
                "data_frequency": "1h",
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
    )["result_series"]

    pd.testing.assert_series_equal(
        result,
        at(["2026-03-01T01:00:00Z", "2026-03-01T02:00:00Z", "2026-03-01T05:00:00Z"], [1, 0.5, 0.5]),
        check_index_type=False,
        check_names=False,
        check_freq=False,
    )


@pytest.mark.parametrize(
    ("output_mode", "time_unit", "gap_handling", "max_gap", "expected"),
    [
        ("rate", "h", "break", "2h", {"01:00": 1.0, "02:00": 0.5, "05:00": 0.5}),
        ("rate", "h", "ignore", "2h", {"01:00": 1.0, "02:00": 0.5, "04:00": 2.0, "05:00": 0.5}),
        ("rate", "h", "ignore", "1h", {"01:00": 1.0, "02:00": 0.5, "05:00": 0.5}),
        ("rate", "min", "break", None, {"01:00": 1 / 60, "02:00": 0.5 / 60, "05:00": 0.5 / 60}),
        (
            "difference",
            "s",
            "ignore",
            None,
            {"01:00": 1.0, "02:00": 0.5, "04:00": 4.0, "05:00": 0.5},
        ),
    ],
)
def test_example_of_the_documentation(output_mode, time_unit, gap_handling, max_gap, expected):
    result = main(
        timeseries=timeseries_from([10.0, 11.0, 11.5, np.nan, 15.5, 16.0]),
        output_mode=output_mode,
        time_unit=time_unit,
        gap_handling=gap_handling,
        max_gap=max_gap,
    )["result_series"]

    pd.testing.assert_series_equal(
        result,
        at([f"2026-03-01T{time}Z" for time in expected], list(expected.values())),
        check_index_type=False,
        check_names=False,
        check_freq=False,
    )


def test_irregular_and_duplicate_timestamps():
    series = at(
        ["2026-03-01T00:30:00Z", "2026-03-01T00:00:00Z", "2026-03-01T00:30:00Z"], [3.0, 1.0, 5.0]
    )

    result = main(timeseries=series, time_unit="h")["result_series"]

    # (mean of 3 and 5 - 1) / 0.5 h
    pd.testing.assert_series_equal(
        result, at(["2026-03-01T00:30:00Z"], [6.0]), check_names=False, check_freq=False
    )


@pytest.mark.parametrize("values", [[], [1.0], [np.nan, np.nan]])
def test_less_than_two_values_give_an_empty_result(values):
    result = main(timeseries=timeseries_from(values))["result_series"]

    assert len(result) == 0
    assert isinstance(result.index, pd.DatetimeIndex)


def test_invalid_max_gap():
    with pytest.raises(ComponentInputValidationException, match="no fixed duration"):
        main(timeseries=timeseries_from([1.0, 2.0]), max_gap="1ME")


def test_rates_have_the_unit_per_time_unit_without_the_recording():
    series = with_conventions_metadata(timeseries_from([1.0, 3.0, 4.0]), "kWh")

    result = main(timeseries=series, output_mode="rate", time_unit="h")["result_series"]

    meta = read_metadata(result, "SERIES", required=True)
    assert meta.unit() == "kW"
    assert meta.metric().value_dimensions[0].measurement is None
    assert meta.metric().recording_mode is None
    assert meta.metric().data_frequency is None
    assert meta.dataset_metadata.ref_data_frequency is None
    assert meta.dataset_metadata.default_timezone == "Europe/Berlin"


def test_differences_keep_the_metadata():
    series = with_conventions_metadata(timeseries_from([1.0, 3.0, 4.0]), "kWh")

    result = main(timeseries=series, output_mode="difference")["result_series"]

    assert read_metadata(result, "SERIES", required=True) == read_metadata(series, "SERIES")


def test_without_metadata_the_result_has_none():
    result = main(timeseries=timeseries_from([1.0, 3.0, 4.0]))["result_series"]

    assert read_metadata(result, "SERIES") is None
