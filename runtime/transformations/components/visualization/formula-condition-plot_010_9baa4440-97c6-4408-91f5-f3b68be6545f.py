"""Documentation for Formula Condition Plot

# Formula Condition Plot

## Description
Plots up to five timeseries, each with its own y axis or with a shared one, and marks the points
in time at which a condition is true, e.g. `a > 100`.

Connect the timeseries you need to the inputs **a**, **b**, **c**, **d** and **e** and write a
condition with these letters as formula, e.g. `(a > 25) & (b < 1)`. The formula is written like in
the component "Formula Calculator" and calculated separately for each point in time. At the
points in time at which it is true, the values of all connected timeseries are marked in the
highlight color, red by default.

Optionally, the ranges of consecutive points in time at which the condition is true are shaded in
the highlight color, and the points in time are marked by vertical lines.

## Inputs
* **a**, **b**, **c**, **d**, **e** (SERIES, optional): The timeseries to plot and to use in the
  formula. Only connect the ones you need. Each of them is plotted, also if the formula does not
  use it.
* **formula** (STRING): The condition, e.g. `a > 100`.
* **highlight_color** (STRING, optional, default "ki.red"): The color of the marks, e.g. a fuseki
  color like "ki.purple", a named color like "red" or a hex code like "#eb6962".
* **shade_ranges** (BOOLEAN, optional, default True): Shades the ranges of consecutive points in
  time at which the condition is true, semi-transparently in the highlight color. Switch it off
  with False.
* **vertical_lines** (BOOLEAN, optional, default False): Marks the points in time at which the
  condition is true by vertical lines in the highlight color. If the ranges are shaded, only the
  start and the end of each range. Switch it on with True.
* **same_y_axis** (BOOLEAN, optional, default False): Plots all timeseries with a shared y axis
  instead of one y axis for each of them, e.g. to compare timeseries with the same unit like in
  `a > b`. Switch it on with True.
* **title** (STRING, optional, default no title): The title above the plot, e.g.
  "Cooling in the heat". Like all texts in plotly plots, it may contain HTML tags, e.g.
  `<b>bold</b>` or `<br>` for a line break, so write `&lt;` for `<`, e.g. `a &lt; 10`.
* **show_legend** (BOOLEAN, optional, default True): Shows the legend of the timeseries and the
  formula. Switch it off with False, so that the plot takes its space.
* **legend_position** (STRING, optional, default "below"): The position of the legend: "below"
  the plot, "above" it (below the title) or on the "right" of it like in the plots with multiple
  y axes, regardless of case.
* **time_zone_from_metadata** (BOOLEAN, optional, default True): Calculates the formula in the
  time zone of the metadata of the timeseries, like the "Formula Calculator", e.g. for conditions
  on the hour of the day in German time. Switch it off with False to calculate the formula in the
  time zones the timeseries have, usually UTC.

## Outputs
* **plot** (PLOTLYJSON): The plot of the timeseries with the marks.

## The plot
Each connected timeseries is plotted as a line in its own color with its own y axis on the right
in the same color, which can be moved and scaled individually by dragging it. With same_y_axis,
all timeseries share one y axis on the right instead, so that their values can be compared
directly. The legend names the timeseries by their input and, if their metadata contain them, by
their name and unit, e.g. `a: Temperature [°C]`.

At each point in time at which the condition is true, the value of each connected timeseries is
marked by a dot in the highlight color, if the timeseries has a value at this point in time. The
legend shows the formula next to such a dot, also if the condition is true at no point in time.
Clicking on it hides and shows all marks.

A range of consecutive points in time at which the condition is true reaches from the first to
the last of these points in time. A range of a single point in time has no width, so that only
its dots (and its vertical line) mark it.

The colors of the timeseries are fuseki colors which differ from the default highlight color
red: green for a, blue for b, purple for c, yellow for d and gray for e. If the highlight color is
one of them, the timeseries from this one on have the next color, and e is light green.

## How to write a condition
The formula is written exactly like in the "Formula Calculator", whose documentation explains
everything it can contain: the inputs a, b, c, d, e, numbers, `+ - * / **`, functions like
`sqrt(a)`, methods of the timeseries like `a.mean()`, `abcde` for all connected timeseries, `meta`
for their metadata, `resample(a, "1h", "mean")` for means, totals and other aggregations in
intervals like hours or days, its shortcuts like `hourly_mean(a)` or `daily_sum(a)`, running totals
like `daily_cumsum(a)`, running integrals like `daily_cumintegral(a, time_unit="1h")`, Python and
lines of Python code before the formula, also in one line with it, each followed by `;`. Conditions in particular use:
* `>`, `>=`, `<` and `<=` for greater (or equal) and smaller (or equal) than, e.g. `a > 100`
* `==` for equal and `!=` for not equal (instead of `=` and `<>` in Excel)
* `&` for and, `|` for or and `~` for not to combine conditions, like with pandas Series, each
  condition in brackets, e.g. `(a > 25) & (b < 1)` or `((a > 25) | (c > 25)) & (b < 1)`
  (instead of AND, OR and NOT in Excel)

Write each condition in brackets, as usual with pandas Series, since Python calculates `&`, `|`
and `~` before comparisons, e.g. in helper functions. Python's `and`, `or` and `not` are meant for
single values like `a.max() > 100`, not for timeseries, and so are comparisons in a row like
`10 < a < 20`: Write `(a > 10) & (a < 20)` instead.

Uppercase and lowercase letters matter: Write `a`, not `A`.

## Examples
The following examples are complete formulas, which you can copy. Each one marks the points in
time at which the text after it is true.

### Comparisons
* `a > 100` : a is greater than 100 (also `>=`, `<` and `<=`)
* `a > b` : a is greater than b
* `a == 0` : a is 0
* `a != b` : a and b differ
* `(a > 10) & (a < 20)` : a is between 10 and 20
* `a.between(10, 20)` : a is between 10 and 20, including 10 and 20
* `~a.between(10, 20)` : a is outside of the range from 10 to 20 (Excel: NOT)

### Combined conditions
* `(a > 25) & (b < 1)` : a is greater than 25 and at the same time b is smaller than 1
  (Excel: AND)
* `(a > 100) | (b > 100)` : at least one of a and b is greater than 100 (Excel: OR)
* `((a > 25) | (c > 25)) & (b < 1)` : a or c is greater than 25 and at the same time b is smaller
  than 1
* `(abcde > 100).any(axis=1)` : at least one of the connected timeseries is greater than 100
* `(abcde > 100).all(axis=1)` : all connected timeseries are greater than 100

### Limits from the metadata
* `a > meta.a.max` : a is greater than its property max
* `(a < meta.a.min) | (a > meta.a.max)` : a is outside of the range from its property min to its
  property max

### Outliers and changes
* `abs(a - a.mean()) > 3 * a.std()` : a deviates from its mean by more than 3 standard
  deviations, e.g. to find outliers
* `a > a.quantile(0.9)` : a is among the highest 10 percent of its values
* `abs(a.diff()) > 10` : a has changed by more than 10 since its previous value
* `a > a.rolling("1h").mean() * 1.2` : a is more than 20 percent above its moving average of the
  last hour
* `a.rolling(3).min() > 100` : the last 3 values of a are greater than 100
* `abs(a - b) > 5` : a and b differ by more than 5
* `a / b * 100 > 90` : a is more than 90 percent of b

### Times of the day and week
* `a.where(a.index.hour < 6) > 100` : a is greater than 100 between midnight and 6:00
* `a.where(a.index.day_of_week >= 5) > 0` : a is greater than 0 on a Saturday or Sunday

### Hourly and daily values
* `hourly_mean(a) > 100` : the mean of a in an hour is greater than 100, marked at the start of
  the hour
* `resample(a, "30min", "max", at="center") > 100` : the largest value of a in 30 minutes is
  greater than 100, marked at their center, e.g. at 10:15 for 10:00 to 10:30
* `daily_sum(a, at="center") > 1000` : the daily total of a is greater than 1000, marked at 12:00
  of the day
* `daily_sum(a, at="center", max_gap="15min") < 1000` : the daily total of a is smaller than 1000,
  marked at 12:00 of the day, only on the days without gaps longer than 15 minutes, whose missing
  values would make the total too small
* `daily_cumsum(a) > 100` : the running total of a, which starts again every day at midnight, is
  greater than 100
* `daily_cumintegral(a, time_unit="1h") > 100` : the energy in kWh of a power a in kW since
  midnight is greater than 100
* `a, b = hourly_mean([a, b]); a > b` : the hourly mean of a is greater than that of b, marked at
  the start of the hour, also if a and b have values at different points in time

### Missing values
* `a.isna()` : a has no value, e.g. to see the values of the other timeseries there

## Good to know
* **Points in time**: The condition is calculated at the points in time of the timeseries it uses.
  Values of different timeseries are only combined at exactly the same points in time: If a point in
  time exists in a, but not in b, `a > b` is false there. If your timeseries have different points
  in time, first bring them to common points in time, e.g. with
  `a, b = resample([a, b], "15min", "mean"); a > b` or
  `a.resample("15min").mean() > b.resample("15min").mean()`.
* **Hourly and daily values**: A condition on `resample(a, ...)` or its shortcuts like
  `daily_sum(a)` is calculated at the points in time of its results, e.g. at the start of each hour
  or at 12:00 of each day. The timeseries are marked there if they have a value at these points in
  time. If lines of Python code before the formula resample the timeseries, e.g. in
  `a, b = daily_sum([a, b], at="center"); a > b`, they are still plotted with their own values, and
  the legend shows only the formula after these lines, `a > b`.
* **Ranges**: Points in time are consecutive if the condition has no point in time in between at
  which it is false. Points in time of connected timeseries which the formula does not use do
  not matter.
* **Missing values** count as false, e.g. `a > 100` is false where a has no value.
* **Numbers** count as true, except 0, like in Excel, if the formula results in numbers instead
  of True and False.
* **Days and hours** are those in the time zone of the metadata of the timeseries, see the
  input time_zone_from_metadata and the "Formula Calculator".
* **Error messages** tell you what to change, e.g. if the formula uses b but nothing is connected
  to the input b.

## Details
The formula is calculated by the component "Formula Calculator" (0.1.0), see its documentation,
including the time zone in which it is calculated with time_zone_from_metadata. Its result
has to be a timeseries (pandas Series), whose values are converted to True and False: numbers
other than 0 and True are true, 0, False and missing values are false.

The values of the connected timeseries are converted to floating point numbers before they are
plotted, so that True and False values are plotted as 1 and 0. The plot shows the points in time
in the time zone in which the calling system shows points in time (`plot_target_timezone`), e.g.
in the hetida platform the time zone of the tenant or of the user viewing the plot, otherwise in
UTC. Points in time without a time zone are shown as they are.

The shaded ranges and the vertical lines are drawn on a hidden y axis from the bottom to the top
of the plot, which zooming does not change, so that they always reach from the bottom to the top.
All shaded ranges are a single trace, and so are all vertical lines.

The legend entry of the formula is a trace of its own with a single missing value, since plotly
does not show traces without values in the legend, e.g. the marks if the condition is true at no
point in time.

The plot is 200 pixels high like the plots with multiple y axes, plus the space of a title and of
a legend above or below it, so that they do not take the space of the plot. If they need more
than one line, e.g. a legend of long names in a narrow plot, the plot becomes lower.
"""

import base64
import copy
import html

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pytest
from hdhelpers import resolve_color, set_agnostic_theme, set_dt_ticks
from hdhelpers.metadata import get_series_display_name, get_series_unit
from hdhelpers.plot_target_settings import get_plot_target_settings
from hdhelpers.plotting.color import FUSEKI_COLORS
from pandas.api.types import is_numeric_dtype

from hdutils import (
    ComponentInputValidationException,
    parse_value,
    plotly_datetimes,
    plotly_fig_to_json_dict,
)
from hetdesrun.component.load import import_comp

# "Formula Calculator", which calculates the formula
formula_calculator = import_comp("1e0e71d0-cd86-4068-bf11-19df7d002737")

SERIES_INPUT_NAMES = formula_calculator.SERIES_INPUT_NAMES

DEFAULT_HIGHLIGHT_COLOR = "ki.red"

# The colors of the timeseries a, b, c, d and e: fuseki colors which are neither the default
# highlight color red nor orange, which is hard to tell apart from red. If the highlight color is
# one of them, the timeseries from this one on have the next color, so that e has the last one.
LINE_COLORS = [
    resolve_color(name)
    for name in ("ki.green", "ki.blue", "ki.purple", "ki.yellow", "ki.gray", "ki.lightgreen")
]

# The opacity of the shaded ranges, through which the grid stays visible
SHADING_OPACITY = 0.25

# Larger than the dots plotly draws on lines with few points, so that the marks cover them
MARKER_SIZE = 8

# The number of characters of the formula the legend shows at most, so that it does not take the
# space of the plot
LEGEND_FORMULA_LENGTH = 60

# The share of the width of the plot each y axis takes, like in the plots with multiple y axes
Y_AXIS_WIDTH = 0.06

# The height of the plot like in the plots with multiple y axes, and the height a title adds: the
# space above the plot a title of one line with TITLE_PAD takes, so that it does not take the
# space of the plot
HEIGHT = 200
TITLE_PAD = {"t": 8, "b": 4}
TITLE_HEIGHT = 26

# The layouts of the legend by the values of legend_position: in rows above or below the plot or
# in a column on the right of it, like in the plots with multiple y axes
LEGEND_LAYOUTS = {
    # at the bottom of the plot, below the labels of the points in time
    "below": {
        "orientation": "h",
        "x": 0,
        "xanchor": "left",
        "yref": "container",
        "y": 0,
        "yanchor": "bottom",
    },
    # right above the plot, below the title
    "above": {"orientation": "h", "x": 0, "xanchor": "left", "y": 1, "yanchor": "bottom"},
    "right": {"orientation": "v", "x": 1.02, "xanchor": "left", "y": 1, "yanchor": "top"},
}
DEFAULT_LEGEND_POSITION = "below"

# The height a legend of one row above or below the plot adds, so that it does not take the space
# of the plot
LEGEND_HEIGHT = 29

# The messages of the "Formula Calculator" explaining mistakes, for conditions where they differ
MESSAGES = formula_calculator.MESSAGES | {
    "empty": "Please enter a condition, e.g. a > 100.",
    "no_timeseries": (
        "The formula does not calculate a condition for each point in time. Use at least one of"
        " the inputs a, b, c, d, e, e.g. a > 100. Single values like a.mean() can be used in a"
        " condition, e.g. a > a.mean(), and conditions for all connected timeseries are written"
        " like (abcde > 100).any(axis=1)."
    ),
    "not_a_condition": (
        "The formula has to result in True or False for each point in time, e.g. a > 100, but"
        " its result contains values which are neither True or False nor numbers."
    ),
    "legend_position": 'Please enter "below", "above" or "right" as legend_position.',
}

ENGLISH = formula_calculator.Language(formula_input_name="formula", messages=MESSAGES)


def as_condition(result, language):
    """True where the result of the formula is true, False elsewhere

    Numbers other than 0 count as true, like in Excel, and missing values as false.
    """
    # True and False count as numbers as well
    if not is_numeric_dtype(result):
        # e.g. points in time
        raise formula_calculator.formula_error(language.messages["not_a_condition"], language)
    return result.astype("float64").fillna(0) != 0


def true_ranges(condition):
    """The starts and ends of the ranges of consecutive points in time at which it is true

    >>> condition = pd.Series([True, True, False, True], index=[1, 2, 3, 4])
    >>> starts, ends = true_ranges(condition)
    >>> starts.tolist(), ends.tolist()
    ([1, 4], [2, 4])
    """
    condition = condition.sort_index(kind="stable")
    starts = condition & ~condition.shift(1, fill_value=False)
    ends = condition & ~condition.shift(-1, fill_value=False)
    return condition.index[starts.to_numpy()], condition.index[ends.to_numpy()]


def compute_plot_positions(num_y_axes, horizontal_relative_space_per_y_axis=0.06, side="left"):
    """
    returns tuple plot_area_x_ratio, y_positions

    Like in "SingleTSFrame Plot with multiple Y Axes": First assumes that a y axis horizontally
    fits into 6% of the total figure width and tries to reserve enough horizontal space to match
    that exactly up to a limit of reserving half the available width.

    If that is not possible it reserves exactly 0.5 times the total width and
    uniformly arranges the y axis positions (now having less than 6% horizontal space
    and therefore maybe overlapping)
    """

    hor_ratio = horizontal_relative_space_per_y_axis

    if num_y_axes * hor_ratio < 0.5:
        positions = [1 - x * hor_ratio - hor_ratio * (side == "right") for x in range(num_y_axes)]
        plot_area_x_ratio = 1 - num_y_axes * hor_ratio
    else:
        plot_area_x_ratio = 0.5
        positions = [1 - x * 0.5 / num_y_axes for x in range(num_y_axes)]
    return plot_area_x_ratio, positions


def display_time_zone():
    """The time zone in which the calling system shows points in time, e.g. the tenant's

    UTC without one, blank like missing.
    """
    plot_target_time_zone = (get_plot_target_settings().plot_target_timezone or "").strip()
    return "UTC" if plot_target_time_zone == "" else plot_target_time_zone


def line_colors(highlight_color):
    """The colors of the timeseries a, b, c, d and e, without the highlight color"""
    return [color for color in LINE_COLORS if color.lower() != highlight_color.strip().lower()][
        : len(SERIES_INPUT_NAMES)
    ]


def trace_name(input_name, series):
    """The input, and the name and unit of the metadata of the series if they contain them

    E.g. "a: Temperature [°C]", or "a" for a timeseries without metadata.
    """
    name = get_series_display_name(series)
    unit = get_series_unit(series)
    text = input_name if name is None else f"{input_name}: {name}"
    if unit not in (None, ""):
        text += f" [{unit}]"
    # plotly reads text in < > as HTML tags
    return html.escape(text, quote=False)


def legend_text(formula, language):
    """The formula for the legend, in one line and shortened if it is long"""
    expression = formula_calculator.parse_formula(formula, language).expression
    if len(expression) > LEGEND_FORMULA_LENGTH:
        expression = expression[: LEGEND_FORMULA_LENGTH - 1] + "…"
    # plotly reads text in < > as HTML tags and & as entities, e.g. in (a < b) & (c > d)
    return html.escape(expression, quote=False)


def shading_trace(starts, ends, color, name):
    """The ranges from the starts to the ends shaded from the bottom to the top of the plot

    As areas of a single trace, separated by None.
    """
    x = []
    y = []
    for start, end in zip(plotly_datetimes(starts), plotly_datetimes(ends), strict=True):
        x += [start, start, end, end, start, None]
        y += [0, 1, 1, 0, 0, None]
    return go.Scatter(
        x=x,
        y=y,
        mode="lines",
        line={"width": 0},
        fill="toself",
        fillcolor=color,
        opacity=SHADING_OPACITY,
        hoverinfo="skip",
        name=name,
        legendgroup="condition",
        showlegend=False,
    )


def vertical_lines_trace(points_in_time, color, name):
    """Vertical lines from the bottom to the top of the plot at the points in time

    As lines of a single trace, separated by None.
    """
    x = []
    y = []
    for point_in_time in plotly_datetimes(points_in_time):
        x += [point_in_time, point_in_time, None]
        y += [0, 1, None]
    return go.Scatter(
        x=x,
        y=y,
        mode="lines",
        line={"color": color, "width": 1},
        hoverinfo="skip",
        name=name,
        legendgroup="condition",
        showlegend=False,
    )


def legend_position_key(legend_position, language):
    """The key of LEGEND_LAYOUTS for the legend position, regardless of case

    "below" if it is None or blank.
    """
    key = (legend_position or "").strip().lower() or DEFAULT_LEGEND_POSITION
    if key not in LEGEND_LAYOUTS:
        raise formula_calculator.invalid_input_error(
            language.messages["legend_position"], "legend_position"
        )
    return key


def legend_entry_trace(color, name):
    """The legend entry of the marks, hiding and showing them all

    Also if the condition is true at no point in time: plotly does not show traces without
    points in the legend, so it has a single missing point.
    """
    return go.Scatter(
        x=[None],
        y=[None],
        mode="markers",
        marker={"color": color, "size": MARKER_SIZE},
        hoverinfo="skip",
        name=name,
        legendgroup="condition",
        showlegend=True,
    )


def timeseries_y_axis(position, color, *, grid):
    """A y axis on the right for timeseries, in their color or, if None, in that of the theme"""
    axis = {
        "overlaying": "y",
        "position": position,
        "side": "right",
        "tickfont": {"size": 12},
        "showline": True,
        "showgrid": grid,
        "zeroline": False,
    }
    if color is not None:
        axis["tickfont"]["color"] = color
        axis["linecolor"] = color
    return axis


def condition_figure(
    series_inputs,
    condition,
    name,
    *,
    highlight_color,
    shade_ranges,
    vertical_lines,
    same_y_axis,
    title,
    show_legend,
    legend_position,
):
    """The plot of the connected series inputs with the marks where the condition is true

    The name of the condition is shown in the legend at the legend position, a key of
    LEGEND_LAYOUTS, unless show_legend is False. With same_y_axis, all series share one y axis,
    otherwise each one has its own. The plot has no title if the title is None or blank.
    """
    time_zone = display_time_zone()
    condition = formula_calculator.in_time_zone(condition, time_zone)
    true_points_in_time = condition.index[condition.to_numpy()]
    highlight = resolve_color(highlight_color)
    colors = line_colors(highlight)

    connected = {
        input_name: series for input_name, series in series_inputs.items() if series is not None
    }
    plot_area_width, positions = compute_plot_positions(
        1 if same_y_axis else len(connected), Y_AXIS_WIDTH, side="right"
    )
    layout = {
        # automargin, so that the bottom margin fits the labels of the points in time
        "xaxis": {"domain": [0, plot_area_width], "automargin": True},
        # for the shaded ranges and the vertical lines, from the bottom (0) to the top (1) of the
        # plot, hidden and not zoomed. The y axes of the timeseries overlay it, so that the
        # ranges are drawn below their lines.
        "yaxis": {"range": [0, 1], "fixedrange": True, "visible": False},
        "height": HEIGHT,
        "margin": {"l": 0, "r": 0, "b": 0, "t": 5, "pad": 0},
        "showlegend": show_legend,
    }
    if title is not None and title.strip() != "":
        # at the top, above a legend above the plot, and automargin, so that the top margin fits
        # the title, also with several lines
        layout["title"] = {
            "text": title,
            "automargin": True,
            "yref": "container",
            "y": 1,
            "yanchor": "top",
            "pad": TITLE_PAD,
        }
        layout["height"] += TITLE_HEIGHT
    if show_legend:
        layout["legend"] = dict(LEGEND_LAYOUTS[legend_position])
        if legend_position != "right":
            layout["height"] += LEGEND_HEIGHT

    traces = []
    if shade_ranges:
        starts, ends = true_ranges(condition)
        traces.append(shading_trace(starts, ends, highlight, name))
        lines_at = starts.union(ends)
    else:
        lines_at = true_points_in_time
    if vertical_lines:
        traces.append(vertical_lines_trace(lines_at, highlight, name))

    if same_y_axis:
        # in the color of the theme, since it belongs to all timeseries
        layout["yaxis2"] = timeseries_y_axis(positions[0], None, grid=True)

    marks = []
    for number, (input_name, series) in enumerate(connected.items()):
        color = colors[SERIES_INPUT_NAMES.index(input_name)]
        axis_number = 2 if same_y_axis else number + 2
        axis = f"y{axis_number}"
        if not same_y_axis:
            # grid only for one of the y axes, since the grids of several do not match
            layout[f"yaxis{axis_number}"] = timeseries_y_axis(
                positions[number], color, grid=number == 0
            )
        shown = formula_calculator.in_time_zone(series, time_zone)
        traces.append(
            go.Scatter(
                x=plotly_datetimes(shown.index),
                y=shown.to_numpy(),
                name=trace_name(input_name, series),
                line={"color": color},
                yaxis=axis,
            )
        )
        marked = shown[shown.index.isin(true_points_in_time) & shown.notna().to_numpy()]
        marks.append(
            go.Scatter(
                x=plotly_datetimes(marked.index),
                y=marked.to_numpy(),
                mode="markers",
                marker={"color": highlight, "size": MARKER_SIZE},
                name=name,
                legendgroup="condition",
                # in the legend by the legend entry of all marks
                showlegend=False,
                yaxis=axis,
            )
        )

    # the marks after all lines, so that they are drawn on top of them, and their legend entry
    # after the legend entries of the lines
    fig = go.Figure(data=[*traces, *marks, legend_entry_trace(highlight, name)], layout=layout)
    set_agnostic_theme(fig)
    if isinstance(condition.index, pd.DatetimeIndex):
        set_dt_ticks(fig)
    return fig


def condition_plot(
    formula,
    series_inputs,
    language,
    *,
    highlight_color,
    shade_ranges,
    vertical_lines,
    same_y_axis,
    title,
    show_legend,
    legend_position,
    time_zone_from_metadata,
):
    """The plot of the series inputs a, b, c, d and e with the marks where the formula is true

    Explains mistakes in the formula in the given language.
    """
    if highlight_color is None or highlight_color.strip() == "":
        highlight_color = DEFAULT_HIGHLIGHT_COLOR
    legend_position = legend_position_key(legend_position, language)
    result = formula_calculator.calculate(
        formula, series_inputs, language, time_zone_from_metadata=time_zone_from_metadata
    )
    condition = as_condition(result, language)
    numbers = {
        input_name: formula_calculator.as_numbers(series, input_name, language)
        for input_name, series in series_inputs.items()
        if series is not None
    }
    return condition_figure(
        numbers,
        condition,
        legend_text(formula, language),
        highlight_color=highlight_color,
        shade_ranges=shade_ranges,
        vertical_lines=vertical_lines,
        same_y_axis=same_y_axis,
        title=title,
        show_legend=show_legend,
        legend_position=legend_position,
    )


# ***** DO NOT EDIT LINES BELOW *****
# These lines may be overwritten if component details or inputs/outputs change.
COMPONENT_INFO = {
    "inputs": {
        "a": {"data_type": "SERIES", "default_value": None},
        "b": {"data_type": "SERIES", "default_value": None},
        "c": {"data_type": "SERIES", "default_value": None},
        "d": {"data_type": "SERIES", "default_value": None},
        "e": {"data_type": "SERIES", "default_value": None},
        "formula": {"data_type": "STRING"},
        "highlight_color": {"data_type": "STRING", "default_value": "ki.red"},
        "shade_ranges": {"data_type": "BOOLEAN", "default_value": True},
        "vertical_lines": {"data_type": "BOOLEAN", "default_value": False},
        "same_y_axis": {"data_type": "BOOLEAN", "default_value": False},
        "title": {"data_type": "STRING", "default_value": None},
        "show_legend": {"data_type": "BOOLEAN", "default_value": True},
        "legend_position": {"data_type": "STRING", "default_value": "below"},
        "time_zone_from_metadata": {"data_type": "BOOLEAN", "default_value": True},
    },
    "outputs": {
        "plot": {"data_type": "PLOTLYJSON"},
    },
    "name": "Formula Condition Plot",
    "category": "Visualization",
    "description": "Plots up to five timeseries and marks where a condition on them is true",
    "version_tag": "0.1.0",
    "tags": ["base"],
    "id": "9baa4440-97c6-4408-91f5-f3b68be6545f",
    "revision_group_id": "ad70012d-5cbf-470d-9d87-1151e4d2feda",
    "state": "RELEASED",
    "released_timestamp": "2026-11-30T12:00:00+00:00",
}

from hdutils import parse_default_value  # noqa: E402, F401


def main(
    *,
    formula,
    a=parse_default_value(COMPONENT_INFO, "a"),
    b=parse_default_value(COMPONENT_INFO, "b"),
    c=parse_default_value(COMPONENT_INFO, "c"),
    d=parse_default_value(COMPONENT_INFO, "d"),
    e=parse_default_value(COMPONENT_INFO, "e"),
    highlight_color="ki.red",
    shade_ranges=True,
    vertical_lines=False,
    same_y_axis=False,
    title=None,
    show_legend=True,
    legend_position="below",
    time_zone_from_metadata=True,
):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    # write your function code here.
    fig = condition_plot(
        formula,
        {"a": a, "b": b, "c": c, "d": d, "e": e},
        ENGLISH,
        highlight_color=highlight_color,
        shade_ranges=shade_ranges,
        vertical_lines=vertical_lines,
        same_y_axis=same_y_axis,
        title=title,
        show_legend=show_legend,
        legend_position=legend_position,
        time_zone_from_metadata=time_zone_from_metadata,
    )
    return {"plot": plotly_fig_to_json_dict(fig)}


TEST_WIRING_FROM_PY_FILE_IMPORT = {
    "input_wirings": [
        {
            "workflow_input_name": "a",
            "filters": {
                "value": '{"2026-07-01T00:00:00Z": 16.0, "2026-07-01T01:00:00Z": 15.5, "2026-07-01T02:00:00Z": 15.0, "2026-07-01T03:00:00Z": 15.0, "2026-07-01T04:00:00Z": 15.5, "2026-07-01T05:00:00Z": 16.5, "2026-07-01T06:00:00Z": 18.0, "2026-07-01T07:00:00Z": 20.0, "2026-07-01T08:00:00Z": 22.0, "2026-07-01T09:00:00Z": 24.0, "2026-07-01T10:00:00Z": 25.5, "2026-07-01T11:00:00Z": 27.0, "2026-07-01T12:00:00Z": 28.5, "2026-07-01T13:00:00Z": 29.5, "2026-07-01T14:00:00Z": 30.0, "2026-07-01T15:00:00Z": 29.5, "2026-07-01T16:00:00Z": 28.0, "2026-07-01T17:00:00Z": 26.5, "2026-07-01T18:00:00Z": 25.0, "2026-07-01T19:00:00Z": 23.0, "2026-07-01T20:00:00Z": 21.0, "2026-07-01T21:00:00Z": 19.5, "2026-07-01T22:00:00Z": 18.0, "2026-07-01T23:00:00Z": 17.0}'
            },
        },
        {
            "workflow_input_name": "b",
            "filters": {
                "value": '{"2026-07-01T00:00:00Z": 0.0, "2026-07-01T01:00:00Z": 0.0, "2026-07-01T02:00:00Z": 0.0, "2026-07-01T03:00:00Z": 0.0, "2026-07-01T04:00:00Z": 0.0, "2026-07-01T05:00:00Z": 0.0, "2026-07-01T06:00:00Z": 0.0, "2026-07-01T07:00:00Z": 0.0, "2026-07-01T08:00:00Z": 0.5, "2026-07-01T09:00:00Z": 1.5, "2026-07-01T10:00:00Z": 0.0, "2026-07-01T11:00:00Z": 0.0, "2026-07-01T12:00:00Z": 3.0, "2026-07-01T13:00:00Z": 4.0, "2026-07-01T14:00:00Z": 4.5, "2026-07-01T15:00:00Z": 4.0, "2026-07-01T16:00:00Z": 0.0, "2026-07-01T17:00:00Z": 1.5, "2026-07-01T18:00:00Z": 2.0, "2026-07-01T19:00:00Z": 1.0, "2026-07-01T20:00:00Z": 0.0, "2026-07-01T21:00:00Z": 0.0, "2026-07-01T22:00:00Z": 0.0, "2026-07-01T23:00:00Z": 0.0}'
            },
        },
        {
            "workflow_input_name": "c",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "d",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "e",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {"workflow_input_name": "formula", "filters": {"value": "(a > 25) & (b < 1)"}},
        {
            "workflow_input_name": "highlight_color",
            "use_default_value": True,
            "filters": {"value": "ki.red"},
        },
        {
            "workflow_input_name": "shade_ranges",
            "use_default_value": True,
            "filters": {"value": "True"},
        },
        {
            "workflow_input_name": "vertical_lines",
            "use_default_value": True,
            "filters": {"value": "False"},
        },
        {
            "workflow_input_name": "same_y_axis",
            "use_default_value": True,
            "filters": {"value": "False"},
        },
        {
            "workflow_input_name": "title",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "show_legend",
            "use_default_value": True,
            "filters": {"value": "True"},
        },
        {
            "workflow_input_name": "legend_position",
            "use_default_value": True,
            "filters": {"value": "below"},
        },
        {
            "workflow_input_name": "time_zone_from_metadata",
            "use_default_value": True,
            "filters": {"value": "True"},
        },
    ]
}
RELEASE_WIRING = {
    "input_wirings": [
        {
            "workflow_input_name": "a",
            "filters": {
                "value": '{"2026-07-01T00:00:00Z": 16.0, "2026-07-01T01:00:00Z": 15.5, "2026-07-01T02:00:00Z": 15.0, "2026-07-01T03:00:00Z": 15.0, "2026-07-01T04:00:00Z": 15.5, "2026-07-01T05:00:00Z": 16.5, "2026-07-01T06:00:00Z": 18.0, "2026-07-01T07:00:00Z": 20.0, "2026-07-01T08:00:00Z": 22.0, "2026-07-01T09:00:00Z": 24.0, "2026-07-01T10:00:00Z": 25.5, "2026-07-01T11:00:00Z": 27.0, "2026-07-01T12:00:00Z": 28.5, "2026-07-01T13:00:00Z": 29.5, "2026-07-01T14:00:00Z": 30.0, "2026-07-01T15:00:00Z": 29.5, "2026-07-01T16:00:00Z": 28.0, "2026-07-01T17:00:00Z": 26.5, "2026-07-01T18:00:00Z": 25.0, "2026-07-01T19:00:00Z": 23.0, "2026-07-01T20:00:00Z": 21.0, "2026-07-01T21:00:00Z": 19.5, "2026-07-01T22:00:00Z": 18.0, "2026-07-01T23:00:00Z": 17.0}'
            },
        },
        {
            "workflow_input_name": "b",
            "filters": {
                "value": '{"2026-07-01T00:00:00Z": 0.0, "2026-07-01T01:00:00Z": 0.0, "2026-07-01T02:00:00Z": 0.0, "2026-07-01T03:00:00Z": 0.0, "2026-07-01T04:00:00Z": 0.0, "2026-07-01T05:00:00Z": 0.0, "2026-07-01T06:00:00Z": 0.0, "2026-07-01T07:00:00Z": 0.0, "2026-07-01T08:00:00Z": 0.5, "2026-07-01T09:00:00Z": 1.5, "2026-07-01T10:00:00Z": 0.0, "2026-07-01T11:00:00Z": 0.0, "2026-07-01T12:00:00Z": 3.0, "2026-07-01T13:00:00Z": 4.0, "2026-07-01T14:00:00Z": 4.5, "2026-07-01T15:00:00Z": 4.0, "2026-07-01T16:00:00Z": 0.0, "2026-07-01T17:00:00Z": 1.5, "2026-07-01T18:00:00Z": 2.0, "2026-07-01T19:00:00Z": 1.0, "2026-07-01T20:00:00Z": 0.0, "2026-07-01T21:00:00Z": 0.0, "2026-07-01T22:00:00Z": 0.0, "2026-07-01T23:00:00Z": 0.0}'
            },
        },
        {
            "workflow_input_name": "c",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "d",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "e",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {"workflow_input_name": "formula", "filters": {"value": "(a > 25) & (b < 1)"}},
        {
            "workflow_input_name": "highlight_color",
            "use_default_value": True,
            "filters": {"value": "ki.red"},
        },
        {
            "workflow_input_name": "shade_ranges",
            "use_default_value": True,
            "filters": {"value": "True"},
        },
        {
            "workflow_input_name": "vertical_lines",
            "use_default_value": True,
            "filters": {"value": "False"},
        },
        {
            "workflow_input_name": "same_y_axis",
            "use_default_value": True,
            "filters": {"value": "False"},
        },
        {
            "workflow_input_name": "title",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "show_legend",
            "use_default_value": True,
            "filters": {"value": "True"},
        },
        {
            "workflow_input_name": "legend_position",
            "use_default_value": True,
            "filters": {"value": "below"},
        },
        {
            "workflow_input_name": "time_zone_from_metadata",
            "use_default_value": True,
            "filters": {"value": "True"},
        },
    ]
}


# Unit tests, see https://hetida.github.io/hetida-designer/user_guide/component_writing/unit_testing/
# ruff: noqa: S101


def timeseries(*values, start="2026-01-01T00:00:00Z"):
    return pd.Series(
        values,
        index=pd.date_range(start, periods=len(values), freq="h"),
        dtype="float64",
    )


def hours(*numbers, day="2026-01-01"):
    """The points in time at the hours of the day, as the plot shows them"""
    return [pd.Timestamp(f"{day}T{number:02d}:00") for number in numbers]


def points_in_time(x):
    """The x coordinates of a trace as points in time, None for the gaps between areas or lines"""
    return [None if value is None else pd.Timestamp(value) for value in x]


def values(y):
    """The y coordinates of a trace, which plotly encodes in base64 for numpy arrays"""
    if isinstance(y, dict):
        return np.frombuffer(base64.b64decode(y["bdata"]), dtype=y["dtype"]).tolist()
    return y


def lines(plot):
    """The traces of the timeseries"""
    return [trace for trace in plot["data"] if "yaxis" in trace and "mode" not in trace]


def marks(plot):
    """The traces of the marks of the timeseries"""
    return [trace for trace in plot["data"] if trace.get("mode") == "markers" and "yaxis" in trace]


def legend_entries(plot):
    """The traces shown in the legend"""
    return [trace for trace in plot["data"] if trace.get("showlegend", True)]


def marked(plot):
    """The points in time of the marks of each timeseries"""
    return [points_in_time(trace["x"]) for trace in marks(plot)]


def shading_traces(plot):
    return [trace for trace in plot["data"] if trace.get("fill") == "toself"]


def vertical_lines_traces(plot):
    return [trace for trace in plot["data"] if trace.get("mode") == "lines" and "fill" not in trace]


def areas(trace):
    """The x coordinates of the areas or lines of the trace, which are separated by None"""
    result = [[]]
    for x in points_in_time(trace["x"]):
        if x is None:
            result.append([])
        else:
            result[-1].append(x)
    return [area for area in result if area != []]


def shaded(plot):
    """The x coordinates of the shaded areas"""
    (trace,) = shading_traces(plot)
    return areas(trace)


def vertical_lines_at(plot):
    """The x coordinates of the vertical lines"""
    (trace,) = vertical_lines_traces(plot)
    return areas(trace)


def test_run_with_test_wiring():
    plot = main(
        **{
            inp_wiring["workflow_input_name"]: parse_value(
                inp_wiring["filters"]["value"],
                COMPONENT_INFO["inputs"][inp_wiring["workflow_input_name"]]["data_type"],
                nullable=True,
            )
            for inp_wiring in TEST_WIRING_FROM_PY_FILE_IMPORT["input_wirings"]
        }
    )["plot"]

    assert [trace["name"] for trace in lines(plot)] == ["a", "b"]
    assert marked(plot) == [hours(10, 11, 16, day="2026-07-01")] * 2
    assert [values(trace["y"]) for trace in marks(plot)] == [[25.5, 27.0, 28.0], [0.0, 0.0, 0.0]]
    # the range at 16:00 has no width
    assert shaded(plot) == [
        hours(10, 10, 11, 11, 10, day="2026-07-01"),
        hours(16, 16, 16, 16, 16, day="2026-07-01"),
    ]
    assert vertical_lines_traces(plot) == []


def documented_example_formulas():
    examples = __doc__.split("\n## Examples\n")[1].split("\n## Good to know\n")[0]
    return [line.split("`")[1] for line in examples.splitlines() if line.startswith("* `")]


def test_documented_examples_can_be_plotted():
    formulas = documented_example_formulas()
    assert len(formulas) > 20

    values = [0.5, 40.0, 160.0, -9.0, 12.0, 101.0, np.nan]
    # different values for each input, e.g. 40.0, 160.0, ... for b
    series = {
        name: formula_calculator.with_metadata(
            timeseries(*values[number:], *values[:number]), {"max": 100.0, "min": -5.0}
        )
        for number, name in enumerate(SERIES_INPUT_NAMES)
    }
    unmarked = []
    for formula in formulas:
        plot = main(formula=formula, **series)["plot"]
        assert len(lines(plot)) == len(SERIES_INPUT_NAMES), formula
        if all(trace["x"] == [] for trace in marks(plot)):
            unmarked.append(formula)
    # most of them mark something, e.g. not a.where(a.index.day_of_week >= 5) > 0 on a Thursday
    assert len(unmarked) < len(formulas) / 3


def test_all_connected_timeseries_are_plotted_and_marked_where_they_have_values():
    plot = main(
        formula="a > 1",
        a=timeseries(1.0, 2.0, 3.0),
        b=timeseries(10.0, np.nan, 30.0),
        d=timeseries(100.0, 200.0, 300.0, start="2026-01-01T01:00:00Z"),
    )["plot"]

    assert [trace["name"] for trace in lines(plot)] == ["a", "b", "d"]
    assert [trace["yaxis"] for trace in lines(plot)] == ["y2", "y3", "y4"]
    assert marked(plot) == [hours(1, 2), hours(2), hours(1, 2)]
    assert [values(trace["y"]) for trace in marks(plot)] == [[2.0, 3.0], [30.0], [100.0, 200.0]]
    assert [trace["yaxis"] for trace in marks(plot)] == ["y2", "y3", "y4"]


def test_each_timeseries_has_its_own_y_axis_on_the_right():
    plot = main(formula="a > b", a=timeseries(1.0), b=timeseries(2.0), c=timeseries(3.0))["plot"]

    layout = plot["layout"]
    axes = [layout[f"yaxis{number}"] for number in (2, 3, 4)]
    assert [axis["side"] for axis in axes] == ["right"] * 3
    assert [axis["overlaying"] for axis in axes] == ["y"] * 3
    positions = [axis["position"] for axis in axes]
    assert positions == sorted(positions, reverse=True)
    assert layout["xaxis"]["domain"][1] <= min(positions)
    assert [axis["linecolor"] for axis in axes] == [trace["line"]["color"] for trace in lines(plot)]
    # the hidden y axis of the shaded ranges and the vertical lines
    assert layout["yaxis"]["visible"] is False
    assert layout["yaxis"]["fixedrange"] is True
    assert layout["yaxis"]["range"] == [0, 1]


def test_timeseries_can_share_a_y_axis():
    plot = main(
        formula="a > b",
        a=timeseries(1.0, 3.0),
        b=timeseries(2.0, 2.0),
        c=timeseries(3.0, 4.0),
        same_y_axis=True,
        vertical_lines=True,
    )["plot"]

    layout = plot["layout"]
    assert [trace["yaxis"] for trace in lines(plot) + marks(plot)] == ["y2"] * 6
    assert {key for key in layout if key.startswith("yaxis")} == {"yaxis", "yaxis2"}
    axis = layout["yaxis2"]
    assert axis["side"] == "right"
    assert axis["overlaying"] == "y"
    assert axis["showgrid"] is True
    assert layout["xaxis"]["domain"][1] <= axis["position"]
    # in the color of the theme instead of the color of one of the timeseries
    assert "linecolor" not in axis
    assert "color" not in axis["tickfont"]
    assert len({trace["line"]["color"] for trace in lines(plot)}) == 3
    assert marked(plot) == [hours(1)] * 3
    # still from the bottom to the top of the hidden y axis
    assert "yaxis" not in shading_traces(plot)[0]
    assert "yaxis" not in vertical_lines_traces(plot)[0]


@pytest.mark.parametrize("title", [None, "", " "])
def test_no_title_by_default(title):
    plot = main(formula="a > 0", a=timeseries(1.0), title=title)["plot"]

    assert "title" not in plot["layout"]
    assert plot["layout"]["height"] == HEIGHT + LEGEND_HEIGHT


def test_the_plot_can_have_a_title():
    plot = main(formula="a > 0", a=timeseries(1.0), title="<b>Cooling</b><br>in the heat")["plot"]

    # with the formatting of plotly
    assert plot["layout"]["title"]["text"] == "<b>Cooling</b><br>in the heat"
    assert plot["layout"]["title"]["automargin"] is True
    # at the top, also with a legend above the plot
    assert plot["layout"]["title"]["yref"] == "container"
    assert plot["layout"]["title"]["y"] == 1
    # so that the title does not take the space of the plot
    assert plot["layout"]["height"] == HEIGHT + TITLE_HEIGHT + LEGEND_HEIGHT


@pytest.mark.parametrize("legend_position", [None, "", " ", "below", "Below "])
def test_the_legend_is_below_the_plot_by_default(legend_position):
    plot = main(formula="a > 0", a=timeseries(1.0), legend_position=legend_position)["plot"]

    legend = plot["layout"]["legend"]
    assert legend["orientation"] == "h"
    # at the bottom, below the labels of the points in time
    assert (legend["yref"], legend["y"], legend["yanchor"]) == ("container", 0, "bottom")
    # so that the legend does not take the space of the plot
    assert plot["layout"]["height"] == HEIGHT + LEGEND_HEIGHT


def test_the_legend_can_be_above_the_plot_below_the_title():
    plot = main(formula="a > 0", a=timeseries(1.0), title="Cooling", legend_position="ABOVE")[
        "plot"
    ]

    legend = plot["layout"]["legend"]
    assert legend["orientation"] == "h"
    # right above the plot, while the title is at the top
    assert "yref" not in legend
    assert (legend["y"], legend["yanchor"]) == (1, "bottom")
    assert plot["layout"]["height"] == HEIGHT + TITLE_HEIGHT + LEGEND_HEIGHT


def test_the_legend_can_be_on_the_right_of_the_plot():
    plot = main(formula="a > 0", a=timeseries(1.0), legend_position="right")["plot"]

    legend = plot["layout"]["legend"]
    assert legend["orientation"] == "v"
    assert legend["x"] > 1
    # it takes width instead of height
    assert plot["layout"]["height"] == HEIGHT


@pytest.mark.parametrize("legend_position", ["left", "bottom", "unten"])
def test_other_legend_positions(legend_position):
    with pytest.raises(ComponentInputValidationException) as exc_info:
        main(formula="a > 0", a=timeseries(1.0), legend_position=legend_position)

    assert exc_info.value.extra_information["invalid_component_inputs"] == ["legend_position"]
    assert '"below", "above" or "right"' in str(exc_info.value)


def test_the_marks_are_red_and_the_timeseries_have_other_fuseki_colors():
    plot = main(
        formula="a > 0",
        **{name: timeseries(1.0) for name in SERIES_INPUT_NAMES},
        vertical_lines=True,
    )["plot"]

    red = resolve_color("ki.red")
    assert {trace["marker"]["color"] for trace in marks(plot)} == {red}
    assert shading_traces(plot)[0]["fillcolor"] == red
    assert vertical_lines_traces(plot)[0]["line"]["color"] == red
    colors = [trace["line"]["color"] for trace in lines(plot)]
    assert len(set(colors)) == len(SERIES_INPUT_NAMES)
    assert set(colors) <= set(FUSEKI_COLORS.values())
    assert red not in colors
    # which is hard to tell apart from red
    assert resolve_color("ki.orange") not in colors


@pytest.mark.parametrize("highlight_color", ["ki.blue", "#80B0EC"])
def test_the_highlight_color_can_be_chosen_and_no_timeseries_has_it(highlight_color):
    plot = main(
        formula="a > 0",
        **{name: timeseries(1.0) for name in SERIES_INPUT_NAMES},
        highlight_color=highlight_color,
    )["plot"]

    assert {trace["marker"]["color"] for trace in marks(plot)} == {resolve_color(highlight_color)}
    colors = [trace["line"]["color"] for trace in lines(plot)]
    assert len(set(colors)) == len(SERIES_INPUT_NAMES)
    assert resolve_color("ki.blue") not in colors


@pytest.mark.parametrize("highlight_color", [None, "", " "])
def test_without_highlight_color_the_marks_are_red(highlight_color):
    plot = main(formula="a > 0", a=timeseries(1.0), highlight_color=highlight_color)["plot"]

    assert marks(plot)[0]["marker"]["color"] == resolve_color("ki.red")


def test_named_colors_can_be_used():
    plot = main(formula="a > 0", a=timeseries(1.0), highlight_color="crimson")["plot"]

    assert marks(plot)[0]["marker"]["color"] == "crimson"


@pytest.mark.parametrize(
    ("values", "ranges"),
    [
        ([1, 1, 0, 1, 1, 1, 0, 0, 1], [(0, 1), (3, 5), (8, 8)]),
        ([0, 0, 0], []),
        ([1, 1, 1], [(0, 2)]),
        ([0, 1, 0], [(1, 1)]),
    ],
)
def test_ranges_of_consecutive_points_in_time_are_shaded(values, ranges):
    plot = main(formula="a > 0", a=timeseries(*values))["plot"]

    assert shaded(plot) == [hours(start, start, end, end, start) for start, end in ranges]
    (trace,) = shading_traces(plot)
    # from the bottom to the top of the hidden y axis
    assert "yaxis" not in trace
    assert trace["y"] == [0, 1, 1, 0, 0, None] * len(ranges)
    assert 0 < trace["opacity"] < 1


def test_points_in_time_of_timeseries_not_used_in_the_formula_do_not_split_ranges():
    plot = main(
        formula="a > 0",
        a=timeseries(1.0, 1.0),
        b=pd.Series([5.0], index=pd.DatetimeIndex(["2026-01-01T00:30:00Z"])),
    )["plot"]

    assert shaded(plot) == [hours(0, 0, 1, 1, 0)]


def test_missing_values_end_ranges():
    plot = main(formula="a > 0", a=timeseries(1.0, np.nan, 1.0))["plot"]

    assert shaded(plot) == [hours(0, 0, 0, 0, 0), hours(2, 2, 2, 2, 2)]


def test_unsorted_points_in_time_are_shaded_in_order():
    plot = main(formula="a > 0", a=timeseries(1.0, 0.0, 1.0, 1.0).iloc[[3, 0, 2, 1]])["plot"]

    assert shaded(plot) == [hours(0, 0, 0, 0, 0), hours(2, 2, 3, 3, 2)]


def test_ranges_need_not_be_shaded():
    plot = main(formula="a > 0", a=timeseries(1.0, 1.0), shade_ranges=False)["plot"]

    assert shading_traces(plot) == []
    assert marked(plot) == [hours(0, 1)]


@pytest.mark.parametrize(
    ("shade_ranges", "lines_at"),
    [(True, [0, 2, 4, 6]), (False, [0, 1, 2, 4, 5, 6])],
)
def test_vertical_lines_mark_the_points_in_time_or_the_starts_and_ends_of_ranges(
    shade_ranges, lines_at
):
    plot = main(
        formula="a > 0",
        a=timeseries(1.0, 1.0, 1.0, 0.0, 1.0, 1.0, 1.0),
        shade_ranges=shade_ranges,
        vertical_lines=True,
    )["plot"]

    assert vertical_lines_at(plot) == [hours(hour, hour) for hour in lines_at]
    (trace,) = vertical_lines_traces(plot)
    # from the bottom to the top of the hidden y axis
    assert "yaxis" not in trace
    assert trace["y"] == [0, 1, None] * len(lines_at)


def test_a_range_of_a_single_point_in_time_has_one_vertical_line():
    plot = main(formula="a > 0", a=timeseries(0.0, 1.0, 0.0), vertical_lines=True)["plot"]

    assert vertical_lines_at(plot) == [hours(1, 1)]


def test_no_vertical_lines_by_default():
    plot = main(formula="a > 0", a=timeseries(1.0, 0.0, 1.0))["plot"]

    assert vertical_lines_traces(plot) == []


def test_the_legend_shows_the_formula_once_for_all_marks():
    plot = main(
        formula="(a < b) & (b > 1)", a=timeseries(1.0), b=timeseries(2.0), vertical_lines=True
    )["plot"]

    condition_traces = [trace for trace in plot["data"] if trace.get("legendgroup") == "condition"]
    # the marks of a and b, the shaded ranges, the vertical lines and the legend entry
    assert len(condition_traces) == 5
    # escaped, since plotly would take "< b) & (b >" for an HTML tag
    assert {trace["name"] for trace in condition_traces} == {"(a &lt; b) &amp; (b &gt; 1)"}
    assert [trace["showlegend"] for trace in condition_traces].count(True) == 1
    # after the timeseries
    assert [trace["name"] for trace in legend_entries(plot)] == [
        "a",
        "b",
        "(a &lt; b) &amp; (b &gt; 1)",
    ]
    assert plot["layout"]["showlegend"] is True


@pytest.mark.parametrize("shade_ranges", [True, False])
def test_the_legend_shows_the_formula_also_if_the_condition_is_true_nowhere(shade_ranges):
    plot = main(
        formula="a > 100",
        a=timeseries(1.0, 2.0),
        b=timeseries(3.0, 4.0),
        shade_ranges=shade_ranges,
        vertical_lines=True,
    )["plot"]

    assert marked(plot) == [[], []]
    *_, entry = legend_entries(plot)
    assert entry["name"] == "a &gt; 100"
    assert entry["marker"]["color"] == resolve_color("ki.red")
    # since plotly does not show traces without points in the legend
    assert entry["x"] == [None]
    assert entry["legendgroup"] == "condition"


def test_the_legend_can_be_switched_off():
    plot = main(formula="a > 0", a=timeseries(1.0), show_legend=False)["plot"]

    assert plot["layout"]["showlegend"] is False
    assert plot["layout"]["height"] == HEIGHT


def test_the_legend_shows_the_formula_in_its_last_line_and_shortens_long_formulas():
    plot = main(
        formula="def high(x):\n    return x > 0\n\nhigh(a)" + " | high(a)" * 10,
        a=timeseries(1.0),
    )["plot"]

    (name,) = {trace["name"] for trace in plot["data"] if trace.get("legendgroup") == "condition"}
    assert name.startswith("high(a) | high(a)")
    assert len(name) == LEGEND_FORMULA_LENGTH
    assert name.endswith("…")


def test_timeseries_are_named_by_their_input_and_the_name_and_unit_of_their_metadata():
    a = formula_calculator.with_metadata(timeseries(1.0), {})
    plot = main(formula="a > b", a=a, b=timeseries(2.0))["plot"]

    assert [trace["name"] for trace in lines(plot)] == ["a: Water level [m]", "b"]


def test_values_are_plotted_as_numbers():
    plot = main(
        formula="a > 0",
        a=timeseries(1.0, 2.0),
        b=pd.Series([True, False], index=timeseries(1.0, 2.0).index),
    )["plot"]

    assert values(lines(plot)[1]["y"]) == [1.0, 0.0]


def test_values_which_are_not_numbers():
    with pytest.raises(ComponentInputValidationException) as exc_info:
        main(formula="a > 0", a=timeseries(1.0), b=pd.Series(["x"], index=timeseries(1.0).index))

    assert exc_info.value.extra_information["invalid_component_inputs"] == ["b"]


# for the nullable "boolean"
@pytest.mark.filterwarnings("ignore:Engine has switched to 'python':RuntimeWarning")
@pytest.mark.parametrize(
    ("formula", "marked_hours"),
    [
        ("a", [0, 2, 3]),
        ("a.where(a > 1)", [2, 3]),
        ("a * 0", []),
        ("(a > 1).astype(int)", [2, 3]),
        ('(a > 1).astype("boolean")', [2, 3]),
    ],
)
def test_numbers_other_than_0_count_as_true(formula, marked_hours):
    plot = main(formula=formula, a=timeseries(1.0, 0.0, 2.0, np.inf))["plot"]

    assert marked(plot) == [hours(*marked_hours)]


# for the points in time with time zone
@pytest.mark.filterwarnings("ignore:Engine has switched to 'python':RuntimeWarning")
@pytest.mark.parametrize(
    ("formula", "invalid_input", "message_part"),
    [
        ("", "formula", "enter a condition, e.g. a > 100"),
        ("a = 1", "formula", "comparisons with == and !="),
        ("c > 1", "c", "no timeseries connected to the input c"),
        ("A > 1", "formula", "a instead of A"),
        ("a.max() > 1", "formula", "does not calculate a condition for each point in time"),
        ("abcde > 1", "formula", "(abcde > 100).any(axis=1)"),
        ("a.index.to_series()", "formula", "neither True or False nor numbers"),
    ],
)
def test_errors_explain_what_to_change(formula, invalid_input, message_part):
    with pytest.raises(ComponentInputValidationException) as exc_info:
        main(formula=formula, a=timeseries(1.0), b=timeseries(2.0))

    assert exc_info.value.extra_information["invalid_component_inputs"] == [invalid_input]
    assert message_part in str(exc_info.value)


def test_conditions_on_resampled_values_are_marked_at_their_points_in_time():
    # 1, 2, 3, 4 in the first hour and 5, 6, 7, 8 in the second, every 15 minutes
    a = pd.Series(
        [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0],
        index=pd.date_range("2026-01-01T00:00:00Z", periods=8, freq="15min"),
    )

    at_start = main(formula='resample(a, "1h", "mean") > 3', a=a)["plot"]
    at_center = main(formula='resample(a, "1h", "mean", at="center") > 3', a=a)["plot"]

    # only the mean of the second hour, 6.5, is greater than 3
    assert marked(at_start) == [hours(1)]
    assert marked(at_center) == [[pd.Timestamp("2026-01-01T01:30")]]


def test_timeseries_resampled_before_the_formula_are_plotted_with_their_own_values():
    # 1, 2, 3, 4 in the first hour and 5, 6, 7, 8 in the second, every 15 minutes
    index = pd.date_range("2026-01-01T00:00:00Z", periods=8, freq="15min")
    a = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0], index=index)
    b = pd.Series(4.0, index=index)

    plot = main(formula='a, b = resample([a, b], "1h", "mean"); a > b', a=a, b=b)["plot"]

    # only the mean of the second hour, 6.5, is greater than 4
    assert marked(plot) == [hours(1), hours(1)]
    assert [values(trace["y"]) for trace in lines(plot)] == [a.tolist(), b.tolist()]
    (name,) = {trace["name"] for trace in plot["data"] if trace.get("legendgroup") == "condition"}
    assert name == "a &gt; b"


def test_metadata_can_be_used():
    a = formula_calculator.with_metadata(timeseries(5.0, 25.0, 15.0), {"max": 20.0})
    plot = main(formula="a > meta.a.max", a=a)["plot"]

    assert marked(plot) == [hours(1)]


def test_points_in_time_are_shown_in_the_plot_target_time_zone():
    plot = formula_calculator.with_plot_target_time_zone(
        "Europe/Berlin",
        lambda: main(formula="a > 0", a=timeseries(1.0, 0.0), b=timeseries(3.0, 4.0)),
    )["plot"]

    # 00:00 UTC is 01:00 in German time
    assert [points_in_time(trace["x"]) for trace in lines(plot)] == [hours(1, 2)] * 2
    assert marked(plot) == [hours(1)] * 2
    assert shaded(plot) == [hours(1, 1, 1, 1, 1)]


@pytest.mark.parametrize(
    ("time_zone_from_metadata", "marked_hours"),
    # 05:00 UTC is 06:00 in German time
    [(True, [0, 1, 2, 3, 4]), (False, [0, 1, 2, 3, 4, 5])],
)
def test_conditions_on_times_of_the_day_are_calculated_in_the_time_zone_of_the_metadata(
    time_zone_from_metadata, marked_hours
):
    a = formula_calculator.with_time_zone(timeseries(*[1.0] * 7), "Europe/Berlin")
    plot = main(
        formula="a.where(a.index.hour < 6) > 0",
        a=a,
        time_zone_from_metadata=time_zone_from_metadata,
    )["plot"]

    # in UTC, since there is no plot target time zone
    assert marked(plot) == [hours(*marked_hours)]


def test_inputs_are_not_changed():
    a = formula_calculator.with_metadata(timeseries(1.0, 2.0), {"max": 1.5})
    a_before = a.copy(deep=True)
    attrs_before = copy.deepcopy(a.attrs)
    b = timeseries(3.0, 4.0)

    formula_calculator.with_plot_target_time_zone(
        "Europe/Berlin", lambda: main(formula="a > meta.a.max", a=a, b=b)
    )

    pd.testing.assert_series_equal(a, a_before)
    assert a.attrs == attrs_before
    pd.testing.assert_series_equal(b, timeseries(3.0, 4.0))
