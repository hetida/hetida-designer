"""Documentation for Integrals per Period

# Integrals per Period

## Description
Integrates a time series over time, e.g. the energy in kWh of a power in kW: either running
integrals starting again in each period, e.g. the energy of the day so far, or one integral per
period, e.g. the energy of each day.

## Inputs
- **timeseries** (Pandas Series):
    Numeric values with a datetime index.
- **output_mode** (Enum, default value: "running"):
    "running" for the integral from the start of the period up to each value, "per_period" for one
    integral for each period.
- **period** (Enum, default value: "daily"):
    "hourly", "daily", "weekly" (from Monday), "monthly" or "yearly". Running integrals start again
    "daily", "monthly" or "yearly".
- **time_unit** (Enum, default value: null):
    The time unit of the values: "s", "min", "h" or "d" (24 hours), e.g. "h" for kWh from kW. null
    for the time unit of a rate in the unit of the metadata, e.g. "h" for m³/h.
- **interpolation** (Enum, default value: null):
    How the values hold between their points in time: "linear" on a straight line to the next
    value, "step" each value until the next one. null as the metadata specify: "step" for values
    recorded on change or for periodic values like means of their intervals, otherwise "linear".
- **interval_type** (Enum, default value: null):
    "left_closed" for values stamped at the start of their intervals, "right_closed" for values
    stamped at their end. null for "left_closed".
- **data_frequency** (String, default value: null):
    The time between the values, e.g. "15min", for values each standing for one period of it.
    null as the metadata specify.
- **max_gap** (String, default value: null):
    Longest time between two values which is integrated, e.g. "1h". Longer gaps are left out. null
    as the metadata specify.

## Outputs
- **integrals** (Pandas Series):
    The integrals: the running integrals at the points in time of the values, or the integrals of
    the periods at their start ("left_closed") or end ("right_closed").

## Details
This component integrates exactly like the Formula Calculator, see its documentation of
`daily_cumintegral`, `monthly_cumintegral` and `yearly_cumintegral` for running integrals and of
the method "integral" of `resample` and its shortcuts like `daily_integral` for the integrals per
period, including how gaps, data frequencies and the metadata are taken into account.

- Days, weeks, months and years start at midnight in the time zone of the metadata
  (`default_timezone`), also on days with 23 or 25 hours, otherwise in UTC.
- A running integral starts again with the period, e.g. at midnight for "daily", and covers the
  time from the start of the period up to the next value, so that the last value of a period has
  the integral of the period. Missing values stay missing.
- Periods without any time with values have no integral (NaN). With **max_gap** also periods with
  longer gaps between their values have none. Use the Formula Calculator to accept a share of such
  time (`min_coverage`).
- The result has the metadata of the timeseries in the unit of the integral, e.g. kWh for kW in
  hours or m³ for m³/h, see
  [metadata conventions](https://hetida.github.io/hetida-designer/user_guide/attached_metadata/).
- An empty **timeseries** gives an empty result.

## Examples
A power in kW at full hours around midnight in UTC, integrated in hours (kWh):
```json
{
    "timeseries": {
        "2026-03-01T22:00:00Z": 2.0,
        "2026-03-01T23:00:00Z": 4.0,
        "2026-03-02T00:00:00Z": 4.0,
        "2026-03-02T01:00:00Z": 2.0,
        "2026-03-02T02:00:00Z": 1.0,
        "2026-03-02T03:00:00Z": 3.0
    },
    "output_mode": "running",
    "period": "daily",
    "time_unit": "h",
    "interpolation": "linear"
}
```
gives the energy of the day so far, starting again at midnight:
```json
{
    "integrals": {
        "2026-03-01T22:00:00Z": 3.0,
        "2026-03-01T23:00:00Z": 7.0,
        "2026-03-02T00:00:00Z": 3.0,
        "2026-03-02T01:00:00Z": 4.5,
        "2026-03-02T02:00:00Z": 6.5,
        "2026-03-02T03:00:00Z": 6.5
    }
}
```
With "per_period" instead, the result is the energy of each day, 7.0 at 2026-03-01T00:00:00Z and
6.5 at 2026-03-02T00:00:00Z. With "step" instead of "linear", each value holds until the next one,
e.g. 2.0 at 22:00 and 6.0 at 23:00 for the running integrals.
"""

import pandas as pd

from hdutils import ComponentInputValidationException
from hetdesrun.component.load import import_comp

# "Formula Calculator", which integrates, see the documentation
formula_calculator = import_comp("1e0e71d0-cd86-4068-bf11-19df7d002737")

TIME_UNITS = {"s": "1s", "min": "1min", "h": "1h", "d": "1D"}

# The input explained by a message of the Formula Calculator by its key
INPUTS_OF_MESSAGES = {
    "resample_needs_time_unit": "time_unit",
    "resample_time_unit_of_unit": "time_unit",
    "resample_time_unit": "time_unit",
    "resample_data_frequency": "data_frequency",
    "resample_data_frequency_alone": "data_frequency",
    "resample_fill_needs_data_frequency": "data_frequency",
    "resample_max_gap": "max_gap",
    "resample_needs_max_gap": "max_gap",
    "resample_interpolation": "interpolation",
    "resample_interval_type": "interval_type",
    "cumsum_interval_type": "interval_type",
}


def invalid_input(message, input_name):
    return ComponentInputValidationException(
        message, error_code=422, invalid_component_inputs=[input_name]
    )


def check_timeseries(timeseries):
    if not isinstance(timeseries.index, pd.DatetimeIndex):
        raise invalid_input("The index of timeseries must contain timestamps", "timeseries")
    if not pd.api.types.is_numeric_dtype(timeseries) or pd.api.types.is_bool_dtype(timeseries):
        raise invalid_input("The values of timeseries must be numeric", "timeseries")


def integrals(timeseries, output_mode, period, parameters):
    """The integrals calculated by the Formula Calculator in the time zone of the metadata"""
    time_zone = formula_calculator.calculation_time_zone([timeseries])
    local = formula_calculator.in_time_zone(timeseries, time_zone)
    try:
        if output_mode == "running":
            result = formula_calculator.running_integrals(
                local, period, whole_only=False, fill=None, **parameters
            )
        else:
            result = formula_calculator.resample(
                local, formula_calculator.PERIODS[period], "integral", **parameters
            )
    except formula_calculator.ResampleError as error:
        input_name = INPUTS_OF_MESSAGES.get(error.key, "timeseries")
        if error.key in {"resample_needs_time_unit", "resample_time_unit_of_unit"}:
            message = (
                "The time unit of the values is needed, e.g. time_unit h for the energy in kWh of"
                " a power in kW, since the unit of the metadata of the timeseries is no rate like"
                " m³/h."
            )
        else:
            message = f"The timeseries cannot be integrated like this: {error}"
        raise invalid_input(message, input_name) from error
    if isinstance(result.index, pd.DatetimeIndex) and result.index.tz is not None:
        result = result.tz_convert("UTC")
    return result


# ***** DO NOT EDIT LINES BELOW *****
# These lines may be overwritten if component details or inputs/outputs change.
COMPONENT_INFO = {
    "inputs": {
        "timeseries": {"data_type": "SERIES"},
        "output_mode": {
            "data_type": "ENUM",
            "enum_values": ["running", "per_period"],
            "default_value": "running",
        },
        "period": {
            "data_type": "ENUM",
            "enum_values": ["hourly", "daily", "weekly", "monthly", "yearly"],
            "default_value": "daily",
        },
        "time_unit": {
            "data_type": "ENUM",
            "enum_values": ["s", "min", "h", "d"],
            "default_value": None,
        },
        "interpolation": {
            "data_type": "ENUM",
            "enum_values": ["linear", "step"],
            "default_value": None,
        },
        "interval_type": {
            "data_type": "ENUM",
            "enum_values": ["left_closed", "right_closed"],
            "default_value": None,
        },
        "data_frequency": {"data_type": "STRING", "default_value": None},
        "max_gap": {"data_type": "STRING", "default_value": None},
    },
    "outputs": {
        "integrals": {"data_type": "SERIES"},
    },
    "name": "Integrals per Period",
    "category": "Arithmetic",
    "description": "Running integrals starting again in each period or integrals of the periods",
    "version_tag": "1.0.0",
    "tags": ["base"],
    "id": "543ffb9a-07da-49b8-83f3-64202de91e54",
    "revision_group_id": "3f56cedc-4241-4ae3-be5c-b85c1987fded",
    "state": "RELEASED",
    "released_timestamp": "2026-12-14T12:00:00+00:00",
}

from hdutils import parse_default_value  # noqa: E402, F401


def main(
    *,
    timeseries,
    output_mode="running",
    period="daily",
    time_unit=None,
    interpolation=None,
    interval_type=None,
    data_frequency=None,
    max_gap=None,
):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    # write your function code here.
    if output_mode == "running" and period not in formula_calculator.RUNNING_TOTAL_PERIODS:
        raise invalid_input(
            'Running integrals start again "daily", "monthly" or "yearly". For "hourly" or'
            ' "weekly" use the output_mode "per_period".',
            "period",
        )
    if len(timeseries) == 0:
        result = pd.Series(dtype="float64", index=pd.DatetimeIndex([], tz="UTC"))
        return {"integrals": result}

    check_timeseries(timeseries)
    parameters = {
        "time_unit": None if time_unit is None else TIME_UNITS[time_unit],
        "interpolation": interpolation,
        "interval_type": interval_type,
        "data_frequency": data_frequency,
        "max_gap": max_gap,
    }
    return {"integrals": integrals(timeseries, output_mode, period, parameters)}


TEST_WIRING_FROM_PY_FILE_IMPORT = {
    "input_wirings": [
        {
            "workflow_input_name": "timeseries",
            "filters": {
                "value": '{\n    "2026-03-01T22:00:00Z": 2.0,\n    "2026-03-01T23:00:00Z": 4.0,\n    "2026-03-02T00:00:00Z": 4.0,\n    "2026-03-02T01:00:00Z": 2.0,\n    "2026-03-02T02:00:00Z": 1.0,\n    "2026-03-02T03:00:00Z": 3.0\n}'
            },
        },
        {
            "workflow_input_name": "output_mode",
            "use_default_value": True,
            "filters": {"value": "running"},
        },
        {
            "workflow_input_name": "period",
            "use_default_value": True,
            "filters": {"value": "daily"},
        },
        {"workflow_input_name": "time_unit", "filters": {"value": "h"}},
        {"workflow_input_name": "interpolation", "filters": {"value": "linear"}},
        {
            "workflow_input_name": "interval_type",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "data_frequency",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "max_gap",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
    ]
}
RELEASE_WIRING = {
    "input_wirings": [
        {
            "workflow_input_name": "timeseries",
            "filters": {
                "value": '{\n    "2026-03-01T22:00:00Z": 2.0,\n    "2026-03-01T23:00:00Z": 4.0,\n    "2026-03-02T00:00:00Z": 4.0,\n    "2026-03-02T01:00:00Z": 2.0,\n    "2026-03-02T02:00:00Z": 1.0,\n    "2026-03-02T03:00:00Z": 3.0\n}'
            },
        },
        {
            "workflow_input_name": "output_mode",
            "use_default_value": True,
            "filters": {"value": "running"},
        },
        {
            "workflow_input_name": "period",
            "use_default_value": True,
            "filters": {"value": "daily"},
        },
        {"workflow_input_name": "time_unit", "filters": {"value": "h"}},
        {"workflow_input_name": "interpolation", "filters": {"value": "linear"}},
        {
            "workflow_input_name": "interval_type",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "data_frequency",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "max_gap",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
    ]
}

# Unit tests, see https://hetida.github.io/hetida-designer/user_guide/component_writing/unit_testing/
# ruff: noqa: S101
import numpy as np  # noqa: E402
import pytest  # noqa: E402
from hdhelpers.metadata import read_metadata  # noqa: E402

from hdutils import parse_value  # noqa: E402


def power():
    """The power of the example of the documentation"""
    return pd.Series(
        [2.0, 4.0, 4.0, 2.0, 1.0, 3.0],
        index=pd.date_range("2026-03-01T22:00Z", periods=6, freq="h"),
    )


def at(points_in_time, values):
    return pd.Series(values, index=pd.DatetimeIndex(points_in_time), dtype="float64")


def with_metadata(series, unit, time_zone=None):
    series.attrs = {
        "dataset_metadata": {
            "metric_key": "id",
            "single_metric": "power",
            "queried_metrics": ["power"],
            "ref_interval_start_timestamp": "2026-03-01T00:00:00+00:00",
            "ref_interval_end_timestamp": "2026-04-01T00:00:00+00:00",
            "ref_interval_type": "right_open",
        }
        | ({} if time_zone is None else {"default_timezone": time_zone}),
        "metrics": [
            {
                "id": "power",
                "name": "Leistung",
                "value_dimensions": [{"column": "value", "unit": unit, "measurement": "power"}],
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
    )["integrals"]

    pd.testing.assert_series_equal(
        result, at(power().index, [3.0, 7.0, 3.0, 4.5, 6.5, 6.5]), check_freq=False
    )


@pytest.mark.parametrize(
    ("output_mode", "interpolation", "expected"),
    [
        ("running", "linear", [3.0, 7.0, 3.0, 4.5, 6.5, 6.5]),
        ("running", "step", [2.0, 6.0, 4.0, 6.0, 7.0, 7.0]),
        ("per_period", "linear", {"2026-03-01": 7.0, "2026-03-02": 6.5}),
        ("per_period", "step", {"2026-03-01": 6.0, "2026-03-02": 7.0}),
    ],
)
def test_example_of_the_documentation(output_mode, interpolation, expected):
    result = main(
        timeseries=power(), output_mode=output_mode, time_unit="h", interpolation=interpolation
    )["integrals"]

    if isinstance(expected, dict):
        expected = at([f"{day}T00:00Z" for day in expected], list(expected.values()))
    else:
        expected = at(power().index, expected)
    pd.testing.assert_series_equal(result, expected, check_freq=False, check_names=False)


def test_days_follow_the_time_zone_of_the_metadata_and_the_unit_is_that_of_the_integral():
    # constant 1 kW, hourly from midnight 28 March in German time, the next day has 23 hours
    series = with_metadata(
        pd.Series(1.0, index=pd.date_range("2026-03-27T23:00Z", periods=72, freq="h")),
        "kW",
        time_zone="Europe/Berlin",
    )

    result = main(timeseries=series, output_mode="per_period", time_unit="h", interpolation="step")[
        "integrals"
    ]

    # the last value at midnight 31 March holds no time, since no value follows it
    np.testing.assert_array_equal(result.to_numpy(), [24.0, 23.0, 24.0, np.nan])
    assert result.index[1] == pd.Timestamp("2026-03-28T23:00Z")
    assert read_metadata(result, "SERIES", required=True).unit() == "kWh"


def test_the_time_unit_of_a_rate_in_the_metadata_is_the_default():
    series = with_metadata(power(), "m³/h")

    result = main(timeseries=series, output_mode="per_period", interpolation="linear")["integrals"]

    np.testing.assert_array_equal(result.to_numpy(), [7.0, 6.5])
    assert read_metadata(result, "SERIES", required=True).unit() == "m³"


def test_without_time_unit_and_rate_the_time_unit_is_needed():
    with pytest.raises(ComponentInputValidationException, match="time unit of the values") as error:
        main(timeseries=power())
    assert error.value.extra_information == {"invalid_component_inputs": ["time_unit"]}


@pytest.mark.parametrize("period", ["hourly", "weekly"])
def test_running_integrals_start_again_daily_monthly_or_yearly(period):
    with pytest.raises(ComponentInputValidationException, match="per_period"):
        main(timeseries=power(), period=period, time_unit="h")


def test_with_max_gap_periods_with_longer_gaps_have_no_integral():
    # constant 1 kW, hourly over two days in UTC, but without 02:00 to 04:00 on the first day
    times = pd.date_range("2026-03-01T00:00Z", periods=48, freq="h")
    series = pd.Series(1.0, index=times.delete([2, 3, 4]))

    def daily_energy(max_gap):
        return main(timeseries=series, output_mode="per_period", time_unit="h", max_gap=max_gap)[
            "integrals"
        ].to_numpy()

    # the last value holds no time without max_gap, and up to the end of its day with it
    np.testing.assert_array_equal(daily_energy(None), [24.0, 23.0])
    np.testing.assert_array_equal(daily_energy("1h"), [np.nan, 24.0])


def test_empty_timeseries_gives_an_empty_result():
    result = main(timeseries=pd.Series(dtype="float64"), time_unit="h")["integrals"]

    assert len(result) == 0
    assert isinstance(result.index, pd.DatetimeIndex)
