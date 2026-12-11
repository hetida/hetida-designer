# Enum

The **ENUM** input type is a string from a fixed list of allowed values, e.g. the method of an aggregation (`"sum"`, `"mean"` or `"max"`) or the interval type of a resampling. Instead of a free text input which accepts any string, the user of a component or workflow chooses one of the allowed values, and only these values reach the component code.

ENUM is only available for inputs. In the component code, the value of an ENUM input is a plain Python string (`str`), so it can be compared like any string, e.g. `if method == "sum":`.

## Allowed values

The allowed values are defined together with the input, in the io dialog of a component: Choose the data type `ENUM` and enter each allowed value in the field "Allowed Values", confirming it with Enter. An ENUM input needs at least one allowed value. The allowed values must be unique and must not be empty or `null` (since `null` is the value `None` for optional inputs).

The order of the allowed values is the order in which they are offered for selection.

In the component code, the allowed values are part of the generated `COMPONENT_INFO` (see [Special / Generated Code Parts](../component_writing/special_parts.md)):

```python
COMPONENT_INFO = {
    "inputs": {
        "series": {"data_type": "SERIES"},
        "method": {
            "data_type": "ENUM",
            "enum_values": ["sum", "mean", "max"],
            "default_value": "mean",
        },
    },
    ...
}
```

Via the REST API, the allowed values are the field `enum_values` of an input in the `io_interface` of a transformation revision. It is only present for ENUM inputs.

## Default values, fixed inputs and manual input

The [default value](../default_values.md) of an optional ENUM input is selected from its allowed values, or `null` for `None`. Likewise, in workflows fixed (constant) values for ENUM inputs of operators, the manual input in the execution dialog and inputs exposed in a [dashboard](../dashboarding.md) are selected from the allowed values.

When executing via API, the value is provided as string, e.g. `"filters": {"value": "mean"}` for [direct provisioning](../../integration_guide/adapter_system/builtin_adapters/direct_provisioning.md).

## ENUM inputs in workflows

An ENUM input of an operator can be made an input of the workflow. This workflow input is an ENUM input as well, with the allowed values of the operator input. The allowed values are always taken from the operator input, i.e. ultimately from the transformation revision of the operator. They are passed on in the same way if the workflow is used as operator in another workflow.

If an operator is upgraded to a revision with other allowed values, the allowed values of the workflow input change accordingly. Default values of workflow inputs which are no longer allowed values are replaced by the default value of the operator input after the upgrade. That is its previous default value if it is still allowed (operator inputs generally keep their default values on upgrades), otherwise the default value of the new revision. Fixed values and manual inputs of the test wiring which are no longer allowed values are removed, so these inputs have to be set again.

The same applies if an input of type STRING becomes an ENUM input in the new revision, e.g. when a component which offered the choice of a method as free text gets a new revision with an ENUM input: The input keeps its links, fixed value and test wiring, and a workflow input for it becomes an ENUM input with the allowed values of the new revision. Conversely, an ENUM input which becomes a STRING input keeps them as well, and a workflow input for it becomes a STRING input.

Since there are no ENUM outputs, links into ENUM inputs of operators start at STRING or ANY outputs of other operators. Whether the value is one of the allowed values is checked when the workflow is executed.

There are no sources of type ENUM in adapters. ENUM inputs can be wired to STRING sources (e.g. metadata of type `metadata(str)`), whose values are checked during execution as well.

If a component with ENUM inputs is used as source or sink via the [component adapter](../../integration_guide/adapter_system/builtin_adapters/component_adapter.md), the filters for its ENUM inputs offer their allowed values for selection. Generic REST adapters can offer allowed values for their filters in the same way, see `enum_values` in the [adapter REST API](../../integration_guide/adapter_system/adapter_rest_api_interface.md).

## Checking values during execution

All values for ENUM inputs are checked during execution before the component code is run: manual inputs, values loaded from adapters, fixed values and values from STRING or ANY outputs of other operators. Default values are allowed values anyway, since only those can be saved. A value which is not one of the allowed values makes the execution fail with an error naming the allowed values, e.g.

```
'median' is not one of the allowed values: 'sum', 'mean', 'max'
```

For values coming from other operators, the error is a `ComponentInputValidationException` with the names of the affected inputs in `extra_information.invalid_component_inputs`.

`None` is let through as for other data types, i.e. as value of optional inputs or as value from another operator.

!!! note
    Transformation revisions with ENUM inputs cannot be imported into hetida designer versions without the ENUM data type.
