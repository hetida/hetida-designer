# Writing workflows

A workflow is a directed acyclic graph of operators. Each operator is a (released or draft)
component or workflow. Links pass the output of one operator to the input of another. Operator
inputs which are not linked to another operator become workflow inputs (or get a constant value),
operator outputs which are not linked become workflow outputs.

Workflows are read and written as complete JSON: get_transformation (format "json"), change the
`content`, update_transformation with `transformation`. create_transformation creates a new one
(`"type": "WORKFLOW"`, `"content": {}` for an empty one). The backend validates and returns errors
verbatim; read the "backend changed" notes of the result: invalid links and workflow
inputs/outputs are removed there, not reported as errors.

## Building it

1. Find the transformations to use (search_transformations; prefer released ones, never deprecated
   ones).
2. For each, get_operator_template(transformation_id, x, y): it returns the operator entry and, per
   input and output, ready workflow input/output/constant entries with their links. All ids fit
   together; take what you need.
3. Add links between operators: start = an output of one operator, end = an input of another.
4. For every operator input without a link: either a named workflow input with a link from it, or a
   constant with a link from it. For every operator output without a link: a named workflow output
   with a link to it.
5. Store it and read the notes. The io_interface of a workflow is derived from its inputs and
   outputs; it may be sent empty.

## The content

```json
{
  "operators": [<operator>, ...],
  "links": [<link>, ...],
  "inputs": [<workflow input>, ...],
  "outputs": [<workflow output>, ...],
  "constants": [<constant>, ...]
}
```

**Operator**: `id` (new UUID, unique in the workflow), `transformation_id`, `revision_group_id`,
`name`, `type`, `state`, `version_tag` (of the transformation), `inputs` and `outputs`: copies of the
transformation's io_interface inputs/outputs **with the same ids**, each with
`"position": {"x": 0, "y": 0}`; inputs additionally `"exposed"`: always true for REQUIRED inputs,
for OPTIONAL inputs true only if the input is wired (otherwise the operator uses its default).
`position`: the operator's position. Several operators of the same transformation get names with
" (2)", " (3)", DRAFT operators the prefix "(DRAFT) " (the backend adjusts names).

**Link** between operators:
```json
{"id": "<uuid>",
 "start": {"operator": "<operator id>", "connector": {"id": "<output id>", "name": "<output name>", "data_type": "SERIES", "position": {"x": 0, "y": 0}}},
 "end": {"operator": "<operator id>", "connector": {"id": "<input id>", "name": "<input name>", "data_type": "SERIES", "position": {"x": 0, "y": 0}}},
 "path": []}
```
Data types must match, or one side is ANY, or a STRING output goes to an ENUM input. At most one link
ends at an operator input; links must not form cycles.

**Workflow input** (a named input of the workflow, linked to one operator input):
```json
{"id": "<new uuid>", "name": "series", "data_type": "SERIES", "type": "REQUIRED",
 "operator_id": "<operator id>", "connector_id": "<operator input id>",
 "operator_name": "<operator name>", "connector_name": "<operator input name>",
 "position": {"x": <operator x - 250>, "y": <operator y + 60 + 30 * input row>}}
```
plus a link from it: `"start": {"connector": {"id": "<workflow input id>", "name": "series",
"data_type": "SERIES", "position": <same position>}}` (no "operator"), `"end"`: the operator input
as above. OPTIONAL workflow inputs have `"type": "OPTIONAL"` and `"value"` (the default),
ENUM ones `"enum_values"`.

**Constant** (a fixed value for an operator input): like a workflow input but without `name` and
`type`, with `"value": "<value as string, as in a wiring>"`, and a link from it whose start
connector has the constant's id and no name.

**Workflow output** (linked from one operator output):
```json
{"id": "<new uuid>", "name": "result", "data_type": "SERIES",
 "operator_id": "<operator id>", "connector_id": "<operator output id>",
 "operator_name": "...", "connector_name": "...",
 "position": {"x": <operator x + 450>, "y": <operator y + 60 + 30 * output row>}}
```
plus a link from the operator output (`"start"` with "operator") to it (`"end"`: `{"connector":
{"id": "<workflow output id>", "name": "result", "data_type": "SERIES", "position": <same>}}`).

Names of workflow inputs and outputs must be unique and valid Python identifiers. A workflow input
whose link is missing or does not match is removed by the backend, and an unnamed workflow input is
added for every operator input without link or constant (likewise for outputs); such unnamed ones
must get a name and link before the workflow can be released.

## Layout

Place the operators from left to right along the links: x = 0, 500, 1000, ... per step of the data
flow, operators of the same step below each other with a y distance of about 150 plus 30 per input.
Workflow inputs go 250 left of their operator, outputs 450 right of it (as the templates do).
After structural changes, the user can tidy the layout with the "Auto layout" button of the workflow
editor.

## Test wiring and execution

The test wiring of a workflow names its workflow inputs and outputs (get_guide("wiring")). Run it
with execute. Errors name the failing operator.

## Releasing

A workflow can only be released when it contains no DRAFT operators and every operator input and
output has a named workflow input/output with a link (or a constant). Release the used draft
components first, then upgrade_workflow_operators. See get_guide("lifecycle").
