from keyword import iskeyword
from typing import Any, Protocol, TypeVar

from hetdesrun.datatypes import DataType


class NamedEntity(Protocol):
    name: str


class OptionallyNamedEntity(Protocol):
    name: str | None


def valid_python_identifier(cls: Any, name: str) -> str:  # noqa: ARG001
    if name.isidentifier() and not iskeyword(name):
        return name
    raise ValueError(f"{name} is not a valid Python identifier")


T = TypeVar("T", bound=NamedEntity | OptionallyNamedEntity)


def names_unique(cls: Any, inputs_or_outputs: list[T]) -> list[T]:  # noqa: ARG001,UP047
    if any(io.name is None for io in inputs_or_outputs):
        raise ValueError("uniqueness of names can only be checked if name is not None")
    if len({io.name for io in inputs_or_outputs}) == len(inputs_or_outputs):
        return inputs_or_outputs
    raise ValueError("duplicates in names not allowed.")


def valid_enum_values(enum_values: list[str] | None) -> list[str] | None:
    """Check the allowed values of an ENUM input

    They must be a non-empty list of unique non-empty strings. "null" is not allowed, since
    for optional inputs it is interpreted as None.
    """
    if enum_values is None:
        return None
    if len(enum_values) == 0:
        raise ValueError("The list of allowed values of an ENUM input must not be empty.")
    if "" in enum_values:
        raise ValueError("The allowed values of an ENUM input must not be empty strings.")
    if "null" in enum_values:
        raise ValueError(
            'The allowed values of an ENUM input must not contain "null",'
            " since it is interpreted as None for optional inputs."
        )
    if len(set(enum_values)) != len(enum_values):
        raise ValueError("The allowed values of an ENUM input must be unique.")
    return enum_values


def check_enum_values_fit_data_type(
    data_type: DataType, enum_values: list[str] | None, required_for_enum: bool = True
) -> None:
    """Check that allowed values are given exactly for ENUM inputs

    With required_for_enum=False, ENUM inputs may come without allowed values, e.g. if they
    are derived later from somewhere else.
    """
    if data_type is not DataType.Enum and enum_values is not None:
        raise ValueError(
            f"Allowed values (enum_values) can only be set for ENUM inputs, not for {data_type}."
        )
    if required_for_enum and data_type is DataType.Enum and enum_values is None:
        raise ValueError("ENUM inputs require a list of allowed values (enum_values).")


def check_data_type_allowed_for_output(data_type: DataType) -> DataType:
    if data_type is DataType.Enum:
        raise ValueError("The data type ENUM is only available for inputs, not for outputs.")
    return data_type


def enum_value_valid(value: Any, enum_values: list[str] | None, nullable: bool) -> bool:
    """Whether a value (e.g. a default or constant value) is a valid value of an ENUM input

    If nullable, None and "null" (which is parsed as None) are valid as well.
    Without known allowed values every value is considered valid. Values of other types than
    str are never allowed values. They are not compared with the allowed values at all, since
    comparing e.g. a pandas Series yields no single truth value.
    """
    if enum_values is None:
        return True
    if nullable and (value is None or (isinstance(value, str) and value == "null")):
        return True
    return isinstance(value, str) and value in enum_values


def link_data_types_compatible(start_data_type: DataType, end_data_type: DataType) -> bool:
    """Whether a link may connect a connector of start_data_type to one of end_data_type

    The data types must be the same, except if at least one of them is ANY. Additionally,
    STRING outputs may be linked to ENUM inputs. Whether the actual value is one of the
    allowed values of the ENUM input is checked during execution.
    """
    return (
        start_data_type == end_data_type  # noqa: PLR1714
        or start_data_type == DataType.Any
        or end_data_type == DataType.Any
        or (start_data_type == DataType.String and end_data_type == DataType.Enum)
    )
