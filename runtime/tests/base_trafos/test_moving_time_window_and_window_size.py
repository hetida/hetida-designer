"""Day based window frequencies and spacings in moving time window components

Since pandas 3 days are calendar offsets instead of fixed 24 hour offsets, which made the moving
time window components fail for window frequencies like "1D". Infer Window Size took only the
seconds part of the median spacing and thus ignored whole days.
"""

import glob
import json
import warnings

import numpy as np
import pandas as pd
import pytest

from hetdesrun.component.load import import_func_from_code_wrapper

COMPONENTS_PATH = "transformations/components/"

MOVING_TIME_WINDOW_PATHS = sorted(
    glob.glob(COMPONENTS_PATH + "statistic/moving-time-window-me*.json")
)


def component_main(path: str):  # type: ignore[no-untyped-def]
    if path.endswith(".json"):
        with open(path) as f:
            code = json.load(f)["content"]
    else:
        with open(path) as f:
            code = f.read()
    return import_func_from_code_wrapper(code, "main")


def test_all_moving_time_window_revisions_are_covered() -> None:
    # mean and median, each in revisions 1.0.0 and 1.0.1
    assert len(MOVING_TIME_WINDOW_PATHS) == 4


@pytest.mark.parametrize("path", MOVING_TIME_WINDOW_PATHS)
@pytest.mark.parametrize(("days", "hours"), [("1D", "24h"), ("2D", "48h")], ids=["1 day", "2 days"])
@pytest.mark.parametrize("interval_type", ["left_closed", "closed"])
@pytest.mark.parametrize("label_position", ["left", "center"])
def test_moving_time_window_accepts_days_like_hours(
    path: str, days: str, hours: str, interval_type: str, label_position: str
) -> None:
    main = component_main(path)
    index = pd.date_range("2026-01-01 00:30", periods=24 * 10, freq="h", tz="UTC")
    timeseries = pd.Series(np.random.default_rng(0).normal(size=len(index)), index=index)

    def window_values(size_and_frequency: str) -> pd.Series:
        with warnings.catch_warnings():
            # e.g. pandas ignoring offset and origin when resampling with a Day frequency
            warnings.simplefilter("error", RuntimeWarning)
            result = main(
                timeseries=timeseries,
                window_size=size_and_frequency,
                window_frequency=size_and_frequency,
                frequency_offset="4min",
                interval_type=interval_type,
                label_position=label_position,
            )
        return next(iter(result.values()))

    from_days = window_values(days)

    assert len(from_days) > 0
    pd.testing.assert_series_equal(from_days, window_values(hours), check_freq=False)


@pytest.mark.parametrize(
    ("spacing", "expected"),
    [
        ("20min", "12000.0s"),  # unchanged for spacings below one day
        ("1D", "864000.0s"),
        ("1D 2h", "936000.0s"),
    ],
)
def test_infer_window_size_takes_whole_days_into_account(spacing: str, expected: str) -> None:
    main = component_main(
        COMPONENTS_PATH + "statistic/infer-window-size_100_4615ec0d-99bd-40ba-a88b-643dd28fa6e7.py"
    )
    index = pd.date_range("2026-01-01", periods=50, freq=pd.Timedelta(spacing), tz="UTC")

    result = main(
        series=pd.Series(1.0, index=index),
        min_num_desired_datapoints_in_window=10,
        buffer_factor=1.0,
    )

    assert result == {"frequency_string": expected}
