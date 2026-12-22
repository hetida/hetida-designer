"""Source and sink classes for adapter data selection"""

from typing import Any, Literal

from pydantic import BaseModel, Field

from hdutils import DataType


class FilteredSource(BaseModel):
    ref_id: str | None = None
    ref_id_type: Literal["SOURCE", "SINK", "THINGNODE"] | None = None
    ref_key: str | None = None
    type: str | None = None  # noqa: A003
    io_data_type: DataType | None = Field(
        None,
        description=(
            "Data type of the workflow input the source is wired to. Adapters may use it,"
            " e.g. generic rest adapters infer an unset type from it."
        ),
    )

    # we must allow Any as filter value here, since InputWirings for Component Adapter
    # sinks need to get the actual value as Python object isntead of a str in order
    # to avoid unnecessary serializing/deserializing between trafo output and
    # component adapter sink execution.
    filters: dict[str, str | Any] = Field({}, description="actually set filters", examples=[{}])


class FilteredSink(BaseModel):
    ref_id: str | None = None
    ref_id_type: Literal["SOURCE", "SINK", "THINGNODE"] | None = None
    ref_key: str | None = None
    type: str | None = None  # ExternalType or will be set to DataType # noqa: A003
    io_data_type: DataType | None = Field(
        None,
        description=(
            "Data type of the workflow output the sink is wired to. Adapters may use it,"
            " e.g. generic rest adapters infer an unset type from it."
        ),
    )

    filters: dict[str, str] = Field({}, description="actually set filters", examples=[{}])
