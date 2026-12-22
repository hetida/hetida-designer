"""Documentation for Moving Window MAD Band Filter

# Moving Window MAD Band Filter

## Description
Detects outliers of a time series: values outside of a band around the median of a moving window,
whose width is a multiple of the median absolute deviation (MAD) in the window.

## Inputs
- **series** (Pandas Series):
    Numeric values with a datetime index.
- **window_size** (String, default value: null):
    Duration of the moving window centered at each value, e.g. "5h". null to infer it like the
    component "Infer Window Size" with a buffer factor of 1.4: the median time between two
    consecutive values in whole seconds times **min_num_datapoints_in_window** times 1.4.
- **min_num_datapoints_in_window** (Integer, default value: 10):
    Minimum number of values in a window to calculate its median and MAD. Values without a
    calculation are no outliers.
- **mad_scaling_factor** (Float, default value: 4.4478):
    The MADs are multiplied by this factor to get the half width of the band. 1.4826 makes them
    equivalent to the standard deviation for normally distributed values, so the default 4.4478 is
    a robust 3-sigma band.
- **min_band_width_factor** (Float, default value: 1.0):
    Minimum half width of the band as factor of the median of all scaled MADs, so that the band is
    not unrealistically narrow in very stable phases.
- **direction** (Enum, default value: "both"):
    Which values are outliers: "both" above and below the band, "high" only above, "low" only
    below.

## Outputs
- **band_filter_dataframe** (Pandas DataFrame):
    The values (column "values"), the median of their window ("band_center"), the half width of
    the band ("rolling_deviation") and the filter mask ("filter_mask"), e.g. for the component
    "Band Filter Plot".
- **filter_mask** (Pandas Series):
    True for the values to keep, false for outliers and missing values (NaN), e.g. for the
    component "Filter".
- **outlier_mask** (Pandas Series):
    True for the outliers.

## Details
For each value the median and the MAD of the values in the window of **window_size** centered at
it are calculated, if the window has at least **min_num_datapoints_in_window** values. The MAD is
the median of the absolute deviations of the values from their median. The scaled MADs which are
smaller than the median of all scaled MADs times **min_band_width_factor** are set to it. A value
is an outlier if its distance to the median of its window is larger than its scaled MAD, depending
on **direction**.

- The values are sorted by time, values with the same timestamp are replaced by their mean.
- Missing values (NaN) are left out for the calculation. They are no outliers, but are not kept
  by the filter mask either.
- Windows given in days, e.g. "1D", are 24 hours long.
- An empty **series** gives empty results.

This revision adds the inference of the window size, **direction**, **outlier_mask**, default
values, sorting and the handling of missing values. For values without them it gives the results
of revision 1.0.0 for the same inputs.

The masks have the metadata of the **series** for boolean values, see
[metadata conventions](https://hetida.github.io/hetida-designer/user_guide/attached_metadata/).

## Examples
The values of about every 21 minutes of the test wiring of this component with all inputs at their
default values: the inferred window size is "17486.0s" (20 minutes 49 seconds times 10 times 1.4),
and the outliers are
```json
{
    "outlier_mask": {
        "2022-01-01T03:28:09.000Z": true,
        "2022-01-01T05:53:52.000Z": true,
        "2022-01-01T11:06:07.000Z": true
    }
}
```
with all other values false.
"""

import numpy as np
import pandas as pd
from hdhelpers.metadata import read_metadata, set_metadata
from numba import njit

from hdutils import ComponentInputValidationException

# like the default of the component "Infer Window Size" in the example workflows
BUFFER_FACTOR = 1.4

# The fields of a metric and its value dimensions which describe the original values and how they
# were recorded, which do not apply to the masks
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


def median_absolute_deviation(data):
    return np.median(np.abs(data - np.median(data)))


@njit
def median_absolute_deviation_numba(data):
    return np.median(np.abs(data - np.median(data)))


def numeric_values(series):
    """The values sorted by time, with the mean for duplicate timestamps"""
    if not isinstance(series.index, pd.DatetimeIndex):
        raise invalid_input("The index of series must contain timestamps", "series")
    if not pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
        raise invalid_input("The values of series must be numeric", "series")
    values = series.astype("float64").sort_index(kind="stable")
    if not values.index.is_unique:
        values = values.groupby(level=0).mean()
    return values


def window_of(window_size, values, min_num_datapoints_in_window):
    """The window size given or inferred, see the documentation"""
    if window_size is None:
        median_spacing = values.index.to_series().diff().median()
        seconds = 0 if pd.isna(median_spacing) else int(median_spacing.total_seconds())
        if seconds <= 0:
            raise invalid_input(
                "The window size cannot be inferred, since the median time between two values of"
                " series is less than a second. Please give window_size.",
                "window_size",
            )
        # the string of "Infer Window Size", e.g. "17486.0s"
        return str(seconds * (min_num_datapoints_in_window * BUFFER_FACTOR)) + "s"
    try:
        offset = pd.tseries.frequencies.to_offset(window_size)
        if not isinstance(offset, pd.offsets.Tick | pd.offsets.Day):
            raise ValueError
        duration = pd.Timedelta(offset)
    except (TypeError, ValueError) as error:
        raise invalid_input(
            f'"{window_size}" is no fixed duration like "30min", "5h" or "1D"', "window_size"
        ) from error
    if duration <= pd.Timedelta(0):
        raise invalid_input("window_size must be longer than zero", "window_size")
    return duration


def band_filter(
    values, window, min_num_datapoints_in_window, mad_scaling_factor, min_band_width_factor
):
    """The band filter statistics of the values without missing ones, like in revision 1.0.0"""
    rolling = values.rolling(window=window, min_periods=min_num_datapoints_in_window, center=True)
    band_center = rolling.median()
    if len(values) < 10000:
        mad = rolling.apply(median_absolute_deviation, raw=True)
    else:
        mad = rolling.apply(median_absolute_deviation_numba, raw=True, engine="numba")
    rolling_deviation = mad_scaling_factor * mad
    calculated = rolling_deviation.dropna()
    if len(calculated) > 0:
        min_width = np.median(calculated) * min_band_width_factor
        rolling_deviation = rolling_deviation.where(~(rolling_deviation < min_width), min_width)
    return band_center, rolling_deviation


def outliers(values, band_center, rolling_deviation, direction):
    deviation = values - band_center
    if direction == "high":
        outside = deviation > rolling_deviation
    elif direction == "low":
        outside = deviation < -rolling_deviation
    else:
        outside = np.abs(deviation) > rolling_deviation
    # values without a calculation are no outliers
    return outside & band_center.notna()


def with_metadata_of_mask(mask, series):
    """The mask with the metadata of the series for boolean values"""
    meta = read_metadata(series, "SERIES")
    mask.attrs = dict(series.attrs)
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


def detect(
    series,
    window_size,
    min_num_datapoints_in_window,
    mad_scaling_factor,
    min_band_width_factor,
    direction,
):
    values = numeric_values(series)
    present = values.dropna()
    window = window_of(window_size, present, min_num_datapoints_in_window)
    band_center, rolling_deviation = band_filter(
        present, window, min_num_datapoints_in_window, mad_scaling_factor, min_band_width_factor
    )
    outlier_mask = outliers(present, band_center, rolling_deviation, direction)
    # missing values are no outliers, but are not kept by the filter mask
    outlier_mask = outlier_mask.reindex(values.index, fill_value=False)
    filter_mask = ~outlier_mask & values.notna()
    band_filter_dataframe = pd.DataFrame(
        {
            "values": values,
            "band_center": band_center.reindex(values.index),
            "rolling_deviation": rolling_deviation.reindex(values.index),
            "filter_mask": filter_mask,
        }
    )
    return band_filter_dataframe, filter_mask, outlier_mask


# ***** DO NOT EDIT LINES BELOW *****
# These lines may be overwritten if component details or inputs/outputs change.
COMPONENT_INFO = {
    "inputs": {
        "series": {"data_type": "SERIES"},
        "window_size": {"data_type": "STRING", "default_value": None},
        "min_num_datapoints_in_window": {"data_type": "INT", "default_value": 10},
        "mad_scaling_factor": {"data_type": "FLOAT", "default_value": 4.4478},
        "min_band_width_factor": {"data_type": "FLOAT", "default_value": 1.0},
        "direction": {
            "data_type": "ENUM",
            "enum_values": ["both", "high", "low"],
            "default_value": "both",
        },
    },
    "outputs": {
        "band_filter_dataframe": {"data_type": "DATAFRAME"},
        "filter_mask": {"data_type": "SERIES"},
        "outlier_mask": {"data_type": "SERIES"},
    },
    "name": "Moving Window MAD Band Filter",
    "category": "Filters",
    "description": "Detect outliers by moving window median absolute deviation (MAD) bandpass filter",  # noqa: E501
    "version_tag": "1.1.0",
    "tags": ["base"],
    "id": "1449552b-60b5-45aa-8e5b-09ba2418b143",
    "revision_group_id": "4cf6f5e7-e4de-4714-8929-5206c595a148",
    "state": "RELEASED",
    "released_timestamp": "2026-12-14T12:00:00+00:00",
}

from hdutils import parse_default_value  # noqa: E402, F401


def main(
    *,
    series,
    window_size=None,
    min_num_datapoints_in_window=10,
    mad_scaling_factor=4.4478,
    min_band_width_factor=1.0,
    direction="both",
):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    # write your function code here.
    if min_num_datapoints_in_window is None or min_num_datapoints_in_window < 1:
        raise invalid_input(
            "min_num_datapoints_in_window must be at least 1", "min_num_datapoints_in_window"
        )
    if len(series) == 0:
        empty_mask = pd.Series(dtype="bool", index=pd.DatetimeIndex([], tz="UTC"))
        band_filter_dataframe = pd.DataFrame(
            {
                "values": pd.Series(dtype="float64"),
                "band_center": pd.Series(dtype="float64"),
                "rolling_deviation": pd.Series(dtype="float64"),
                "filter_mask": pd.Series(dtype="bool"),
            },
            index=empty_mask.index,
        )
        return {
            "band_filter_dataframe": band_filter_dataframe,
            "filter_mask": with_metadata_of_mask(empty_mask.copy(), series),
            "outlier_mask": with_metadata_of_mask(empty_mask.copy(), series),
        }

    band_filter_dataframe, filter_mask, outlier_mask = detect(
        series,
        window_size,
        min_num_datapoints_in_window,
        mad_scaling_factor,
        min_band_width_factor,
        direction,
    )
    return {
        "band_filter_dataframe": band_filter_dataframe,
        "filter_mask": with_metadata_of_mask(filter_mask.rename("filter_mask"), series),
        "outlier_mask": with_metadata_of_mask(outlier_mask.rename("outlier_mask"), series),
    }


TEST_WIRING_FROM_PY_FILE_IMPORT = {
    "input_wirings": [
        {
            "workflow_input_name": "series",
            "filters": {
                "value": '{\n    "2022-01-01T00:00:00Z": 1.058,\n    "2022-01-01T00:20:48Z": 0.699,\n    "2022-01-01T00:41:37Z": 1.08,\n    "2022-01-01T01:02:26Z": 1.054,\n    "2022-01-01T01:23:15Z": 0.763,\n    "2022-01-01T01:44:04Z": 1.034,\n    "2022-01-01T02:04:53Z": 0.965,\n    "2022-01-01T02:25:42Z": 0.601,\n    "2022-01-01T02:46:31Z": 0.933,\n    "2022-01-01T03:07:20Z": 1.081,\n    "2022-01-01T03:28:09Z": 2.1,\n    "2022-01-01T03:48:58Z": 0.988,\n    "2022-01-01T04:09:47Z": 0.741,\n    "2022-01-01T04:30:36Z": 0.647,\n    "2022-01-01T04:51:25Z": 0.556,\n    "2022-01-01T05:12:14Z": 0.453,\n    "2022-01-01T05:33:03Z": 1.009,\n    "2022-01-01T05:53:52Z": 1.72,\n    "2022-01-01T06:14:41Z": 1.002,\n    "2022-01-01T06:56:19Z": 0.857,\n    "2022-01-01T07:17:08Z": 0.864,\n    "2022-01-01T07:37:57Z": 0.606,\n    "2022-01-01T07:58:46Z": 0.899,\n    "2022-01-01T08:40:24Z": 0.62,\n    "2022-01-01T10:03:40Z": 0.721,\n    "2022-01-01T10:24:29Z": 1.193,\n    "2022-01-01T10:45:18Z": 0.833,\n    "2022-01-01T11:06:07Z": 2.06,\n    "2022-01-01T11:26:56Z": 0.68,\n    "2022-01-01T11:47:45Z": 1.136,\n    "2022-01-01T12:08:34Z": 0.62,\n    "2022-01-01T12:29:23Z": 0.946,\n    "2022-01-01T12:50:12Z": 0.746,\n    "2022-01-01T13:11:01Z": 0.833,\n    "2022-01-01T13:31:50Z": 0.857,\n    "2022-01-01T14:13:28Z": 0.947,\n    "2022-01-01T14:34:17Z": 0.841,\n    "2022-01-01T14:55:06Z": 0.668,\n    "2022-01-01T15:15:55Z": 0.675,\n    "2022-01-01T15:36:44Z": 0.84,\n    "2022-01-01T15:57:33Z": 0.821,\n    "2022-01-01T16:18:22Z": 0.625,\n    "2022-01-01T16:39:11Z": 1.155,\n    "2022-01-01T17:00:00Z": 0.968\n}'
            },
        },
        {
            "workflow_input_name": "window_size",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "min_num_datapoints_in_window",
            "use_default_value": True,
            "filters": {"value": "10"},
        },
        {
            "workflow_input_name": "mad_scaling_factor",
            "use_default_value": True,
            "filters": {"value": "4.4478"},
        },
        {
            "workflow_input_name": "min_band_width_factor",
            "use_default_value": True,
            "filters": {"value": "1.0"},
        },
        {
            "workflow_input_name": "direction",
            "use_default_value": True,
            "filters": {"value": "both"},
        },
    ]
}
RELEASE_WIRING = {
    "input_wirings": [
        {
            "workflow_input_name": "series",
            "filters": {
                "value": '{\n    "2022-01-01T00:00:00Z": 1.058,\n    "2022-01-01T00:20:48Z": 0.699,\n    "2022-01-01T00:41:37Z": 1.08,\n    "2022-01-01T01:02:26Z": 1.054,\n    "2022-01-01T01:23:15Z": 0.763,\n    "2022-01-01T01:44:04Z": 1.034,\n    "2022-01-01T02:04:53Z": 0.965,\n    "2022-01-01T02:25:42Z": 0.601,\n    "2022-01-01T02:46:31Z": 0.933,\n    "2022-01-01T03:07:20Z": 1.081,\n    "2022-01-01T03:28:09Z": 2.1,\n    "2022-01-01T03:48:58Z": 0.988,\n    "2022-01-01T04:09:47Z": 0.741,\n    "2022-01-01T04:30:36Z": 0.647,\n    "2022-01-01T04:51:25Z": 0.556,\n    "2022-01-01T05:12:14Z": 0.453,\n    "2022-01-01T05:33:03Z": 1.009,\n    "2022-01-01T05:53:52Z": 1.72,\n    "2022-01-01T06:14:41Z": 1.002,\n    "2022-01-01T06:56:19Z": 0.857,\n    "2022-01-01T07:17:08Z": 0.864,\n    "2022-01-01T07:37:57Z": 0.606,\n    "2022-01-01T07:58:46Z": 0.899,\n    "2022-01-01T08:40:24Z": 0.62,\n    "2022-01-01T10:03:40Z": 0.721,\n    "2022-01-01T10:24:29Z": 1.193,\n    "2022-01-01T10:45:18Z": 0.833,\n    "2022-01-01T11:06:07Z": 2.06,\n    "2022-01-01T11:26:56Z": 0.68,\n    "2022-01-01T11:47:45Z": 1.136,\n    "2022-01-01T12:08:34Z": 0.62,\n    "2022-01-01T12:29:23Z": 0.946,\n    "2022-01-01T12:50:12Z": 0.746,\n    "2022-01-01T13:11:01Z": 0.833,\n    "2022-01-01T13:31:50Z": 0.857,\n    "2022-01-01T14:13:28Z": 0.947,\n    "2022-01-01T14:34:17Z": 0.841,\n    "2022-01-01T14:55:06Z": 0.668,\n    "2022-01-01T15:15:55Z": 0.675,\n    "2022-01-01T15:36:44Z": 0.84,\n    "2022-01-01T15:57:33Z": 0.821,\n    "2022-01-01T16:18:22Z": 0.625,\n    "2022-01-01T16:39:11Z": 1.155,\n    "2022-01-01T17:00:00Z": 0.968\n}'
            },
        },
        {
            "workflow_input_name": "window_size",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "min_num_datapoints_in_window",
            "use_default_value": True,
            "filters": {"value": "10"},
        },
        {
            "workflow_input_name": "mad_scaling_factor",
            "use_default_value": True,
            "filters": {"value": "4.4478"},
        },
        {
            "workflow_input_name": "min_band_width_factor",
            "use_default_value": True,
            "filters": {"value": "1.0"},
        },
        {
            "workflow_input_name": "direction",
            "use_default_value": True,
            "filters": {"value": "both"},
        },
    ]
}

# Unit tests, see https://hetida.github.io/hetida-designer/user_guide/component_writing/unit_testing/
# ruff: noqa: S101
import pytest  # noqa: E402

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


def outlier_times(outlier_mask):
    return [str(timestamp.time()) for timestamp in outlier_mask.index[outlier_mask.to_numpy()]]


def test_run_with_test_wiring():
    result = main(**inputs_of_the_test_wiring())

    assert outlier_times(result["outlier_mask"]) == ["03:28:09", "05:53:52", "11:06:07"]
    pd.testing.assert_series_equal(
        result["filter_mask"], ~result["outlier_mask"], check_names=False
    )
    assert list(result["band_filter_dataframe"].columns) == [
        "values",
        "band_center",
        "rolling_deviation",
        "filter_mask",
    ]


def test_the_inferred_window_size_is_that_of_infer_window_size():
    inputs = inputs_of_the_test_wiring()
    inferred = main(**inputs)
    given = main(**(inputs | {"window_size": "17486.0s"}))

    pd.testing.assert_frame_equal(inferred["band_filter_dataframe"], given["band_filter_dataframe"])


@pytest.mark.parametrize(
    ("direction", "expected"),
    [
        ("both", ["03:28:09", "05:53:52", "11:06:07"]),
        ("high", ["03:28:09", "05:53:52", "11:06:07"]),
    ],
)
def test_direction(direction, expected):
    result = main(**(inputs_of_the_test_wiring() | {"direction": direction}))

    assert outlier_times(result["outlier_mask"]) == expected


def test_low_outliers():
    inputs = inputs_of_the_test_wiring()
    mirrored = -inputs["series"]

    high = main(**(inputs | {"direction": "high"}))["outlier_mask"]
    low = main(**(inputs | {"series": mirrored, "direction": "low"}))["outlier_mask"]

    pd.testing.assert_series_equal(high, low)
    assert not main(**(inputs | {"direction": "low"}))["outlier_mask"].any()


def test_missing_values_are_left_out_and_not_kept():
    inputs = inputs_of_the_test_wiring()
    with_missing = inputs["series"].copy()
    with_missing.iloc[[5, 20]] = np.nan

    result = main(**(inputs | {"series": with_missing, "window_size": "17486.0s"}))
    expected = main(**(inputs | {"series": with_missing.dropna(), "window_size": "17486.0s"}))

    assert not result["filter_mask"].iloc[[5, 20]].any()
    assert not result["outlier_mask"].iloc[[5, 20]].any()
    pd.testing.assert_series_equal(
        result["outlier_mask"].drop(with_missing.index[[5, 20]]), expected["outlier_mask"]
    )


def test_unsorted_and_duplicate_timestamps():
    inputs = inputs_of_the_test_wiring()
    series = inputs["series"]
    shuffled_with_duplicate = pd.concat([series.iloc[::-1], series.iloc[:1]])

    result = main(**(inputs | {"series": shuffled_with_duplicate}))

    pd.testing.assert_series_equal(result["outlier_mask"], main(**inputs)["outlier_mask"])


def test_empty_series_gives_empty_results():
    result = main(series=pd.Series(dtype="float64"))

    assert len(result["outlier_mask"]) == 0
    assert len(result["filter_mask"]) == 0
    assert len(result["band_filter_dataframe"]) == 0


@pytest.mark.parametrize(("window_size", "message"), [("1ME", "fixed duration"), ("0min", "zero")])
def test_invalid_window_sizes(window_size, message):
    with pytest.raises(ComponentInputValidationException, match=message):
        main(**(inputs_of_the_test_wiring() | {"window_size": window_size}))
