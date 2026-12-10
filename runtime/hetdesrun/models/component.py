from typing import Any, Self
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from hetdesrun.datatypes import DataType
from hetdesrun.models.base import AbstractNode
from hetdesrun.models.util import (
    check_data_type_allowed_for_output,
    check_enum_values_fit_data_type,
    names_unique,
    valid_enum_values,
    valid_python_identifier,
)


class UnnamedInput(BaseModel):
    """Base class for representing an input of a Component or a Workflow

    Note that this base class has no name attribute, since name can be null for
    workflow inputs which are constant, while name is mandatory for component inputs
    since there the name is the mean through which the input is mapped to a function parameter.
    """

    id: UUID  # noqa: A003
    type: DataType = Field(  # noqa: A003
        ...,
        description="one of " + ", ".join(['"' + x + '"' for x in list(DataType)]),
        examples=[DataType.Float],
    )
    enum_values: list[str] | None = Field(
        None,
        description="The allowed values of an input of type ENUM. Must be set exactly for ENUM.",
        examples=[["sum", "mean"]],
        # not serialized for all other data types, so their serialization stays unchanged
        exclude_if=lambda enum_values: enum_values is None,
    )

    @field_validator("enum_values")
    @classmethod
    def enum_values_valid(cls, enum_values: list[str] | None) -> list[str] | None:
        return valid_enum_values(enum_values)

    @model_validator(mode="after")
    def enum_values_fit_type(self) -> Self:
        check_enum_values_fit_data_type(self.type, self.enum_values)
        return self


class ComponentInput(UnnamedInput):
    """Component Input

    Represents an input of a Component.
    """

    name: str = Field(..., examples=["x"], description="must be a valid Python identifier")
    default: bool = Field(False, description="Whether this input has a default value")
    default_value: Any = Field(
        None,
        description=("The default value for this input if default is True."),
    )

    @field_validator("name")
    @classmethod
    def name_valid_python_identifier(cls, name: str) -> str:
        return valid_python_identifier(cls, name)


class ComponentOutput(BaseModel):
    id: UUID  # noqa: A003

    name: str = Field(..., examples=["z"], description="must be a valid Python identifier")
    type: DataType = Field(  # noqa: A003
        ...,
        description="one of "
        + ", ".join(['"' + x + '"' for x in list(DataType) if x is not DataType.Enum]),
        examples=[DataType.Integer],
    )

    @field_validator("type")
    @classmethod
    def type_allowed_for_output(cls, data_type: DataType) -> DataType:
        return check_data_type_allowed_for_output(data_type)

    @field_validator("name")
    @classmethod
    def name_valid_python_identifier(cls, name: str) -> str:
        return valid_python_identifier(cls, name)


class ComponentRevision(BaseModel):
    """Runtime representation of a component revision"""

    uuid: UUID
    name: str | None = Field(None, description="component name")
    tag: str
    code_module_uuid: UUID = Field(
        ...,
        description=(
            "Reference to the code module in which the components entrypoint function can be found."
        ),
    )
    function_name: str = Field(
        ...,
        examples=["main"],
        title="Entry point function name",
        description="The name of the function in the provided code module"
        "which is the entrypoint for this component",
    )

    inputs: list[ComponentInput]
    outputs: list[ComponentOutput]

    @field_validator("function_name")
    @classmethod
    def function_name_valid_python_identifier(cls, function_name: str) -> str:
        return valid_python_identifier(cls, function_name)

    @field_validator("inputs")
    @classmethod
    def input_names_unique(cls, inputs: list[ComponentInput]) -> list[ComponentInput]:
        return names_unique(cls, inputs)

    @field_validator("outputs")
    @classmethod
    def output_names_unique(cls, outputs: list[ComponentOutput]) -> list[ComponentOutput]:
        return names_unique(cls, outputs)


class ComponentNode(AbstractNode):
    component_uuid: str  # ref to the component
    name: str | None = Field(None, description="component node name")
