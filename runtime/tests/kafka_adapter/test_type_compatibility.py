from unittest import mock

import pandas as pd
import pytest

from hetdesrun.adapters.exceptions import AdapterHandlingException
from hetdesrun.adapters.kafka import load_data
from hetdesrun.models.data_selection import FilteredSource


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("kafka_type", "value", "requested_type", "accepted"),
    [
        ("metadata(float)", 42.3, None, True),
        ("metadata(float)", 42.3, "metadata(float)", True),
        ("metadata(float)", 42.3, "metadata(numeric)", True),
        ("metadata(float)", 42.3, "metadata(any)", True),
        ("metadata(float)", 42.3, "metadata(int)", False),
        ("metadata(float)", 42.3, "metadata(string)", False),
        ("metadata(float)", 42.3, "timeseries(float)", False),
        ("timeseries(float)", pd.Series([1.2]), "timeseries(numeric)", True),
        ("timeseries(int)", pd.Series([1]), "timeseries(numeric)", True),
        ("timeseries(boolean)", pd.Series([True]), "timeseries(numeric)", False),
        ("timeseries(boolean)", pd.Series([True]), "timeseries(any)", True),
    ],
)
async def test_kafka_adapter_accepts_compatible_types(
    two_kafka_configs,
    kafka_type: str,
    value: object,
    requested_type: str | None,
    accepted: bool,
):
    with mock.patch(
        "hetdesrun.adapters.kafka.receive_kafka_message",
        new=mock.AsyncMock(return_value={None: value}),
    ):
        load = load_data(
            {
                "inp": FilteredSource(
                    ref_id="base",
                    ref_id_type="THINGNODE",
                    ref_key=f"test_kafka_config2_{kafka_type}",
                    type=requested_type,
                )
            },
            adapter_key="kafka",
        )
        if accepted:
            assert (await load)["inp"] is value
        else:
            with pytest.raises(AdapterHandlingException, match="Received wrong external type"):
                await load
