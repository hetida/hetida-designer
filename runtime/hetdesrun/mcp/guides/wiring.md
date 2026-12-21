# Wirings

A wiring says where the inputs of a transformation come from and where its outputs go. Every
transformation has a `test_wiring` (used by test executions and by execute without a wiring) and,
once released, a `release_wiring` (the test wiring at release time). In code mode they are the
module globals `TEST_WIRING_FROM_PY_FILE_IMPORT` and `RELEASE_WIRING`.

```json
{
  "input_wirings": [
    {"workflow_input_name": "series", "adapter_id": "direct_provisioning",
     "filters": {"value": "{\"2026-01-01T00:00:00Z\": 1.5, \"2026-01-01T01:00:00Z\": 2.0}"}},
    {"workflow_input_name": "window", "filters": {"value": "3"}},
    {"workflow_input_name": "method", "use_default_value": true, "filters": {"value": "mean"}}
  ],
  "output_wirings": []
}
```

## Manual input (adapter "direct_provisioning", the default)

- `filters.value` is always a **string**: the value as JSON text. INT `"3"`, FLOAT `"2.5"`, STRING
  `"text"` (no extra quotes), ENUM one of its values, BOOLEAN `"True"` or `"False"` (capitalized:
  the designer's wiring dialog rejects other spellings), ANY JSON text.
- SERIES: `"{\"<timestamp>\": value, ...}"` (index: value pairs; null for missing values).
  DATAFRAME: JSON of records or columns, e.g. `"[{\"a\": 1, \"b\": 2}, ...]"`;
  MULTITSFRAME: records with timestamp, metric, value; SINGLETSFRAME: records with timestamp and the
  value columns. Metadata in `.attrs` and parsing options via the wrapped format
  (read_doc("user_guide/attached_metadata.md")):
  `{"__hd_wrapped_data_object__": "SERIES", "__metadata__": {...}, "__data__": ...}`.
  All formats: read_doc("integration_guide/adapter_system/builtin_adapters/direct_provisioning.md").
- Optional inputs: `"use_default_value": true` uses the default; keep `filters.value` set to the
  default anyway, `"null"` for a None default (so unticking "use default value" in the UI keeps
  it). Without a wiring an optional input uses its default as well.
- Outputs without output wiring are returned with the result (direct provisioning); usually
  `"output_wirings": []`.

Keep test data small (a few to a few dozen values) but meaningful: include the edge cases the
component handles (gaps, NaN, duplicates, ...).

## Other adapters

Inputs can also come from adapters (databases, files, the demo adapter, ...):
`{"workflow_input_name": "x", "adapter_id": "<adapter key>", "ref_id": "<source id>",
"ref_id_type": "SOURCE", "type": "timeseries(float)", "filters": {"timestampFrom": "...",
"timestampTo": "..."}}`. Their sources are selected in the designer's execution dialog; when the
user has set up such a wiring, keep it. Outputs can be dropped with the adapter "drop".

## Using wirings

- execute(id) runs with the stored test wiring; execute(id, wiring={...}) with another one without
  storing it; use_release_wiring for the release wiring.
- To store a test wiring: in JSON mode set `test_wiring`, in code mode
  `TEST_WIRING_FROM_PY_FILE_IMPORT`, then update_transformation.
- The input names of a component wiring are the component's input names; for workflows the names of
  the workflow inputs.
