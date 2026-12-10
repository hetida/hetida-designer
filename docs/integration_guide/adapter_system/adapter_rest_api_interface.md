# Adapter API Interface Specification

This page describes the web service endpoints which

- any Adapter should implement to enable discovering and searching sinks and sources, e.g. in frontends like the hetida designer execution dialog
- a generic Rest adapter must implement additionally to actually provide and receive data.

If not stated differently all endpoints provide JSON responses (application/JSON) and POST endpoints require JSON bodies.

You may also have a look at an example OpenAPI description by running the [docker-compose setup](../../get_started.md) and then access the Python Demo Adapter OpenAPI docs at: http://localhost:8092/docs

## Enumerations used in endpoints

The following enumerations are used in the interface:

### Enumeration “datatype“

Possible values

- `int`

- `float`

- `string`

- `boolean`,

- `any`

- `numeric`,

### Enumeration "type"

- `metadata({datatype})`(for example “metadata(string)” or “metadata(float)”)

- `timeseries({datatype})` (for example "timeseries(float)" or "timeseries(int)")

- `dataframe`

- `multitsframe`

- `singletsframe`

## Endpoints for browsing, filtering and wiring construction in UIs

These endpoints enable user interfaces (like the hetida designer test execution dialog) to construct wirings. They provide information on which data sources and sinks are available. All adapters should implement these endpoints if wirings for them are meant to be configured in user interfaces.

### /info endpoint (GET)

General information about the adapter.

- no query parameters
- Response:

  ```json
  {
    "id": STRING,
    "name": STRING,
    "version": STRING
  }
  ```

### /structure endpoint (GET)

This endpoints allows for hierarchical browsing of data sources / data sinks. It returns exactly one level of the hierarchy (e.g. used by the hetida designer frontend for lazy loading). The nodes of the hierarchy are called thingNodes.

- query parameters:
    - `parentId`(optional, String): If not provided the response only consists of the root thingNodes and no sources or sinks. If provided the response contains all sources and sinks which have the `parentId` as `thingNodeId` (sources, sinks) and all thingNodes which have the `parentId` as parentId. (i.e. everything directly attached to the parentId thingNode)

Response:

```json
{
  "id": STRING                // id of adapter
  "name": STRING              // name of adapter
  "thingNodes": [
    {
      "id": STRING,
      "parentId": STRING,
      "name": STRING,
      "description": STRING
    }
  ],
  "sources": [
    {
      "id": STRING,
      "thingNodeId": STRING,
      "name": STRING,
      "type": TYPE,           // enumeration (see above)
      "metadataKey": STRING,  // optional/null if type not of form metadata(...)
      "visible": BOOL,        // optional, default is true
      "path": STRING,         // path to this element that is shown in frontend
      "filters":{             // may be used to request additional filters
        "<key>": {
          "name": STRING,
          "type": FILTERTYPE, // enumeration, possible value: "free_text"
          "required": BOOLEAN,
          "default_value": STRING, // optional, prefilled into the filter input field
          "description": STRING,   // optional, shown below the filter input field
          "enum_values": [STRING]  // optional, the values offered for selection
        },
        ...
      }
    }
  ],
  "sinks": [
    {
      "id": STRING,
      "thingNodeId": STRING,
      "name": STRING,
      "metadataKey": STRING,  // optional/null if type not of form metadata(...)
      "type": STRING,         // enumeration (see above)
      "visible": BOOL,
      "path": STRING,         // path to this element that is shown in frontend
      "filters":{             // may be used to request additional filters
        "<key>": {
          "name": STRING,
          "type": FILTERTYPE, // enumeration, possible value: "free_text"
          "required": BOOLEAN,
          "default_value": STRING, // optional, prefilled into the filter input field
          "description": STRING,   // optional, shown below the filter input field
          "enum_values": [STRING]  // optional, the values offered for selection
        },
        ...
      }
    }
  ]
}
```

**Some details**:

- sources and sinks have an optional (default true) `visible` attribute. In future versions hetida designer might not show sources and sinks in the tree with visible being false.

- `filters` may request additional filters. Currently this can either be an empty mapping object (`{}`) or a mapping with filters of type `free_text`. Note that for timeseries type sources, the frontend asks for the time interval automatically, so there is no need to specify this as a filter for now. If additional filters are required, the user interface provides additional input fields where the value for each filter can be entered.
  Via the REST API these filters are used by adding a corresponding key-value pair in the `filters` attribute of the input wiring.

    !!! info "Handling of filters"
        If the adapter requests filters it must handle the respective additional query parameters of form filterkey=filtervalue at the respective endpoint.
        The value is always sent as a string. If other data types are desired, the value must be parsed accordingly within the adapter. If no value is entered in the user interface, an empty string is sent.

- a filter may provide an optional `default_value`. The execution dialog prefills the input field of that filter with it, so the user only has to enter something if the default does not fit. The prefilled value is treated like any other entered value, i.e. it is stored in the wiring and sent back to the adapter on execution - the adapter does not have to apply the default itself. Like every filter value it is transferred as a string, so structured defaults have to be provided as their json text. The built-in component adapter for example maps the default values of a component's inputs to filter default values and thus sends `{"__DEFAULT__": {"offset": 0.0, "factor": 3.0, "frequency": "1h"}}` for an input with such a value.

- a filter may provide an optional `enum_values`, a non-empty list of the values allowed for it, e.g. `["sum", "mean", "max"]`. The execution dialog then offers these values for selection instead of a free text input field, in the given order. As long as no value is selected, an empty string is sent like for an empty input field. To offer leaving the filter empty explicitly, include the empty string in the list, which is shown as "(no value)". Other values which are not in the list, e.g. a value stored in a wiring before the adapter changed its list, are rejected by the execution dialog. They can still be sent via the REST API (and by hetida designer versions without this field, which ignore it and show a free text input field), so the adapter must check the value itself. The filter stays of type `free_text`. The built-in component adapter provides the allowed values of [ENUM](../../user_guide/data_types/enum.md) inputs this way.

- a filter may provide an optional `description`, a short explanation of what the filter expects. The execution dialog shows it below the input field of that filter and repeats it, together with the `default_value`, in the tooltip of that input field. Since the space below the input field is a single line, only the beginning of a long description is visible there - keep it to a few words and do not use it for multi-sentence documentation.

- `path` should be a human readable "breadcrumb"-like path to the source or sink. This attribute is used in the designer frontend for example when filtering and is displayed below the selected source/sink in the wiring dialog.

!!! info "Metadata in hierarchy"
    Metadata sources (and sinks) can be part of the hierarchy, i.e. as a source or sink leaf in the hierarchy tree. Internally they will then be handled as if they are attached to the thingNode at which they occur. In particular metadata occurring this way will be requested/send from/to the thingNode metadata endpoint (see below) for generic rest adapters:

```
/thingNodes/{thingNodeId}/metadata/{metadataKey}
```

So the generic rest adapter implementation must then provide/accept data at that endpoint accordingly.

In general it is of course necessary that a generic rest adapter implementation actually provides/accepts data at the appropriate endpoints if it offers sources/sinks for them.

### Sources, Sinks and thingNodes endpoints

These endpoints provide direct information on sources and sinks and allow to search/filter them. They are used by the user interface to provide fulltext filtering functionality and to store and load wirings in the test execution dialog.

#### /sources/{id} (id is optional) (GET)

parameters:

- filter (String). Only available for /sources/ (without id)!. The fulltext filter search string.

Response of /sources/ (without id):

```json
{
"resultCount": INTEGER
"sources":
  [
    {
      "id": STRING,
      "thingNodeId": STRING,
      "name": STRING,
      "type": TYPE,
      "visible": BOOL,
      "path": STRING,
      "filters":{
        "<key>": {
          "name": STRING,
          "type": STRING,
          "required": BOOLEAN,
          "default_value": STRING,
          "description": STRING
        },
        ...
      }
    }
  ]
}
```

Response of /sources/{id} (with id):

```json
{
  "id": STRING,
  "thingNodeId": STRING,
  "name": STRING,
  "type": TYPE,
  "visible": BOOL
  "path": STRING,
  "filters":{
    "<key>": {
      "name": STRING,
      "type": STRING,
      "required": BOOLEAN,
      "default_value": STRING,
      "description": STRING
    },
    ...
  }
}
```

#### /sinks/{id} (id is optional) (GET)

This is completely analogous to /sources.

parameters:

- filter (String). Only available for /sinks/ (without id)!. The fulltext filter search string.

Response of /sinks/ (without id):

```json
{
  "resultCount": INTEGER
  "sinks": [
    {
      "id": STRING,
      "thingNodeId": STRING,
      "name": STRING,
      "visible": BOOL,
      "path": STRING,
      "type": TYPE
      "filters":{
        "<key>": {
          "name": STRING,
          "type": STRING,
          "required": BOOLEAN,
          "default_value": STRING,
          "description": STRING
        },
        ...
      }
    },
    ...
  ]
}
```

Response of /sinks/{id} (with id):

```json
{
  "id": STRING,
  "thingNodeId": STRING,
  "name": STRING,
  "visible": BOOL,
  "path": STRING,
  "type": TYPE
  "filters":{
    "<key>": {
      "name": STRING,
      "type": STRING,
      "required": BOOLEAN,
      "default_value": STRING,
      "description": STRING
    },
    ...
  }
}
```

#### /thingNodes/{id} (GET)

This only needs to implement the endpoint with id, i.e. retrieval of a single thingNode. And there is no filter here.

Response:

```json
{
    "id": STRING,
    "parentId": STRING,
    "name": STRING,
    "description": STRING
}
```

## Metadata Endpoints

On the one side metadata endpoints tell which metadatum is available at every source / sink or thingNode to make it available in the user interface. This is necessary for the frontend to construct wirings which access metadata.

On the other side these endpoints directly return metadata values and are accessed from the runtime-side generic rest adapter implementation to obtain wired metadata or to send them.

!!! info "Not providing/receiving Metadata"
    If you do not need metadata in your adapter, just implement these endpoints to return empty lists as response or NotFound HTTP errors for those endpoints accessing a single metadatum.

#### Query parameters for metadata endpoints

Metadata endpoint may get the following metadata

- `job_id`: Runtime may send a job id (UUID) which the adapter implementation can e.g. use for logging to identify log messages belonging to the same execution across services.
- `filter_key=filter_value`: The runtime provides filter values from wirings for metadata sources/sinks as query parameters when requesting them during execution.

#### /sources/{id}/metadata/ (GET)

Get all metadata attached to a specific source. `id` is the source's id.

Response:

```json
[
    {
        "key": STRING,
        "value": value // json datatype corresponding to the dataType
                       // field. For "any" dataType this can be either
                       // a Json object or a string containing a Json
                       // object.
        "dataType": DATATYPE // see "datatype" enum description above
        "isSinK": BOOL // optional (default: False). Will be used in
                       // a later version to determine which metadata
                       // is writable
    },
    ...
]
```

This endpoint should always exist and return an empty list if no metadata is provided/accepted by the adapter.

#### /sources/{id}/metadata/{key} (GET, POST)

Get/Post a specific metadatum. `id` is the source's id and `key` is the `metdataKey` of the corresponding source.

Response (GET):

```json
{
    "key": STRING,
    "value": value // json datatype corresponding to the dataType
                    // field. For "any" dataType this can be either
                    // a Json object or a string containing a Json
                    // object.
    "dataType": DATATYPE // see "datatype" enum description above
    "isSinK": BOOL // optional (default: False). Will be used in
                    // a later version to determine which metadata
                    // is writable / wirableto workflow outputs
}
```

Payload (POST):

```json
{
    "key": STRING,
    "value": value // json datatype corresponding to the dataType
                    // field. When posting this must be the
                    // JSON datatype corresponding to dataType
}
```

#### /sinks/{id}/metadata/ (GET)

Analogous to /sources/{id}/metadata/ (GET) but handles metadata attached to sinks.

#### /sinks/{id}/metadata/{key} (GET, POST)

Analogous to /sources/{id}/metadata/{key} (GET, POST) but handles metadata attached to sinks.

#### /thingNodes/{id}/metadata/ (GET)

Analogous to /sources/{id}/metadata/ (GET) but handles metadata attached to thingNodes. This includes metadata occurring directly in the hierarchy tree (they are considered attached to their parent thingNode).

#### /thingNodes/{id}/metadata/{key} (GET, POST)

Analogous to /sources/{id}/metadata/{key} (GET, POST) but handles metadata attached to thingNodes. This includes metadata occurring directly in the hierarchy tree (they are considered attached to their parent thingNode).

## Data Endpoints

#### HTTP version and header sizes

The designer runtime fetches data from the `/timeseries`, `/dataframe`, `/multitsframe` and `/singletsframe` GET endpoints via HTTP/1.1, also over https (HTTP/2 and HTTP/3 are not used).

The status line plus all response headers of these GET endpoints, including a possibly large `Data-Attributes` (metadata) header, may be at most 5 MiB by default. Larger responses fail with the error "Receive buffer too long". This limit can be adjusted via the `GENERIC_REST_ADAPTER_MAX_RESPONSE_HEADER_SIZE` environment variable (in bytes, default `5242880`) on the runtime service.

For orientation: For 1000 timeseries requested together, each with reasonable metadata according to the [metadata conventions](../../user_guide/attached_metadata.md) (interval, ids, names and unit), the base64-encoded `Data-Attributes` header has a size of about 0.8 MiB. Avoid metadata that grows with the number of requested timeseries in each timeseries' entry (e.g. repeating the full list of `queried_metrics` for every timeseries), since the header then grows quadratically. The limit is only an upper bound: it neither preallocates memory nor slows down responses with smaller headers.

If a reverse proxy (e.g. nginx or a Kubernetes ingress) is placed between the designer runtime and your adapter, it may reject large response headers of your adapter on its own, independent of the setting above. For example, nginx fails with "upstream sent too big header" if the headers exceed its `proxy_buffer_size` (4 KiB or 8 KiB by default).

The runtime parses the received metadata of SERIES, SINGLETSFRAME and MULTITSFRAME data and attaches it to the data as model if it is valid metadata of the [metadata conventions](../../user_guide/attached_metadata.md#metadata-attached-as-model). In particular, timestamps in the metadata must be UTC isoformat strings ending with `Z` or `+00:00`, e.g. `"2020-03-11T13:00:00Z"`. Whether metadata not following the conventions is reported or lets the execution fail can be configured, see [Validating received metadata](adapter_registration.md#validating-received-metadata).

In the other direction, the designer runtime sends metadata as `Data-Attributes` request header to the POST endpoints. Here, the HTTP server of your adapter determines the allowed size. Many servers limit request headers to 8 KiB to 16 KiB by default (e.g. Tomcat, nginx, uvicorn). If you expect large metadata, increase this limit in your adapter's server configuration.

#### Compressed metadata

The `Data-Attributes` header of the responses of the GET endpoints may contain the metadata gzip-compressed: the UTF-8-encoded JSON is compressed with gzip before base64-encoding, i.e. `base64(gzip(json))` instead of `base64(json)`. Since metadata repeats many field names and values, this typically shrinks the header 4 to 14 times, e.g. for 1000 timeseries with reasonable metadata. So compressing helps to stay below the header size limits above, also of reverse proxies and of the HTTP server of your adapter.

The runtime recognizes compressed metadata by the gzip magic bytes `1f 8b` after base64-decoding, which JSON text never starts with. So there is no further header to set, and uncompressed metadata keeps working. The runtime announces that it understands compressed metadata by sending the request header `Data-Attributes-Accept-Encoding: gzip`. Your adapter may use this to decide whether to compress, but it may also compress without it, e.g. depending on the size of the metadata. hetida designer runtimes up to version 0.14.7 cannot decode compressed metadata and do not send this request header.

Compressed metadata is decompressed up to at most 64 MiB, which protects the runtime against decompression bombs. Larger metadata lets loading fail. This limit can be adjusted via the `GENERIC_REST_ADAPTER_MAX_DECOMPRESSED_METADATA_SIZE` environment variable (in bytes, default `67108864`) on the runtime service. Invalid or truncated gzip data lets loading fail as well.

For example in Python:

```python
import base64
import gzip
import json

header_value = base64.b64encode(gzip.compress(json.dumps(metadata).encode("utf-8"))).decode("ascii")
```

or in Java:

```java
ByteArrayOutputStream compressed = new ByteArrayOutputStream();
try (GZIPOutputStream gzip = new GZIPOutputStream(compressed)) {
    gzip.write(metadataJson.getBytes(StandardCharsets.UTF_8));
}
String headerValue = Base64.getEncoder().encodeToString(compressed.toByteArray());
```

Do not use the `Content-Encoding` response header for this: it applies to the body only. The body may be compressed independently of the metadata as usual.

#### /timeseries (GET)

This endpoint streams several timeseries together. This endpoint is only necessary if the adapter provides timeseries data.

Query parameters:

- `id` (can occur multiple times, must occur at least once): The ids of the requested timeseries. These will be the source ids of the timeseries sources as they occur in the structure endpoint.
- `from`: The timestamp from which on datapoints of the source are requested. Isoformat, up to nanosecond precision. E.g. 2020-03-11T13:45:18.194000000Z" or "2025-11-11T02:03:15+00:00".
- `to`: Analogous to the `from` query parameter, the timestamp until which datapoints of the source are requested.
- `job_id`: Runtime may send a job id (UUID) which the adapter implementation can e.g. use for logging to identify log messages belonging to the same execution across services.

Response (Line delimited Stream of Json records):

```json
{"timeseriesId": STRING, "timestamp": "2020-03-11T13:45:18.194000000Z", "value": 42.3}
{"timeseriesId": STRING, "timestamp": "2020-03-11T14:45:18.194000000Z", "value": 41.7}
{"timeseriesId": STRING, "timestamp": "2020-03-11T15:45:18.194000000Z", "value": 15.89922333}
```

The `timestamp` entries have to be ISO-8601 timestamps and should always have UTC timezone and nanosecond resolution. Their precision may differ within a response, e.g. `2020-03-11T13:45:18Z` next to `2020-03-11T13:45:18.194Z` as Java's `DateTimeFormatter.ISO_INSTANT` (the Jackson default for `Instant`) writes them. Timestamps without offset are taken as UTC. Every record must have a timestamp, with at most 9 fractional digits and in the range of nanosecond timestamps (1677-09-21 to 2262-04-11), otherwise loading the data fails.

`timeseriesId` is always one of the ids provided by the id query parameter.

Type of value must be the datatype of the timeseries source, i.e. if the timeseries source with that id has type `timeseries(int)` the value of a corresponding record must be a Json integer.

##### Attaching metadata to each timeseries

Additionally, metadata in the form of (arbitrarily nested) JSON mappings can be provided that is then attached to the Pandas Series objects' `attrs` attribute in the designer runtime during component/workflow execution. See [metadata attrs documentation](../../user_guide/attached_metadata.md) for details and the conventions for fields that an adapter should provide. We strongly recommend to send at least the metadata fields described there!

For this the response is allowed to send a header `Data-Attributes` which must contain a base64 encoded UTF8-encoded JSON String (optionally gzip-compressed, see [Compressed metadata](#compressed-metadata)) representing a mapping from timeseries ids to their metadata. The metadata of each timeseries should follow the metadata conventions for SERIES, which are specified by the `SeriesMetadata` schema in the [openapi.json](../api.md) of the backend. You can check your metadata via the backend API, see [Specification and validation](../../user_guide/attached_metadata.md#specification-and-validation). Additional fields are allowed, like `anomalies` in the following example. Checking metadata warns about them, in case they are misspelled.

```json
{
  "id_1": {
    "dataset_metadata": {
      "metric_key": "id",
      "single_metric": "id_1",
      "queried_metrics": [
        "id_1"
      ],
      "ref_interval_start_timestamp": "2020-03-11T13:00:00.000000000Z",
      "ref_interval_end_timestamp": "2020-03-11T16:00:00.000000000Z",
      "ref_interval_type": "closed"
    },
    "metrics": [
      {
        "id": "id_1",
        "name": "Milling Influx Temperature",
        "value_dimensions": [
          {
            "column": "value",
            "unit": "°C",
            "measurement": "temperature"
          }
        ]
      }
    ]
  },
  "id_2": {
    "dataset_metadata": {
      "metric_key": "id",
      "single_metric": "id_2",
      "queried_metrics": [
        "id_2"
      ],
      "ref_interval_start_timestamp": "2020-03-11T13:00:00.000000000Z",
      "ref_interval_end_timestamp": "2020-03-11T16:00:00.000000000Z",
      "ref_interval_type": "closed"
    },
    "metrics": [
      {
        "id": "id_2",
        "name": "Milling Outfeed Temperature",
        "value_dimensions": [
          {
            "column": "value",
            "unit": "°C",
            "measurement": "temperature"
          }
        ]
      }
    ],
    "anomalies": [
      "2020-03-11T14:45:00.000000000Z",
      "2020-03-11T14:48:00.000000000Z"
    ]
  }
}
```

Note: The designer runtime will default to an empty dictionary if no metadata is provided for a timeseries.

The size of this header is limited, see [HTTP version and header sizes](#http-version-and-header-sizes).

#### /timeseries (POST)

This endpoint accepts a single timeseries per POST request.

Query parameters:

- `timeseriesId`: required, must occur exactly once. This is a sink id of a timeseries sink occurring in the structure endpoint.
- `job_id`: Runtime may send a job id (UUID) which the adapter implementation can e.g. use for logging to identify log messages belonging to the same execution across services.

Payload (List of timeseries records):

```json
[
  { "timestamp": "2020-03-11T13:45:18.194000000Z", "value": 42.3 },
  { "timestamp": "2020-03-11T14:45:18.194000000Z", "value": 41.7 },
  { "timestamp": "2020-03-11T15:45:18.194000000Z", "value": 15.89922333 }
]
```

The same rules as described in the corresponding GET apply to `timestamp` and `value`

##### Retrieving attached timeseries metadata

Metadata stored in the Pandas Series `attrs` attribute will be sent by the designer runtime in a header `Data-Attributes` as a base64-encoded UTF8-encoded JSON string.

See [metadata attrs documentation](../../user_guide/attached_metadata.md) for details and conventions.

It is up to your adapter implementation what you do with that metadata.

Make sure that the HTTP server of your adapter accepts sufficiently large request headers for this, see [HTTP version and header sizes](#http-version-and-header-sizes).

#### /dataframe (GET)

Query parameters:

- `id`: required exactly once: This is a source id of a dataframe source occurring in the structure endpoint
- `job_id`: Runtime may send a job id (UUID) which the adapter implementation can e.g. use for logging to identify log messages belonging to the same execution across services.

Response (Line delimited Stream of Json records):

```json
{"columnA": "UK", "timestamp": "2020-03-11T13:45:18.194000000Z", "column_B": 42.3}
{"columnA": "UK", "timestamp": "2020-03-11T14:45:18.194000000Z", "column_B": 41.3}
{"columnA": "Germany", "timestamp": "2020-03-11T15:45:18.194000000Z", "column_B": 19.5}
```

This response can have arbitrary entries in the record which then correspond to columns of a table of data. Coming from a table of data imposes restrictions which should be clear, like every key should occur in every record. The runtime parses the columns with the [JSON reader of Apache Arrow](https://arrow.apache.org/docs/python/json.html), so all entries of a column must have the same JSON type or be `null`, e.g. not a string in one record and a number in another. Integers and floating point numbers may be mixed.

There is a special convention on "timestamp" columns: If a timestamp column exists the runtime will try to parse this column as datetimes (ISO-8601 timestamps, also of differing precision, or another format Pandas infers from the first entry) and if this is successful will set the index of the Pandas DataFrame to this column and sort by it. If that does not work the index of the resulting Pandas DataFrame will be the default RangeIndex. In every case the column timestamp will also be available as column in the resulting Pandas DataFrame.

##### Attaching metadata to the dataframe

Additionally, [metadata](../../user_guide/attached_metadata.md) in the form of an (arbitrarily nested) JSON mapping can be provided that is then attached to the Pandas DataFrame objects' `attrs` attribute in the designer runtime during component/workflow execution.

For this the response is allowed to send a header `Data-Attributes` which must contain a base64 encoded UTF8-encoded JSON String (optionally gzip-compressed, see [Compressed metadata](#compressed-metadata)) representing the metadata, e.g.:

```json
{
  "column_units": {
    "main_engine_pw": "W",
    "pump_throughput": "l/s"
  },
  "plant_name": "north-west 3"
}
```

The size of this header is limited, see [HTTP version and header sizes](#http-version-and-header-sizes).

#### /dataframe (POST)

Query parameters:

- `id`: required exactly once: This is a sink id of a dataframe sink occurring in the structure endpoint
- `job_id`: Runtime may send a job id (UUID) which the adapter implementation can e.g. use for logging to identify log messages belonging to the same execution across services.

Payload:

```json
[
  { "columnA": "UK", "timestamp": "2020-03-11T13:45:18.194000000Z", "column_B": 42.3 },
  { "columnA": "UK", "timestamp": "2020-03-11T14:45:18.194000000Z", "column_B": 41.3 },
  { "columnA": "Germany", "timestamp": "2020-03-11T15:45:18.194000000Z", "column_B": 19.5 }
]
```

Same rules as in the corresponding GET endpoint apply here, only timestamp handling is different. The runtime will not try to convert a DateTimeIndex of the Pandas DataFrame to send into a timestamp column. Actually when Posting results, the index will be completely ignored. If index data should be send it should be converted into a column as part of the workflow.

##### Retrieving attached dataframe metadata

Again, metadata stored in the Pandas DataFrame `attrs` attribute will be sent by the designer runtime in a header `Data-Attributes` as a base64-encoded UTF8-encoded JSON string.

See [metadata attrs documentation](../../user_guide/attached_metadata.md) for details and conventions.

It is up to your adapter implementation what you do with that metadata.

Make sure that the HTTP server of your adapter accepts sufficiently large request headers for this, see [HTTP version and header sizes](#http-version-and-header-sizes).

#### /multitsframe (GET)

Query parameters:

- `id`: required exactly once: This is a source id of a multitsframe source occurring in the structure endpoint
- `from`: The timestamp from which on datapoints of the source are requested. Isoformat, up to nanosecond precision. E.g. 2020-03-11T13:45:18.194000000Z" or "2025-11-11T02:03:15+00:00".
- `to`: Analogous to the `from` query parameter, the timestamp until which datapoints of the source are requested.
- `job_id`: Runtime may send a job id (UUID) which the adapter implementation can e.g. use for logging to identify log messages belonging to the same execution across services.

Response (Line delimited Stream of Json records):

```json
{"metric": "Milling Influx Temperature", "timestamp": "2020-03-11T13:45:18.194000000Z", "value": 42.3}
{"metric": "Milling Outfeed Temperature", "timestamp": "2020-03-11T14:45:18.237000000Z", "value": 41.7}
{"metric": "Pickling Influx Temperature", "timestamp": "2020-03-11T15:45:18.081000000Z", "value": 18.4}
{"metric": "Pickling Outfeed Temperature", "timestamp": "2020-03-11T15:45:18.153000000Z", "value": 18.3}
```

This response will always have the entries `metric`, `timestamp` and `value`. Neither `metric` nor `timestamp` may be `null`. The `timestamp` entries have to be ISO-8601 timestamps and should always have UTC timezone and nanosecond resolution. Like for `/timeseries` their precision may differ within a response, and they must be in the range of nanosecond timestamps.

##### Attaching metadata to the multitsframe

Additionally, metadata in the form of an (arbitrarily nested) JSON mapping can be provided that is then attached to the Pandas DataFrame objects' `attrs` attribute in the designer runtime during component/workflow execution. See [metadata attrs documentation](../../user_guide/attached_metadata.md) for details and the conventions for fields that an adapter should provide. We strongly recommend to send at least the metadata fields described there!

For this the response is allowed to send a header `Data-Attributes` which must contain a base64 encoded UTF8-encoded JSON String (optionally gzip-compressed, see [Compressed metadata](#compressed-metadata)) representing the metadata. It should follow the metadata conventions for MULTITSFRAME, which are specified by the `MultiTSFrameMetadata` schema in the [openapi.json](../api.md) of the backend. You can check your metadata via the backend API, see [Specification and validation](../../user_guide/attached_metadata.md#specification-and-validation). An example:

```json
{
  "dataset_metadata": {
    "metric_key": "id",
    "queried_metrics": [
      "Milling Influx Temperature",
      "Milling Outfeed Temperature",
      "Pickling Influx Temperature",
      "Pickling Outfeed Temperature"
    ],
    "ref_interval_start_timestamp": "2020-03-11T13:00:00.000000000Z",
    "ref_interval_end_timestamp": "2020-03-11T16:00:00.000000000Z",
    "ref_interval_type": "closed"
  },
  "metrics": [
    {
      "id": "Milling Influx Temperature",
      "name": "Milling Influx Temperature",
      "value_dimensions": [
        {
          "column": "value",
          "unit": "°C",
          "measurement": "temperature"
        }
      ]
    },
    {
      "id": "Milling Outfeed Temperature",
      "name": "Milling Outfeed Temperature",
      "value_dimensions": [
        {
          "column": "value",
          "unit": "°C",
          "measurement": "temperature"
        }
      ]
    },
    {
      "id": "Pickling Influx Temperature",
      "name": "Pickling Influx Temperature",
      "value_dimensions": [
        {
          "column": "value",
          "unit": "°C",
          "measurement": "temperature"
        }
      ]
    },
    {
      "id": "Pickling Outfeed Temperature",
      "name": "Pickling Outfeed Temperature",
      "value_dimensions": [
        {
          "column": "value",
          "unit": "°C",
          "measurement": "temperature"
        }
      ]
    }
  ]
}
```

Here the entries of the `metric` column are the `id`s of the metrics under `metrics`, since `dataset_metadata.metric_key` is `"id"`.

The size of this header is limited, see [HTTP version and header sizes](#http-version-and-header-sizes).

#### /multitsframe (POST)

Query parameters:

- `id`: required exactly once: This is a sink id of a multitsframe sink occurring in the structure endpoint
- `job_id`: Runtime may send a job id (UUID) which the adapter implementation can e.g. use for logging to identify log messages belonging to the same execution across services.

Payload:

```json
[
  {"metric": "Milling Influx Temperature", "timestamp": "2020-03-11T13:45:18.194000000Z", "value": 42.3},
  {"metric": "Milling Outfeed Temperature", "timestamp": "2020-03-11T14:45:18.237000000Z", "value": 41.7},
  {"metric": "Pickling Influx Temperature", "timestamp": "2020-03-11T15:45:18.081000000Z", "value": 18.4},
  {"metric": "Pickling Outfeed Temperature", "timestamp": "2020-03-11T15:45:18.153000000Z", "value": 18.3}
]
```

Same rules as in the corresponding GET endpoint apply here, only timestamp handling is different.

##### Retrieving attached multitsframe metadata

Analogous to the corresponding GET endpoint, metadata stored in the underlying Pandas DataFrame `attrs` attribute will be sent by the designer runtime in a header `Data-Attributes` as a base64-encoded UTF8-encoded JSON string.

See [metadata attrs documentation](../../user_guide/attached_metadata.md) for details and conventions.

It is up to your adapter implementation what you do with that metadata.

Make sure that the HTTP server of your adapter accepts sufficiently large request headers for this, see [HTTP version and header sizes](#http-version-and-header-sizes).

#### /singletsframe (GET)

A [SINGLETSFRAME](../../user_guide/data_types/singletsframes.md) is a single, possibly multi-dimensional timeseries. The endpoint works exactly like `/multitsframe`, except that the records have **no** `metric` field, since all records belong to one and the same metric.

Query parameters:

- `id`: required exactly once: This is a source id of a singletsframe source occurring in the structure endpoint
- `from`: The timestamp from which on datapoints of the source are requested. Isoformat, up to nanosecond precision. E.g. 2020-03-11T13:45:18.194000000Z" or "2025-11-11T02:03:15+00:00".
- `to`: Analogous to the `from` query parameter, the timestamp until which datapoints of the source are requested.
- `job_id`: Runtime may send a job id (UUID) which the adapter implementation can e.g. use for logging to identify log messages belonging to the same execution across services.

Response (Line delimited Stream of Json records):

```json
{"timestamp": "2020-03-11T13:45:18.194000000Z", "value": 42.3, "state": "ok"}
{"timestamp": "2020-03-11T14:45:18.237000000Z", "value": 41.7, "state": "ok"}
{"timestamp": "2020-03-11T15:45:18.081000000Z", "value": 18.4, "state": "suspicious"}
```

This response will always have a `timestamp` entry plus at least one further entry. Each entry besides `timestamp` is a value dimension of the timeseries — in the example above `value` and `state`. `timestamp` may not be `null`, must be an ISO-8601 timestamp and should always have UTC timezone. Like for `/timeseries` the precision of the timestamps may differ within a response, and they must be in the range of nanosecond timestamps.

!!! info "no metric field"
    An entry named `metric` is not forbidden, but it is _not_ interpreted as a metric — it would simply be another value dimension. If your data has several metrics, offer it as a `multitsframe` source instead.

##### Attaching metadata to the singletsframe

Analogous to `/multitsframe`, the response is allowed to send a header `Data-Attributes` containing a base64 encoded UTF8-encoded JSON String (optionally gzip-compressed, see [Compressed metadata](#compressed-metadata)) representing the metadata that is attached to the Pandas DataFrame objects' `attrs` attribute.

It should follow the metadata conventions for SINGLETSFRAME, which are specified by the `SingleTSFrameMetadata` schema in the [openapi.json](../api.md) of the backend. Since a singletsframe has exactly one metric, that metric is named via `dataset_metadata.single_metric` — see the [SINGLETSFRAME metadata example](../../user_guide/attached_metadata.md#example-for-singletsframe).

The size of this header is limited, see [HTTP version and header sizes](#http-version-and-header-sizes).

#### /singletsframe (POST)

Query parameters:

- `id`: required exactly once: This is a sink id of a singletsframe sink occurring in the structure endpoint
- `job_id`: Runtime may send a job id (UUID) which the adapter implementation can e.g. use for logging to identify log messages belonging to the same execution across services.

Payload:

```json
[
  {"timestamp": "2020-03-11T13:45:18.194000000Z", "value": 42.3, "score": 0.7},
  {"timestamp": "2020-03-11T14:45:18.237000000Z", "value": 41.7, "score": 0.2}
]
```

Same rules as in the corresponding GET endpoint apply here, only timestamp handling is different.

##### Retrieving attached singletsframe metadata

Analogous to the corresponding GET endpoint, metadata stored in the underlying Pandas DataFrame `attrs` attribute will be sent by the designer runtime in a header `Data-Attributes` as a base64-encoded UTF8-encoded JSON string.

See [metadata attrs documentation](../../user_guide/attached_metadata.md) for details and conventions.

It is up to your adapter implementation what you do with that metadata.

Make sure that the HTTP server of your adapter accepts sufficiently large request headers for this, see [HTTP version and header sizes](#http-version-and-header-sizes).

## A minimal Generic Rest adapter

Lets imagine you want to make some tables from a SQL database available as sources in hetida designer as DataFrames. There is no metadata around. And you don't want to send result data anywhere (You take result directly from the workflow execution response, i.e. use direct provisioning (Only Output) for accessing result)

In this case you have to implement the following endpoints:

- /info (GET) endpoint

- /structure (GET) endpoint where the tables occur as sources

- all /sources/\* (GET) endpoints responding with appropriate sources for your tables

- the /sinks (GET) endpoint returning an empty list.

- /thingNodes/{id} (GET) endpoint where the thingNodes you offer in /structure occur.

- All metadata (GET) endpoints of the form /source|sink|thingNode/metadata/ (those that return a list, without key) responding with empty lists.

- The /dataframe (GET) endpoint delivering your tables

In particular you do not need:

- the /sources|sinks|thingNodes/metadata/{key} endpoints

- the /timeseries endpoints

- the /multitsframe endpoints

- the /singletsframe endpoints

- /dataframe (POST) endpoint

## Registering your adapter

see [adapter registration documentation](adapter_registration.md)!
