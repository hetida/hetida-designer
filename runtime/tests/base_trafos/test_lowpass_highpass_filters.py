"""Lowpass and Highpass Filter 1.0.2 with unsorted, duplicate, empty and short inputs and metadata

Improvements of the Frequency Filter of pull request #270, changed in place.
"""

import numpy as np
import pandas as pd
import pytest

from hdutils import ComponentInputValidationException
from hetdesrun.component.load import import_func_from_code_wrapper

FILTER_PATHS = [
    "transformations/components/filters/lowpass-filter_102_7372a2fd-ff94-44ca-90ea-ab5372da953c.py",
    "transformations/components/filters/highpass-filter_102_d8f129cc-54c2-415b-b2e6-f83a9a05458d.py",
]


def component_main(path: str):  # type: ignore[no-untyped-def]
    with open(path) as f:
        return import_func_from_code_wrapper(f.read(), "main")


def signal() -> pd.Series:
    index = pd.date_range("2026-01-01", periods=50, freq="100ms", tz="UTC")
    values = np.sin(np.arange(50) / 3) + np.sin(np.arange(50) * 2)
    series = pd.Series(values, index=index, name="vibration")
    series.attrs = {"note": "kept"}
    return series


@pytest.mark.parametrize("path", FILTER_PATHS)
def test_unsorted_and_duplicate_timestamps_are_sorted_and_averaged(path: str) -> None:
    main = component_main(path)
    sorted_unique = signal()
    shuffled = sorted_unique.sample(frac=1, random_state=3)
    # a duplicate of the first timestamp, the mean of both is its value
    duplicate = pd.Series(
        [2 * sorted_unique.iloc[0]], index=sorted_unique.index[:1], name=sorted_unique.name
    )
    with_duplicate = pd.concat([shuffled, duplicate, pd.Series([0.0], index=duplicate.index)])
    with_duplicate.name = sorted_unique.name

    result = main(data=with_duplicate, cutoff_frequency=1.0)["filtered"]
    expected = main(data=sorted_unique, cutoff_frequency=1.0)["filtered"]

    pd.testing.assert_series_equal(result, expected, check_freq=False)


@pytest.mark.parametrize("path", FILTER_PATHS)
def test_name_and_metadata_are_kept(path: str) -> None:
    result = component_main(path)(data=signal(), cutoff_frequency=1.0)["filtered"]

    assert result.name == "vibration"
    assert result.attrs == {"note": "kept"}


@pytest.mark.parametrize("path", FILTER_PATHS)
def test_empty_data_gives_an_empty_result(path: str) -> None:
    result = component_main(path)(data=pd.Series(dtype="float64"), cutoff_frequency=1.0)["filtered"]

    assert len(result) == 0


@pytest.mark.parametrize("path", FILTER_PATHS)
def test_too_short_data_for_forward_backward_filtering(path: str) -> None:
    main = component_main(path)
    short = signal().iloc[:12]

    with pytest.raises(ComponentInputValidationException, match="more than 12 values"):
        main(data=short, cutoff_frequency=1.0, order=3)
    # possible with a lower order or without filtering backward
    assert len(main(data=short, cutoff_frequency=1.0, order=1)["filtered"]) == 12
    assert (
        len(main(data=short, cutoff_frequency=1.0, order=3, forward_backward=False)["filtered"])
        == 12
    )
