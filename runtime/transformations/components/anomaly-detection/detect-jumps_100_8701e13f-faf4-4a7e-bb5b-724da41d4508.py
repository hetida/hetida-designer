"""Documentation for Detect Jumps

# Detect Jumps

## Description
Marks jumps of a time series, i.e. sudden changes to a new level which persists, unlike spikes
which return to the old level.

## Inputs
- **timeseries** (Pandas Series):
    Numeric values with a datetime index.
- **method** (Enum, default value: "robust_zscore_on_diff"):
    How strong changes are found:
    - "robust_zscore_on_diff": changes between consecutive values which are unusually large
      compared to the typical changes (robust z-score with median and MAD). Recommended for most
      signals, also noisy ones with occasional spikes.
    - "threshold_on_derivative": unusually large changes per second, which takes irregular time
      between the values into account.
    - "absolute_change": changes of at least **min_jump_size** in the unit of the values.
- **threshold_factor** (Float, default value: 1.0):
    Factor for the automatically determined threshold of the first two methods: larger values,
    e.g. 1.25, only detect clearer jumps, smaller values, e.g. 0.8, also weaker ones. No effect for
    "absolute_change".
- **min_jump_size** (Float, default value: null):
    Smallest change of a jump for "absolute_change", where it is needed. No effect for the other
    methods.
- **min_distance_time** (String, default value: null):
    Minimum time between two jumps, e.g. "30min" or "2h". Of jumps closer together, the one with
    the largest change of the level is kept. null for twice the typical time between two values.
- **direction** (Enum, default value: "both"):
    Which jumps are marked: "both", "up" to a higher level or "down" to a lower level.
- **smoothing_before** (Boolean, default value: False):
    Whether each value is replaced by the median of the 5 values centered at it before the
    detection. This removes spikes and keeps jumps sharp, which helps for noisy signals.

## Outputs
- **jump_mask** (Pandas Series):
    Boolean series on the timestamps of **timeseries**, true at the value which starts a new level.

## Details
1. The changes between consecutive values are scored with the **method**. Changes across a gap of
   more than three times the typical time between two values are not scored, so that a jump is
   not inferred from a gap alone.
2. Changes with a score above the threshold are candidates.
3. A candidate is a jump if the median of the 5 values after it (the new level) differs from the
   median of up to 5 values before it (the old level) and from that of up to 10 values before it
   in the direction of the change, if its value is nearer to the new level than to the old one, if
   most of these 5 values stay near the new level and if the 5 values after them do not return to
   the old level. So spikes and short excursions are no jumps, while a step which first overshoots,
   e.g. 10, 25, 15, 15, ..., is.
4. Of jumps closer together than **min_distance_time** the one with the largest change of the
   level is kept, the first one of jumps with the same change.

Consequently a jump is only reported when 5 values after it are there, so jumps within the last 5
values or before a gap are not (yet) reported.

- The values are sorted by time, values with the same timestamp are replaced by their mean, and
  the mask has the same value at all of them. Missing values (NaN) are left out and are no
  jumps.
- An empty **timeseries** gives an empty result.

The mask has the metadata of the **timeseries** for boolean values, see
[metadata conventions](https://hetida.github.io/hetida-designer/user_guide/attached_metadata/).

## Examples
Hourly values with a jump from about 18 to 31 at 23:00. The change from 10 to 18 lies across a gap
of 7 hours and is therefore no jump:
```json
{
    "timeseries": {
        "2026-03-01T00:00:00Z": 10.0,
        "2026-03-01T01:00:00Z": 10.1,
        "2026-03-01T02:00:00Z": 10.0,
        "2026-03-01T03:00:00Z": 10.2,
        "2026-03-01T04:00:00Z": 10.1,
        "2026-03-01T05:00:00Z": 10.0,
        "2026-03-01T06:00:00Z": 10.2,
        "2026-03-01T07:00:00Z": 10.1,
        "2026-03-01T08:00:00Z": 10.0,
        "2026-03-01T15:00:00Z": 18.0,
        "2026-03-01T16:00:00Z": 18.1,
        "2026-03-01T17:00:00Z": 18.0,
        "2026-03-01T18:00:00Z": 18.2,
        "2026-03-01T19:00:00Z": 18.1,
        "2026-03-01T20:00:00Z": 18.0,
        "2026-03-01T21:00:00Z": 18.1,
        "2026-03-01T22:00:00Z": 18.0,
        "2026-03-01T23:00:00Z": 31.0,
        "2026-03-02T00:00:00Z": 31.2,
        "2026-03-02T01:00:00Z": 31.1,
        "2026-03-02T02:00:00Z": 31.0,
        "2026-03-02T03:00:00Z": 31.1,
        "2026-03-02T04:00:00Z": 31.0,
        "2026-03-02T05:00:00Z": 31.2
    },
    "method": "robust_zscore_on_diff"
}
```
gives a jump mask which is true only at 2026-03-01T23:00:00Z. With "absolute_change" and a
**min_jump_size** of 5.0 the result is the same.
"""

import numpy as np
import pandas as pd
from hdhelpers.metadata import read_metadata, set_metadata

from hdutils import ComponentInputValidationException

SMOOTHING_WINDOW = 5
# values after a candidate which show the new level, and values before it for the old level
PERSISTENCE_POINTS = 5
LOOKBACK_POINTS = 5
PERSISTENCE_TOLERANCE_FACTOR = 1.5
# changes across a gap of more than this times the typical time between values are not scored
MAX_ALLOWED_GAP_FACTOR = 3.0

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
    values = timeseries.astype("float64").sort_index(kind="stable")
    if not np.isfinite(values.dropna().to_numpy()).all():
        raise invalid_input("The values of timeseries must not be infinite", "timeseries")
    if not values.index.is_unique:
        values = values.groupby(level=0).mean()
    return values


def parse_min_distance_time(min_distance_time):
    if min_distance_time is None or min_distance_time.strip() == "":
        return None
    try:
        offset = pd.tseries.frequencies.to_offset(min_distance_time)
        if not isinstance(offset, pd.offsets.Tick | pd.offsets.Day):
            raise ValueError
        duration = pd.Timedelta(offset)
    except (TypeError, ValueError) as error:
        raise invalid_input(
            f'"{min_distance_time}" is no fixed duration like "30min" or "2h"',
            "min_distance_time",
        ) from error
    if duration <= pd.Timedelta(0):
        raise invalid_input("min_distance_time must be longer than zero", "min_distance_time")
    return duration


def spacings_in_seconds(index):
    """The time since the previous value, NaN for the first one"""
    return index.to_series().diff().dt.total_seconds().to_numpy()


def typical_spacing(index):
    """The median time between two values in seconds, None for less than two values"""
    spacings = spacings_in_seconds(index)
    positive = spacings[spacings > 0]
    return float(np.median(positive)) if len(positive) > 0 else None


def robust_auto_threshold(score):
    """The median plus 3.5 robust standard deviations of the scores"""
    valid = score.dropna()
    if valid.empty:
        return 0.0
    median = float(valid.median())
    sigma = 1.4826 * float((valid - median).abs().median())
    if sigma == 0.0 or np.isnan(sigma):
        iqr = float(valid.quantile(0.75) - valid.quantile(0.25))
        sigma = iqr / 1.349 if iqr > 0 else 0.0
    if sigma == 0.0 or np.isnan(sigma):
        # almost constant signals with rare large changes, the persistence check decides
        return max(median, float(valid.quantile(0.90)))
    return median + 3.5 * sigma


def scores_and_changes(values, method, threshold_factor, min_jump_size, across_gap):
    """The scores of the changes, the changes and the threshold of the scores"""
    changes = values.diff().mask(across_gap)
    if method == "absolute_change":
        return changes.abs(), changes, float(min_jump_size)
    if method == "threshold_on_derivative":
        spacings = pd.Series(spacings_in_seconds(values.index), index=values.index)
        changes = (changes / spacings.replace(0.0, np.nan)).replace([np.inf, -np.inf], np.nan)
        score = changes.abs()
    else:
        median = changes.median()
        scale = 1.4826 * (changes - median).abs().median()
        if scale == 0 or np.isnan(scale):
            scale = changes.std()
        if scale == 0 or np.isnan(scale):
            score = pd.Series(0.0, index=values.index)
        else:
            score = ((changes - median) / scale).abs()
    return score, changes, robust_auto_threshold(score) * threshold_factor


def persistent_jumps(candidates, values, across_gap, noise):
    """The positions of the candidates which start a new level and the changes of the level

    The old level is the median of the values just before a candidate. The median of more values
    before it has to differ from the new level as well, so that the end of a short excursion is no
    jump, and neither is a spike shortly after a jump.
    """
    gap_positions = np.flatnonzero(across_gap)
    jumps = {}
    for position in candidates:
        gaps_before = gap_positions[gap_positions <= position]
        gaps_after = gap_positions[gap_positions > position]
        first = gaps_before[-1] if len(gaps_before) > 0 else 0
        end = gaps_after[0] if len(gaps_after) > 0 else len(values)
        old = values.iloc[max(first, position - LOOKBACK_POINTS) : position].dropna()
        longer_old = values.iloc[max(first, position - 2 * LOOKBACK_POINTS) : position].dropna()
        new = values.iloc[position + 1 : min(end, position + 1 + PERSISTENCE_POINTS)].dropna()
        if len(old) == 0 or len(new) < PERSISTENCE_POINTS:
            continue
        old_level, new_level = float(old.median()), float(new.median())
        longer_old_level = float(longer_old.median())
        # the value at the candidate already belongs to the new level, not e.g. a change of the
        # noise just before a jump
        value = float(values.iloc[position])
        if abs(value - new_level) >= abs(value - old_level):
            continue
        # robust spread of the new level, at least the noise of the values, so that a spike among
        # them does not widen it
        spread = max(1.4826 * float((new - new_level).abs().median()), noise)
        tolerance = max(PERSISTENCE_TOLERANCE_FACTOR * spread, 1e-9)
        level_change = new_level - old_level
        longer_change = new_level - longer_old_level
        if (
            abs(level_change) <= tolerance
            or abs(longer_change) <= tolerance
            or np.sign(level_change) != np.sign(longer_change)
        ):
            continue
        # the new level is stable
        if ((new - new_level).abs() <= tolerance).mean() < 2 / 3:
            continue
        # and the values after it do not return to the old level
        later = values.iloc[
            position + 1 + PERSISTENCE_POINTS : min(end, position + 1 + 2 * PERSISTENCE_POINTS)
        ].dropna()
        if ((later - old_level).abs() <= tolerance).any():
            continue
        jumps[position] = level_change
    return jumps


def noise_of(values, across_gap):
    """Robust standard deviation of the noise of single values, estimated from their changes"""
    changes = values.diff().mask(across_gap).dropna()
    if len(changes) == 0:
        return 0.0
    return 1.4826 * float((changes - changes.median()).abs().median()) / np.sqrt(2)


def jump_positions(
    values, method, threshold_factor, min_jump_size, min_distance, direction, smoothing_before
):
    spacing = typical_spacing(values.index)
    if spacing is None:
        return []
    across_gap = spacings_in_seconds(values.index) > MAX_ALLOWED_GAP_FACTOR * spacing
    # the noise of the original values, smoothing makes the changes of the values smaller
    noise = noise_of(values, across_gap)
    if smoothing_before:
        values = values.rolling(window=SMOOTHING_WINDOW, min_periods=1, center=True).median()
    score, changes, threshold = scores_and_changes(
        values, method, threshold_factor, min_jump_size, across_gap
    )
    candidates = np.flatnonzero((score > threshold).to_numpy())
    jumps = {
        position: level_change
        for position, level_change in persistent_jumps(
            candidates, values, across_gap, noise
        ).items()
        # in the direction of the change of the candidate, e.g. not the overshoot of a step
        if np.sign(level_change) == np.sign(changes.iloc[position])
        and (
            direction == "both"
            or (direction == "up" and level_change > 0)
            or (direction == "down" and level_change < 0)
        )
    }
    if min_distance is None:
        min_distance = pd.Timedelta(seconds=2 * spacing)
    kept = []
    for position in sorted(jumps):
        if len(kept) == 0 or values.index[position] - values.index[kept[-1]] >= min_distance:
            kept.append(position)
        elif abs(jumps[position]) > abs(jumps[kept[-1]]):
            kept[-1] = position
    return kept


def with_metadata_of_mask(mask, timeseries):
    """The mask with the metadata of the timeseries for boolean values"""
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
        "method": {
            "data_type": "ENUM",
            "enum_values": ["robust_zscore_on_diff", "threshold_on_derivative", "absolute_change"],
            "default_value": "robust_zscore_on_diff",
        },
        "threshold_factor": {"data_type": "FLOAT", "default_value": 1.0},
        "min_jump_size": {"data_type": "FLOAT", "default_value": None},
        "min_distance_time": {"data_type": "STRING", "default_value": None},
        "direction": {
            "data_type": "ENUM",
            "enum_values": ["both", "up", "down"],
            "default_value": "both",
        },
        "smoothing_before": {"data_type": "BOOLEAN", "default_value": False},
    },
    "outputs": {
        "jump_mask": {"data_type": "SERIES"},
    },
    "name": "Detect Jumps",
    "category": "Anomaly Detection",
    "description": "Marks sudden changes of a time series to a new, persisting level",
    "version_tag": "1.0.0",
    "tags": ["base"],
    "id": "8701e13f-faf4-4a7e-bb5b-724da41d4508",
    "revision_group_id": "70ce7c79-ce2d-4ca2-81a1-80a0920b5bd8",
    "state": "RELEASED",
    "released_timestamp": "2026-12-14T12:00:00+00:00",
}

from hdutils import parse_default_value  # noqa: E402, F401


def main(
    *,
    timeseries,
    method="robust_zscore_on_diff",
    threshold_factor=1.0,
    min_jump_size=None,
    min_distance_time=None,
    direction="both",
    smoothing_before=False,
):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    # write your function code here.
    if threshold_factor is None or not threshold_factor > 0:
        raise invalid_input("threshold_factor must be greater than zero", "threshold_factor")
    if method == "absolute_change" and (min_jump_size is None or not min_jump_size > 0):
        raise invalid_input(
            'The method "absolute_change" needs a min_jump_size greater than zero',
            "min_jump_size",
        )
    min_distance = parse_min_distance_time(min_distance_time)
    if len(timeseries) == 0:
        mask = pd.Series(dtype="bool", index=pd.DatetimeIndex([], tz="UTC"))
        return {"jump_mask": with_metadata_of_mask(mask, timeseries)}

    # missing values are left out
    values = numeric_values(timeseries).dropna()
    positions = jump_positions(
        values, method, threshold_factor, min_jump_size, min_distance, direction, smoothing_before
    )
    mask = pd.Series(False, index=values.index)
    mask.iloc[positions] = True
    # in the order of the timeseries, at all timestamps, also duplicate ones and missing values
    mask = mask.reindex(timeseries.index, fill_value=False).astype("bool")
    return {"jump_mask": with_metadata_of_mask(mask, timeseries)}


TEST_WIRING_FROM_PY_FILE_IMPORT = {
    "input_wirings": [
        {
            "workflow_input_name": "timeseries",
            "filters": {
                "value": '{\n    "2026-03-01T00:00:00Z": 10.0,\n    "2026-03-01T01:00:00Z": 10.1,\n    "2026-03-01T02:00:00Z": 10.0,\n    "2026-03-01T03:00:00Z": 10.2,\n    "2026-03-01T04:00:00Z": 10.1,\n    "2026-03-01T05:00:00Z": 10.0,\n    "2026-03-01T06:00:00Z": 10.2,\n    "2026-03-01T07:00:00Z": 10.1,\n    "2026-03-01T08:00:00Z": 10.0,\n    "2026-03-01T15:00:00Z": 18.0,\n    "2026-03-01T16:00:00Z": 18.1,\n    "2026-03-01T17:00:00Z": 18.0,\n    "2026-03-01T18:00:00Z": 18.2,\n    "2026-03-01T19:00:00Z": 18.1,\n    "2026-03-01T20:00:00Z": 18.0,\n    "2026-03-01T21:00:00Z": 18.1,\n    "2026-03-01T22:00:00Z": 18.0,\n    "2026-03-01T23:00:00Z": 31.0,\n    "2026-03-02T00:00:00Z": 31.2,\n    "2026-03-02T01:00:00Z": 31.1,\n    "2026-03-02T02:00:00Z": 31.0,\n    "2026-03-02T03:00:00Z": 31.1,\n    "2026-03-02T04:00:00Z": 31.0,\n    "2026-03-02T05:00:00Z": 31.2\n}'
            },
        },
        {
            "workflow_input_name": "method",
            "use_default_value": True,
            "filters": {"value": "robust_zscore_on_diff"},
        },
        {
            "workflow_input_name": "threshold_factor",
            "use_default_value": True,
            "filters": {"value": "1.0"},
        },
        {
            "workflow_input_name": "min_jump_size",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "min_distance_time",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "direction",
            "use_default_value": True,
            "filters": {"value": "both"},
        },
        {
            "workflow_input_name": "smoothing_before",
            "use_default_value": True,
            "filters": {"value": "False"},
        },
    ]
}
RELEASE_WIRING = {
    "input_wirings": [
        {
            "workflow_input_name": "timeseries",
            "filters": {
                "value": '{\n    "2026-03-01T00:00:00Z": 10.0,\n    "2026-03-01T01:00:00Z": 10.1,\n    "2026-03-01T02:00:00Z": 10.0,\n    "2026-03-01T03:00:00Z": 10.2,\n    "2026-03-01T04:00:00Z": 10.1,\n    "2026-03-01T05:00:00Z": 10.0,\n    "2026-03-01T06:00:00Z": 10.2,\n    "2026-03-01T07:00:00Z": 10.1,\n    "2026-03-01T08:00:00Z": 10.0,\n    "2026-03-01T15:00:00Z": 18.0,\n    "2026-03-01T16:00:00Z": 18.1,\n    "2026-03-01T17:00:00Z": 18.0,\n    "2026-03-01T18:00:00Z": 18.2,\n    "2026-03-01T19:00:00Z": 18.1,\n    "2026-03-01T20:00:00Z": 18.0,\n    "2026-03-01T21:00:00Z": 18.1,\n    "2026-03-01T22:00:00Z": 18.0,\n    "2026-03-01T23:00:00Z": 31.0,\n    "2026-03-02T00:00:00Z": 31.2,\n    "2026-03-02T01:00:00Z": 31.1,\n    "2026-03-02T02:00:00Z": 31.0,\n    "2026-03-02T03:00:00Z": 31.1,\n    "2026-03-02T04:00:00Z": 31.0,\n    "2026-03-02T05:00:00Z": 31.2\n}'
            },
        },
        {
            "workflow_input_name": "method",
            "use_default_value": True,
            "filters": {"value": "robust_zscore_on_diff"},
        },
        {
            "workflow_input_name": "threshold_factor",
            "use_default_value": True,
            "filters": {"value": "1.0"},
        },
        {
            "workflow_input_name": "min_jump_size",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "min_distance_time",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "direction",
            "use_default_value": True,
            "filters": {"value": "both"},
        },
        {
            "workflow_input_name": "smoothing_before",
            "use_default_value": True,
            "filters": {"value": "False"},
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


def hourly(values):
    rng = np.random.default_rng(1)
    noisy = np.asarray(values, dtype="float64") + rng.uniform(-0.1, 0.1, len(values))
    return pd.Series(noisy, index=pd.date_range("2026-03-01T00:00Z", periods=len(values), freq="h"))


def jump_positions_of(timeseries, **inputs):
    mask = main(timeseries=timeseries, **inputs)["jump_mask"]
    assert mask.dtype == bool
    pd.testing.assert_index_equal(mask.index, timeseries.index)
    return list(np.flatnonzero(mask.to_numpy()))


def test_run_with_test_wiring():
    inputs = inputs_of_the_test_wiring()
    mask = main(**inputs)["jump_mask"]

    assert list(mask.index[mask.to_numpy()]) == [pd.Timestamp("2026-03-01T23:00:00Z")]


def test_example_of_the_documentation_with_absolute_change():
    inputs = inputs_of_the_test_wiring() | {"method": "absolute_change", "min_jump_size": 5.0}
    mask = main(**inputs)["jump_mask"]

    assert list(mask.index[mask.to_numpy()]) == [pd.Timestamp("2026-03-01T23:00:00Z")]


@pytest.mark.parametrize("method", ["robust_zscore_on_diff", "threshold_on_derivative"])
def test_steps_up_and_down(method):
    values = hourly([10] * 15 + [20] * 15 + [12] * 15)

    assert jump_positions_of(values, method=method) == [15, 30]
    assert jump_positions_of(values, method=method, direction="up") == [15]
    assert jump_positions_of(values, method=method, direction="down") == [30]


def test_spikes_and_short_excursions_are_no_jumps():
    spike = [10] * 15 + [25] + [10] * 15
    excursion = [10] * 15 + [20] * 3 + [10] * 15

    assert jump_positions_of(hourly(spike)) == []
    assert jump_positions_of(hourly(excursion)) == []


def test_a_step_overshooting_first_is_one_jump():
    values = hourly([10] * 15 + [25] + [15] * 15)

    assert jump_positions_of(values) == [15]
    assert jump_positions_of(values, direction="down") == []


def test_jumps_need_5_values_after_them():
    assert jump_positions_of(hourly([10] * 15 + [20] * 5)) == []
    assert jump_positions_of(hourly([10] * 15 + [20] * 6)) == [15]


def test_threshold_factor():
    # a clear and a weak step
    values = hourly([10] * 15 + [20] * 15 + [21.5] * 15)

    assert jump_positions_of(values) == [15, 30]
    assert jump_positions_of(values, threshold_factor=10.0) == [15]


@pytest.mark.parametrize(
    ("min_distance_time", "expected"), [(None, [15, 21]), ("", [15, 21]), ("8h", [21])]
)
def test_min_distance_time(min_distance_time, expected):
    # two jumps 6 hours apart, the second is stronger
    values = hourly([10] * 15 + [20] * 6 + [35] * 15)

    assert jump_positions_of(values, min_distance_time=min_distance_time) == expected


def test_missing_values_unsorted_and_duplicate_timestamps():
    values = hourly([10] * 15 + [20] * 15)
    values.iloc[[3, 20]] = np.nan
    shuffled = pd.concat([values.iloc[::-1], values.iloc[[15]]])

    mask = main(timeseries=shuffled)["jump_mask"]

    assert list(mask.index[mask.to_numpy()]) == [values.index[15], values.index[15]]


def test_empty_timeseries_gives_an_empty_mask():
    mask = main(timeseries=pd.Series(dtype="float64"))["jump_mask"]

    assert len(mask) == 0
    assert mask.dtype == bool


@pytest.mark.parametrize(
    ("inputs", "input_name"),
    [
        ({"method": "absolute_change"}, "min_jump_size"),
        ({"threshold_factor": 0.0}, "threshold_factor"),
        ({"min_distance_time": "1ME"}, "min_distance_time"),
    ],
)
def test_invalid_inputs(inputs, input_name):
    with pytest.raises(ComponentInputValidationException) as error:
        main(**(inputs_of_the_test_wiring() | inputs))
    assert error.value.extra_information == {"invalid_component_inputs": [input_name]}


def test_smoothing_removes_spikes_of_noisy_signals():
    rng = np.random.default_rng(3)
    level = np.repeat([0.0, 6.0, 1.0], 40)
    values = pd.Series(
        level + rng.normal(0, 1.5, len(level)),
        index=pd.date_range("2026-03-01T00:00Z", periods=len(level), freq="h"),
    )
    values.iloc[[10, 60, 100]] += 15.0

    positions = jump_positions_of(values, smoothing_before=True)

    assert len(positions) == 2
    assert abs(positions[0] - 40) <= 2
    assert abs(positions[1] - 80) <= 2
