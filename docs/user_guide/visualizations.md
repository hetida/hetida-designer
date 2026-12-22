# Visualizations / Plots

hetida designer supports visualizations and plots via

* Plotly (PLOTLYJSON type)
* arbitrary HTML and images via the [ANY type](./data_types/any.md).

## Plotly

Via the PLOTLYJSON type for transformation outputs Plotly figures can be used for visualizing data. The test execution result view and the [experimental dashboarding](./dashboarding.md) render such plots directly.

To develop your own custom plot components we recommend to start with one of the existing plot base components like "Single Timeseries Plot" from the "Visualization" category and make a copy of it. The code of "Single Timeseries Plot" in particular explains how to take into account target timezone and locale information provided by an external system as context to the execution.

Operators with just plot output(s) are only run if the execution runs pure plot operators ([run_pure_plot_operators](../integration_guide/trafo_exec_guide/execution_via_api.md#optional-parameters)) and their plots are not discarded, e.g. wired to the drop adapter. Executions from the hetida designer user interface run them, executions via the web service endpoints by default do not. Operators providing plots together with other outputs are always run, but their component code can skip creating plots that are not needed. See [Skipping Unneeded Outputs](./component_writing/discarded_outputs.md) for details.

## ANY type for arbitrary html

Via [ANY type](./data_types/any.md) outputs you can provide arbitrary HTML output that is then rerendered by the test execution result view and the [experimental dashboarding](./dashboarding.md). An example is

```json
{
  "content_type": "text/html",
  "encoding": "plain",
  "name": "HTML Output via ANY",
  "data": "<h2>HTML example</h2><br>So<b>me</b><br>HTML"
}
```

See the [ANY type documentation](./data_types/any.md) for the correct json structure that must be provided for this feature.

This allows to write components that use pure javascript visualization libraries like apache echarts or µplot.

### µplot component example

The "µplot Single Timeseries Plot" base component demonstrates how one can integrate µplot to render high-volume timeseries data efficiently.

## Flow Scheme Tile

The base component "Flow Scheme Tile" from the "Visualization" category draws water and wastewater plants with their current values as an animated tile for dashboards. You describe the plant in one line of text and need neither a drawing tool nor code:

```text
C1 > 3*P > C2 > 2*O
```

This is a tank C1, three pumps in parallel, a second tank and two outflows. Every letter stands for a kind of element (C tank, P pump, V valve, F filter, O outflow, ...), `>` for the direction of the flow. The layout is done automatically.

A treatment plant drawn with one symbol for all units of a stage, the sludge in dark grey, one aeration tank out of service and one pump with a fault:

![Flow Scheme Tile of a treatment plant](../assets/flow_scheme_tile_plant.png)

Whole pumping stations, storm tanks and tunnels are cards with their status, level and key figures, e.g. for the overview of a catchment:

![Flow Scheme Tile of a catchment](../assets/flow_scheme_tile_catchment.png)

### First steps

1. Open the component "Flow Scheme Tile" and its execution dialog.
2. Enter a **scheme**, e.g. `C1 > 3*P > C2 > 2*O`. All other inputs are optional.
3. Enter values as JSON object into **data**, with the names of the elements as keys:

    ```json
    {
      "C1": {"label": "Wet well", "level": 3.4, "max": 5},
      "P1": 48.1,
      "P2": 44.3,
      "P3": {"value": 0, "state": "fault"}
    }
    ```

4. Execute. The tile is the output **tile** of type [ANY](./data_types/any.md) and is also rendered by the [experimental dashboarding](./dashboarding.md).

Water only flows through the lines that carry water according to the data, e.g. not behind pumps standing still or closed valves. Hovering an element shows further values.

### Showing measurements

Wire the measurements to the input **values** (MULTITSFRAME) and write the names of the metrics into the data instead of the values:

```json
{
  "C1": {"label": "Wet well", "level": "station.well.level", "max": 5},
  "P1": {"frequency": "station.p1.frequency", "state": "station.p1.state"},
  "_states": {"10": "standby", "20": "running", "90": "fault"}
}
```

`_states` says what the codes of measured states mean. All values shown belong to the same time, which the tile shows: the last one at which all measured numbers have a value. States, which are often only written when they change, have their last value before this time, so choose a time range that reaches back far enough to contain it. Units come from the [metadata](./attached_metadata.md) of the metrics, if available.

### What else is possible

- weirs with the height of the water above or below their crest
- further outlets like overflows and sludge outlets, and lines for sludge, air, gas and chemicals
- shapes and equipment of tanks, e.g. clarifiers, digesters, mixers and aeration
- frames around parts of a plant, and repeated elements drawn once with the number in operation
- a headline value with its normal range, and lines as thick as their flows

The documentation of the component describes all of this and has complete examples to copy.
