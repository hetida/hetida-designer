"""Generic Rest Adapter datatype representation and management

The generic rest adapter "types" differ from the types used in the designer.
"""

import json
import logging
from enum import Enum, StrEnum
from typing import Any

import pandas as pd
from pydantic import create_model

from hdutils import (
    DataType,
    ParsedAny,
    PydanticMultiTimeseriesPandasDataFrame,
    PydanticPandasDataFrame,
    PydanticPandasSeries,
    PydanticSingleTimeseriesPandasDataFrame,
    parse_obj_as_type,
)

logger = logging.getLogger(__name__)


def df_empty(
    col_to_dtype_map: dict[str, type | str],
    index: pd.Index | None = None,
    attrs: Any | None = None,
) -> pd.DataFrame:
    """Create empty Pandas DataFrame with columns of given dtypes"""
    df = pd.DataFrame(index=index)
    for c, d in col_to_dtype_map.items():
        df[c] = pd.Series(dtype=d)
    if attrs is None:
        attrs = {}
    df.attrs = attrs
    return df


class ValueDataType(StrEnum):
    """Represents an external value datatype"""

    INT = "int", int, int, "integer"
    FLOAT = "float", float, float
    NUMERIC = "numeric", float | int, float, "int|float"
    STRING = "string", str, str, "str"
    BOOLEAN = "boolean", bool, bool, "bool"
    ANY = "any", Any, object, "object"

    def __new__(cls, *values: Any) -> ValueDataType:
        obj = str.__new__(cls, values[0])  # type: ignore

        # first value is canonical value (e.g. what you get when calling ValueDataType.INT.value)
        obj._value_ = values[0]

        cls.parse_type: type  # for mypy # noqa: B032
        obj.parse_type = values[1]  # set parse_type to second tuple entry

        cls.pandas_value_type: type  # for mypy # noqa: B032
        obj.pandas_value_type = values[2]

        for other_value in values[3:]:
            # register other values in order to allow initializations ValueDataType("integer")
            # and ValueDataType("str") to work. This uses an internal attribute of Enum!

            cls._value2member_map_[other_value] = obj  # type: ignore

        obj._all_values = (values[0],) + values[2:]  # type: ignore
        return obj  # type:ignore

    def __repr__(self) -> str:
        return "<{}.{}: {}>".format(
            self.__class__.__name__,
            self._name_,
            ", ".join([repr(v) for v in self._all_values]),  # type: ignore
        )

    def parse_object(self, obj: Any) -> Any:
        """Parse a Python object using pydantic dynamic parsing

        For example ValueDataType.BOOLEAN.parse_object("yes") will return True.

        Raises pydantic.ValidationError if parsing fails.
        """
        DynamicallyParsedValue = create_model(  # type: ignore
            "DynamicallyParsedValue",
            value=(
                self.parse_type,
                ...,
            ),
        )

        if self is ValueDataType.ANY and isinstance(obj, str):
            # If we get a string for an ANY source we first try to handle it as a json string
            # and try to parse it using the stdlib json module.
            # Only if that does not work we take that str literally
            try:  # try to json-parse str
                parsed_json_obj = json.loads(obj)
            except json.JSONDecodeError as e:  # handle as actual string
                logger.info(
                    "Could not parse string received from metadata(any) as json. "
                    "Therefore we take it literally as a string object. "
                    "Exception was: %s.\nValue string was (first 250 chars): %s",
                    str(e),
                    obj[:250],
                )
                parsed_json_obj = obj
            return parsed_json_obj

        parsed_value = DynamicallyParsedValue(value=obj)
        return parsed_value.value  # type: ignore


class GeneralType(Enum):
    """General aspect / container type of a supported external type"""

    METADATA = "metadata"
    TIMESERIES = "timeseries"
    SERIES = "series"
    MULTITSFRAME = "multitsframe"
    SINGLETSFRAME = "singletsframe"
    DATAFRAME = "dataframe"
    PLOTLYJSON = "plotlyjson"


class ExternalType(StrEnum):
    METADATA_INT = "metadata(int)", "metadata(integer)"
    METADATA_FLOAT = "metadata(float)"
    METADATA_NUMERIC = "metadata(numeric)"
    METADATA_STR = "metadata(string)", "metadata(str)"
    METADATA_BOOLEAN = "metadata(boolean)", "metadata(bool)"
    METADATA_ANY = "metadata(any)"

    TIMESERIES_INT = "timeseries(int)", "timeseries(integer)"
    TIMESERIES_FLOAT = "timeseries(float)"
    TIMESERIES_NUMERIC = "timeseries(numeric)"
    TIMESERIES_STR = "timeseries(string)", "timeseries(str)"
    TIMESERIES_BOOLEAN = "timeseries(boolean)", "timeseries(bool)"
    TIMESERIES_ANY = "timeseries(any)", "timeseries(object)"

    SERIES_INT = "series(int)", "series(integer)"
    SERIES_FLOAT = "series(float)"
    SERIES_NUMERIC = "series(numeric)"
    SERIES_STR = "series(string)", "series(str)"
    SERIES_BOOLEAN = "series(boolean)", "series(bool)"
    SERIES_ANY = "series(any)", "series(object)"

    MULTITSFRAME = "multitsframe"

    SINGLETSFRAME = "singletsframe"

    DATAFRAME = "dataframe"

    PLOTLYJSON = "plotlyjson"

    def __new__(cls, *values: Any) -> ExternalType:
        obj = str.__new__(cls, values[0])  # type: ignore

        # first value is canonical value
        obj._value_ = values[0]

        cls.general_type: GeneralType  # for mypy # noqa: B032
        cls.value_datatype: ValueDataType | None  # for mypy # noqa: B032

        cls.store_value_datatypes(obj)
        cls.store_general_type(obj)

        for other_value in values[1:]:
            cls._value2member_map_[other_value] = obj  # type: ignore
        obj._all_values = values  # type: ignore
        return obj  # type: ignore

    def __repr__(self) -> str:
        return "<{}.{}: {}>".format(
            self.__class__.__name__,
            self._name_,
            ", ".join([repr(v) for v in self._all_values]),  # type: ignore
        )

    @classmethod
    def store_value_datatypes(cls, member: ExternalType) -> None:
        """Use the first value string to obtain the ValueDataType of values

        Stores this ValueDataType on the member attribute "value_datatype".
        Will be set to None if value_datatype can be determined.
        """

        if member._value_.endswith("(string)"):
            member.value_datatype = ValueDataType.STRING
        elif member._value_.endswith("(float)"):
            member.value_datatype = ValueDataType.FLOAT
        elif member._value_.endswith("(int)"):
            member.value_datatype = ValueDataType.INT
        elif member._value_.endswith("(boolean)"):
            member.value_datatype = ValueDataType.BOOLEAN
        elif member._value_.endswith("(numeric)"):
            member.value_datatype = ValueDataType.NUMERIC
        elif member._value_.endswith("(any)"):
            member.value_datatype = ValueDataType.ANY
        else:
            member.value_datatype = None

    @classmethod
    def store_general_type(cls, member: ExternalType) -> None:
        general_type_str = member.value.split("(", 1)[0]
        member.general_type = GeneralType(general_type_str)

    def accepts(self, provided_type: ExternalType) -> bool:
        """Whether data of the provided type fits a wiring requesting this type

        The general type must be the same. Then numeric accepts int and float values,
        any accepts values of every value datatype, the other value datatypes only themselves.
        """
        if self is provided_type:
            return True
        if self.general_type is not provided_type.general_type:
            return False
        if self.value_datatype is ValueDataType.ANY:
            return True
        return self.value_datatype is ValueDataType.NUMERIC and provided_type.value_datatype in (
            ValueDataType.INT,
            ValueDataType.FLOAT,
        )


external_type_to_pydantic_type: dict[ExternalType, type] = {
    ExternalType.METADATA_INT: int,
    ExternalType.METADATA_FLOAT: float,
    ExternalType.METADATA_NUMERIC: float,
    ExternalType.METADATA_STR: str,
    ExternalType.METADATA_BOOLEAN: bool,
    ExternalType.METADATA_ANY: ParsedAny,
    ExternalType.TIMESERIES_INT: PydanticPandasSeries,
    ExternalType.TIMESERIES_FLOAT: PydanticPandasSeries,
    ExternalType.TIMESERIES_NUMERIC: PydanticPandasSeries,
    ExternalType.TIMESERIES_STR: PydanticPandasSeries,
    ExternalType.TIMESERIES_BOOLEAN: PydanticPandasSeries,
    ExternalType.TIMESERIES_ANY: PydanticPandasSeries,
    ExternalType.SERIES_INT: PydanticPandasSeries,
    ExternalType.SERIES_FLOAT: PydanticPandasSeries,
    ExternalType.SERIES_NUMERIC: PydanticPandasSeries,
    ExternalType.SERIES_STR: PydanticPandasSeries,
    ExternalType.SERIES_BOOLEAN: PydanticPandasSeries,
    ExternalType.SERIES_ANY: PydanticPandasSeries,
    ExternalType.MULTITSFRAME: PydanticMultiTimeseriesPandasDataFrame,
    ExternalType.SINGLETSFRAME: PydanticSingleTimeseriesPandasDataFrame,
    ExternalType.DATAFRAME: PydanticPandasDataFrame,
    ExternalType.PLOTLYJSON: dict,
}

external_type_to_datatype: dict[ExternalType, DataType] = {
    ExternalType.METADATA_INT: DataType.Integer,
    ExternalType.METADATA_FLOAT: DataType.Float,
    ExternalType.METADATA_NUMERIC: DataType.Float,
    ExternalType.METADATA_STR: DataType.String,
    ExternalType.METADATA_BOOLEAN: DataType.Boolean,
    ExternalType.METADATA_ANY: DataType.Any,
    ExternalType.TIMESERIES_INT: DataType.Series,
    ExternalType.TIMESERIES_FLOAT: DataType.Series,
    ExternalType.TIMESERIES_NUMERIC: DataType.Series,
    ExternalType.TIMESERIES_STR: DataType.Series,
    ExternalType.TIMESERIES_BOOLEAN: DataType.Series,
    ExternalType.TIMESERIES_ANY: DataType.Series,
    ExternalType.SERIES_INT: DataType.Series,
    ExternalType.SERIES_FLOAT: DataType.Series,
    ExternalType.SERIES_NUMERIC: DataType.Series,
    ExternalType.SERIES_STR: DataType.Series,
    ExternalType.SERIES_BOOLEAN: DataType.Series,
    ExternalType.SERIES_ANY: DataType.Series,
    ExternalType.MULTITSFRAME: DataType.MultiTSFrame,
    ExternalType.SINGLETSFRAME: DataType.SingleTSFrame,
    ExternalType.DATAFRAME: DataType.DataFrame,
    ExternalType.PLOTLYJSON: DataType.PlotlyJson,
}


def to_correct_obj(obj: Any, external_type: ExternalType | None) -> Any:
    if obj is None:
        return None
    if external_type is None:
        return obj
    return parse_obj_as_type(obj, external_type_to_pydantic_type[external_type])


# The types of generic rest adapter wirings inferred from the data types of the workflow inputs
# and outputs, if the wirings do not provide them (e.g. uri wirings). These are the types the
# wiring dialog offers for these data types. ANY only works for metadata. For a SERIES output,
# the value datatype is taken from the series sent instead, see infer_timeseries_type_of_series.
inferred_metadata_type_by_datatype: dict[DataType, ExternalType] = {
    DataType.Integer: ExternalType.METADATA_INT,
    DataType.Float: ExternalType.METADATA_FLOAT,
    DataType.String: ExternalType.METADATA_STR,
    DataType.Boolean: ExternalType.METADATA_BOOLEAN,
    DataType.Enum: ExternalType.METADATA_STR,
    DataType.Any: ExternalType.METADATA_ANY,
}

inferred_non_metadata_type_by_datatype: dict[DataType, ExternalType] = {
    DataType.Series: ExternalType.TIMESERIES_NUMERIC,
    DataType.DataFrame: ExternalType.DATAFRAME,
    DataType.MultiTSFrame: ExternalType.MULTITSFRAME,
    DataType.SingleTSFrame: ExternalType.SINGLETSFRAME,
}


def infer_external_type(data_type: DataType, *, metadata: bool) -> ExternalType | None:
    """Infer the type of a generic rest adapter wiring from the data type of its input or output

    metadata tells whether the wiring refers to a metadatum, i.e. has a ref_key.

    Returns None if the type cannot be inferred, e.g. for ANY without ref_key or for
    a SERIES with ref_key.
    """
    if metadata:
        return inferred_metadata_type_by_datatype.get(data_type)
    return inferred_non_metadata_type_by_datatype.get(data_type)


def infer_timeseries_type_of_series(series: Any) -> ExternalType | None:
    """Infer the timeseries type fitting the value dtype of a series

    Returns None if there is none, e.g. for an object dtype series of mixed values.
    """
    if not isinstance(series, pd.Series):
        return None
    if pd.api.types.is_bool_dtype(series):
        return ExternalType.TIMESERIES_BOOLEAN
    if pd.api.types.is_integer_dtype(series):
        return ExternalType.TIMESERIES_INT
    if pd.api.types.is_float_dtype(series):
        return ExternalType.TIMESERIES_FLOAT
    if pd.api.types.is_string_dtype(series):
        return ExternalType.TIMESERIES_STR
    return None
