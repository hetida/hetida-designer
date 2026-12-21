# URI Wirings

## Usage
Input / output wirings can alternatively specified via only `workflow_input_name` (or `workflow_output_name`) and a `uri` field.

If such a uri is provided, its information
will override other wiring fields. The uri's filters (via query params) will update
and supplement filters provided via the filters field, possibly overwriting
them. I.e. filters set by uri have higher precedence.

Only the parts the uri contains override fields: the host overrides `adapter_id`, the path overrides `ref_id`, and the fragment overrides the fields it contains (see below). E.g. `hd://my-adapter` without a path keeps a `ref_id` provided as a field. The wiring is validated after the uri is applied, so fields that are only provided by the uri (like `ref_key` for metadata types) do not have to be provided as fields as well.

The format is

    hd://<adapter_key>/<ref_id>?filter_key_1=filter_value_1&other_filter=other_value#ref_key=<ref_key>&ref_id_type=<ref_id_type>&type=<type>

Notes on uri:

* Schema must be "hd"
* must be properly url encoded
* multiple values for the same filter key will yield a json serialized array
    (i.e. as string) to this filter. This string will then also override any
    value possibly provided with the filters field.
* `ref_key`, `ref_id_type`, `type`, `attrs` and `use_default_value` can be provided in the "fragment" part of the uri (after `#`), if necessary. The fragment has the same `key=value&key=value` form as the query. Each key may occur at most once, and unknown keys are rejected. `attrs` must be a JSON object, e.g. `attrs=%7B%22a%22%3A1%7D` for `{"a":1}`. `attrs` and `use_default_value` only apply to input wirings.

E.g, an input wiring that uses the pass through int component via the component adapter can be specified via

```json
{
    "uri": "hd://component-adapter/57eea09f-d28e-89af-4e81-2027697a3f0f?input=55",
    "workflow_input_name": "input",
}
```

A metadata input wiring provides `ref_key` and `ref_id_type` in the fragment:

```json
{
    "uri": "hd://my-adapter/my-thing-node-id#ref_key=my_metadata_key&ref_id_type=THINGNODE&type=metadata(any)",
    "workflow_input_name": "metadata_input",
}
```

### Type
[Generic REST adapters](../adapter_system/custom_adapters/generic_rest_adapters.md), e.g. the demo adapters, need the type of the referenced source or sink, e.g. `timeseries(float)`: their web services offer each kind of data on an endpoint of its own. Provide it in the fragment, e.g. for the "Influx Temperature" timeseries of the Python demo adapter:

```json
{
    "uri": "hd://demo-adapter-python/root.plantA.picklingUnit.influx.temp?timestampFrom=2020-01-01T00:00:00Z&timestampTo=2020-01-02T00:00:00Z#type=timeseries(float)",
    "workflow_input_name": "influx_temperature",
}
```

The parentheses may also be url encoded, e.g. `type=timeseries%28float%29`. The type is the one the adapter states for the source or sink, i.e. the one shown in the wiring dialog. Without a type, the execution fails with "Unset type in the wirings of ... using generic rest adapter". Instead of the fragment, the `type` field of the wiring can be used. A type in the uri takes precedence.

The other adapters determine the type from the referenced source or sink themselves, so their uri wirings need no type:

* [component adapter](../adapter_system/builtin_adapters/component_adapter.md)
* [SQL adapter](../adapter_system/builtin_adapters/sql_adapter.md)
* [local file adapter](../adapter_system/builtin_adapters/local_file_adapter.md)
* [blob storage adapter](../adapter_system/builtin_adapters/blob_storage_adapter.md)
* [Kafka adapter](../adapter_system/builtin_adapters/kafka_adapter.md): the type is part of the id of its sources and sinks
* [virtual structure adapter](../adapter_system/builtin_adapters/virtual_structure_adapter.md): the type is taken from the structure, also for the adapter the virtual source or sink refers to

## Uri Wiring Shortcuts
Configuratively you can specify shortcuts via `HETIDA_DESIGNER_URI_WIRING_SHORTCUTS` environment variable, for both backend and runtime service. This is a dict pointing to pairs of adapter id and ref id of a source. E.g.

```
{"assets": ["component-adapter", "<id of some component adapter source component>"]}
```

allows to use uri wirings of form `hd://assets?recursive=true` as a shortcut for the full `hd://component-adapter/<id of some component adapter source component>?recursive=true`.

Furthermore it allows to configuratively upgrade/change such wirings by simply changing it to pointing to another component adapter source id. Note: Doing this may negatively impact reproducibility if configuration changes are not carefully taken into account when trying to reproduce results.

### Uri Wiring shortcuts in hetida platform
Using [hetida platform](https://hetida.io/), typically the following wiring shortcuts are configured:

* `hd://assets` — points to the hetida platform source component "Hetida Platform Assets" that provides assets as a dataframe at the current point in the hierarchy.
* `hd://timeseries` — points to (a revision of) the hetida platform source component "Hetida Platform Signal Timeseries Data" that provides dynamic collections of timeseries data at and below the current asset as a multitsframe.