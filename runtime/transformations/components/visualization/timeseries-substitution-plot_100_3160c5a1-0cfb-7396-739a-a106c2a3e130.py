"""Documentation for Timeseries Substitution Plot

# Timeseries Substitution Plot

## Description
Apply a substitution to a timeseries and plot the results together with ignored, replaced and new values marked.

## Inputs
* **raw_values** (Pandas Series): The original (raw) values. Entries should be numeric and Index should be a DateTime Index.
* **substitution_series** (Pandas Series): The substitution series containing replacement and new values as well as null/NaN values where original values should be ignored.

## Outputs
* **substituted_ts_plot** (Plotly Json): The plot showing the substituted (new) timeseries and additionally marks for the replaced values, ignored values and added values.

## Details
Use this component to see how a substitution is applied. Substitution allows to
* replace existing values
* add new values
* ignore original values

## Examples
The json input of a typical call of this component is
```
{
        "raw_values": {
    "2020-07-01T00:00:00Z": 0,
    "2020-07-02T00:00:00Z": 17,
    "2020-07-03T00:00:00Z": 18,
    "2020-07-04T00:00:00Z": 3,
    "2020-07-04T08:00:00Z": 15,
    "2020-07-04T14:00:00Z": 16,
    "2020-07-04T18:00:00Z": 19,
    "2020-07-07T00:00:00Z": 6,
    "2020-07-08T00:00:00Z": 7
                },
        "substitution_series": {
    "2020-07-02T00:00:00Z": 1.0,
    "2020-07-03T00:00:00Z": 2.0,
    "2020-07-04T08:00:00Z": null,
    "2020-07-04T14:00:00Z": null,
    "2020-07-04T18:00:00Z": null,
    "2020-07-05T00:00:00Z": 4,
    "2020-07-06T00:00:00Z": 5,
    "2020-07-09T00:00:00Z": 18.0,
    "2020-07-10T00:00:00Z": 19.0
                }
}
```
"""

# add your own imports here
import pandas as pd
import plotly.io as pio
from plotly.graph_objects import Figure

from hdutils import plotly_datetimes, plotly_fig_to_json_dict

pio.templates.default = None


def handle_substitutions(original_series, substitution_series):
    """Applies substituion series on raw values

    The substitution series can contain
    * replacement values (at indices occuring in original)
    * new values (values at indices not in original)
    * null values at indices in original marking values for invalidation (ignoring)

    Returns a tuple of pandas Series objects
        (completely_handled, replaced_values, replacements, new_values, ignored_values)
    """

    new = original_series.copy().astype(float)
    deleted = new.loc[substitution_series.notna().reindex(new.index, fill_value=False)]

    kept_before_replacing = new.loc[substitution_series.notna().reindex(new.index, fill_value=True)]  # noqa: F841

    replaced_originals = new.loc[substitution_series.notna().reindex(new.index, fill_value=False)]

    replacements = substitution_series.reindex(original_series.index).dropna()

    new_values = substitution_series.loc[~substitution_series.index.isin(original_series.index)]

    completely_handled_series = new.copy()
    completely_handled_series = completely_handled_series.loc[
        substitution_series.notna().reindex(completely_handled_series.index, fill_value=True)
    ]
    completely_handled_series.update(substitution_series)
    completely_handled_series = pd.concat([completely_handled_series, new_values])

    return (
        completely_handled_series.sort_index(),
        replaced_originals,
        replacements,
        new_values,
        deleted,
    )


def substituted_data_plot(
    raw_values: pd.Series,
    substitutions: pd.Series,
    message_series: pd.Series = None,  # noqa: ARG001
    traces_opts: dict = {},  # noqa: B006
    layout_opts: dict = {  # noqa: B006
        "xaxis_title": "Time",
        "yaxis_title": "Values",
        "autosize": True,
        "height": 200,
    },
    line_opts: dict = {},  # noqa: B006, ARG001
) -> Figure:
    """Create a single time series line plot Plotly figure

    Returns the plotly figure object.
    """

    fig = Figure()

    s1 = raw_values.sort_index()
    s1 = s1.loc[~s1.index.duplicated(keep="first")]

    s2 = substitutions.sort_index()
    s2 = s2.loc[~s2.index.duplicated(keep="first")]

    (
        completely_handled_series,
        replaced_originals,
        replacements,
        new_values,
        deleted,
    ) = handle_substitutions(s1, s2)

    fig.add_scatter(
        x=plotly_datetimes(completely_handled_series.index),
        y=completely_handled_series,
        mode="markers+lines",
        name=(raw_values.name + "_substituted" if raw_values.name else "raw_values_substituted"),
        line_color="blue",
        opacity=0.6,
    )  # Not what is desired - need a line

    fig.add_scatter(
        x=plotly_datetimes(replaced_originals.index),
        y=replaced_originals,
        mode="markers",
        name="replaced raw values",
        line_color="orange",
        marker={"size": 10, "opacity": 0.6},
    )  # Not what is desired - need a line

    fig.add_scatter(
        x=plotly_datetimes(deleted.index),
        y=deleted,
        mode="markers",
        name="ignored raw values",
        line_color="red",
        marker={"symbol": "x", "size": 10, "opacity": 0.6},
    )  # Not what is desired - need a line

    fig.add_scatter(
        x=plotly_datetimes(new_values.index),
        y=new_values,
        mode="markers",
        name="added values",
        line_color="green",
        marker={"symbol": "cross", "size": 10, "opacity": 0.6},
    )  # Not what is desired - need a line

    fig.update_layout(**layout_opts)  # see https://plotly.com/python/figure-labels/
    fig.update_traces(traces_opts)  # set line color?

    fig.update_layout(margin={"l": 0, "r": 0, "b": 0, "t": 5, "pad": 0})

    fig.update_yaxes(automargin=True)
    fig.update_xaxes(automargin=True)
    return fig


# ***** DO NOT EDIT LINES BELOW *****
# These lines may be overwritten if component details or inputs/outputs change.
COMPONENT_INFO = {
    "inputs": {
        "raw_values": {"data_type": "SERIES"},
        "substitution_series": {"data_type": "SERIES"},
    },
    "outputs": {
        "substituted_ts_plot": {"data_type": "PLOTLYJSON"},
    },
    "name": "Timeseries Substitution Plot",
    "category": "Visualization",
    "description": "Apply a substitution to a timeseries and plot the results together with ignored, replaced and new values",  # noqa: E501
    "version_tag": "1.0.0",
    "tags": ["base"],
    "id": "3160c5a1-0cfb-7396-739a-a106c2a3e130",
    "revision_group_id": "3160c5a1-0cfb-7396-739a-a106c2a3e130",
    "state": "RELEASED",
    "released_timestamp": "2022-02-09T17:33:29.721225+00:00",
}

from hdutils import parse_default_value  # noqa: E402, F401


def main(*, raw_values, substitution_series):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    # write your function code here.
    return {
        "substituted_ts_plot": plotly_fig_to_json_dict(
            substituted_data_plot(raw_values, substitution_series)
        )
    }


TEST_WIRING_FROM_PY_FILE_IMPORT = {
    "input_wirings": [
        {
            "workflow_input_name": "raw_values",
            "filters": {
                "value": '{\n    "2020-07-01T00:00:00.000Z": 0,\n    "2020-07-02T00:00:00.000Z": 17,\n    "2020-07-03T00:00:00.000Z": 18,\n    "2020-07-04T00:00:00.000Z": 3,\n    "2020-07-04T08:00:00.000Z": 15,\n    "2020-07-04T14:00:00.000Z": 16,\n    "2020-07-04T18:00:00.000Z": 19,\n    "2020-07-07T00:00:00.000Z": 6,\n    "2020-07-08T00:00:00.000Z": 7\n}'
            },
        },
        {
            "workflow_input_name": "substitution_series",
            "filters": {
                "value": '{\n    "2020-07-02T00:00:00.000Z": 1.0,\n    "2020-07-03T00:00:00.000Z": 2.0,\n    "2020-07-04T08:00:00.000Z": null,\n    "2020-07-04T14:00:00.000Z": null,\n    "2020-07-04T18:00:00.000Z": null,\n    "2020-07-05T00:00:00.000Z": 4,\n    "2020-07-06T00:00:00.000Z": 5,\n    "2020-07-09T00:00:00.000Z": 18.0,\n    "2020-07-10T00:00:00.000Z": 19.0\n}'
            },
        },
    ]
}
RELEASE_WIRING = {
    "input_wirings": [
        {
            "workflow_input_name": "raw_values",
            "filters": {
                "value": '{\n    "2020-07-01T00:00:00.000Z": 0,\n    "2020-07-02T00:00:00.000Z": 17,\n    "2020-07-03T00:00:00.000Z": 18,\n    "2020-07-04T00:00:00.000Z": 3,\n    "2020-07-04T08:00:00.000Z": 15,\n    "2020-07-04T14:00:00.000Z": 16,\n    "2020-07-04T18:00:00.000Z": 19,\n    "2020-07-07T00:00:00.000Z": 6,\n    "2020-07-08T00:00:00.000Z": 7\n}'
            },
        },
        {
            "workflow_input_name": "substitution_series",
            "filters": {
                "value": '{\n    "2020-07-02T00:00:00.000Z": 1.0,\n    "2020-07-03T00:00:00.000Z": 2.0,\n    "2020-07-04T08:00:00.000Z": null,\n    "2020-07-04T14:00:00.000Z": null,\n    "2020-07-04T18:00:00.000Z": null,\n    "2020-07-05T00:00:00.000Z": 4,\n    "2020-07-06T00:00:00.000Z": 5,\n    "2020-07-09T00:00:00.000Z": 18.0,\n    "2020-07-10T00:00:00.000Z": 19.0\n}'
            },
        },
    ]
}
