"""Documentation for Formula Calculator

# Formula Calculator

## Description
Calculates a formula with up to five timeseries, similar to a formula in Excel.

Connect the timeseries you need to the inputs **a**, **b**, **c**, **d** and **e** and write a
formula with these letters, e.g. `(a + b) / 2` for the mean of a and b. The formula is calculated
separately for each point in time: The result at 10:00 is calculated from the values of a and b
at 10:00, the result at 10:15 from the values at 10:15, and so on.

Methods of the timeseries can be used as well, e.g. `a - a.mean()` for the deviation of a from its
mean, `a.rolling("1h").mean()` for the moving average of the last hour or `abcde.std(axis=1)` for
the standard deviation of all connected timeseries at each point in time.

The metadata of the timeseries, like the properties of their signals, can be used as well, e.g.
`a > meta.a.max` for the points in time at which a is larger than its property max.

Python can be used as well: its built-in functions like `len`, expressions like
`0 if b.empty else b` or `lambda x: x * 2`, and lines of Python code before the formula, e.g.
defining helper functions, see the examples for Python.

There is also a German version of this component: "Formelrechner".

## Inputs
* **a**, **b**, **c**, **d**, **e** (SERIES, optional): The timeseries used in the formula. Only
  connect the ones you need.
* **formula** (STRING): The formula, e.g. `(a + b) / 2`.
* **time_zone_from_metadata** (BOOLEAN, optional, default True): Calculates the formula in the
  time zone of the metadata of the timeseries, e.g. for days from midnight to midnight in German
  time, or, if their metadata specify none, in the time zone in which the calling system shows
  points in time, see the examples for time zones. Switch it off with False to calculate the
  formula in the time zones the timeseries have, usually UTC.

## Outputs
* **result** (SERIES): The result of the formula for each point in time.

## How to write a formula
Write formulas like in Excel or on a calculator:
* `+` plus, `-` minus, `*` times, `/` divided by
* `**` to the power of, e.g. `a**2` for a squared (in Excel: `^`)
* `( )` brackets, which are calculated first, e.g. `(a + b) * 2`. Without brackets, powers are
  calculated first, then times and divided by, then plus and minus. So `a + b * 2` is a plus
  twice b.
* Numbers with a point as decimal separator, e.g. `1.5`. Very large and very small numbers can
  be written like `2.5e6` for 2.5 million (2.5 times 10 to the power of 6) and `3e-3` for 0.003.
* `pi` for the number π = 3.14159...
* Functions in lowercase letters followed by brackets, e.g. `sqrt(a)` for the square root of a.
* Methods of a timeseries after a point, e.g. `a.mean()` for the mean of all values of a or
  `a.round(2)` for a rounded to 2 decimal places. All methods are listed in the
  [pandas documentation of Series](https://pandas.pydata.org/docs/reference/series.html).
* `abcde` for a table with all connected timeseries as columns, e.g. `abcde.max(axis=1)` for the
  largest value of all connected timeseries at each point in time.
* `meta` for the metadata of the connected timeseries, e.g. `meta.a.max` for the field max of the
  metadata of a, see the examples for metadata below.
* `modify_timezone(a, "Europe/Berlin")` for a with its points in time in German time, e.g. for
  days from midnight to midnight in German time if a has no metadata, see the examples for time
  zones below.
* `max_at_noon(a)` for the largest value of a on each day at 12:00 of the day,
  `max_at_noon(a, exclude_today=True)` for the same without the current day and
  `max_at_noon(a, interval_type="right_closed")` for values stamped at the end of their intervals
  like running totals, see the examples for time zones below.
* `resample(a, "1D", "sum")` for the daily totals of a, and other aggregations of a in intervals
  like 30 minutes or months, also integrals over time like the daily energy of a power, with the
  results at the start, the end or the center of the intervals, see the examples for resampling
  below.
* `pd`, `np` and `hdhelpers` for the Python libraries pandas, numpy and hdhelpers, e.g.
  `pd.Grouper(freq="D")`, `np.sign(a)` or `hdhelpers.metadata.get_series_info(a, "max")`.
* Text in quotes, e.g. durations like `"1h"` for one hour in `a.rolling("1h").mean()`.
* The built-in functions of Python, e.g. `len(a)` for the number of points in time of a.
* Python expressions like `0 if b.empty else b` (0 if b has no values, otherwise b) or
  `lambda x: x * 2` (a function doubling its value), see the examples for Python below.
* Lines of Python code before the formula, e.g. defining helper functions, which the formula in the
  last line uses, also in one line with it, each followed by `;`, see the examples for Python below.

Spaces do not matter: `a+b` is the same as `a + b`, except for the indentation of lines of Python
code. But uppercase and lowercase letters matter: Write `a` and `sqrt`, not `A` and `SQRT`.

## Differences to Excel
* The inputs a, b, c, d, e take the place of cells like A1 or B2.
* The formula does not need to start with `=` (but it may).
* Powers: `a**2` instead of `a^2`.
* Percent: `a * 19 / 100` or `a * 0.19` instead of `a * 19%`. The sign `%` is the remainder of
  a division here, e.g. `a % 60` (Excel: MOD(a, 60)).
* Comparisons: `==` for equal and `!=` for not equal instead of `=` and `<>`.
* Combining conditions: `(a > 10) & (b > 10)` instead of AND(a > 10, b > 10),
  `(a > 10) | (b > 10)` instead of OR(a > 10, b > 10) and `~(a > 10)` instead of NOT(a > 10),
  like with pandas Series. Write each condition in brackets, as usual with pandas Series, since
  Python calculates `&`, `|` and `~` before comparisons, e.g. in helper functions. Python's `and`,
  `or` and `not` are meant for single values, not for timeseries, and so are comparisons in a row
  like `10 < a < 20`: Write `(a > 10) & (a < 20)` instead.
* Empty cells count as 0 in Excel. Here, a missing value stays missing: `a + b` has no value
  where a value of a or b is missing. To count missing values as 0, write
  `a.add(b, fill_value=0)` instead of `a + b`, see the examples for missing values below.
* Logarithms: `log` is the natural logarithm (Excel: LN). The logarithm to base 10 is `log10`
  (Excel: LOG).
* Angle of a point: `arctan2(b, a)` is Excel's ATAN2(a, b), with a and b swapped.
* Functions like SUM, AVERAGE, MAX, MIN, ROUND and IF are written differently, e.g.
  `abcde.sum(axis=1)`, `abcde.mean(axis=1)`, `a.round(2)` or `a.where(c > 0, b)`, see the
  examples below.

## Examples
For the timeseries
* a: 10 at 00:00, 20 at 01:00 and 30 at 02:00
* b: 30 at 00:00, 50 at 01:00 and 40 at 02:00

the formula `(a + b) / 2` results in 20 at 00:00, 35 at 01:00 and 35 at 02:00.

The following examples are complete formulas, which you can copy.

### Basic arithmetic
* `a + b` : a plus b
* `a + b + c + d + e` : sum of all five timeseries
* `a - b` : a minus b, e.g. the difference between inflow and outflow
* `a * b` : a times b
* `a / b` : a divided by b
* `a * 2.5` : a times 2.5
* `-a` : a with the opposite sign (+/- key)
* `(a + b) / 2` : mean (average) of a and b
* `(a + b + c) / 3` : mean of a, b and c
* `1 / a` : reciprocal of a (1/x key)
* `a % 60` : remainder when dividing a by 60, e.g. the minutes after the full hours of a duration
  in minutes

### Percent
* `a * 19 / 100` : 19 percent of a
* `a * 1.19` : a plus 19 percent
* `a * (1 - 0.25)` : a minus 25 percent
* `a / b * 100` : a as percentage of b
* `(b - a) / a * 100` : change from a to b in percent

### Powers and roots
* `a**2` : a squared (x² key)
* `a**3` : a cubed
* `a**b` : a to the power of b (xʸ key)
* `10**a` : 10 to the power of a (10ˣ key)
* `sqrt(a)` : square root of a (√ key, Excel: SQRT)
* `a**(1/3)` : cube root of a
* `a**(1/b)` : b-th root of a
* `sqrt(a**2 + b**2)` : hypotenuse of a right triangle with the sides a and b (Pythagoras)

### Logarithms and exponential function
* `log(a)` : natural logarithm of a (ln key, Excel: LN)
* `log10(a)` : logarithm of a to base 10 (log key, Excel: LOG)
* `log(a) / log(2)` : logarithm of a to base 2
* `log(a) / log(b)` : logarithm of a to base b
* `exp(a)` : e to the power of a (eˣ key, Excel: EXP)
* `exp(1) * a` : a times Euler's number e = 2.71828...

### Absolute value and rounding
* `abs(a)` : absolute value of a, i.e. a without its sign (Excel: ABS)
* `abs(a - b)` : distance between a and b, always positive
* `a.round(2)` : a rounded to 2 decimal places
* `a.round()` : a rounded to a whole number. Values exactly in the middle are rounded to the even
  number, e.g. 2.5 becomes 2 and 3.5 becomes 4.
* `floor(a + 0.5)` : a rounded to a whole number like with Excel's ROUND(a, 0) for positive
  numbers, e.g. 2.5 becomes 3
* `floor(a * 100 + 0.5) / 100` : a rounded to 2 decimal places like with Excel's ROUND(a, 2) for
  positive numbers
* `floor(a)` : a rounded down to a whole number, e.g. 2.7 becomes 2 and -2.3 becomes -3 (Excel:
  INT)
* `ceil(a)` : a rounded up to a whole number, e.g. 2.3 becomes 3 and -2.7 becomes -2
* `floor(a / 15) * 15` : a rounded down to a multiple of 15

### Angles (trigonometry)
Like in Excel, angles are in radians. A full circle has 2 times π radians, which is 360 degrees.
* `sin(a)` : sine of the angle a in radians (also `cos(a)` and `tan(a)`)
* `sin(a * pi / 180)` : sine of the angle a in degrees (also with cos and tan)
* `arcsin(a)` : angle in radians whose sine is a (sin⁻¹ key, also `arccos(a)` and `arctan(a)`)
* `arcsin(a) * 180 / pi` : angle in degrees whose sine is a
* `arctan2(b, a)` : angle in radians of the point with x-coordinate a and y-coordinate b (Excel:
  ATAN2(a, b))
* `a * 180 / pi` : angle a converted from radians to degrees
* `a * pi / 180` : angle a converted from degrees to radians
* `sinh(a)` : hyperbolic sine of a (also `cosh`, `tanh`, `arcsinh`, `arccosh` and `arctanh`)

### Comparisons
A comparison results in True or False for each point in time.
* `a > 100` : True where a is greater than 100 (also `>=`, `<` and `<=`)
* `a == b` : True where a equals b
* `a != 0` : True where a is not 0
* `(a > 10) & (a < 20)` : True where a is between 10 and 20
* `a.between(10, 20)` : True where a is between 10 and 20, including 10 and 20
* `(a > 10) & (b > 10)` : True where both are greater than 10 (Excel: AND)
* `(a > 10) | (b > 10)` : True where at least one of them is greater than 10 (Excel: OR)
* `~(a > 10)` : True where a is not greater than 10 (Excel: NOT)

### Conditions, limits, larger and smaller value
* `a.where(c > 0, b)` : a where c is greater than 0, otherwise b (Excel: IF(c > 0, a, b))
* `a.where(a > 0, 0)` : a where a is greater than 0, otherwise 0 (Excel: IF(a > 0, a, 0))
* `a.where(a > 0)` : a where a is greater than 0, otherwise no value, e.g. to leave out invalid
  values
* `a.clip(0, 100)` : a limited to the range from 0 to 100, i.e. values below 0 become 0 and
  values above 100 become 100
* `a.clip(lower=b)` : the larger value of a and b (Excel: MAX(a, b))
* `a.clip(upper=b)` : the smaller value of a and b (Excel: MIN(a, b))
* `(a > 0) * a` : also a where a is greater than 0, otherwise 0, since True counts as 1 and False
  as 0 in calculations

### Statistics of a timeseries
Methods like `a.mean()` calculate a single value from all values of the timeseries a. Use them in
a formula, so that the result is a timeseries again. Such methods are `mean` (mean), `median`,
`std` (standard deviation), `var` (variance), `min`, `max`, `sum`, `count` (number of values) and
`quantile`.
* `a - a.mean()` : deviation of a from its mean
* `(a - a.mean()) / a.std()` : standardized values (z-score), i.e. the deviation from the mean in
  multiples of the standard deviation
* `abs(a - a.mean()) > 3 * a.std()` : True where a deviates from its mean by more than 3 standard
  deviations, e.g. to find outliers
* `a / a.max() * 100` : a in percent of its largest value
* `(a - a.min()) / (a.max() - a.min())` : a scaled to the range from 0 to 1
* `a / a.sum() * 100` : share of each value in the sum of all values in percent
* `a > a.quantile(0.9)` : True for the highest 10 percent of the values
* `a * 0 + a.mean()` : the mean of a at each point in time, e.g. to show it as a line in a plot

### Values over time
These methods calculate a value at each point in time from the values before:
* `a.diff()` : change from the previous value
* `a.shift(1)` : the previous value of a
* `a.pct_change() * 100` : change from the previous value in percent
* `a.cumsum()` : running total of a
* `a.cummax()` : the largest value so far (also `a.cummin()`)
* `a.rolling(5).mean()` : moving average of the last 5 values (the first 4 points in time have no
  value)
* `a.rolling("1h").mean()` : moving average of the values of the last hour (durations like
  `"15min"`, `"1h"` or `"1D"` are written in quotes)
* `a.rolling(5).std()` : moving standard deviation of the last 5 values (also `max`, `min`, `sum`
  and `median` instead of `std`)
* `a.ewm(span=10).mean()` : exponentially weighted moving average, in which recent values count
  more
* `a.resample("1h").mean()` : hourly means with one value per hour (also `"15min"` or `"1D"` and
  `sum`, `max` or `min` instead of `mean`)
* `a.resample("1D").sum()` : daily totals (days from midnight to midnight in the time zone of a,
  see the examples for time zones)

### Time zones
Days start at midnight in the time zone in which the timeseries should be evaluated according to
their metadata (`default_timezone`), e.g. in German time for timeseries from a plant in Germany,
also on the days with 23 or 25 hours on which daylight saving time starts or ends. The same
applies to hours of the day, weekdays, weeks and months. For this, the timeseries used in the
formula are converted to this time zone before the calculation. If their metadata specify
different time zones, the formula is calculated in UTC. Timeseries without a time zone in their
metadata, e.g. manual inputs, are calculated in the time zone of the other timeseries. If none of
the timeseries specifies a time zone, the formula is calculated in the time zone in which the
calling system shows points in time (`plot_target_timezone`), e.g. in the hetida platform the
time zone of the tenant or of the user viewing the result. `modify_timezone(a)` without a time
zone converts to this time zone as well. Without it, e.g. in hetida designer, the formula is
calculated in UTC. With the input time_zone_from_metadata switched off (False), the timeseries
are not converted, so that the formula is calculated in the time zones they have, usually UTC.
The result has its points in time in UTC again, like the timeseries of data sources, e.g. the
daily total of 28 March in German time at 23:00 UTC on 27 March.

`modify_timezone(a, "Europe/Berlin")` converts the points in time of a to German time, e.g. for
timeseries without metadata. Points in time without a time zone are taken as German time then.
Other time zones are written like `"Europe/London"` or `"UTC"`.
* `a.groupby(pd.Grouper(freq="D")).cumsum()` : running total of a, which starts again at midnight
  every day
* `a.where(a.index.hour < 6)` : a only from midnight to 6:00
* `a.where(a.index.day_of_week < 5)` : a only from Monday to Friday
* `max_at_noon(a)` : the largest value of a on each day at 12:00 of the day, also on the days on
  which daylight saving time starts or ends. `(max_at_noon(a) * b).dropna()` is this value times
  the value of b at 12:00 of the day, without the days on which a or b has no value.
* `max_at_noon(a, exclude_today=True)` : the same without the current day, whose largest value is
  only known after the day has ended. The values of a from midnight at the start of the current
  day on are left out.
* `max_at_noon(a, interval_type="right_closed")` : the largest value of a on each day at 12:00 of
  the day, where the value at midnight belongs to the day ending then, for values stamped at the
  end of their intervals, e.g. running totals which start again every day at midnight, see the
  cumulative daily totals below. With `exclude_today=True`, only the values after midnight at the
  start of the current day are left out.
* `modify_timezone(a, "Europe/Berlin").resample("1D").sum()` : daily totals for the days in German
  time, also if the metadata of a specify no or another time zone
* `modify_timezone(a, "UTC").resample("1D").sum()` : daily totals for the days in UTC

### Resampling
`resample(a, frequency, method)` aggregates the values of a in intervals of the frequency, e.g.
5-minute values in intervals of 30 minutes or of a day, with one result per interval. Days, weeks
and months start at midnight in the time zone the formula is calculated in, also on the days with
23 or 25 hours, see the examples for time zones. By default, like the values of timeseries in the
metadata conventions, an interval contains the values from its start to before its end, and its
result is at its start.
* `resample(a, "30min", "mean")` : the mean of each 30 minutes at their start, e.g. at 10:00 the
  mean of the values from 10:00 to before 10:30
* `resample(a, "30min", "mean", at="center")` : the same at the center of the 30 minutes, e.g. at
  10:15
* `resample(a, "1D", "sum")` : daily totals at midnight at the start of the day
* `resample(a, "1D", "sum", at="end")` : daily totals at midnight at the end of the day
* `resample(a, "1D", "max", at="center")` : the largest value of each day at 12:00 of the day,
  like `max_at_noon(a)`
* `resample(a, "1M", "sum", at="center")` : monthly totals on the 16th of the month at midnight
* `resample(a, "1h", "mean", interval_type="right_closed")` : hourly means of values stamped at
  the end of their intervals, e.g. of the 5-minute values from 10:05 to 11:00 for the hour from
  10:00 to 11:00, at its end 11:00
* `resample(a, "1D")` : daily values aggregated as the metadata of a specify
  (`default_aggregation_method`, e.g. SUM), otherwise daily means
* `resample(a, "1h", "sum", whole_only=True)` : hourly totals only of the hours the queried
  period contains completely, e.g. without the current hour
* `resample(a, "1h", "sum", whole_only="start")` : hourly totals without the incomplete first hour
  of the queried period, but with the current hour up to now
* `resample(a, "1D", "sum", data_frequency="5min", max_gap="15min")` : daily totals of 5-minute
  values, in which up to two missing values in a row are filled in, only for the days without
  longer gaps
* `resample(a, "1D", "sum", at="center", interval_type="right_closed", data_frequency="5min", max_gap="15min")` :
  the same at 12:00 for 5-minute values stamped at the end of their intervals
* `resample(a, "1D", "sum", data_frequency="5min", max_gap="15min", min_coverage=0.95)` : the
  same also for the days with longer gaps, if there are values for at least 95 percent of the day.
  Their totals lack the values of the longer gaps.
* `resample(a, "1D", "sum", data_frequency="15min", max_gap="1h", fill=0)` : daily totals of
  15-minute quantities like energy in kWh, counting up to three missing values in a row as 0 and
  leaving out the days with longer gaps
* `resample(a, "1D", "mean", data_frequency="5min", max_gap="30min", fill="ffill")` : daily
  means of 5-minute values, with gaps of up to half an hour filled in with the value before them
* `resample(a, "1D", "mean", min_coverage=0.9)` : daily means only of the days with values for
  at least 90 percent of the day, according to the data frequency of the metadata of a
* `resample(a, "1D", "max", max_gap="1h")` : the largest value of each day only for the days on
  which no two neighboring values are more than an hour apart, e.g. for timeseries without a
  fixed frequency
* `resample(a, "1D", "integral", time_unit="1h")` : the daily energy in kWh of a power in kW,
  i.e. each value times the hours it holds, also for values recorded at irregular points in time
* `resample(a, "1h", "integral", time_unit="1s", interpolation="step")` : the hourly mass in mg
  of a mass flow in mg/s, each of whose values holds until the next one
* `resample(a, "1D", "integral", time_unit="1h", max_gap="1h")` : the daily energy only for the
  days on which no two neighboring values are more than an hour apart

The values in the brackets after a:
* **frequency**: the length of the intervals, written like in pandas, e.g. "15min", "1h", "1D"
  for days, "1W" for weeks from Monday, "1M" for months, "1Q" for quarters or "1Y" for years.
  Uppercase and lowercase letters matter.
* **method**: how the values of an interval are aggregated: "mean", "sum", "min", "max",
  "median", "first", "last", "count", "std" or another aggregation of pandas, "integral" for the
  integral over time, see below, also "avg" or German names like "summe" or "mittelwert",
  regardless of case, or a function like
  `lambda values: values.max() - values.min()`. Without it, as the metadata of a specify
  (`default_aggregation_method`), otherwise the mean.
* **at**: where the results are: at the "start", the "end" or the "center" of the intervals,
  also "left", "right" or "middle", or in German "anfang", "ende", "mitte", "links" or
  "rechts", regardless of case. The center is halfway for intervals of a fixed length like
  "30min" or "1h", 12:00 for days and the 16th at midnight for months. For other intervals like
  weeks it is not clear and therefore not possible. By default at the start, and with the
  interval_type "right_closed" at the end.
* **interval_type**: which interval a value at the boundary of two intervals belongs to, e.g. at
  exactly 10:30, like the interval types of the metadata conventions: with "left_closed" (the
  same as "right_open", the default) to the interval starting there, with "right_closed" (the
  same as "left_open") to the interval ending there, e.g. for values stamped at the end of their
  intervals like in the component "Kumulierte Tagessumme", with "closed" to both and with "open"
  to none. Also in German, e.g. "links_geschlossen", "rechts_offen" or "rechtsbündig",
  regardless of case and with spaces or hyphens instead of underscores.
* **whole_only**: True leaves out the intervals the queried period of a does not contain completely,
  e.g. the first and the current day if the last 7 days up to now were queried. "start" leaves out
  only those at its start, e.g. only the first day, and "end" only those at its end, also "left" and
  "right" or in German "anfang", "links", "ende" and "rechts", regardless of case. Without a queried
  period in the metadata of a, e.g. for manual inputs, all intervals are kept.
* **data_frequency**, **max_gap**, **min_coverage** and **fill**: how gaps are handled, see
  below.
* **time_unit** and **interpolation**: for the method "integral", see below.

Intervals without values have no value, also for sums. Only "count" results in 0 for them. The
result has all intervals from the one with the first value of a to the one with its last value.

Gaps, e.g. missing 5-minute values, make the totals of their intervals too small without notice,
and they also change other aggregations. By default, resample aggregates the values there are. To
fill in short gaps and to leave out intervals with longer ones, write:
* **max_gap**: the longest time between two neighboring values which is no gap, e.g. "15min" for
  5-minute values, of which up to two in a row may be missing. Shorter gaps are filled in if the
  data frequency is known, see below, by default with values on a straight line in time between the
  values before and after, see fill. Intervals with longer gaps have no value. Without max_gap, the
  data frequency is the longest time between two values, so that each missing value is a gap, which
  is not filled in.
* **min_coverage**: the share of the time of an interval for which there have to be values,
  otherwise it has no value, e.g. 0.9 for 90 percent, by default 1, i.e. all of the time. The values
  filled in count as well. Only the time within the queried period of a counts, see below.
* **data_frequency**: the frequency of the values of a, e.g. "5min", written like the frequency
  of the intervals. Without it, the frequency the metadata of a specify for periodic values
  (`data_frequency`, see the metadata conventions). With a data frequency, each value stands for
  one period of it, before its point in time with the interval_type "right_closed", otherwise
  after it. So min_coverage is the share of the values an interval should have, e.g. 288
  5-minute values on a day, 276 or 300 on the days with 23 or 25 hours.
* **fill**: how the gaps up to max_gap are filled in: "linear" (the default) with values on a
  straight line in time between the values before and after, "ffill" with the value before,
  "bfill" with the value after or a fixed number, e.g. fill=0 for quantities which are not
  recorded when they are 0. Also "interpolate", "forward" and "backward" or in German
  "interpolieren", "vorwärts" and "rückwärts", regardless of case. fill needs max_gap and a data
  frequency.

Timeseries without a fixed frequency have no missing values which could be filled in, only time
without values. For them, max_gap is needed: The time between two neighboring values counts as
covered if it is at most max_gap long, and so does the time from the start of the interval with the
first value, or of the query if it starts later, to it and from the last value to the end of its
interval, or of the query if it ends before, e.g. now for the current day. So
`resample(a, "1D", "max", max_gap="1h", min_coverage=0.9)` has the largest value of each day on
which at most 10 percent of the time lies between values more than an hour apart. The totals and
means of such timeseries, however, depend on how often values were recorded, unlike their integrals.
With max_gap or min_coverage, also missing values (NaN) of a are gaps.

Before the start and after the end of the queried period of a, there are no values because none were
queried, which is no gap. So only the time within it counts for min_coverage, e.g. for the current
day the time up to now and for the first day of the last 7 days up to now the time from the start of
the query on. whole_only leaves out such days. With a data frequency, the time from the start of the
query to the first value and from the last value to the end of the query counts as covered as well
if it is at most max_gap long, e.g. if the value due before now is not there yet. So
`resample(a, "1D", "sum", at="center", interval_type="right_closed", whole_only="start", data_frequency="5min", max_gap="15min")`
has the total of each day without longer gaps at 12:00, without the incomplete first day, but with
the current day up to now.

The method "integral" integrates a over time, i.e. it calculates the area under its curve, e.g.
the energy in kWh of each day from a power in kW. Each value counts with the time it holds, so
that the result does not depend on how often values were recorded. For this, write:
* **time_unit**: the time unit of the values, which the integral needs, e.g. "1h" for kWh from
  kW, "1s" for mg from mg/s or "1min" for liters from l/min, written like in pandas. "1D" are 24
  hours.
* **interpolation**: how the values hold between their points in time: "linear" on a straight
  line from one value to the next, e.g. for measurements at points in time, or "step" with each
  value until the next one, e.g. for values recorded on change. With the interval_type
  "right_closed", each value holds since the value before it instead. Also "stufe" or "treppe" in
  German, regardless of case. By default "step" if the metadata of a specify values recorded on
  change (`recording_mode` "on_change") or periodic values aggregating their intervals like means
  (`recording_aggregation_method`), otherwise "linear".

The time between two values is split at the boundaries of the intervals, e.g. a value at 23:50 which
holds until the next one at 00:10 counts for 10 minutes on each day. The integral covers the time
from the first to the last value of a. With a data frequency, given or from the metadata of periodic
values, also without max_gap and min_coverage, each value stands for one period of it like above,
and two values only hold between them if they are at most one period apart. So the daily integral of
15-minute values in kW with `time_unit="1h"` and `interpolation="step"` is a quarter of their daily
total. With max_gap, given or from the metadata like above, also without min_coverage, e.g. the
heartbeat of values recorded on change, the time between values more than max_gap apart is left out,
while the first value holds back to the start of its interval or of the query and the last value
until the end of its interval or of the query, like for the time covered above, if they are at most
max_gap away. So the integral of the current day of a power recorded on change with a heartbeat of
an hour includes the time from the last value up to now, unless the last value is more than an hour
old, i.e. values are missing. min_coverage leaves out intervals like for the other methods.
Intervals without any time with values have no value.

Several timeseries are resampled the same way with a list of them, e.g.
`resample([a, b, c, d], "1D", "sum")` for the list of the daily totals of a, b, c and d, each
according to its own metadata, e.g. its queried period and data frequency. If a line before the
formula assigns them to the inputs, the formula calculates with them instead of the values of the
inputs. So the following calculates (a + b) * c / d with the daily totals at 12:00 of the days
without gaps longer than 15 minutes, without the incomplete first day:

```python
a, b, c, d = resample([a, b, c, d], "1D", "sum", at="center", whole_only="start", max_gap="15min")
(a + b) * c / d
```

Without the method, each timeseries is aggregated as its metadata specify
(`default_aggregation_method`), e.g. to totals of energies and means of temperatures. `meta.a`
remains the metadata of the input a, and `abcde` the table of the values of the inputs.

### Cumulative daily and monthly totals
The following formulas calculate what the components "Kumulierte Tagessumme" and "Kumulierte
Monatssumme" calculate: running totals which start again every day at midnight or on the 1st of
every month at midnight, in the time zone the formula is calculated in, also on the days with 23 or
25 hours, see the examples for time zones. With `closed="right"` and
`interval_type="right_closed"`, the value at midnight belongs to the day ending then, for values
stamped at the end of their intervals, e.g. 5-minute values at 00:05 for the 5 minutes from 00:00
to 00:05 (rechtsbuendig, the default of the components). Without them, the value at midnight
starts the new day, for values stamped at the start of their intervals (rechtsbuendig False).
* `a.groupby(pd.Grouper(freq="D", closed="right")).cumsum()` : running total of a, which starts
  again every day at midnight, for values stamped at the end of their intervals
* `a.groupby(pd.Grouper(freq="D")).cumsum()` : the same for values stamped at the start of their
  intervals
* `a.groupby(pd.Grouper(freq="MS", closed="right")).cumsum()` : running total of a, which starts
  again on the 1st of every month at midnight (`pd.Grouper(freq="MS")` for values stamped at the
  start of their intervals)
* `(a * 300).groupby(pd.Grouper(freq="D", closed="right")).cumsum() * 0.000001` : daily running
  total in kg of the 5-minute values of a mass flow in mg/s: Each value times the 300 seconds of
  its 5 minutes is its mass in mg (faktor_zeiteinheit of the components), and the totals times
  0.000001 are in kg (faktor_mengeneinheit).
* `resample(a, "1h", "sum", interval_type="right_closed").fillna(0).groupby(pd.Grouper(freq="D", closed="right")).cumsum()` :
  the total of the day up to each full hour, e.g. at 10:00 the total from midnight to 10:00, also
  for hours without values (frequenz "1h" of the components)
* `resample(a, "1h", "sum").fillna(0).groupby(pd.Grouper(freq="D")).cumsum()` : the same for
  values stamped at the start of their intervals, e.g. at 10:00 the total of the day up to 11:00
* `resample(a, "1D", "sum", interval_type="right_closed").fillna(0)` : the total of each whole day
  at midnight at its end (frequenz "1D")
* `resample(a.groupby(pd.Grouper(freq="D", closed="right")).cumsum(), "1D", "max", at="center", interval_type="right_closed")` :
  the largest running total of each day at 12:00 of the day (nur_maximum_bei "mitte"), with
  `at="start"` or `at="end"` at midnight at the start or the end of the day ("links" or "rechts")
* `max_at_noon(a.groupby(pd.Grouper(freq="D", closed="right")).cumsum(), interval_type="right_closed")` :
  the same at 12:00 (nur_maximum_bei "mitte"). For the result of the component "Kumulierte
  Tagessumme" (rechtsbuendig), `max_at_noon(a, interval_type="right_closed")` is the largest running
  total of each day as well, with the days in the time zone the formula is calculated in, since the
  result has no metadata. `max_at_noon(a)` would count its value at midnight, which is the total of
  the day ending then, to the new day.
* `resample(a, "1D", "sum", at="center", interval_type="right_closed")` : the total of each day at
  12:00 of the day, which is its largest running total if a has no negative values
* `resample(a, "1M", "sum", at="center", interval_type="right_closed")` : the total of each month
  on the 16th at midnight, which is its largest running total if a has no negative values

If the queried period starts in the middle of a day, e.g. for the last 24 hours, the running totals
of its first day are too small, since the values of this day before the start are missing. Like the
components, the following leaves out this day, i.e. the values up to the first midnight from the
start of the queried period on:

```python
start = hdhelpers.metadata.get_queried_interval(a)[0]
if start is not None:
    first_day = pd.Timestamp(start).tz_convert(a.index.tz).ceil("D")
    a = a[a.index > first_day]

a.groupby(pd.Grouper(freq="D", closed="right")).cumsum()
```

The value exactly at this midnight belongs to the day before and is left out with it. For values
stamped at the start of their intervals, write `a.index >= first_day` and `pd.Grouper(freq="D")`.
For months, `pd.offsets.MonthBegin().rollforward(first_day)` is the first 1st at midnight from the
start on, which takes the place of `first_day`, with `pd.Grouper(freq="MS", closed="right")`.
Without a queried period in the metadata of a, e.g. for manual inputs, all values are summed up.

With resample, `whole_only="start"` leaves out the incomplete first day or month as well, e.g.
`resample(a, "1D", "sum", at="center", interval_type="right_closed", whole_only="start")` for the
total of each day at 12:00 from the first whole day on, including the current day.

### Missing values
* `a.fillna(0)` : a with 0 instead of missing values
* `a.fillna(b)` : a with the values of b instead of missing values
* `a.ffill()` : a with the previous value instead of missing values
* `a.interpolate(method="time")` : a with missing values filled in on a straight line between the
  values before and after
* `a.dropna()` : a without the points in time with missing values
* `a.isna()` : True where a value of a is missing

`a + b` has no value where a value of a or b is missing, and no value at all if b has no values.
With the following formulas, missing values count as 0 instead, like empty cells in Excel:
* `a.add(b, fill_value=0)` : a plus b, in which a missing value of a or b counts as 0. Only
  where both values are missing, the result is missing, too.
* `a.sub(b, fill_value=0)` : a minus b, in which a missing value of a or b counts as 0
* `abcde.sum(axis=1, min_count=1)` : sum of all connected timeseries at each point in time, in
  which missing values count as 0. Only where all values are missing, the result is missing, too
  (with `abcde.sum(axis=1)` it is 0 there).
* `a.resample("1h").mean().add(b.resample("1h").mean(), fill_value=0)` : sum of the hourly means
  of a and b, e.g. for timeseries with different points in time. If a or b has no values in an
  hour, its hourly mean counts as 0.
* `abcde.resample("1h").mean().sum(axis=1, min_count=1)` : sum of the hourly means of all
  connected timeseries, in which missing hourly means count as 0

### Several timeseries at each point in time
`abcde` is a table with all connected timeseries as columns a, b, c, d and e. With `axis=1`, its
methods calculate one value from the values of all connected timeseries at each point in time.
Missing values are left out.
* `abcde.mean(axis=1)` : mean of the timeseries at each point in time (Excel: AVERAGE)
* `abcde.std(axis=1)` : standard deviation of the timeseries at each point in time (Excel:
  STDEV.S)
* `abcde.max(axis=1)` : largest value at each point in time (Excel: MAX)
* `abcde.min(axis=1)` : smallest value at each point in time (Excel: MIN)
* `abcde.max(axis=1) - abcde.min(axis=1)` : difference between the largest and the smallest value
* `abcde.sum(axis=1)` : sum of the timeseries at each point in time, in which missing values count
  as 0 (Excel: SUM)
* `abcde.median(axis=1)` : median of the timeseries at each point in time (Excel: MEDIAN)
* `abcde.count(axis=1)` : number of timeseries with a value at each point in time

### Metadata
Timeseries from data sources like the hetida platform come with metadata, e.g. their unit, the
number of decimal places to show them with and the properties of their signals. `meta.a.max` is
the field max of the metadata of a, e.g. the property max of the signal connected to a. Write
fields whose names contain spaces or other special characters in square brackets and quotes, e.g.
`meta.a["upper limit"]`. Uppercase and lowercase letters matter here, too. If the metadata do not
contain a field, the error message lists the fields they contain.
* `a > meta.a.max` : True where a is larger than its property max
* `a.where(a <= meta.a.max)` : a without the values larger than its property max, e.g. to leave
  out implausible values
* `a.clip(lower=meta.a.min, upper=meta.a.max)` : a limited to the range from its property min to
  its property max
* `a / meta.a.max * 100` : a in percent of its property max
* `(a - meta.a.min) / (meta.a.max - meta.a.min) * 100` : position of a in the range from its
  property min to its property max in percent
* `a.round(meta.a.decimals)` : a rounded to the number of decimal places of its metadata
* `a.resample("1D").agg(meta.a.default_aggregation_method.lower())` : daily values of a,
  aggregated with the aggregation method of its metadata, e.g. the mean or the sum

The functions of hdhelpers for metadata can be used as well, e.g. for the period for which the
timeseries were queried, see the
[hdhelpers documentation](https://hetida.github.io/hdhelpers/index.html#module-hdhelpers.metadata):
* `a > hdhelpers.metadata.get_series_info(a, "max")` : the same as `a > meta.a.max`
* `a.reindex(pd.date_range(hdhelpers.metadata.get_queried_interval(a)[0], hdhelpers.metadata.get_queried_interval(a)[1], freq=meta.a.data_frequency, inclusive="left"))` :
  a at all points in time of the queried period according to its data frequency, with missing
  values where a has no value, e.g. to find gaps

### Python
The built-in functions of Python and Python expressions, which pandas eval does not calculate
itself, like `x if condition else y`, `lambda` and list comprehensions, can be used as well. They
are calculated with the rules of Python: `and`, `or`, `not` and `if` work with single values like
`b.empty` or `x > 0`, but not with timeseries, and `sum`, `min` and `max` calculate with single
values, e.g. `max(a.max(), b.max())`, not at each point in time like `abcde.max(axis=1)`.
* `a + (0 if b.empty else b)` : a plus b, or a if b has no values at all (then `a + b` has no
  values)
* `a.apply(lambda x: x * 2 if x > 0 else 0)` : twice a where a is greater than 0, otherwise 0,
  calculated with a Python function (lambda) for each value
* `a.resample("1D").apply(lambda day: day.max() - day.min())` : difference between the largest
  and the smallest value of a on each day
* `a / max(a.max(), b.max())` : a divided by the largest value of a and b
* `round(a, 2)` : a rounded to 2 decimal places, like `a.round(2)`
* `(s := a + b) / s.max()` : a + b divided by its largest value, with the name s for a + b, which
  `:=` (the walrus operator) assigns
* `a, b = resample([a, b], "1h", "mean"); a - b` : the hourly means of a minus those of b, with a
  line of Python code before the formula in the same line, followed by `;`

Before the formula, lines of Python code can define helper functions and variables, which the
formula in the last line uses. For example, the following calculates the largest value of a on
each day at 12:00, times b divided by 1000, in which b counts as 0 if it has no values at all:

```python
def if_empty(series, default=0):
    return default if series.empty else series

max_at_noon(a) * if_empty(b) / 1000
```

The values of b have to be at 12:00 as well, since values are combined at the same points in
time.

The lines of Python code can also be written in one line with the formula, each followed by `;`,
e.g. `factor = 2; a * factor`. After the `:` of `def`, `if`, `for`, `while` or `with`, however, the
rest of the line belongs to it, also the formula. So in one line, write `lambda` instead of `def`,
e.g. `double = lambda x: x * 2; double(a) + double(b)`.

### Everyday examples
* `a * 1000` : cubic meters to liters
* `a / 3.6` : km/h to m/s
* `a * 9 / 5 + 32` : degrees Celsius to degrees Fahrenheit
* `a + 273.15` : degrees Celsius to Kelvin
* `a * b / 1000` : electric power in kW from the voltage a in V and the current b in A
* `b / a * 100` : efficiency in percent from the power input a and the power output b
* `pi * a**2 / 4` : area of a circle with the diameter a
* `a * b * c` : volume of a box with the length a, the width b and the height c

## Good to know
* **Points in time**: Values of different timeseries are only combined at exactly the same points in
  time. If a point in time exists in a, but not in b, the result of `a + b` has no value there. If
  your timeseries have different points in time, first bring them to common points in time, e.g.
  with `a, b = resample([a, b], "15min", "mean"); a + b`, with
  `a.resample("15min").mean() + b.resample("15min").mean()` or with the component "Resample Datetime
  Index using Mean".
* **Days** start at midnight in the time zone of the metadata of the timeseries, otherwise in the
  time zone in which the calling system shows points in time, otherwise in UTC, see the examples
  for time zones. The input time_zone_from_metadata switches this off. The result is in UTC.
* **Missing values**: Where a value is missing, the result is missing, too, except for methods
  which leave out missing values like `a.mean()` or `abcde.mean(axis=1)`. To count missing values
  as 0, use e.g. `a.add(b, fill_value=0)` instead of `a + b`, see the examples for missing values.
* **Impossible calculations** like a division by 0, the square root of a negative number or the
  logarithm of 0 do not stop the calculation. The result is then missing or infinite at this
  point in time (NaN or inf, both are shown as null in the result view).
* **e** is the fifth input, not Euler's number 2.71828... Use `exp(1)` for Euler's number and
  `exp(a)` for e to the power of a.
* **True and False** values of an input count as 1 and 0.
* **Error messages** tell you what to change, e.g. if the formula uses b but nothing is connected
  to the input b.

## Details
The formula is calculated with the pandas function eval, see the
[pandas documentation of eval](https://pandas.pydata.org/docs/reference/api/pandas.eval.html)
and its [supported syntax](https://pandas.pydata.org/docs/user_guide/enhancingperf.html#supported-syntax).
Everything it supports can be used, in particular the methods of the timeseries, which are
pandas Series, and of `abcde`, which is a pandas DataFrame, see the
[pandas documentation of Series](https://pandas.pydata.org/docs/reference/series.html) and
[of DataFrame](https://pandas.pydata.org/docs/reference/frame.html). The functions are `sqrt`,
`exp`, `expm1`, `log`, `log1p`, `log10`, `abs`, `floor`, `ceil`, `sin`, `cos`, `tan`, `arcsin`,
`arccos`, `arctan`, `arctan2`, `sinh`, `cosh`, `tanh`, `arcsinh`, `arccosh` and `arctanh`. In
addition to pandas eval, `pi`, `abcde`, `meta`, the Python libraries pandas as `pd`, numpy as `np`
and hdhelpers as `hdhelpers`, the function `modify_timezone` of hdhelpers, see the
[hdhelpers documentation](https://hetida.github.io/hdhelpers/), the functions `max_at_noon` and
`resample` and the built-in functions of Python can be used, and the formula may start with `=`.

The parts of the formula which pandas eval does not calculate, like `x if condition else y`,
`lambda`, comprehensions, dictionaries, sets, f-strings, `is`, `:=` and `*` or `**` in calls, are
calculated with Python before pandas eval calculates the formula. So a name which `:=` assigns, e.g.
s in `(s := a + b) / s.max()`, can be used after the assignment, but not before it like in
`s.max() + (s := a + b)`. Lines of Python code before the formula are executed first. They can use
the same names as the formula, in which the functions like `sqrt` are those of numpy, and the
formula can use the names they define, also with `:=`, e.g. `(s := a + b)` like `s = a + b`. Errors
in them report the line, counted from the first line of the formula input. A formula spanning
several lines, e.g. copied from a text with line breaks, is read as one line if this is possible,
and otherwise as lines of code before the formula in the last line.

`meta.a.max` reads the field max of the metadata of a as specified by the
[metadata conventions](https://hetida.github.io/hetida-designer/user_guide/attached_metadata/):
A field is looked up in the value dimension "value", in the metric, in `value_dimensions_shared`
and finally in the properties the metric inherits (`inherited`), in which the hetida platform
provides the properties of signals. Fields the conventions define for the timeseries itself, like
`unit`, are not taken from the inherited properties. The fields on how the values are recorded,
like `data_frequency`, and `default_timezone` fall back to the dataset metadata.

The values of the inputs are converted to floating point numbers before the calculation. They keep
their names and metadata, so that e.g. the functions of hdhelpers can read their metadata. The
result has neither a name nor metadata, since the formula calculates a new quantity.

The formula is calculated in the `default_timezone` of the timeseries used in it (with the
fallback to the dataset metadata) if all of them which have one specify the same, and in UTC if
they specify different ones. If none of them has one, it is calculated in the
`plot_target_timezone` of the plot target settings of the execution context, to which
`modify_timezone` falls back as well, e.g. for hetida platform versions providing the time zone
of the tenant there, but not yet in the metadata, and without one in UTC. For this, the points in
time of these timeseries are converted to this time zone, unless they have no time zone or
time_zone_from_metadata is False. The points in time of the result are converted to UTC if they
have a time zone, since e.g. generic REST adapters only accept timeseries in UTC.

`max_at_noon(a, ...)` is `resample(a, "1D", "max", at="center", ...)` with the parameters
interval_type, whole_only, data_frequency, max_gap, min_coverage and fill of resample, given by
name, e.g. `max_at_noon(a, interval_type="right_closed", whole_only="start")`, see below. By
default, it is `a.resample("1D").max()` at 12:00 instead of midnight in the time zone of the points
in time of a, i.e. the one the formula is calculated in, or without a time zone if a has none. Days
without values of a in between have no value. If a has no values at all, e.g. an empty manual input
without points in time, `max_at_noon(a)` is a, and for a list of timeseries, it is the list of their
results. `max_at_noon(a, exclude_today=True)` is `max_at_noon(a)` without the results of the current
day, which starts at midnight in the same time zone, or in UTC if a has none, and of later days. By
default (`exclude_today=False`), the current day is included.

`resample(a, frequency, method, at, interval_type, whole_only, data_frequency=..., max_gap=...,
min_coverage=..., fill=..., time_unit=..., interpolation=...)` aggregates with the pandas method
`a.resample(frequency, closed="left")`, i.e. in intervals containing their start. For the other
interval types, the values exactly at the boundaries of the intervals are moved into the interval
ending there ("right_closed"), also put into it ("closed") or left out ("open"). The intervals of a
day or longer follow the calendar of the time zone of the points in time of a, i.e. the one the
formula is calculated in, and shorter ones start at midnight of the first day. "1M", "1ME" and "1MS"
are calendar months, since pandas no longer accepts "1M", "1Q" and "1Y" likewise quarters and years,
and "1W" weeks from Monday ("1W-SUN" from Sunday). The center of an interval of a fixed length is
its start plus half of its length, of a day 12:00 and of a month the 16th at midnight in local time,
like in the components "Kumulierte Tagessumme" and "Kumulierte Monatssumme". With whole_only, an
interval is kept if the queried interval of the dataset metadata of a
(`ref_interval_start_timestamp`, `ref_interval_end_timestamp` and `ref_interval_type`) contains all
points in time which belong to it, regarding which boundaries both contain. With "start", it is only
left out if points in time belonging to it lie before the queried interval, with "end" only if they
lie after it. Discrete datasets (`ref_dataset_discrete`) have no queried interval. If a has no
values at all, `resample(a, ...)` is a.

max_gap or min_coverage switch on the handling of gaps, data_frequency only together with one of
them or for the method "integral". The data frequency of the metadata of a is the `data_frequency`
of its recording, with the fallback to the dataset metadata, if its `recording_mode` is "periodic".
If its recording mode is "on_change", the data frequency is the longest time after which a value is
recorded again, also without a change (heartbeat), and therefore only the default of max_gap, like
without a recording mode. For "irregular" recordings, it is ignored. The method "integral" uses the
data frequency and max_gap of the metadata also without max_gap and min_coverage. Gaps are filled in
from the value before them on in steps of the data frequency, following the calendar for days, as
long as the value after them is at least half a step away, and only if they are at least one and a
half steps long. A max_gap in days follows the calendar as well, e.g. "2D" are 49 hours across the
day on which daylight saving time ends. The values filled in lie on a straight line in time between
these two values or, with fill, are the value before (the last of several at the same point in
time), the value after (the first of several) or the fixed value. They replace missing values at the
same points in time. The share of the time of an interval for which there are values is calculated
in absolute time, e.g. of 23 hours for the day on which daylight saving time starts, from the points
in time with values after filling in. Only the time within the queried interval of the dataset
metadata of a (`ref_interval_start_timestamp` and `ref_interval_end_timestamp`) counts if it starts
between the start of the first interval and the first value or ends between the last value and the
end of the last interval, otherwise it is not the one of the values, e.g. after shifting them.
Intervals of which it contains no time, e.g. only their end, have no value.

The method "integral" integrates a function of time through the values after filling in, which runs
on a straight line from one value to the next ("linear") or keeps the value before, or the value
after for "right_closed" ("step"), in absolute time divided by the time_unit, a pandas Timedelta.
The function has no value between two neighboring values more than one period of the data frequency
apart, except for the period of the value before them, or after them for "right_closed". Without a
data frequency, it has no value between values more than max_gap apart, but up to max_gap before the
first and after the last value as far as the start of the first and the end of the last interval or
of the queried interval like for the share of time above. In these periods, the value next to them
holds also for "linear". Without data frequency and max_gap, the function runs from the first to the
last value. Values at the same point in time are a jump of the function, and missing values (NaN)
are left out.
"""

import ast
import builtins
import contextvars
import dataclasses
import re
import textwrap
import traceback
import types
import warnings
from typing import Any

import hdhelpers
import numpy as np
import pandas as pd
import pytest
from hdhelpers.metadata import (
    Recording,
    attach_metadata,
    attrs_to_json,
    get_series_default_aggregation_method,
    get_series_default_timezone,
    get_series_info,
    get_series_recording,
    read_metadata,
)
from hdhelpers.metadata.conventions import IntervalType, MetricMetadata, ValueDimensionMetadata

from hdutils import ComponentInputValidationException, parse_value
from hetdesrun.component.load import import_comp
from hetdesrun.runtime.context import RuntimeExecutionContext, set_runtime_exec_context

SERIES_INPUT_NAMES = ("a", "b", "c", "d", "e")

# The functions of pandas eval with their number of arguments
FUNCTIONS = dict.fromkeys(
    (
        "sqrt",
        "exp",
        "expm1",
        "log",
        "log1p",
        "log10",
        "abs",
        "floor",
        "ceil",
        "sin",
        "cos",
        "tan",
        "arcsin",
        "arccos",
        "arctan",
        "sinh",
        "cosh",
        "tanh",
        "arcsinh",
        "arccosh",
        "arctanh",
    ),
    1,
) | {"arctan2": 2}

# The FUNCTIONS in the lines of Python code before the formula, calculated with numpy like pandas
# eval does, e.g. for sqrt(x) in a helper function. abs is the built-in function of Python there.
PYTHON_FUNCTIONS = {name: getattr(np, name) for name in FUNCTIONS if name != "abs"}

# The built-in functions of Python, e.g. for len(a) or round(a, 2) in a formula, except abs, which
# is the function of pandas eval in formulas
BUILTINS = {
    name: value
    for name, value in vars(builtins).items()
    if not name.startswith("_") and name not in FUNCTIONS
}

# Python syntax which pandas eval does not calculate, e.g. 0 if b.empty else b or lambda x: x * 2.
# It is calculated in Python before pandas eval calculates the rest of the formula.
PYTHON_SYNTAX = (
    ast.IfExp,
    ast.Lambda,
    ast.ListComp,
    ast.SetComp,
    ast.DictComp,
    ast.GeneratorExp,
    ast.Dict,
    ast.Set,
    ast.NamedExpr,
    ast.JoinedStr,
)

# The names of the values of the Python syntax in the formula pandas eval calculates, numbered
PYTHON_VALUE_NAME = "__python_value_{}"

# The file name of the lines of Python code before the formula, e.g. in tracebacks
CODE_FILE_NAME = "<code before the formula>"

CONSTANTS = {"pi": np.pi}

# The Python libraries pandas, numpy and hdhelpers, e.g. for pd.Grouper(freq="D"), np.sign(a) or
# the metadata functions of hdhelpers in a formula
MODULES = {"pd": pd, "np": np, "hdhelpers": hdhelpers}


def now(time_zone: Any) -> pd.Timestamp:
    """The current point in time in the time zone, which the tests replace by a fixed one"""
    return pd.Timestamp.now(time_zone)


def start_of_today(index: pd.DatetimeIndex) -> pd.Timestamp:
    """Midnight at the start of the current day in the time zone of the points in time

    In UTC for points in time without a time zone, like formulas are calculated without one.
    """
    if index.tz is None:
        return now("UTC").normalize().tz_localize(None)
    return now(index.tz).normalize()


class ResampleError(ValueError):
    """A mistake in a call of resample, explained by the message with the key in MESSAGES

    The calculation explains it in the language of the component.
    """

    def __init__(self, key: str, **values: str):
        super().__init__(MESSAGES[key].format(**values))
        self.key = key
        self.values = values


def variant_key(text: str) -> str:
    """The text in lowercase without spaces, hyphens and underscores, for comparing variants

    German umlauts and ß are written like without them.

    >>> variant_key("Right-Open"), variant_key("rechts geschlossen"), variant_key("Rechtsbündig")
    ('rightopen', 'rechtsgeschlossen', 'rechtsbuendig')
    >>> variant_key("Rückwärts")
    'rueckwaerts'
    """
    text = re.sub(r"[\s_\-]", "", text).lower()
    return text.translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}))


# The interval types of resample by the variant_key of their variants, in English and German:
# which of its boundaries an interval contains, like the IntervalType of the metadata conventions.
# Values stamped at the end of their intervals ("rechtsbündig") belong to the intervals containing
# their end.
INTERVAL_TYPES = {
    **dict.fromkeys(
        ("leftclosed", "rightopen", "linksgeschlossen", "rechtsoffen", "linksbuendig", "[)"),
        IntervalType.LEFT_CLOSED,
    ),
    **dict.fromkeys(
        ("rightclosed", "leftopen", "rechtsgeschlossen", "linksoffen", "rechtsbuendig", "(]"),
        IntervalType.RIGHT_CLOSED,
    ),
    **dict.fromkeys(("closed", "geschlossen", "[]"), IntervalType.CLOSED),
    **dict.fromkeys(("open", "offen", "()"), IntervalType.OPEN),
}

# Like the values of periodic timeseries of the metadata conventions, which belong to the interval
# [timestamp, timestamp + data_frequency)
DEFAULT_INTERVAL_TYPE = IntervalType.LEFT_CLOSED

# The points in time of the intervals resample stamps its results at, by the variant_key of their
# variants, in English and German
STAMPS = {
    **dict.fromkeys(("start", "begin", "beginning", "left", "anfang", "beginn", "links"), "start"),
    **dict.fromkeys(("end", "right", "ende", "rechts"), "end"),
    **dict.fromkeys(
        ("center", "centre", "middle", "mid", "mitte", "zentrum", "zentriert"), "center"
    ),
}

# The default stamps of the interval types: at the boundary the intervals contain, like the values
# of the timeseries are stamped
DEFAULT_STAMPS = {
    IntervalType.LEFT_CLOSED: "start",
    IntervalType.RIGHT_CLOSED: "end",
    IntervalType.CLOSED: "start",
    IntervalType.OPEN: "start",
}

# The frequencies of calendar periods by the pandas aliases accepted for them, e.g. 1M for months,
# which pandas no longer accepts. Each interval contains its start, so that the frequencies are
# those anchored at the starts of the periods, e.g. weeks from Monday.
CALENDAR_FREQUENCIES = {
    **dict.fromkeys(("M", "ME", "MS"), "MS"),
    **dict.fromkeys(("Q", "QE", "QS"), "QS"),
    **dict.fromkeys(("Y", "YE", "YS", "A", "AS"), "YS"),
    "W": "W-MON",
}

# German and Excel names of aggregation methods by their variant_key, besides the names of pandas
METHOD_ALIASES = {
    **dict.fromkeys(("avg", "average", "mittelwert", "durchschnitt"), "mean"),
    "summe": "sum",
    "minimum": "min",
    "maximum": "max",
    "anzahl": "count",
    **dict.fromkeys(("erster", "erste", "erstes"), "first"),
    **dict.fromkeys(("letzter", "letzte", "letztes"), "last"),
    **dict.fromkeys(("integrate", "integration", "integrieren"), "integral"),
}

# Methods whose result for an interval without values is a value, not missing
COUNTING_METHODS = ("count", "size", "nunique")

# How the values hold between their points in time for the integral of resample, by the
# variant_key of their variants, in English and German: on a straight line between two
# neighboring values, or each value until the next one (steps)
INTERPOLATIONS = {
    **dict.fromkeys(("linear", "linearly", "trapezoid", "trapez"), "linear"),
    **dict.fromkeys(("step", "steps", "hold", "stufe", "stufen", "treppe", "halten"), "step"),
}

# How resample fills in the missing values in gaps up to max_gap, besides with a fixed value, by
# the variant_key of their variants, in English and German: on a straight line between the values
# before and after a gap, with the value before it (ffill) or with the value after it (bfill)
FILLS = {
    **dict.fromkeys(("linear", "linearly", "interpolate", "interpolieren"), "linear"),
    **dict.fromkeys(("ffill", "pad", "forward", "vorwaerts"), "ffill"),
    **dict.fromkeys(("bfill", "backfill", "backward", "rueckwaerts"), "bfill"),
}

# At which of its ends whole_only leaves out the intervals the queried interval does not contain
# whole, besides True for both, by the variant_key of their variants, in English and German: at its
# start and at its end
WHOLE_ONLY = {
    **dict.fromkeys(
        ("start", "begin", "beginning", "left", "anfang", "beginn", "links"), (True, False)
    ),
    **dict.fromkeys(("end", "right", "ende", "rechts"), (False, True)),
}


def resample_offset(frequency: Any) -> pd.DateOffset:
    """The pandas frequency of the intervals, e.g. months for "1M"

    >>> resample_offset("1M"), resample_offset("1W"), resample_offset("15min")
    (<MonthBegin>, <Week: weekday=0>, <15 * Minutes>)
    """
    text = frequency.strip() if isinstance(frequency, str) else frequency
    if isinstance(text, str) and (match := re.fullmatch(r"(\d*)\s*([A-Za-z]+)", text)):
        text = match[1] + CALENDAR_FREQUENCIES.get(match[2], match[2])
    try:
        offset = pd.tseries.frequencies.to_offset(text)
    except (ValueError, TypeError) as error:
        raise ResampleError("resample_frequency", frequency=str(frequency)) from error
    if offset.n <= 0:
        raise ResampleError("resample_frequency", frequency=str(frequency))
    return offset


def center_of_interval(offset: pd.DateOffset) -> tuple[pd.Timedelta, bool] | None:
    """The center of the intervals of the frequency after their start, and whether in local time

    Halfway for intervals of a fixed length, e.g. 15 minutes after the start for 30 minutes. In
    local time 12:00 for days and the 16th at midnight for months, like in the components
    "Kumulierte Tagessumme" and "Kumulierte Monatssumme", since days and months differ in length.
    None for other frequencies, e.g. weeks, whose center is not clear.
    """
    if isinstance(offset, pd.offsets.Tick):
        return pd.Timedelta(offset) / 2, False
    if offset.n == 1 and isinstance(offset, pd.offsets.Day):
        return pd.Timedelta(hours=12), True
    if offset.n == 1 and isinstance(offset, pd.offsets.MonthBegin):
        return pd.Timedelta(days=15), True
    return None


def variant(value: Any, variants: dict[str, Any], key: str, name: str) -> Any:
    """The meaning of the value of the parameter name, one of the variants"""
    meaning = variants.get(variant_key(value)) if isinstance(value, str) else None
    if meaning is None:
        raise ResampleError(key, **{name: str(value)})
    return meaning


def with_interval_type(
    values: pd.Series, offset: pd.DateOffset, interval_type: IntervalType
) -> pd.Series:
    """The values to resample in intervals containing their start, like pandas does

    The values at the boundaries of the intervals are moved for the interval type: just before
    the boundary into the interval ending there if the intervals contain their end, also in both
    intervals if they contain both boundaries, and left out if they contain neither.
    """
    if interval_type is IntervalType.LEFT_CLOSED:
        return values
    boundaries = values.resample(offset, closed="left", label="left").size().index
    at_boundary = values.index.isin(boundaries)
    if interval_type is IntervalType.OPEN:
        return values[~at_boundary]
    before = values[at_boundary].set_axis(values.index[at_boundary] - pd.Timedelta(1, "ns"))
    kept = values if interval_type is IntervalType.CLOSED else values[~at_boundary]
    # the value at the end of an interval after its other values, e.g. for "last"
    return pd.concat([kept, before]).sort_index(kind="stable")


def queried_timestamp(timestamp: Any, index: pd.DatetimeIndex) -> pd.Timestamp:
    """A point in time of the queried interval like those of the index, in UTC without time zone"""
    timestamp = pd.Timestamp(timestamp)
    return timestamp if index.tz is not None else timestamp.tz_convert("UTC").tz_localize(None)


def whole_sides(whole_only: Any) -> tuple[bool, bool]:
    """At which ends of the queried interval resample leaves out the intervals it does not contain
    whole, at its start and at its end: at both for True, at none for False, or as the variant of
    WHOLE_ONLY specifies, e.g. only at its start for "start"

    >>> whole_sides(True), whole_sides("Links"), whole_sides("end")
    ((True, True), (True, False), (False, True))
    """
    if isinstance(whole_only, bool | np.bool_):
        return bool(whole_only), bool(whole_only)
    return variant(whole_only, WHOLE_ONLY, "resample_whole_only", "whole_only")


def whole_intervals(
    series: pd.Series,
    starts: pd.DatetimeIndex,
    ends: pd.DatetimeIndex,
    interval_type: IntervalType,
    *,
    at_start: bool = True,
    at_end: bool = True,
) -> np.ndarray:
    """Whether the queried interval of the metadata of the series contains each interval whole

    At its start and at its end, or only at one of them, e.g. for the intervals from the first
    whole one on, also the one up to now. True for all intervals without a queried interval, e.g.
    for manual inputs, and for discrete datasets, which are points in time instead of an interval.
    """
    whole = np.ones(len(starts), dtype=bool)
    meta = read_metadata(series, "SERIES")
    if meta is None or meta.dataset_metadata.ref_dataset_discrete:
        return whole
    dataset = meta.dataset_metadata
    if at_start and dataset.ref_interval_start_timestamp is not None:
        start = queried_timestamp(dataset.ref_interval_start_timestamp, starts)
        contains_start = dataset.ref_interval_type in {
            IntervalType.CLOSED,
            IntervalType.LEFT_CLOSED,
            IntervalType.RIGHT_OPEN,
        }
        needs_start = interval_type in {IntervalType.CLOSED, IntervalType.LEFT_CLOSED}
        whole &= (start < starts) | ((start == starts) & (contains_start or not needs_start))
    if at_end and dataset.ref_interval_end_timestamp is not None:
        end = queried_timestamp(dataset.ref_interval_end_timestamp, ends)
        contains_end = dataset.ref_interval_type in {
            IntervalType.CLOSED,
            IntervalType.RIGHT_CLOSED,
            IntervalType.LEFT_OPEN,
        }
        needs_end = interval_type in {IntervalType.CLOSED, IntervalType.RIGHT_CLOSED}
        whole &= (end > ends) | ((end == ends) & (contains_end or not needs_end))
    return whole


def covered_since(
    series: pd.Series, present: pd.DatetimeIndex, starts: pd.DatetimeIndex
) -> pd.DatetimeIndex:
    """The start of the time the values present can cover before the first one, like starts[:1]

    The start of the first interval, or the start of the queried interval of the metadata of the
    series if it lies between it and the first value, e.g. 10:00 for the last 24 hours up to now
    at 10:00: Before it, there are no values because none were queried, which is no gap. A queried
    interval which starts after the first value is not the one of the values, e.g. after shifting
    them.
    """
    since = starts[:1]
    if len(present) == 0 or len(since) == 0:
        return since
    meta = read_metadata(series, "SERIES")
    if (
        meta is None
        or meta.dataset_metadata.ref_dataset_discrete
        or meta.dataset_metadata.ref_interval_start_timestamp is None
    ):
        return since
    start = queried_timestamp(meta.dataset_metadata.ref_interval_start_timestamp, starts)
    if not since[0] < start <= present[0]:
        return since
    return (
        pd.DatetimeIndex([start]).tz_convert(starts.tz)
        if starts.tz is not None
        else pd.DatetimeIndex([start])
    )


def covered_until(
    series: pd.Series, present: pd.DatetimeIndex, ends: pd.DatetimeIndex
) -> pd.DatetimeIndex:
    """The end of the time the values present can cover after the last one, like ends[-1:]

    The end of the last interval, or the end of the queried interval of the metadata of the series
    if it lies between the last value and it, e.g. now for the current day: After it, there are no
    values because none were queried, which is no gap. A queried interval which ends before the
    last value is not the one of the values, e.g. after shifting them.
    """
    until = ends[-1:]
    if len(present) == 0 or len(until) == 0:
        return until
    meta = read_metadata(series, "SERIES")
    if (
        meta is None
        or meta.dataset_metadata.ref_dataset_discrete
        or meta.dataset_metadata.ref_interval_end_timestamp is None
    ):
        return until
    end = queried_timestamp(meta.dataset_metadata.ref_interval_end_timestamp, ends)
    if not present[-1] <= end < until[0]:
        return until
    return (
        pd.DatetimeIndex([end]).tz_convert(ends.tz)
        if ends.tz is not None
        else pd.DatetimeIndex([end])
    )


@dataclasses.dataclass(frozen=True)
class Gaps:
    """How resample handles gaps in the values of a series

    With a data frequency, each value stands for one period of it, and the missing values in gaps
    up to max_gap are filled in as fill specifies, see with_filled_gaps. Without one, e.g. for
    series without a fixed frequency, the time between two neighboring values is covered if it is
    at most max_gap long. An interval needs values for at least the share min_coverage of its
    time within the queried interval, otherwise it has no value, see coverage.
    """

    frequency: pd.DateOffset | None
    max_gap: pd.DateOffset | None
    min_coverage: float
    fill: str | float = "linear"


def is_duration(offset: pd.DateOffset) -> bool:
    """Whether the frequency is a duration: a fixed length like 15 minutes, or days

    Days follow the calendar, with 23 or 25 hours on the days on which daylight saving time starts
    or ends. Months and years are no durations, since their length varies too much.
    """
    return isinstance(offset, pd.offsets.Tick | pd.offsets.Day)


def duration(value: Any, key: str, name: str) -> pd.DateOffset:
    """The frequency or duration of the parameter name of resample, e.g. 5 minutes for "5min"

    Explained by the message with the key if it is none, e.g. "15 minutes".
    """
    try:
        return resample_offset(value)
    except ResampleError as error:
        raise ResampleError(key, **{name: str(value)}) from error


def metadata_frequency(series: pd.Series) -> tuple[pd.DateOffset | None, pd.DateOffset | None]:
    """The frequency of the values of the series and the longest time between two of them

    As the metadata conventions specify the recording of the values: The data_frequency of
    periodic values is their frequency, which is also the longest time between two values, since
    each missing value is a gap. For values recorded on change, it is the longest time after which
    a value is recorded again (heartbeat). Without a recording mode, it is taken as the longest
    time between two values as well, but not as the frequency. Values recorded irregularly have
    neither. Frequencies which are not written like in pandas are ignored.
    """
    recording = get_series_recording(series)
    if recording.data_frequency is None or recording.recording_mode == "irregular":
        return None, None
    try:
        offset = resample_offset(recording.data_frequency)
    except ResampleError:
        return None, None
    return (offset if recording.recording_mode == "periodic" else None), offset


def gap_handling(
    series: pd.Series,
    data_frequency: Any,
    max_gap: Any,
    min_coverage: Any,
    fill: Any,
    *,
    integral: bool,
) -> Gaps | None:
    """How resample handles gaps in the series, None if it does not

    max_gap and min_coverage switch it on. Without max_gap, the longest time between two values is
    the data frequency, given or from the metadata. Without min_coverage, an interval needs values
    for all of its time. The data frequency alone is only meaningful for the integral, see
    Integration. fill is only meaningful with max_gap and a data frequency, since without them,
    nothing is filled in.
    """
    filling = gap_filling(fill)
    if fill is not None and max_gap is None:
        raise ResampleError("resample_fill_needs_max_gap")
    if max_gap is None and min_coverage is None:
        if data_frequency is not None and not integral:
            raise ResampleError("resample_data_frequency_alone")
        return None
    if min_coverage is not None and (
        isinstance(min_coverage, bool)
        or not isinstance(min_coverage, int | float | np.integer | np.floating)
        or not 0 <= min_coverage <= 1
    ):
        raise ResampleError("resample_min_coverage", min_coverage=str(min_coverage))
    if data_frequency is not None:
        frequency = duration(data_frequency, "resample_data_frequency", "data_frequency")
        longest = frequency
    else:
        frequency, longest = metadata_frequency(series)
    if max_gap is not None:
        longest = duration(max_gap, "resample_max_gap", "max_gap")
        if not is_duration(longest):
            raise ResampleError("resample_max_gap", max_gap=str(max_gap))
    if longest is not None and not is_duration(longest):
        # e.g. for monthly values, whose gaps are not filled in without max_gap anyway
        longest = None
    if frequency is None and longest is None:
        raise ResampleError("resample_needs_max_gap")
    if fill is not None and frequency is None:
        raise ResampleError("resample_fill_needs_data_frequency")
    return Gaps(
        frequency=frequency,
        max_gap=longest,
        min_coverage=1.0 if min_coverage is None else float(min_coverage),
        fill=filling,
    )


def gap_filling(fill: Any) -> str | float:
    """How resample fills in gaps: "linear" by default, "ffill", "bfill" or a fixed number"""
    if fill is None:
        return "linear"
    if (
        isinstance(fill, int | float | np.integer | np.floating)
        and not isinstance(fill, bool)
        and not np.isnan(fill)
    ):
        return float(fill)
    return variant(fill, FILLS, "resample_fill", "fill")


def with_filled_gaps(
    values: pd.Series, frequency: pd.DateOffset, max_gap: pd.DateOffset, fill: str | float
) -> pd.Series:
    """The values with the missing values in gaps up to max_gap filled in

    A gap is the time between two neighboring values (which are not missing) of at least one and a
    half periods of the frequency. The values filled in are one period apart from the value before
    the gap on, until the value after it is less than half a period away. They lie on a straight
    line in time between these two values ("linear"), are the value before ("ffill"), the value
    after ("bfill") or the fixed value fill. Of several values at the same point in time, the last
    one is before the gap and the first one after it. They replace missing values at the same
    points in time.
    """
    present = values.dropna()
    firsts = present[~present.index.duplicated(keep="first")]
    present = present[~present.index.duplicated(keep="last")]
    times = present.index
    if len(times) < 2:
        return values
    # the length of the period after each value, e.g. 23 hours for the day on which daylight
    # saving time starts
    periods = (times[:-1] + frequency) - times[:-1]
    # at most max_gap apart, in days of the calendar for days, and at least one and a half periods
    fillable = (times[1:] <= times[:-1] + max_gap) & (times[1:] - times[:-1] >= periods * 1.5)
    filled = []
    # the position of the value before the gap of each value filled in
    gaps = []
    for position in np.flatnonzero(fillable):
        after, before = times[position], times[position + 1]
        timestamp = after + frequency
        while before - timestamp >= periods[position] / 2:
            filled.append(timestamp)
            gaps.append(position)
            timestamp += frequency
    if not filled:
        return values
    filled_index = pd.DatetimeIndex(filled).as_unit(times.unit)
    if fill == "ffill":
        numbers = present.to_numpy(dtype=float)[gaps]
    elif fill == "bfill":
        numbers = firsts.to_numpy(dtype=float)[np.array(gaps) + 1]
    elif fill == "linear":
        numbers = np.interp(
            filled_index.asi8.astype(float),
            times.asi8.astype(float),
            present.to_numpy(dtype=float),
        )
    else:
        numbers = np.full(len(filled), fill, dtype=float)
    filled_values = pd.Series(numbers, index=filled_index)
    return pd.concat([values[~values.index.isin(filled_index)], filled_values]).sort_index(
        kind="stable"
    )


def covered_time(
    points_in_time: np.ndarray, segment_starts: np.ndarray, segment_ends: np.ndarray
) -> np.ndarray:
    """The time of the segments up to each point in time, all of them as integers, e.g. in ns

    The segments may overlap. Their time is counted once.
    """
    if len(segment_starts) == 0:
        return np.zeros(len(points_in_time), dtype=np.int64)
    order = np.argsort(segment_starts, kind="stable")
    starts = segment_starts[order]
    # the end of the merged segment each segment belongs to so far
    ends = np.maximum.accumulate(segment_ends[order])
    first = np.ones(len(starts), dtype=bool)
    first[1:] = starts[1:] > ends[:-1]
    merged_starts = starts[first]
    merged_ends = ends[np.append(np.flatnonzero(first)[1:] - 1, len(ends) - 1)]
    lengths = merged_ends - merged_starts
    before = np.concatenate([[0], np.cumsum(lengths)])
    # the merged segment starting last at or before each point in time
    last = np.searchsorted(merged_starts, points_in_time, side="right") - 1
    clipped = np.maximum(last, 0)
    within = np.clip(points_in_time - merged_starts[clipped], 0, lengths[clipped])
    return np.where(last >= 0, before[clipped] + within, 0)


def coverage(
    present: pd.DatetimeIndex,
    starts: pd.DatetimeIndex,
    ends: pd.DatetimeIndex,
    gaps: Gaps,
    *,
    end_stamped: bool,
    since: pd.DatetimeIndex,
    until: pd.DatetimeIndex,
) -> np.ndarray:
    """The share of the time of each interval for which there are values, NaN without time

    Only the time from since to until counts, the time the values can cover, see covered_since and
    covered_until, e.g. for the current day the time up to now. present are the points in time
    with values. With a data frequency, each value stands for one period of it, before its point
    in time if the values are stamped at the end of their intervals, otherwise after it, and so
    does the time from since to the first value and from the last value to until if it is at most
    max_gap long and since and until are those of the queried interval, e.g. if the value due
    before now is not there yet. Without a data frequency, the time between two neighboring values
    is covered if it is at most max_gap long, and so is the time from since to the first value and
    from the last value to until.
    """
    present = present.unique().sort_values().as_unit("ns")
    since, until = since.as_unit("ns"), until.as_unit("ns")
    if len(present) == 0:
        segment_starts = segment_ends = np.array([], dtype=np.int64)
    elif gaps.frequency is not None:
        before, after = (
            (present - gaps.frequency, present)
            if end_stamped
            else (present, present + gaps.frequency)
        )
        segment_starts, segment_ends = before.asi8, after.asi8
        if gaps.max_gap is not None:
            # from the start of the query to the first value and from the last value to its end,
            # at most max_gap long, in days of the calendar for days
            if since[0] > starts[0] and present[0] <= since[0] + gaps.max_gap:
                segment_starts = np.append(segment_starts, since.asi8)
                segment_ends = np.append(segment_ends, present[:1].asi8)
            if until[0] < ends[-1] and until[0] <= present[-1] + gaps.max_gap:
                segment_starts = np.append(segment_starts, present[-1:].asi8)
                segment_ends = np.append(segment_ends, until.asi8)
    else:
        points = since.append(present).append(until)
        # at most max_gap apart, in days of the calendar for days
        covered = points[1:] <= points[:-1] + gaps.max_gap
        segment_starts, segment_ends = points.asi8[:-1][covered], points.asi8[1:][covered]
    starts_ns = np.maximum(starts.as_unit("ns").asi8, since.asi8[0])
    ends_ns = np.minimum(ends.as_unit("ns").asi8, until.asi8[0])
    covered = covered_time(ends_ns, segment_starts, segment_ends) - covered_time(
        starts_ns, segment_starts, segment_ends
    )
    lengths = ends_ns - starts_ns
    return np.divide(covered, lengths, out=np.full(len(lengths), np.nan), where=lengths > 0)


@dataclasses.dataclass(frozen=True)
class Integration:
    """How resample integrates the values of a series over time, e.g. a power to energy

    The integral is that of a function of time through the values, which runs on a straight line
    between two neighboring values (linear) or keeps each value until the next one (step), see
    integrated_function. time_unit is the length of the time unit of the values in nanoseconds,
    e.g. of an hour for kWh from kW. With a data frequency, each value stands for at most one
    period of it, like for the coverage. Without one, max_gap is the longest time between two
    values which is integrated, None for all.
    """

    time_unit: float
    step: bool
    frequency: pd.DateOffset | None
    max_gap: pd.DateOffset | None


def time_unit_length(time_unit: Any) -> float:
    """The length of the time unit of the integral in nanoseconds, e.g. of an hour for "1h"

    A duration written like in pandas, e.g. "1h", "1s" or "1D" for 24 hours, or a Timedelta.
    Numbers without a unit are no durations, unlike in pandas, for which "1" is a nanosecond.
    """
    if time_unit is None:
        raise ResampleError("resample_needs_time_unit")
    length = pd.NaT
    if (isinstance(time_unit, str) and re.search(r"[A-Za-z]", time_unit)) or isinstance(
        time_unit, pd.Timedelta | np.timedelta64
    ):
        try:
            length = pd.Timedelta(time_unit.strip() if isinstance(time_unit, str) else time_unit)
        except ValueError, OverflowError:
            length = pd.NaT
    if pd.isna(length) or length <= pd.Timedelta(0):
        raise ResampleError("resample_time_unit", time_unit=str(time_unit))
    return length / pd.Timedelta(1, "ns")


def default_interpolation(series: pd.Series) -> str:
    """How the values of the series hold between their points in time, as the metadata specify

    As the metadata conventions specify the recording of the values: Values recorded on change
    hold until the next one, and so do periodic values which aggregate their intervals, e.g.
    means of 15 minutes. Other values, e.g. periodic samples, values recorded irregularly or
    values without a recording mode, lie on a straight line in between.
    """
    recording = get_series_recording(series)
    if recording.recording_mode == "on_change" or (
        recording.recording_mode == "periodic"
        and recording.recording_aggregation_method is not None
    ):
        return "step"
    return "linear"


def integration(
    series: pd.Series,
    method: Any,
    time_unit: Any,
    interpolation: Any,
    data_frequency: Any,
    gaps: Gaps | None,
) -> Integration | None:
    """How resample integrates the series, None for other methods than "integral"

    The data frequency and max_gap are those of gap handling, also without it: the data frequency
    given or those of the metadata, e.g. the heartbeat of values recorded on change as max_gap.
    """
    if method != "integral":
        for name, value in (("time_unit", time_unit), ("interpolation", interpolation)):
            if value is not None:
                raise ResampleError("resample_only_integral", name=name)
        return None
    length = time_unit_length(time_unit)
    holding = (
        default_interpolation(series)
        if interpolation is None
        else variant(interpolation, INTERPOLATIONS, "resample_interpolation", "interpolation")
    )
    if gaps is not None:
        frequency, max_gap = gaps.frequency, gaps.max_gap
    elif data_frequency is not None:
        frequency = duration(data_frequency, "resample_data_frequency", "data_frequency")
        max_gap = None
    else:
        frequency, max_gap = metadata_frequency(series)
        if max_gap is not None and not is_duration(max_gap):
            max_gap = None
    return Integration(
        time_unit=length, step=holding == "step", frequency=frequency, max_gap=max_gap
    )


def integrated_function(
    values: pd.Series,
    since: pd.DatetimeIndex,
    until: pd.DatetimeIndex,
    integrated: Integration,
    *,
    end_stamped: bool,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """The function of time resample integrates, as pieces of straight lines in the intervals

    values are the values which are not missing, sorted by their points in time. Each piece runs
    from a point in time to a later one, given as integers in nanoseconds, with the values of the
    function at these points in time: the starts and ends of the pieces, sorted, and the values at
    them. The pieces do not overlap.

    Between two neighboring values, the function runs on a straight line (linear) or keeps the
    value before (step), for values stamped at the end of their intervals the value after. With a
    data frequency, this is the case for values at most one period apart, and each value without a
    neighbor this close stands for one period of it on its own, after its point in time, or before
    it for values stamped at the end of their intervals, like for the coverage. Without one, this
    is the case for values at most max_gap apart, and the first value also holds from the start of
    the time the values can cover (since, see covered_since) and the last value until its end
    (until, see covered_until) if they are at most max_gap away, like for the coverage. Without
    max_gap either, it is the case for all values.
    """
    times = values.index.as_unit("ns")
    numbers = values.to_numpy(dtype=float)
    if len(times) == 0:
        empty = np.array([], dtype=np.int64)
        return empty, empty, empty.astype(float), empty.astype(float)
    limit = integrated.frequency if integrated.frequency is not None else integrated.max_gap
    # in days of the calendar for days
    bridged = (
        np.ones(len(times) - 1, dtype=bool)
        if limit is None
        else np.asarray(times[1:] <= times[:-1] + limit)
    )
    ns = times.asi8
    at_starts, at_ends = numbers[:-1][bridged], numbers[1:][bridged]
    if integrated.step:
        at_starts = at_ends = at_ends if end_stamped else at_starts
    pieces = [(ns[:-1][bridged], ns[1:][bridged], at_starts, at_ends)]
    if integrated.frequency is not None:
        if end_stamped:
            alone = np.append(True, ~bridged)
            others = (times[alone] - integrated.frequency).asi8, ns[alone]
        else:
            alone = np.append(~bridged, True)
            others = ns[alone], (times[alone] + integrated.frequency).asi8
        pieces.append((*others, numbers[alone], numbers[alone]))
    elif integrated.max_gap is not None:
        first_start, last_end = since.as_unit("ns"), until.as_unit("ns")
        if times[0] <= first_start[0] + integrated.max_gap:
            pieces.append((first_start.asi8, ns[:1], numbers[:1], numbers[:1]))
        if last_end[0] <= times[-1] + integrated.max_gap:
            pieces.append((ns[-1:], last_end.asi8, numbers[-1:], numbers[-1:]))
    piece_starts, piece_ends, at_starts, at_ends = (
        np.concatenate(part) for part in zip(*pieces, strict=True)
    )
    # without the pieces between values at the same point in time
    kept = piece_ends > piece_starts
    order = np.argsort(piece_starts[kept], kind="stable")
    return (
        piece_starts[kept][order],
        piece_ends[kept][order],
        at_starts[kept][order],
        at_ends[kept][order],
    )


def integral_up_to(
    points_in_time: np.ndarray,
    piece_starts: np.ndarray,
    piece_ends: np.ndarray,
    at_starts: np.ndarray,
    at_ends: np.ndarray,
) -> np.ndarray:
    """The integral of the pieces of straight lines up to each point in time, in nanoseconds

    The pieces do not overlap and are sorted, see integrated_function.
    """
    if len(piece_starts) == 0:
        return np.zeros(len(points_in_time))
    lengths = piece_ends - piece_starts
    before = np.concatenate([[0.0], np.cumsum(lengths * (at_starts + at_ends) / 2)])
    # the piece starting last at or before each point in time
    last = np.searchsorted(piece_starts, points_in_time, side="right") - 1
    clipped = np.maximum(last, 0)
    within = np.clip(points_in_time - piece_starts[clipped], 0, lengths[clipped])
    slopes = (at_ends[clipped] - at_starts[clipped]) / lengths[clipped]
    partial = within * (at_starts[clipped] + slopes * within / 2)
    return np.where(last >= 0, before[clipped] + partial, 0.0)


def integrals(
    values: pd.Series,
    starts: pd.DatetimeIndex,
    ends: pd.DatetimeIndex,
    integrated: Integration,
    *,
    end_stamped: bool,
    since: pd.DatetimeIndex,
    until: pd.DatetimeIndex,
) -> pd.Series:
    """The integral of the values in each interval, in the time unit, at the starts of the intervals

    Intervals without any time the function integrated runs in have no value. since and until are
    the start and the end of the time the values can cover, see covered_since and covered_until.
    """
    if len(starts) == 0:
        return pd.Series(np.array([], dtype=float), index=starts)
    pieces = integrated_function(values, since, until, integrated, end_stamped=end_stamped)
    starts_ns, ends_ns = starts.as_unit("ns").asi8, ends.as_unit("ns").asi8
    areas = integral_up_to(ends_ns, *pieces) - integral_up_to(starts_ns, *pieces)
    times = covered_time(ends_ns, *pieces[:2]) - covered_time(starts_ns, *pieces[:2])
    return pd.Series(np.where(times > 0, areas / integrated.time_unit, np.nan), index=starts)


def aggregation(resampler: Any, method: Any, in_range: slice) -> pd.Series:
    """The values aggregated with the method in the intervals of the range, at their starts

    Intervals without values have no value, except for counting methods like "count".
    """
    if isinstance(method, str) and not callable(getattr(resampler, method, None)):
        raise ResampleError("resample_method", method=method)
    aggregated = resampler.agg(method).iloc[in_range]
    if method not in COUNTING_METHODS:
        aggregated = aggregated.where(resampler.count().iloc[in_range].to_numpy() > 0)
    return aggregated


def result_stamps(
    starts: pd.DatetimeIndex,
    ends: pd.DatetimeIndex,
    stamp: str,
    center: tuple[pd.Timedelta, bool] | None,
) -> pd.DatetimeIndex:
    """The points in time of the results of the intervals: their starts, ends or centers"""
    if stamp == "start":
        return starts
    if stamp == "end":
        return ends
    after_start, in_local_time = center
    if in_local_time and starts.tz is not None:
        # 12:00 is not the start plus 12 hours on days with 23 or 25 hours
        return (starts.tz_localize(None) + after_start).tz_localize(
            starts.tz, ambiguous=np.full(len(starts), True), nonexistent="shift_forward"
        )
    return starts + after_start


def resample(
    series: pd.Series | list[pd.Series] | tuple[pd.Series, ...],
    frequency: Any,
    method: Any = None,
    at: str | None = None,
    interval_type: str | None = None,
    whole_only: bool | str = False,  # noqa: FBT001, FBT002 # like in pandas
    *,
    data_frequency: Any = None,
    max_gap: Any = None,
    min_coverage: Any = None,
    fill: Any = None,
    time_unit: Any = None,
    interpolation: Any = None,
) -> pd.Series | list[pd.Series]:
    """The values of the series aggregated in the intervals of the frequency, e.g. daily totals

    The intervals of a day or longer follow the calendar of the time zone of the points in time,
    e.g. days from midnight to midnight. The method aggregates the values of an interval, e.g.
    "sum", also any other aggregation of pandas or a function, by default the
    default_aggregation_method of the metadata of the series. The interval_type is which of their
    boundaries the intervals contain, by default their start (left_closed). The result is stamped
    at the start, end or center of the intervals (at), by default at the boundary they contain,
    or at their start. The center is halfway for intervals of a fixed length like 30 minutes,
    12:00 for days and the 16th at midnight for months.

    Intervals without values have no value, except for counting methods like "count". The result
    has the intervals from the one of the first value to the one of the last value. With
    whole_only, it has only those the queried interval of the metadata contains whole, see
    whole_sides, or only at its start or its end, e.g. for "start" the intervals from the first
    whole one on, also the current one.

    max_gap and min_coverage handle gaps, see Gaps: With the data_frequency of the values, given or
    from the metadata, missing values in gaps up to max_gap are filled in, on a straight line
    between the values before and after by default, or as fill specifies: "ffill" with the value
    before, "bfill" with the value after or a fixed number. Intervals with values for less than
    the share min_coverage of their time within the queried interval have no value, by default for
    less than all of it, see coverage.

    The method "integral" integrates the values over time in the time_unit, e.g. "1h" for kWh
    from kW, with the values on a straight line between their points in time or holding until the
    next one, by default as the metadata specify, see Integration.

    A series without values, e.g. an empty manual input without points in time, stays as it is.
    A list (or tuple) of series results in the list of the results of each of them, aggregated
    according to its own metadata, e.g. for a, b = resample([a, b], "1D", "sum").

    >>> a = pd.Series(
    ...     [1.0, 2.0, 4.0, 8.0],
    ...     index=pd.date_range("2026-03-29T00:00", periods=4, freq="8h", tz="Europe/Berlin"),
    ... )
    >>> resample(a, "1D", "sum", at="center")
    2026-03-29 12:00:00+02:00    7.0
    2026-03-30 12:00:00+02:00    8.0
    dtype: float64
    """
    offset = resample_offset(frequency)
    interval_type = (
        DEFAULT_INTERVAL_TYPE
        if interval_type is None
        else variant(interval_type, INTERVAL_TYPES, "resample_interval_type", "interval_type")
    )
    stamp = (
        DEFAULT_STAMPS[interval_type] if at is None else variant(at, STAMPS, "resample_at", "at")
    )
    center = center_of_interval(offset)
    if stamp == "center" and center is None:
        raise ResampleError("resample_center", frequency=str(frequency))
    at_start, at_end = whole_sides(whole_only)
    if isinstance(series, list | tuple):
        return [
            resample(
                single,
                frequency,
                method,
                at,
                interval_type,
                whole_only,
                data_frequency=data_frequency,
                max_gap=max_gap,
                min_coverage=min_coverage,
                fill=fill,
                time_unit=time_unit,
                interpolation=interpolation,
            )
            for single in series
        ]
    if not isinstance(series, pd.Series):
        raise ResampleError("resample_series")
    if method is None:
        method = get_series_default_aggregation_method(series)
    if isinstance(method, str):
        method = METHOD_ALIASES.get(variant_key(method), method.strip().lower())
    gaps = gap_handling(
        series, data_frequency, max_gap, min_coverage, fill, integral=method == "integral"
    )
    integrated = integration(series, method, time_unit, interpolation, data_frequency, gaps)
    if series.empty:
        return series
    if not isinstance(series.index, pd.DatetimeIndex):
        raise ResampleError("resample_series")

    # in nanoseconds, so that the values at the boundaries can be moved just before them
    values = series.sort_index(kind="stable").set_axis(series.index.sort_values().as_unit("ns"))
    if gaps is not None and gaps.frequency is not None and gaps.max_gap is not None:
        values = with_filled_gaps(values, gaps.frequency, gaps.max_gap, gaps.fill)
    present = values.dropna()
    end_stamped = interval_type is IntervalType.RIGHT_CLOSED
    values = with_interval_type(values, offset, interval_type)
    resampler = values.resample(offset, closed="left", label="left")
    sizes = resampler.size()
    ends = values.resample(offset, closed="left", label="right").size().index
    # without the intervals before the first and after the last value pandas may add
    with_values = np.flatnonzero(sizes.to_numpy() > 0)
    in_range = slice(with_values[0], with_values[-1] + 1) if len(with_values) > 0 else slice(0, 0)
    starts = sizes.index[in_range]
    ends = ends[in_range]
    since, until = (
        (starts[:1], ends[-1:])
        if gaps is None and integrated is None
        else (
            covered_since(series, present.index, starts),
            covered_until(series, present.index, ends),
        )
    )
    aggregated = (
        aggregation(resampler, method, in_range)
        if integrated is None
        else integrals(
            present, starts, ends, integrated, end_stamped=end_stamped, since=since, until=until
        )
    )
    if gaps is not None and len(starts) > 0:
        shares = coverage(
            present.index, starts, ends, gaps, end_stamped=end_stamped, since=since, until=until
        )
        # with a tolerance for the rounding of the share, e.g. of 0.9 of a day
        aggregated = aggregated.where(shares >= gaps.min_coverage - 1e-9)
    stamps = result_stamps(starts, ends, stamp, center)
    # in the resolution of the points in time of the series, unless it cannot represent them,
    # e.g. the centers of seconds for points in time in seconds
    in_resolution = stamps.as_unit(series.index.unit)
    if (in_resolution == stamps).all():
        stamps = in_resolution
    result = aggregated.set_axis(stamps)
    if at_start or at_end:
        result = result[
            whole_intervals(series, starts, ends, interval_type, at_start=at_start, at_end=at_end)
        ]
    return result


def before_today(series: pd.Series) -> pd.Series:
    """The series without its values from midnight at the start of the current day on

    In the time zone of its points in time, or in UTC for points in time without a time zone. A
    series without points in time, e.g. an empty manual input, stays as it is.
    """
    if not isinstance(series.index, pd.DatetimeIndex):
        return series
    return series[series.index < start_of_today(series.index)]


def max_at_noon(
    series: pd.Series | list[pd.Series] | tuple[pd.Series, ...],
    *,
    interval_type: str | None = None,
    whole_only: bool | str = False,
    exclude_today: bool = False,
    data_frequency: Any = None,
    max_gap: Any = None,
    min_coverage: Any = None,
    fill: Any = None,
) -> pd.Series | list[pd.Series]:
    """The largest value of the series on each day, at 12:00 of the day

    resample(series, "1D", "max", at="center") with the other parameters of resample, except
    time_unit and interpolation, which are only meaningful for the method "integral". So by
    default like series.resample("1D").max(), i.e. for the days from midnight to midnight in the
    time zone of the points in time of the series, but at 12:00 instead of midnight, also on the
    days with 23 or 25 hours on which daylight saving time starts or ends, on which midnight plus
    12 hours is 13:00 or 11:00. With interval_type="right_closed", the value at midnight belongs to
    the day ending then, for values stamped at the end of their intervals, e.g. the running totals
    of the component "Kumulierte Tagessumme", whose value at midnight is the total of the day
    ending then. A series without values, e.g. an empty manual input without points in time, stays
    as it is, and a list of series results in the list of the results of each of them.

    With exclude_today=True, the results of the current day and later days are left out, e.g.
    since the largest value of the current day is only known after the day has ended.

    >>> a = pd.Series(
    ...     [1.0, 3.0, 2.0],
    ...     index=pd.DatetimeIndex(["2026-03-29T01:00", "2026-03-30T00:00", "2026-03-30T08:00"]),
    ... ).tz_localize("Europe/Berlin")
    >>> max_at_noon(a)
    2026-03-29 12:00:00+02:00    1.0
    2026-03-30 12:00:00+02:00    3.0
    dtype: float64
    >>> max_at_noon(a, interval_type="right_closed")
    2026-03-29 12:00:00+02:00    3.0
    2026-03-30 12:00:00+02:00    2.0
    dtype: float64
    """
    result = resample(
        series,
        "1D",
        "max",
        at="center",
        interval_type=interval_type,
        whole_only=whole_only,
        data_frequency=data_frequency,
        max_gap=max_gap,
        min_coverage=min_coverage,
        fill=fill,
    )
    if not exclude_today:
        return result
    if isinstance(result, list):
        return [before_today(single) for single in result]
    return before_today(result)


# Functions which are called in Python, unlike the FUNCTIONS of pandas eval, e.g. for
# modify_timezone(a, "Europe/Berlin") or max_at_noon(a) * b in a formula
HELPER_FUNCTIONS = {
    "modify_timezone": hdhelpers.modify_timezone,
    "max_at_noon": max_at_noon,
    "resample": resample,
}

# The names formulas can use in addition to the inputs, abcde and meta
PREDEFINED_NAMES = CONSTANTS | MODULES | HELPER_FUNCTIONS

# The name of the table (DataFrame) of all connected timeseries, e.g. for abcde.mean(axis=1)
DATAFRAME_NAME = "abcde"

# The name of the metadata of the connected timeseries, e.g. for meta.a.max
METADATA_NAME = "meta"

# Fields of the metadata conventions which describe a timeseries itself, like its unit, and are
# therefore not taken from the properties it inherits, e.g. from the plant a sensor belongs to
OWN_METADATA_FIELDS = (
    set(MetricMetadata.model_fields) | set(ValueDimensionMetadata.model_fields)
) - {"inherited"}

# Fields of the metadata conventions on how the values are recorded, which fall back to the
# dataset metadata
RECORDING_FIELDS = tuple(field.name for field in dataclasses.fields(Recording))

# Formulas replacing functions known from Excel (English and German names) and calculators, by
# lowercase name
REPLACEMENTS = {
    "wurzel": "sqrt(a)",
    "ln": "log(a)",
    "log": "log10(a)",  # Excel's LOG is the logarithm to base 10
    "power": "a**b",
    "potenz": "a**b",
    "round": "a.round(2)",
    "runden": "a.round(2)",
    "int": "floor(a)",
    "ganzzahl": "floor(a)",
    "mod": "a % b",
    "rest": "a % b",
    "sum": "abcde.sum(axis=1)",
    "summe": "abcde.sum(axis=1)",
    "average": "abcde.mean(axis=1)",
    "mittelwert": "abcde.mean(axis=1)",
    "median": "abcde.median(axis=1)",
    "max": "abcde.max(axis=1)",
    "min": "abcde.min(axis=1)",
    "stdev": "abcde.std(axis=1)",
    "stabw": "abcde.std(axis=1)",
    "count": "abcde.count(axis=1)",
    "anzahl": "abcde.count(axis=1)",
    "if": "a.where(c > 0, b)",
    "wenn": "a.where(c > 0, b)",
    "and": "(a > 0) & (b > 0)",
    "und": "(a > 0) & (b > 0)",
    "or": "(a > 0) | (b > 0)",
    "oder": "(a > 0) | (b > 0)",
    "not": "~(a > 0)",
    "nicht": "~(a > 0)",
    "pi": "pi",
    "asin": "arcsin(a)",
    "acos": "arccos(a)",
    "atan": "arctan(a)",
    "asinh": "arcsinh(a)",
    "acosh": "arccosh(a)",
    "atanh": "arctanh(a)",
    "atan2": "arctan2(b, a)",  # Excel's ATAN2(a, b)
    "arctan2": "arctan2(b, a)",
}

MESSAGES = {
    "empty": "Please enter a formula, e.g. (a + b) / 2.",
    "syntax": (
        "The formula cannot be read. Please check: Are all brackets closed? Is there a * between"
        " numbers and letters, e.g. 2 * a instead of 2a? Decimal numbers are written with a"
        " point, e.g. 1.5, comparisons with == and != instead of = and <>, and percent as / 100,"
        " e.g. a * 19 / 100."
    ),
    "syntax_line": " Python reports in line {line}: {error}.",
    "last_line": (
        "The last line has to be the formula, e.g. a * 2, after the lines of Python code, e.g."
        " definitions of helper functions."
    ),
    "rest_of_line": (
        "After the : of def, if, for, while or with, the rest of the line belongs to it, also the"
        " formula after ;. Write the formula in a line of its own, or lambda instead of def, e.g."
        " double = lambda x: x * 2; double(a) + double(b)."
    ),
    "one_formula": (
        "Several lines calculate something, but only the last line is the formula. The lines"
        " before it can define helper functions and variables, e.g. factor = 2."
    ),
    "walrus_order": (
        "{name} is used in the formula before ({name} := ...) assigns it. Write the assignment"
        " with := before the uses of {name}, e.g. (s := a + b) / s.max()."
    ),
    "power": "Powers are written with ** instead of ^, e.g. a**2 for a squared.",
    "decimal_comma": (
        "Decimal numbers are written with a point instead of a comma: 1.5 instead of 1,5."
    ),
    "not_connected": (
        "The formula uses {name}, but there is no timeseries connected to the input {name}."
    ),
    "not_connected_e": " For Euler's number 2.71828... write exp(1).",
    "uppercase_input": "The inputs are written in lowercase letters: {lower} instead of {name}.",
    "unknown_name": (
        "{name} is unknown. The formula can use the inputs a, b, c, d, e (in lowercase letters),"
        " the table abcde of all of them, their metadata like meta.a.max, numbers, the number pi,"
        " the functions modify_timezone, max_at_noon and resample, the built-in functions of"
        " Python like len, the Python libraries pandas as pd, numpy as np and hdhelpers, and names"
        " defined in lines of Python code before the formula."
    ),
    "metadata_input": (
        "meta is followed by the input whose metadata the formula uses, e.g. meta.a.max for the"
        " field max of the metadata of a."
    ),
    "metadata_field": (
        "meta.{name} is followed by the field of the metadata the formula uses, e.g."
        " meta.{name}.max."
    ),
    "no_metadata": (
        "The timeseries connected to the input {name} has no metadata, or its metadata do not"
        " follow the metadata conventions of hetida designer."
    ),
    "unknown_metadata": (
        "The metadata of {name} contain no field {field}. Available fields: {fields}. Write"
        ' fields with spaces or other special characters like meta.{name}["upper limit"].'
    ),
    "nothing_connected": (
        "The formula uses abcde, but there is no timeseries connected to any of the inputs a, b,"
        " c, d, e."
    ),
    "function_without_brackets": "{name} is a function and needs brackets, e.g. {example}.",
    "unknown_function": "The function {name} does not exist here.",
    "replacement": " Write for example {replacement} instead.",
    "functions": (
        " Available functions: {functions}, the built-in functions of Python like len and"
        " functions defined in lines of Python code before the formula."
    ),
    "sum": (
        "sum(a, b) of Python adds b to the sum of all values of a. For the sum at each point in"
        " time write a + b or abcde.sum(axis=1)."
    ),
    "multiplication": "Multiplying needs a *, e.g. a * (b + c) instead of a(b + c).",
    "one_value": "{name} needs exactly one value in its brackets, e.g. {example}.",
    "two_values": (
        "{name} needs exactly two values in its brackets, separated by a comma, e.g. {example}."
    ),
    "log_base": " The logarithm to another base is calculated like log(a) / log(2) for base 2.",
    "not_numbers": (
        "The timeseries connected to the input {name} has values which are not numbers."
    ),
    "no_timeseries": (
        "The formula does not calculate a timeseries. Use at least one of the inputs a, b, c, d,"
        " e, e.g. a * 2. Single values like a.mean() can be used in a formula, e.g. a - a.mean()."
    ),
    "resample_series": (
        "resample aggregates a timeseries with points in time or a list of them, e.g."
        ' resample(a, "1h", "mean") or resample([a, b], "1h", "mean").'
    ),
    "resample_frequency": (
        'resample does not know the frequency "{frequency}". Frequencies are greater than 0 and'
        ' written like in pandas, e.g. "15min" for 15 minutes, "1h" for an hour, "1D" for a day,'
        ' "1W" for a week from Monday or "1M" for a month. Uppercase and lowercase letters'
        " matter."
    ),
    "resample_method": (
        '"{method}" is no method of resample. Write e.g. "mean", "sum", "min", "max", "median",'
        ' "first", "last", "count" or "integral".'
    ),
    "resample_at": (
        'resample does not know at="{at}". Write at="start", at="end" or at="center" for the'
        " points in time of the results at the start, the end or the center of the intervals."
    ),
    "resample_center": (
        'resample puts the results in the center of the intervals (at="center") for intervals of'
        ' a fixed length like "30min" or "1h", for days ("1D") at 12:00 and for months ("1M") on'
        ' the 16th at midnight, but not for the frequency "{frequency}", whose center is not'
        " clear."
    ),
    "resample_interval_type": (
        'resample does not know interval_type="{interval_type}". Write "left_closed" (the same'
        ' as "right_open") for intervals containing their start, "right_closed" (the same as'
        ' "left_open") for intervals containing their end, "closed" for both or "open" for'
        " neither."
    ),
    "resample_data_frequency": (
        'resample does not know data_frequency="{data_frequency}". The data frequency is the'
        ' time between the values of the timeseries, written like in pandas, e.g. "5min" for 5'
        ' minutes, "1h" for an hour or "1D" for a day. Uppercase and lowercase letters matter.'
    ),
    "resample_max_gap": (
        'resample does not know max_gap="{max_gap}". The longest gap is a duration greater than'
        ' 0, written like in pandas, e.g. "15min" for 15 minutes, "1h" for an hour or "1D" for a'
        " day, but not in months or years, whose length varies. Uppercase and lowercase letters"
        " matter."
    ),
    "resample_min_coverage": (
        "min_coverage={min_coverage} is no share. Write a number from 0 to 1, e.g."
        " min_coverage=0.9 for values for 90 percent of the time of each interval."
    ),
    "resample_needs_max_gap": (
        'resample needs max_gap, e.g. max_gap="15min", to know which time between two values is'
        " a gap, since the metadata of the timeseries do not specify its data frequency. For"
        " timeseries with a fixed frequency, data_frequency can be given instead, e.g."
        ' data_frequency="5min".'
    ),
    "resample_data_frequency_alone": (
        "resample uses data_frequency for gaps, together with max_gap or min_coverage, e.g."
        ' resample(a, "1D", "sum", data_frequency="5min", max_gap="15min") to fill in up to two'
        " missing 5-minute values in a row and to leave out the days with longer gaps, and for"
        ' the method "integral".'
    ),
    "resample_fill": (
        'resample does not know fill="{fill}". Write fill="linear" for values on a straight line'
        ' between the values before and after a gap (the default), fill="ffill" for the value'
        ' before it, fill="bfill" for the value after it or a number like fill=0.'
    ),
    "resample_whole_only": (
        "resample does not know whole_only={whole_only}. Write whole_only=True to leave out the"
        ' intervals the queried period does not contain completely, or "start" or "end" to leave'
        ' out only those at its start or its end, e.g. whole_only="start" for daily totals'
        " without the incomplete first day, but with the current day up to now."
    ),
    "resample_fill_needs_max_gap": (
        "resample fills in gaps up to max_gap, e.g."
        ' resample(a, "1D", "sum", data_frequency="5min", max_gap="15min", fill=0) to count up to'
        " two missing 5-minute values in a row as 0. Without max_gap, each missing value is a gap,"
        " which is not filled in."
    ),
    "resample_fill_needs_data_frequency": (
        "resample fills in missing values in steps of the data frequency, which the metadata of the"
        " timeseries do not specify for periodic values. For timeseries with a fixed frequency,"
        ' give it, e.g. data_frequency="5min". Timeseries without one have no missing values'
        " which could be filled in."
    ),
    "resample_needs_time_unit": (
        'The method "integral" of resample needs the time unit of the values, e.g.'
        ' time_unit="1h" for the energy in kWh of a power in kW or time_unit="1s" for the mass in'
        " mg of a mass flow in mg/s."
    ),
    "resample_time_unit": (
        'resample does not know time_unit="{time_unit}". The time unit is a duration greater than'
        ' 0, written like in pandas, e.g. "1h" for an hour, "1min" for a minute or "1s" for a'
        " second, but not in months or years, whose length varies."
    ),
    "resample_interpolation": (
        'resample does not know interpolation="{interpolation}". Write "linear" for values on a'
        ' straight line between their points in time or "step" for each value holding until the'
        " next one."
    ),
    "resample_only_integral": (
        '{name} is only meaningful for the method "integral" of resample, e.g.'
        ' resample(a, "1D", "integral", time_unit="1h") for the daily energy in kWh of a power in'
        " kW."
    ),
    "failed": "The formula could not be calculated: {error}",
    "failed_in_line": "The formula could not be calculated because of line {line}: {error}",
}


@dataclasses.dataclass(frozen=True)
class Language:
    """The texts of the formula calculator in a language

    "Formelrechner", the German version of this component, imports this component and calculates
    formulas with German texts.
    """

    # the name of the formula input, which errors report as invalid for mistakes in the formula
    formula_input_name: str
    # the messages explaining mistakes, by the keys of MESSAGES
    messages: dict[str, str]


ENGLISH = Language(formula_input_name="formula", messages=MESSAGES)


def invalid_input_error(message: str, input_name: str) -> ComponentInputValidationException:
    return ComponentInputValidationException(
        message, error_code=422, invalid_component_inputs=[input_name]
    )


def formula_error(message: str, language: Language) -> ComponentInputValidationException:
    return invalid_input_error(message, language.formula_input_name)


def function_example(name: str) -> str:
    """
    >>> function_example("sqrt")
    'sqrt(a)'
    >>> function_example("arctan2")
    'arctan2(b, a)'
    """
    return "arctan2(b, a)" if FUNCTIONS[name] == 2 else f"{name}(a)"


def check_function_call(call: ast.Call, language: Language, defined: set[str]) -> None:
    """Explain mistakes in calls of functions like sqrt(a)

    pandas eval only knows the functions in FUNCTIONS, in addition to methods like a.mean().
    The HELPER_FUNCTIONS, the BUILTINS and the functions defined in the lines of Python code before
    the formula are called in Python like methods.
    """
    if not isinstance(call.func, ast.Name) or (
        call.func.id in SERIES_INPUT_NAMES and call.func.id not in defined
    ):
        # a missing * between a number or input and a bracket, like in 2(a + b) or a(b + c)
        raise formula_error(language.messages["multiplication"], language)
    name = call.func.id
    if name in defined or name in HELPER_FUNCTIONS:
        # Python checks the values in the brackets
        return
    if name in BUILTINS:
        if (
            name == "sum"
            and len(call.args) == 2
            and isinstance(call.args[0], ast.Name)
            and call.args[0].id in (*SERIES_INPUT_NAMES, DATAFRAME_NAME)
        ):
            # like SUM(a, b) in Excel, but adding b to the sum of all values of a
            raise formula_error(language.messages["sum"], language)
        return
    if name not in FUNCTIONS:
        replacement = REPLACEMENTS.get(name.lower())
        if replacement is None and name.lower() in FUNCTIONS:
            replacement = function_example(name.lower())
        if replacement is None and name.lower() in BUILTINS:
            replacement = f"{name.lower()}(a)"
        raise formula_error(
            language.messages["unknown_function"].format(name=name)
            + (
                language.messages["replacement"].format(replacement=replacement)
                if replacement is not None
                else language.messages["functions"].format(
                    functions=", ".join([*FUNCTIONS, *HELPER_FUNCTIONS])
                )
            ),
            language,
        )
    if len(call.args) != FUNCTIONS[name]:
        message = language.messages["one_value" if FUNCTIONS[name] == 1 else "two_values"].format(
            name=name, example=function_example(name)
        )
        if name in ("log", "log10") and len(call.args) == 2:
            message += language.messages["log_base"]
        if len(call.args) > FUNCTIONS[name]:
            message += " " + language.messages["decimal_comma"]
        raise formula_error(message, language)


def check_name(
    name: str,
    series_inputs: dict[str, pd.Series | None],
    language: Language,
    defined: set[str] | frozenset[str] = frozenset(),
) -> None:
    """Explain mistakes in names, e.g. of inputs which are not connected

    The names in defined are defined in the lines of Python code before the formula.
    """
    if name in defined:
        return
    if name in SERIES_INPUT_NAMES:
        if series_inputs[name] is None:
            raise invalid_input_error(
                language.messages["not_connected"].format(name=name)
                + (language.messages["not_connected_e"] if name == "e" else ""),
                name,
            )
    elif name == DATAFRAME_NAME:
        if all(series is None for series in series_inputs.values()):
            raise formula_error(language.messages["nothing_connected"], language)
    elif name == METADATA_NAME:
        # without an input, which check_node checks for meta.a
        raise formula_error(language.messages["metadata_input"], language)
    elif name in PREDEFINED_NAMES or name in BUILTINS:
        return
    elif name.lower() in SERIES_INPUT_NAMES:
        raise formula_error(
            language.messages["uppercase_input"].format(name=name, lower=name.lower()), language
        )
    elif name.lower() in FUNCTIONS:
        raise formula_error(
            language.messages["function_without_brackets"].format(
                name=name, example=function_example(name.lower())
            ),
            language,
        )
    else:
        raise formula_error(language.messages["unknown_name"].format(name=name), language)


def metadata_input(node: ast.AST) -> str | None:
    """The input whose metadata the node is, e.g. a for meta.a, None for other nodes"""
    if (
        isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == METADATA_NAME
    ):
        return node.attr
    return None


def check_metadata_input(
    input_name: str, series_inputs: dict[str, pd.Series | None], language: Language
) -> None:
    if input_name not in SERIES_INPUT_NAMES:
        raise formula_error(language.messages["metadata_input"], language)
    check_name(input_name, series_inputs, language)


def is_python_syntax(node: ast.AST) -> bool:
    """Whether the node is Python syntax which pandas eval does not calculate, e.g. a lambda"""
    if isinstance(node, PYTHON_SYNTAX):
        return True
    if isinstance(node, ast.Compare):
        # comparisons with is, e.g. whether b is None
        return any(isinstance(operator, ast.Is | ast.IsNot) for operator in node.ops)
    if isinstance(node, ast.Call):
        # calls with values unpacked by * or **, e.g. f(*values)
        return any(isinstance(argument, ast.Starred) for argument in node.args) or any(
            keyword.arg is None for keyword in node.keywords
        )
    if isinstance(node, ast.List | ast.Tuple):
        # lists or tuples with values unpacked by *, e.g. [*values, 1]
        return any(isinstance(element, ast.Starred) for element in node.elts)
    return False


def python_syntax(node: ast.AST) -> list[ast.expr]:
    """The outermost parts of the node which are Python syntax pandas eval does not calculate"""
    if is_python_syntax(node):
        return [node]
    return [part for child in ast.iter_child_nodes(node) for part in python_syntax(child)]


def without_python_syntax(expression: str, parts: list[ast.expr]) -> str:
    """The formula with the parts replaced by the names of their values, for pandas eval

    The parts are those of the expression, numbered like in PYTHON_VALUE_NAME. Replaced in the
    expression, not with ast.unparse, since pandas eval gives & and | a lower precedence than
    Python, so that dropping brackets could change the result.

    >>> expression = "a * (0 if b.empty else b) + c.apply(lambda x: x)"
    >>> without_python_syntax(expression, python_syntax(ast.parse(expression, mode="eval")))
    'a * ((__python_value_0)) + c.apply((__python_value_1))'
    """
    # the positions of the parts in the formula in one line are in bytes of UTF-8
    source = expression.encode()
    for number, part in sorted(enumerate(parts), key=lambda item: -item[1].col_offset):
        source = (
            source[: part.col_offset]
            + f"({PYTHON_VALUE_NAME.format(number)})".encode()
            + source[part.end_col_offset :]
        )
    return source.decode()


def defined_names(statements: list[ast.stmt]) -> set[str]:
    """The names the lines of Python code before the formula define, e.g. of helper functions

    Including names defined inside of functions, for which Python explains the mistake if the
    formula uses them.
    """
    names = set()
    for node in ast.walk(ast.Module(body=statements, type_ignores=[])):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            names.add(node.name)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names.add(node.id)
        elif isinstance(node, ast.alias):
            # e.g. import scipy.signal
            names.add((node.asname or node.name).partition(".")[0])
    return names


def walrus_assignments(node: ast.AST) -> list[ast.NamedExpr]:
    """The assignments with := of the formula, e.g. s := a + b in (s := a + b) / s.max()

    Also in comprehensions, whose := assigns the name outside of them, but not in a lambda, whose
    := assigns a name only it knows.
    """
    if isinstance(node, ast.Lambda):
        return []
    own = [node] if isinstance(node, ast.NamedExpr) else []
    return own + [
        assignment
        for child in ast.iter_child_nodes(node)
        for assignment in walrus_assignments(child)
    ]


def walrus_names(tree: ast.Expression) -> set[str]:
    """The names the formula assigns with :=, e.g. s in (s := a + b) / s.max()"""
    return {assignment.target.id for assignment in walrus_assignments(tree)}


def pandas_eval_names(node: ast.AST) -> list[ast.Name]:
    """The names pandas eval calculates with, i.e. those outside of the Python syntax"""
    if is_python_syntax(node):
        return []
    if isinstance(node, ast.Name):
        return [node]
    return [name for child in ast.iter_child_nodes(node) for name in pandas_eval_names(child)]


def check_walrus_order(tree: ast.Expression, language: Language) -> None:
    """Explain names which pandas eval would calculate with before := assigns them

    The parts with := are calculated with Python before pandas eval calculates the formula, see
    calculate. So in the formula, the names they assign have their last value everywhere outside
    of the Python syntax, e.g. in s.max() + (s := a + b), unlike in Python, which calculates from
    left to right.
    """
    last_assignments = {}
    for assignment in walrus_assignments(tree):
        name = assignment.target.id
        last_assignments[name] = max(last_assignments.get(name, -1), assignment.col_offset)
    for name in pandas_eval_names(tree.body):
        if name.col_offset < last_assignments.get(name.id, -1):
            raise formula_error(language.messages["walrus_order"].format(name=name.id), language)


def check_node(
    node: ast.AST,
    series_inputs: dict[str, pd.Series | None],
    language: Language,
    defined: set[str],
) -> None:
    """Explain typical mistakes in the formula, which pandas eval reports less helpfully

    Everything else, e.g. methods like a.mean(), is left to pandas eval, and Python syntax which
    pandas eval does not calculate, e.g. lambda x: x * 2, to Python. The names in defined are
    defined in the lines of Python code before the formula.
    """
    if is_python_syntax(node):
        # Python explains its mistakes, e.g. unknown names, see calculation_error
        return
    if (
        isinstance(node, ast.Attribute | ast.Subscript)
        and (input_name := metadata_input(node.value)) is not None
    ):
        # a field of the metadata, e.g. meta.a.max or meta.a["upper limit"]
        check_metadata_input(input_name, series_inputs, language)
        children = [node.slice] if isinstance(node, ast.Subscript) else []
    elif (input_name := metadata_input(node)) is not None:
        # meta.a without a field
        check_metadata_input(input_name, series_inputs, language)
        raise formula_error(language.messages["metadata_field"].format(name=input_name), language)
    elif isinstance(node, ast.Call) and not isinstance(node.func, ast.Attribute):
        check_function_call(node, language, defined)
        children = [*node.args, *node.keywords]
    elif isinstance(node, ast.Name):
        check_name(node.id, series_inputs, language, defined)
        children = []
    elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitXor):
        raise formula_error(language.messages["power"], language)
    else:
        children = list(ast.iter_child_nodes(node))
    for child in children:
        check_node(child, series_inputs, language, defined)


def as_numbers(series: pd.Series, input_name: str, language: Language) -> pd.Series:
    """The values of the series as floating point numbers, with its name and metadata"""
    try:
        numbers = pd.to_numeric(series).astype("float64")
    except (ValueError, TypeError) as error:
        raise invalid_input_error(
            language.messages["not_numbers"].format(name=input_name), input_name
        ) from error
    # which pd.to_numeric drops, e.g. for hdhelpers.metadata.get_series_info(a, "max")
    numbers.attrs = series.attrs
    return numbers


def calculation_time_zone(inputs: list[pd.Series]) -> str:
    """The time zone in which the formula is calculated, e.g. for days from midnight to midnight

    The default_timezone of the metadata of the inputs if those which have one agree on it,
    otherwise UTC. Inputs without, e.g. manual inputs, do not count. If none of them has one, the
    time zone of the plot target settings, like modify_timezone(a, None), e.g. the tenant's time
    zone, which hetida platform versions provide there before their metadata specify it, and UTC
    without one.
    """
    time_zones = {
        time_zone
        for series in inputs
        if (time_zone := get_series_default_timezone(series)) is not None
    }
    if len(time_zones) == 1:
        return time_zones.pop()
    if len(time_zones) == 0:
        # the plot target settings modify_timezone falls back to, blank like missing
        plot_target_time_zone = (
            hdhelpers.plot_target_settings.get_plot_target_settings().plot_target_timezone or ""
        ).strip()
        if plot_target_time_zone != "":
            return plot_target_time_zone
    return "UTC"


def in_time_zone(series: pd.Series, time_zone: str) -> pd.Series:
    """The series with its points in time converted to the time zone, if they have a time zone"""
    if isinstance(series.index, pd.DatetimeIndex) and series.index.tz is not None:
        return series.tz_convert(time_zone)
    return series


def metadata_value(series: pd.Series, field: str) -> Any:
    """A field of the metadata of the series, None if it is missing

    The field is looked up as specified in "Fallbacks and inherited properties" of
    https://hetida.github.io/hetida-designer/user_guide/attached_metadata/
    """
    if field in RECORDING_FIELDS:
        return getattr(get_series_recording(series), field)
    if field == "default_timezone":
        return get_series_default_timezone(series)
    if field == "default_aggregation_method":
        return get_series_default_aggregation_method(series)
    return get_series_info(series, field, include_inherited=field not in OWN_METADATA_FIELDS)


def metadata_fields(series: pd.Series) -> list[str]:
    """The fields of the metadata of the series which have a single value, like a number"""
    attrs = attrs_to_json(series.attrs)
    fields = [*RECORDING_FIELDS, "default_timezone", "default_aggregation_method"]
    for metric in attrs.get("metrics") or []:
        fields += metric
        fields += metric.get("inherited") or {}
        for value_dimension in [
            *(metric.get("value_dimensions") or []),
            *(attrs.get("value_dimensions_shared") or []),
        ]:
            if value_dimension.get("column") == "value":
                fields += value_dimension
    return sorted(
        (
            field
            for field in set(fields)
            if isinstance(metadata_value(series, field), bool | int | float | str)
        ),
        key=str.lower,
    )


class MissingMetadataError(Exception):
    def __init__(self, input_name: str, field: str):
        super().__init__(f"The metadata of {input_name} contain no field {field}")
        self.input_name = input_name
        self.field = field


class MissingMetadataAttributeError(MissingMetadataError, AttributeError):
    """An AttributeError, as which pandas eval expects missing attributes

    pandas eval checks e.g. whether values have a dtype.
    """


class Metadata:
    """The metadata of the timeseries connected to an input, e.g. meta.a

    Its fields are its attributes, e.g. meta.a.max, and items, e.g. meta.a["upper limit"].
    """

    def __init__(self, input_name: str, series: pd.Series):
        self._input_name = input_name
        self._series = series

    def __getattr__(self, field: str) -> Any:
        if field.startswith("_"):
            # e.g. pandas checking for its internal attributes, or copy and pickle before
            # _series is set. Such fields are written like meta.a["_field"].
            raise AttributeError(field)
        if (value := metadata_value(self._series, field)) is None:
            raise MissingMetadataAttributeError(self._input_name, field)
        return value

    def __getitem__(self, field: str) -> Any:
        if (value := metadata_value(self._series, field)) is None:
            raise MissingMetadataError(self._input_name, field)
        return value


def missing_metadata_error(
    input_name: str, field: str, series: pd.Series, language: Language
) -> ComponentInputValidationException:
    if read_metadata(series, "SERIES") is None:
        return invalid_input_error(
            language.messages["no_metadata"].format(name=input_name), input_name
        )
    return formula_error(
        language.messages["unknown_metadata"].format(
            name=input_name, field=field, fields=", ".join(metadata_fields(series))
        ),
        language,
    )


@dataclasses.dataclass(frozen=True)
class Formula:
    """A formula, possibly in the last line after lines of Python code, e.g. helper functions"""

    # the lines of Python code before the formula, empty without
    statements: list[ast.stmt]
    # the formula in one line, since pandas eval does not calculate formulas spanning several
    # lines
    expression: str
    # the syntax tree of the formula
    tree: ast.Expression


def parse_expression(expression: str) -> ast.Expression:
    with warnings.catch_warnings():
        # e.g. "'int' object is not callable" for 2(a + b), which check_function_call explains
        warnings.simplefilter("ignore", SyntaxWarning)
        return ast.parse(expression, mode="eval")


def syntax_error(
    error: SyntaxError, language: Language, *, several_lines: bool
) -> ComponentInputValidationException:
    """Explain the syntax error, with the line Python reports for formulas with several lines"""
    message = language.messages["syntax"]
    if several_lines:
        message += language.messages["syntax_line"].format(line=error.lineno, error=error.msg)
    return formula_error(message, language)


def formula_in_block(statement: ast.stmt) -> bool:
    """Whether the statement is a block in one line ending with what may be the formula

    E.g. def double(x): return x * 2; double(a), in which Python reads double(a) after ; as part
    of the function, like everything after the : of def, if, for, while and with in its line.
    """
    body = getattr(statement, "body", None)
    return (
        isinstance(body, list)
        and statement.lineno == statement.end_lineno
        and isinstance(body[-1], ast.Expr)
    )


def parse_formula(formula: str | None, language: Language) -> Formula:
    """The formula, possibly after lines of Python code, e.g. defining helper functions

    A formula in several lines which can be read in one line is a formula without lines of code,
    e.g. copied from a text with line breaks.
    """
    expression = " ".join((formula or "").split()).removeprefix("=").strip()
    if expression == "":
        raise formula_error(language.messages["empty"], language)
    try:
        return Formula(statements=[], expression=expression, tree=parse_expression(expression))
    except SyntaxError as error:
        one_line_error = error

    # lines of Python code with the formula in the last line
    code = textwrap.dedent(formula or "")
    several_lines = "\n" in code.strip()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            statements = ast.parse(code, filename=CODE_FILE_NAME).body
    except SyntaxError as error:
        raise syntax_error(
            error if several_lines else one_line_error, language, several_lines=several_lines
        ) from error
    if len(statements) == 0:
        # only comments
        raise formula_error(language.messages["empty"], language)
    if not isinstance(statements[-1], ast.Expr):
        if len(statements) == 1 and isinstance(statements[0], ast.Assign):
            # e.g. a = b instead of a == b
            raise syntax_error(one_line_error, language, several_lines=False) from one_line_error
        if formula_in_block(statements[-1]):
            raise formula_error(language.messages["rest_of_line"], language)
        raise formula_error(language.messages["last_line"], language)
    if any(
        isinstance(statement, ast.Expr)
        # e.g. print(b) or (factor := 2), which defines factor like factor = 2
        and not isinstance(statement.value, ast.Call | ast.Constant | ast.NamedExpr)
        for statement in statements[:-1]
    ):
        # e.g. a formula in each line, of which only the last one would be the result
        raise formula_error(language.messages["one_formula"], language)
    expression = " ".join(ast.get_source_segment(code, statements[-1].value).split())
    try:
        tree = parse_expression(expression)
    except SyntaxError as error:
        # e.g. after a backslash at the end of a line, which cannot be written in one line
        raise syntax_error(error, language, several_lines=False) from error
    return Formula(statements=statements[:-1], expression=expression, tree=tree)


def code_line(error: BaseException) -> int | None:
    """The line of Python code before the formula the error occurred in, None if not in them"""
    lines = [
        frame.lineno
        for frame in traceback.extract_tb(error.__traceback__)
        if frame.filename == CODE_FILE_NAME
    ]
    return lines[-1] if lines else None


def calculation_error(
    error: Exception, tree: ast.Expression, defined: set[str], language: Language
) -> ComponentInputValidationException:
    """Explain why the formula could not be calculated, e.g. which line of code failed"""
    if (line := code_line(error)) is not None:
        message = language.messages["failed_in_line"].format(line=line, error=error)
    else:
        message = language.messages["failed"].format(error=error)
    if isinstance(error, TypeError | ValueError):
        # e.g. max(a, b), which Python cannot calculate for timeseries, unlike MAX(a, b) in Excel
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id in BUILTINS
                and node.func.id not in defined
                and (replacement := REPLACEMENTS.get(node.func.id)) is not None
            ):
                # after the error of pandas or Python, which often ends without a point
                message = message.rstrip(".") + "."
                message += language.messages["replacement"].format(replacement=replacement)
                break
    return formula_error(message, language)


def calculate(
    formula: str | None,
    series_inputs: dict[str, pd.Series | None],
    language: Language,
    *,
    time_zone_from_metadata: bool,
) -> pd.Series:
    """The result of the formula, calculated from the series inputs a, b, c, d and e

    Calculates the formula in the time zone of the metadata of the inputs if
    time_zone_from_metadata is True. Explains mistakes in the formula in the given language.

    The formula may follow lines of Python code, e.g. defining helper functions. They are executed
    first, then the parts of the formula which are Python syntax pandas eval does not calculate,
    e.g. 0 if b.empty else b, and then the formula with pandas eval.
    """
    parsed = parse_formula(formula, language)
    tree = parsed.tree
    if isinstance(tree.body, ast.Tuple):
        # e.g. a * 1,5
        raise formula_error(language.messages["decimal_comma"], language)
    defined = defined_names(parsed.statements) | walrus_names(tree)
    check_node(tree, series_inputs, language, defined)
    check_walrus_order(tree, language)
    try:
        code = compile(ast.Module(body=parsed.statements, type_ignores=[]), CODE_FILE_NAME, "exec")
    except SyntaxError as error:
        # e.g. return outside of a function, which ast.parse accepts
        raise syntax_error(error, language, several_lines=True) from error

    used_names = {
        node.id
        for root in [*parsed.statements, tree]
        for node in ast.walk(root)
        if isinstance(node, ast.Name)
    }
    numbers = {
        name: as_numbers(series, name, language)
        for name, series in series_inputs.items()
        if series is not None and (name in used_names or DATAFRAME_NAME in used_names)
    }
    if time_zone_from_metadata:
        time_zone = calculation_time_zone([series_inputs[name] for name in numbers])
        numbers = {name: in_time_zone(series, time_zone) for name, series in numbers.items()}
    # without inputs which are not connected, for which Python raises a NameError explained below
    variables = {name: series for name, series in numbers.items() if name in used_names}
    if DATAFRAME_NAME in used_names:
        variables[DATAFRAME_NAME] = pd.concat(numbers, axis=1, sort=True)
    if METADATA_NAME in used_names:
        variables[METADATA_NAME] = types.SimpleNamespace(
            **{
                name: Metadata(name, series)
                for name, series in series_inputs.items()
                if series is not None
            }
        )
    # the global names of Python for the lines of code and the Python syntax in the formula
    namespace = {"__builtins__": builtins, **PYTHON_FUNCTIONS, **PREDEFINED_NAMES, **variables}
    python_parts = python_syntax(tree)
    try:
        # numpy warns about impossible calculations if pandas eval does not use numexpr
        with np.errstate(all="ignore"):
            exec(code, namespace)  # noqa: S102 # the lines of code are part of the formula
            for number, part in enumerate(python_parts):
                namespace[PYTHON_VALUE_NAME.format(number)] = eval(  # noqa: S307 # as the code
                    compile(ast.Expression(body=part), "<formula>", "eval"), namespace
                )
            result = pd.eval(
                without_python_syntax(parsed.expression, python_parts),
                local_dict=BUILTINS
                | {
                    name: value
                    for name, value in namespace.items()
                    # the FUNCTIONS of pandas eval, unless the lines of code define their own
                    if name != "__builtins__"
                    and not (name in PYTHON_FUNCTIONS and value is PYTHON_FUNCTIONS[name])
                },
                global_dict={},
            )
    except MissingMetadataError as error:
        raise missing_metadata_error(
            error.input_name, error.field, series_inputs[error.input_name], language
        ) from error
    except ResampleError as error:
        raise formula_error(
            language.messages[error.key].format(**error.values), language
        ) from error
    except NameError as error:
        if type(error) is NameError and error.name is not None:
            # e.g. an input which is not connected, used in the lines of code before the formula
            check_name(error.name, series_inputs, language, defined)
        raise calculation_error(error, tree, defined, language) from error
    except Exception as error:  # noqa: BLE001 # pandas eval and Python raise various exceptions
        raise calculation_error(error, tree, defined, language) from error
    if not isinstance(result, pd.Series):
        raise formula_error(language.messages["no_timeseries"], language)
    if isinstance(result.index, pd.DatetimeIndex) and result.index.tz is not None:
        # e.g. after modify_timezone(a, "Europe/Berlin"), since e.g. generic REST adapters only
        # accept timeseries in UTC
        result = result.tz_convert("UTC")
    result = result.rename(None)
    result.attrs = {}
    return result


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
        "time_zone_from_metadata": {"data_type": "BOOLEAN", "default_value": True},
    },
    "outputs": {
        "result": {"data_type": "SERIES"},
    },
    "name": "Formula Calculator",
    "category": "Basic Arithmetic",
    "description": "Calculates a formula like in Excel with up to five timeseries a, b, c, d, e",
    "version_tag": "0.1.0",
    "id": "1e0e71d0-cd86-4068-bf11-19df7d002737",
    "revision_group_id": "c5f1b53a-b2ce-4833-a108-4c38d4a53b9d",
    "state": "RELEASED",
    "released_timestamp": "2026-11-12T12:10:05+00:00",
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
    time_zone_from_metadata=True,
):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    # write your function code here.
    return {
        "result": calculate(
            formula,
            {"a": a, "b": b, "c": c, "d": d, "e": e},
            ENGLISH,
            time_zone_from_metadata=time_zone_from_metadata,
        )
    }


TEST_WIRING_FROM_PY_FILE_IMPORT = {
    "input_wirings": [
        {
            "workflow_input_name": "a",
            "filters": {
                "value": '{"2026-01-01T00:00:00Z": 10.0, "2026-01-01T01:00:00Z": 20.0, "2026-01-01T02:00:00Z": 30.0}'
            },
        },
        {
            "workflow_input_name": "b",
            "filters": {
                "value": '{"2026-01-01T00:00:00Z": 30.0, "2026-01-01T01:00:00Z": 50.0, "2026-01-01T02:00:00Z": 40.0}'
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
        {"workflow_input_name": "formula", "filters": {"value": "(a + b) / 2"}},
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
                "value": '{"2026-01-01T00:00:00Z": 10.0, "2026-01-01T01:00:00Z": 20.0, "2026-01-01T02:00:00Z": 30.0}'
            },
        },
        {
            "workflow_input_name": "b",
            "filters": {
                "value": '{"2026-01-01T00:00:00Z": 30.0, "2026-01-01T01:00:00Z": 50.0, "2026-01-01T02:00:00Z": 40.0}'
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
        {"workflow_input_name": "formula", "filters": {"value": "(a + b) / 2"}},
        {
            "workflow_input_name": "time_zone_from_metadata",
            "use_default_value": True,
            "filters": {"value": "True"},
        },
    ]
}


# Unit tests, see https://hetida.github.io/hetida-designer/user_guide/component_writing/unit_testing/
# ruff: noqa: S101


def timeseries(*values):
    return pd.Series(
        values,
        index=pd.date_range("2026-01-01T00:00:00Z", periods=len(values), freq="h"),
        dtype="float64",
    )


def test_run_with_test_wiring():
    result = main(
        **{
            inp_wiring["workflow_input_name"]: parse_value(
                inp_wiring["filters"]["value"],
                COMPONENT_INFO["inputs"][inp_wiring["workflow_input_name"]]["data_type"],
                nullable=True,
            )
            for inp_wiring in TEST_WIRING_FROM_PY_FILE_IMPORT["input_wirings"]
        }
    )["result"]

    pd.testing.assert_series_equal(result, timeseries(20.0, 35.0, 35.0), check_freq=False)


def documented_example_formulas():
    examples = __doc__.split("\n## Examples\n")[1].split("\n## Good to know\n")[0]
    return [line.split("`")[1] for line in examples.splitlines() if line.startswith("* `")]


def test_documented_examples_can_be_calculated():
    formulas = documented_example_formulas()
    assert len(formulas) > 60

    for formula in formulas:
        result = main(
            formula=formula,
            **{
                name: with_metadata(timeseries(0.5, 4.0, 16.0, -9.0), {"max": 10.0, "min": -5.0})
                for name in SERIES_INPUT_NAMES
            },
        )["result"]
        # e.g. a.resample("1D").sum() has fewer points in time, and a.reindex(...) all 24 hours
        # of the queried day
        assert 1 <= len(result) <= 24, formula


def documented_code(documentation):
    """The formulas after lines of Python code in the documentation, in blocks of Python code"""
    return [block.split("\n```")[0] for block in documentation.split("```python\n")[1:]]


def noon_in_german_time(days):
    """12:00 in German time on the days of March 2026, in UTC"""
    return pd.DatetimeIndex(
        [pd.Timestamp(f"2026-03-{day}T12:00", tz="Europe/Berlin") for day in days]
    ).tz_convert("UTC")


@pytest.mark.parametrize(
    ("b_values", "expected"),
    [([1000.0, 2000.0, 3000.0], [1.0, 2.0, 3.0]), ([], [0.0, 0.0, 0.0])],
)
def test_documented_code_can_be_calculated(b_values, expected):
    (code,) = [code for code in documented_code(__doc__) if "max_at_noon" in code]
    # days in German time from 28 to 30 March, on the 29th of which daylight saving time starts
    a = with_time_zone(utc_timeseries_around_start_of_daylight_saving_time(), "Europe/Berlin")
    b = pd.Series(
        b_values, index=noon_in_german_time([28, 29, 30])[: len(b_values)], dtype="float64"
    )

    result = main(formula=code, a=a, b=b)["result"]

    pd.testing.assert_series_equal(
        result, pd.Series(expected, index=noon_in_german_time([28, 29, 30])), check_freq=False
    )


def cumulative_sum_component(periods):
    """The component "Kumulierte Tagessumme" or "Kumulierte Monatssumme" for days or months"""
    trafo_id = {
        "days": "8f7982f7-fb6d-4886-a0da-3487bfebfb4a",
        "months": "e448cf4d-f12b-4c2a-bd2a-16b2dfa87b05",
    }[periods]
    return import_comp(trafo_id)


def values_to_sum_up(periods, *, queried_from="2026-01-01T00:00:00+00:00", negative=True):
    """Values of a mass flow or a power in German time, queried from the given start on

    For days 5-minute values from 28 to 31 March, on the 29th of which daylight saving time
    starts, with 3 hours without values on the 30th, for months hourly values from 20 February to
    10 April. With missing values and, unless negative is False, with negative values.
    """
    start, end, freq = {
        "days": ("2026-03-28T00:05", "2026-03-31T06:00", "5min"),
        "months": ("2026-02-20T00:00", "2026-04-10T00:00", "1h"),
    }[periods]
    index = pd.date_range(start, end, freq=freq, tz="Europe/Berlin")
    values = pd.Series((np.arange(len(index)) * 7 % 13 - (3.0 if negative else 0.0)), index=index)
    values.iloc[::97] = np.nan
    if periods == "days":
        gap_start, gap_end = (
            pd.Timestamp("2026-03-30T03:00+02:00"),
            pd.Timestamp("2026-03-30T06:00+02:00"),
        )
        values = values[(values.index < gap_start) | (values.index >= gap_end)]
    values = with_time_zone(values.tz_convert("UTC"), "Europe/Berlin")
    values.attrs["dataset_metadata"]["ref_interval_start_timestamp"] = queried_from
    values.attrs["dataset_metadata"]["ref_interval_end_timestamp"] = "2027-01-01T00:00:00+00:00"
    return values


def assert_sums_of_the_component(formula, periods, a, **inputs):
    expected = cumulative_sum_component(periods).main(zeitreihe=a.copy(), **inputs)
    result = main(formula=formula, a=a.copy())["result"]

    assert len(result) > 0
    pd.testing.assert_series_equal(
        result, expected["kumulierte_summe"], check_freq=False, check_index_type=False
    )


CUMULATIVE_DAILY_TOTAL = 'a.groupby(pd.Grouper(freq="D", closed="right")).cumsum()'


def largest_cumulative_daily_total(at):
    return (
        f'resample({CUMULATIVE_DAILY_TOTAL}, "1D", "max", at="{at}", interval_type="right_closed")'
    )


@pytest.mark.parametrize(
    ("formula", "periods", "inputs"),
    [
        (CUMULATIVE_DAILY_TOTAL, "days", {}),
        ('a.groupby(pd.Grouper(freq="D")).cumsum()', "days", {"rechtsbuendig": False}),
        ('a.groupby(pd.Grouper(freq="MS", closed="right")).cumsum()', "months", {}),
        (
            '(a * 300).groupby(pd.Grouper(freq="D", closed="right")).cumsum() * 0.000001',
            "days",
            {"faktor_zeiteinheit": 300.0, "faktor_mengeneinheit": 0.000001},
        ),
        (
            (
                'resample(a, "1h", "sum", interval_type="right_closed").fillna(0)'
                '.groupby(pd.Grouper(freq="D", closed="right")).cumsum()'
            ),
            "days",
            {"frequenz": "1h"},
        ),
        (
            'resample(a, "1h", "sum").fillna(0).groupby(pd.Grouper(freq="D")).cumsum()',
            "days",
            {"frequenz": "1h", "rechtsbuendig": False},
        ),
        (
            'resample(a, "1D", "sum", interval_type="right_closed").fillna(0)',
            "days",
            {"frequenz": "1D"},
        ),
        (largest_cumulative_daily_total("center"), "days", {"nur_maximum_bei": "mitte"}),
        (
            f'max_at_noon({CUMULATIVE_DAILY_TOTAL}, interval_type="right_closed")',
            "days",
            {"nur_maximum_bei": "mitte"},
        ),
    ],
)
def test_documented_cumulative_totals_are_those_of_the_components(formula, periods, inputs):
    assert f"* `{formula}` :" in __doc__

    assert_sums_of_the_component(formula, periods, values_to_sum_up(periods), **inputs)


@pytest.mark.parametrize(
    ("formula", "periods", "inputs"),
    [
        ('a.groupby(pd.Grouper(freq="MS")).cumsum()', "months", {"rechtsbuendig": False}),
        (largest_cumulative_daily_total("start"), "days", {"nur_maximum_bei": "links"}),
        (largest_cumulative_daily_total("end"), "days", {"nur_maximum_bei": "rechts"}),
        (
            'resample(a.groupby(pd.Grouper(freq="D")).cumsum(), "1D", "max", at="center")',
            "days",
            {"nur_maximum_bei": "mitte", "rechtsbuendig": False},
        ),
    ],
)
def test_described_variants_of_the_cumulative_totals_are_those_of_the_components(
    formula, periods, inputs
):
    assert_sums_of_the_component(formula, periods, values_to_sum_up(periods), **inputs)


@pytest.mark.parametrize(
    ("formula", "periods"),
    [
        ('resample(a, "1D", "sum", at="center", interval_type="right_closed")', "days"),
        ('resample(a, "1M", "sum", at="center", interval_type="right_closed")', "months"),
    ],
)
def test_documented_totals_are_the_largest_cumulative_totals_without_negative_values(
    formula, periods
):
    assert f"* `{formula}` :" in __doc__

    a = values_to_sum_up(periods, negative=False)
    assert_sums_of_the_component(formula, periods, a, nur_maximum_bei="mitte")


def code_for_whole_periods(periods, rechtsbuendig):
    """The documented code for the cumulative totals of whole days, or as described for months
    and for values stamped at the start of their intervals"""
    (code,) = [code for code in documented_code(__doc__) if "first_day" in code]
    if periods == "months":
        code = code.replace(
            "a.index > first_day", "a.index > pd.offsets.MonthBegin().rollforward(first_day)"
        ).replace('freq="D"', 'freq="MS"')
    if not rechtsbuendig:
        code = code.replace(" > ", " >= ").replace(', closed="right"', "")
    return code


# The periods and the starts of their queries the components drop the first period for, or not
QUERIED_STARTS = [
    # in the middle of the day, at midnight in German time, on the day on which daylight saving
    # time starts, and before the values
    ("days", "2026-03-28T09:00:00+00:00"),
    ("days", "2026-03-28T23:00:00+00:00"),
    ("days", "2026-03-29T08:00:00+00:00"),
    ("days", "2026-01-01T00:00:00+00:00"),
    # in the middle of the month, on the 1st at midnight in German time, and on the 1st
    ("months", "2026-02-25T09:00:00+00:00"),
    ("months", "2026-02-28T23:00:00+00:00"),
    ("months", "2026-03-01T08:00:00+00:00"),
]


@pytest.mark.parametrize("rechtsbuendig", [True, False])
@pytest.mark.parametrize(("periods", "queried_from"), QUERIED_STARTS)
def test_documented_code_for_whole_periods_drops_those_the_components_drop(
    periods, queried_from, rechtsbuendig
):
    code = code_for_whole_periods(periods, rechtsbuendig)
    a = values_to_sum_up(periods, queried_from=queried_from)

    assert_sums_of_the_component(code, periods, a, rechtsbuendig=rechtsbuendig)


def test_documented_code_for_whole_days_sums_up_all_values_without_queried_period():
    a = values_to_sum_up("days")
    a.attrs = {}

    assert_sums_of_the_component(code_for_whole_periods("days", True), "days", a)


@pytest.mark.parametrize(("periods", "queried_from"), QUERIED_STARTS)
def test_documented_totals_from_the_first_whole_period_on_are_those_of_the_components(
    periods, queried_from
):
    formula = (
        'resample(a, "1D", "sum", at="center", interval_type="right_closed", whole_only="start")'
    )
    assert f"`{formula}`" in __doc__
    if periods == "months":
        formula = formula.replace('"1D"', '"1M"')
    a = values_to_sum_up(periods, queried_from=queried_from, negative=False)

    assert_sums_of_the_component(formula, periods, a, nur_maximum_bei="mitte")


# helper functions written by a user, with the formula after them
HELPER_FUNCTIONS_AND_FORMULA = """def if_empty(series, default=0):
    return default if series.empty else series


def noon_index(series):
    result = series.copy()
    result.index = result.index.normalize() + pd.Timedelta(hours=12)
    return result

noon_index(a.resample('D').max()) * if_empty(b) / 1000
"""


@pytest.mark.parametrize(("b_values", "expected"), [([2.0, 4.0], [6.0, 20.0]), ([], [0.0, 0.0])])
def test_formulas_can_use_helper_functions_defined_before(b_values, expected):
    a = pd.Series(
        [1000.0, 3000.0, 2000.0, 5000.0],
        index=pd.date_range("2026-01-01T06:00:00Z", periods=4, freq="12h"),
    )
    noon = pd.DatetimeIndex(["2026-01-01T12:00:00Z", "2026-01-02T12:00:00Z"])
    b = pd.Series(b_values, index=noon[: len(b_values)], dtype="float64")

    result = main(formula=HELPER_FUNCTIONS_AND_FORMULA, a=a, b=b)["result"]

    pd.testing.assert_series_equal(result, pd.Series(expected, index=noon), check_freq=False)


@pytest.mark.parametrize(
    ("formula", "expected"),
    [
        ("factor = 2; a * factor", [2.0, 4.0, 6.0, 8.0]),
        ("double = lambda x: x * 2; double(a) + double(b)", [22.0, 44.0, 66.0, 88.0]),
    ],
)
def test_documented_lines_of_code_can_be_written_in_one_line_with_the_formula(formula, expected):
    assert f"`{formula}`" in __doc__
    a = quarter_hours(1.0, 2.0, 3.0, 4.0)
    b = quarter_hours(10.0, 20.0, 30.0, 40.0)

    assert main(formula=formula, a=a, b=b)["result"].tolist() == expected


def test_documented_resample_of_a_list_brings_timeseries_to_common_points_in_time():
    formula = 'a, b = resample([a, b], "15min", "mean"); a + b'
    assert f"`{formula}`" in __doc__
    # a every 5 minutes from 00:00 and b every 15 minutes from 00:10, without common points in time
    a = pd.Series(
        [1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
        index=pd.date_range("2026-01-15T00:00:00Z", periods=6, freq="5min"),
    )
    b = pd.Series(
        [10.0, 20.0], index=pd.DatetimeIndex(["2026-01-15T00:10:00Z", "2026-01-15T00:25:00Z"])
    )

    result = main(formula=formula, a=a, b=b)["result"]

    # 2 (the mean of 1, 2 and 3) + 10 and 5 + 20
    assert by_time(result) == {"00:00": 12.0, "00:15": 25.0}


def numbered_hours(days, time_zone):
    """0, 1, 2, ... for the hours of each of the days in the time zone, in UTC"""
    index = pd.date_range(
        days[0], pd.Timestamp(days[-1]) + pd.Timedelta(days=1), freq="1h", tz=time_zone
    )[:-1]
    numbers = index.to_series().groupby(index.date).cumcount()
    return pd.Series(numbers.to_numpy(dtype="float64"), index=index.tz_convert("UTC"))


@pytest.mark.parametrize(
    ("time_zone", "days", "hours"),
    [
        # daylight saving time starts on 29 March 2026 and ends on 25 October 2026
        ("Europe/Berlin", ["2026-03-28", "2026-03-29", "2026-03-30"], [24, 23, 24]),
        ("Europe/Berlin", ["2026-10-24", "2026-10-25", "2026-10-26"], [24, 25, 24]),
        ("UTC", ["2026-03-28", "2026-03-29", "2026-03-30"], [24, 24, 24]),
    ],
)
def test_max_at_noon_is_the_largest_value_of_each_day_at_noon(time_zone, days, hours):
    a = with_time_zone(numbered_hours(days, time_zone), time_zone)

    result = main(formula="max_at_noon(a)", a=a)["result"]

    noon = pd.DatetimeIndex([pd.Timestamp(f"{day}T12:00", tz=time_zone) for day in days])
    expected = pd.Series([count - 1.0 for count in hours], index=noon.tz_convert("UTC"))
    pd.testing.assert_series_equal(result, expected, check_freq=False, check_index_type=False)


def test_max_at_noon_has_no_value_on_days_without_values():
    # points in time without a time zone, e.g. of a manual input
    a = pd.Series(
        [1.0, 3.0, 2.0],
        index=pd.DatetimeIndex(["2026-03-29T01:00", "2026-03-29T23:00", "2026-03-31T08:00"]),
    )

    result = main(formula="max_at_noon(a)", a=a)["result"]

    noon = pd.DatetimeIndex(["2026-03-29T12:00", "2026-03-30T12:00", "2026-03-31T12:00"])
    pd.testing.assert_series_equal(
        result, pd.Series([3.0, np.nan, 2.0], index=noon), check_freq=False, check_index_type=False
    )


# an empty manual input without points in time, and an empty timeseries of a data source
EMPTY_TIMESERIES = [
    pd.Series(dtype="float64"),
    pd.Series(dtype="float64", index=pd.DatetimeIndex([], tz="UTC")),
]


@pytest.mark.parametrize("a", EMPTY_TIMESERIES)
def test_max_at_noon_of_a_timeseries_without_values_is_the_timeseries(a):
    pd.testing.assert_series_equal(main(formula="max_at_noon(a)", a=a)["result"], a)


def at(now_in_german_time, monkeypatch):
    """Calculate formulas as if it were the point in time in German time now"""
    monkeypatch.setitem(
        globals(), "now", pd.Timestamp(now_in_german_time, tz="Europe/Berlin").tz_convert
    )


@pytest.mark.parametrize(
    ("now_in_german_time", "time_zone", "days"),
    [
        # in German time 30 March has started, in UTC it is 29 March, whose last hour is in
        # German time on 30 March
        ("2026-03-30T00:30", "Europe/Berlin", ["2026-03-28", "2026-03-29"]),
        ("2026-03-30T00:30", "UTC", ["2026-03-28"]),
        # exactly at midnight, the new day is excluded
        ("2026-03-30T00:00", "Europe/Berlin", ["2026-03-28", "2026-03-29"]),
        ("2026-03-29T23:59", "Europe/Berlin", ["2026-03-28"]),
        # days in the future are excluded as well
        ("2026-03-29T12:00", "Europe/Berlin", ["2026-03-28"]),
        ("2026-03-28T12:00", "Europe/Berlin", []),
        ("2026-04-01T12:00", "Europe/Berlin", ["2026-03-28", "2026-03-29", "2026-03-30"]),
    ],
)
def test_max_at_noon_can_exclude_the_current_day(now_in_german_time, time_zone, days, monkeypatch):
    at(now_in_german_time, monkeypatch)
    all_days = ["2026-03-28", "2026-03-29", "2026-03-30"]
    a = with_time_zone(numbered_hours(all_days, time_zone), time_zone)

    result = main(formula="max_at_noon(a, exclude_today=True)", a=a)["result"]

    expected = main(formula="max_at_noon(a)", a=a)["result"].iloc[: len(days)]
    assert [
        timestamp.tz_convert(time_zone).strftime("%Y-%m-%d") for timestamp in result.index
    ] == days
    pd.testing.assert_series_equal(result, expected, check_freq=False)


def test_max_at_noon_includes_the_current_day_by_default(monkeypatch):
    at("2026-03-29T12:00", monkeypatch)
    a = with_time_zone(utc_timeseries_around_start_of_daylight_saving_time(), "Europe/Berlin")

    result = main(formula="max_at_noon(a, exclude_today=False)", a=a)["result"]

    pd.testing.assert_series_equal(result, main(formula="max_at_noon(a)", a=a)["result"])
    # 28 March, 29 March, which is the current day, and 30 March
    assert len(result) == 3


def test_max_at_noon_excludes_the_current_day_in_utc_without_a_time_zone(monkeypatch):
    # 22:30 UTC on 30 March, so that the current day in UTC is 30 March
    at("2026-03-31T00:30", monkeypatch)
    # points in time without a time zone, e.g. of a manual input
    a = pd.Series(
        [1.0, 3.0, 2.0],
        index=pd.DatetimeIndex(["2026-03-29T01:00", "2026-03-29T23:00", "2026-03-30T08:00"]),
    )

    result = main(formula="max_at_noon(a, exclude_today=True)", a=a)["result"]

    pd.testing.assert_series_equal(
        result,
        pd.Series([3.0], index=pd.DatetimeIndex(["2026-03-29T12:00"])),
        check_freq=False,
    )


@pytest.mark.parametrize("a", EMPTY_TIMESERIES)
def test_max_at_noon_without_the_current_day_of_a_timeseries_without_values_is_the_timeseries(a):
    pd.testing.assert_series_equal(
        main(formula="max_at_noon(a, exclude_today=True)", a=a)["result"], a
    )


@pytest.mark.parametrize(
    ("parameters", "expected"),
    [
        ("", [1.0, 5.0]),
        (', interval_type="right_closed"', [5.0, 2.0]),
        (', interval_type="Rechtsbündig"', [5.0, 2.0]),
        # the current day is 30 March, from whose start at midnight on the values are left out,
        # or after its start for days containing their end
        (", exclude_today=True", [1.0]),
        (', interval_type="right_closed", exclude_today=True', [5.0]),
    ],
)
def test_max_at_noon_of_days_containing_their_end_counts_the_value_at_midnight_to_the_day_before(
    parameters, expected, monkeypatch
):
    at("2026-03-30T00:30", monkeypatch)
    # e.g. running totals, of which the one at midnight is the total of the day ending then
    a = with_time_zone(
        pd.Series(
            [1.0, 5.0, 2.0],
            index=pd.DatetimeIndex(
                ["2026-03-29T23:00", "2026-03-30T00:00", "2026-03-30T00:15"], tz="Europe/Berlin"
            ).tz_convert("UTC"),
        ),
        "Europe/Berlin",
    )

    result = main(formula=f"max_at_noon(a{parameters})", a=a)["result"]

    pd.testing.assert_series_equal(
        result,
        pd.Series(expected, index=noon_in_german_time([29, 30][: len(expected)])),
        check_freq=False,
    )


def running_totals_with_gaps():
    """Running totals of values with gaps, queried from 28 March 2026 at 08:00 in German time on

    Their largest value of each day is at its end. 30 March has 3 hours without values, and 31 March
    values only up to 6:00.
    """
    values = values_to_sum_up("days", queried_from="2026-03-28T06:00:00+00:00", negative=False)
    return values.cumsum()


# parameters of resample, each of which changes the largest values of running_totals_with_gaps
MAX_AT_NOON_PARAMETERS = [
    'interval_type="right_closed"',
    "whole_only=True",
    'whole_only="start"',
    'max_gap="1h"',
    'data_frequency="5min", min_coverage=0.5',
    'data_frequency="5min", max_gap="4h", fill=1000000',
]


@pytest.mark.parametrize("parameters", MAX_AT_NOON_PARAMETERS)
def test_max_at_noon_is_resample_of_the_largest_values_at_the_center_with_its_parameters(
    parameters,
):
    a = running_totals_with_gaps()

    result = main(formula=f"max_at_noon(a, {parameters})", a=a)["result"]

    expected = main(formula=f'resample(a, "1D", "max", at="center", {parameters})', a=a)["result"]
    pd.testing.assert_series_equal(result, expected)
    assert not result.equals(main(formula="max_at_noon(a)", a=a)["result"])


@pytest.mark.parametrize("parameters", ["", *MAX_AT_NOON_PARAMETERS])
def test_max_at_noon_without_the_current_day_is_max_at_noon_up_to_the_day_before(
    parameters, monkeypatch
):
    at("2026-03-30T12:00", monkeypatch)
    a = running_totals_with_gaps()
    with_parameters = f", {parameters}" if parameters else ""

    result = main(formula=f"max_at_noon(a{with_parameters}, exclude_today=True)", a=a)["result"]

    expected = main(formula=f"max_at_noon(a{with_parameters})", a=a)["result"]
    expected = expected[expected.index < in_german_time("2026-03-30T00:00")]
    assert len(expected) > 0
    pd.testing.assert_series_equal(result, expected)


@pytest.mark.parametrize(
    "parameters", ["", ', interval_type="right_closed"', ", whole_only=True, exclude_today=True"]
)
def test_max_at_noon_of_a_list_is_the_list_of_the_results_of_each_timeseries(
    parameters, monkeypatch
):
    at("2026-03-30T12:00", monkeypatch)
    a = running_totals_with_gaps()
    b = values_to_sum_up("days")

    result = main(formula=f"x, y = max_at_noon([a, b]{parameters}); x - y", a=a, b=b)["result"]

    expected = main(formula=f"max_at_noon(a{parameters}) - max_at_noon(b{parameters})", a=a, b=b)
    assert len(result) > 0
    pd.testing.assert_series_equal(result, expected["result"])


def test_max_at_noon_of_the_running_totals_of_the_component_is_the_largest_total_of_each_day():
    component = cumulative_sum_component("days")
    a = values_to_sum_up("days")
    running_totals = component.main(zeitreihe=a.copy())["kumulierte_summe"]
    expected = component.main(zeitreihe=a.copy(), nur_maximum_bei="mitte")["kumulierte_summe"]

    def in_german_days(formula):
        return with_plot_target_time_zone(
            "Europe/Berlin", lambda: main(formula=formula, a=running_totals)["result"]
        )

    result = in_german_days('max_at_noon(a, interval_type="right_closed")')

    pd.testing.assert_series_equal(result, expected, check_freq=False, check_index_type=False)
    # with the total of each day at midnight at its end counted to the next day
    assert not in_german_days("max_at_noon(a)").equals(result)
    # without metadata and plot target time zone in UTC, at 12:00 UTC
    in_utc = main(formula='max_at_noon(a, interval_type="right_closed")', a=running_totals)
    assert set(in_utc["result"].index.hour) == {12}


DAILY_MAXIMUM_TIMES_VALUE_AT_NOON = "(max_at_noon(a) * b).dropna()"


@pytest.mark.parametrize(
    ("b_days", "expected_days"),
    [([28, 29, 30], [28, 29, 30]), ([28, 30], [28, 30]), ([29, 31], [29])],
)
def test_daily_maximum_can_be_multiplied_by_the_value_at_noon(b_days, expected_days):
    # 1.0 on the days in German time from 28 to 30 March
    a = with_time_zone(utc_timeseries_around_start_of_daylight_saving_time(), "Europe/Berlin")
    b = pd.Series([float(day) for day in b_days], index=noon_in_german_time(b_days))

    result = main(formula=DAILY_MAXIMUM_TIMES_VALUE_AT_NOON, a=a, b=b)["result"]

    pd.testing.assert_series_equal(
        result,
        pd.Series([float(day) for day in expected_days], index=noon_in_german_time(expected_days)),
        check_freq=False,
    )


@pytest.mark.parametrize(
    ("a", "b"),
    [
        (a, b)
        for a in [None, *EMPTY_TIMESERIES]
        for b in [None, *EMPTY_TIMESERIES]
        if a is not None or b is not None
    ],
)
def test_daily_maximum_times_value_at_noon_has_no_values_without_values(a, b):
    """None stands for a timeseries with values"""
    if a is None:
        a = with_time_zone(utc_timeseries_around_start_of_daylight_saving_time(), "Europe/Berlin")
    if b is None:
        b = pd.Series(2.0, index=noon_in_german_time([28, 29]))

    result = main(formula=DAILY_MAXIMUM_TIMES_VALUE_AT_NOON, a=a, b=b)["result"]

    assert result.empty


def quarter_hours(*values, start="2026-01-15T00:00:00Z"):
    return pd.Series(
        values, index=pd.date_range(start, periods=len(values), freq="15min"), dtype="float64"
    )


def by_time(result, time_zone="UTC", time_format="%H:%M"):
    """The values of the result by their points in time in the time zone, None for missing"""
    return {
        timestamp.tz_convert(time_zone).strftime(time_format): None if pd.isna(value) else value
        for timestamp, value in result.items()
    }


# 1, 2, 4, 8 and 16 at 00:00, 00:15, 00:30, 00:45 and 01:00, two of them at the boundaries of
# intervals of 30 minutes
BOUNDARY_VALUES = quarter_hours(1.0, 2.0, 4.0, 8.0, 16.0)


def test_resample_aggregates_intervals_containing_their_start_by_default():
    result = main(formula='resample(a, "30min", "sum")', a=BOUNDARY_VALUES)["result"]

    assert by_time(result) == {"00:00": 3.0, "00:30": 12.0, "01:00": 16.0}


INTERVAL_TYPES_OF_RESAMPLE = [
    # the default, in which each value belongs to the interval it starts
    *[
        (interval_type, {"00:00": 3.0, "00:30": 12.0, "01:00": 16.0})
        for interval_type in (
            "left_closed",
            "right_open",
            "Links-Geschlossen",
            "rechts offen",
            "[)",
        )
    ],
    # each value belongs to the interval it ends, which is stamped at its end
    *[
        (interval_type, {"00:00": 1.0, "00:30": 6.0, "01:00": 24.0})
        for interval_type in (
            "right_closed",
            "LEFT_OPEN",
            "rechts_geschlossen",
            "links offen",
            "Rechtsbündig",
            "(]",
        )
    ],
    # to both
    *[
        (interval_type, {"23:30": 1.0, "00:00": 7.0, "00:30": 28.0, "01:00": 16.0})
        for interval_type in ("closed", "Geschlossen", "[]")
    ],
    # to none
    *[(interval_type, {"00:00": 2.0, "00:30": 8.0}) for interval_type in ("open", "OFFEN", "()")],
]


@pytest.mark.parametrize(("interval_type", "expected"), INTERVAL_TYPES_OF_RESAMPLE)
def test_resample_assigns_values_at_boundaries_as_the_interval_type_specifies(
    interval_type, expected
):
    result = main(
        formula=f'resample(a, "30min", "sum", interval_type="{interval_type}")', a=BOUNDARY_VALUES
    )["result"]

    assert by_time(result) == expected


@pytest.mark.parametrize(
    ("formula", "expected"),
    [
        (
            'resample(a, "30min", "mean", interval_type="right_closed")',
            {"00:30": 1.0, "01:00": 2.0},
        ),
        (
            'resample(a, "30min", "mean", interval_type="right_closed", at="start")',
            {"00:00": 1.0, "00:30": 2.0},
        ),
        # like a.resample("30min").mean(), which mixes up the values of the intervals
        ('resample(a, "30min", "mean")', {"00:00": 1.0, "00:30": 11 / 6, "01:00": 2.0}),
    ],
)
def test_resample_values_stamped_at_the_end_of_their_intervals(formula, expected):
    # 1 from 00:00 to 00:30 and 2 from 00:30 to 01:00, in values of 5 minutes stamped at their end
    a = pd.Series(
        [1.0] * 6 + [2.0] * 6,
        index=pd.date_range("2026-01-15T00:05:00Z", "2026-01-15T01:00:00Z", freq="5min"),
    )

    assert by_time(main(formula=formula, a=a)["result"]) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("at", "expected"),
    [
        *[(at, {"00:00": 3.0, "00:30": 12.0, "01:00": 16.0}) for at in ("start", "Anfang", "left")],
        *[(at, {"00:30": 3.0, "01:00": 12.0, "01:30": 16.0}) for at in ("end", "ENDE", "rechts")],
        *[
            (at, {"00:15": 3.0, "00:45": 12.0, "01:15": 16.0})
            for at in ("center", "Mitte", "middle", "centre")
        ],
    ],
)
def test_resample_stamps_the_results_at_the_start_the_end_or_the_center(at, expected):
    result = main(formula=f'resample(a, "30min", "sum", at="{at}")', a=BOUNDARY_VALUES)["result"]

    assert by_time(result) == expected


@pytest.mark.parametrize(
    ("time_zone", "days", "hours"),
    [
        # daylight saving time starts on 29 March 2026 and ends on 25 October 2026
        ("Europe/Berlin", ["2026-03-28", "2026-03-29", "2026-03-30"], [24, 23, 24]),
        ("Europe/Berlin", ["2026-10-24", "2026-10-25", "2026-10-26"], [24, 25, 24]),
        ("UTC", ["2026-03-28", "2026-03-29", "2026-03-30"], [24, 24, 24]),
    ],
)
@pytest.mark.parametrize(
    ("at", "local_time", "next_day"),
    [("start", "00:00", 0), ("end", "00:00", 1), ("center", "12:00", 0)],
)
def test_resample_days_start_at_midnight_and_their_center_is_noon_also_with_23_or_25_hours(
    time_zone, days, hours, at, local_time, next_day
):
    a = with_time_zone(numbered_hours(days, time_zone), time_zone)

    result = main(formula=f'resample(a, "1D", "count", at="{at}")', a=a)["result"]

    stamps = pd.DatetimeIndex(
        [pd.Timestamp(f"{day}T{local_time}") + pd.Timedelta(days=next_day) for day in days]
    ).tz_localize(time_zone)
    pd.testing.assert_series_equal(
        result,
        pd.Series(hours, index=stamps.tz_convert("UTC")),
        check_freq=False,
        check_index_type=False,
    )


def test_resample_of_the_largest_values_of_days_at_their_center_is_max_at_noon():
    a = with_time_zone(
        numbered_hours(["2026-03-28", "2026-03-29", "2026-03-30"], "Europe/Berlin"),
        "Europe/Berlin",
    )

    pd.testing.assert_series_equal(
        main(formula='resample(a, "1D", "max", at="center")', a=a)["result"],
        main(formula="max_at_noon(a)", a=a)["result"],
        check_freq=False,
    )


def hours_of_the_first_quarter_in_german_time():
    """1.0 for each hour from 1 January 2026 to 31 March 2026 in German time"""
    index = pd.date_range(
        "2026-01-01", "2026-04-01", freq="1h", inclusive="left", tz="Europe/Berlin"
    )
    return with_time_zone(pd.Series(1.0, index=index.tz_convert("UTC")), "Europe/Berlin")


@pytest.mark.parametrize("frequency", ["1M", "M", "1ME", "1MS"])
@pytest.mark.parametrize(
    ("at", "stamps"),
    [
        ("start", ["2026-01-01", "2026-02-01", "2026-03-01"]),
        ("end", ["2026-02-01", "2026-03-01", "2026-04-01"]),
        ("center", ["2026-01-16", "2026-02-16", "2026-03-16"]),
    ],
)
def test_resample_months_start_on_the_1st_and_their_center_is_the_16th(frequency, at, stamps):
    result = main(
        formula=f'resample(a, "{frequency}", "sum", at="{at}")',
        a=hours_of_the_first_quarter_in_german_time(),
    )["result"]

    # the hours of the months, the one of March with the start of daylight saving time
    assert by_time(result, "Europe/Berlin", "%Y-%m-%d %H:%M") == {
        f"{stamp} 00:00": hours for stamp, hours in zip(stamps, [744.0, 672.0, 743.0], strict=True)
    }


def test_resample_weeks_start_on_monday():
    result = main(
        formula='resample(a, "1W", "count")', a=hours_of_the_first_quarter_in_german_time()
    )["result"]

    starts = [timestamp.tz_convert("Europe/Berlin") for timestamp in result.index]
    assert {(start.day_name(), start.strftime("%H:%M")) for start in starts} == {
        ("Monday", "00:00")
    }
    weeks = by_time(result, "Europe/Berlin", "%Y-%m-%d")
    # from Thursday, 1 January 2026, on
    assert weeks["2025-12-29"] == 4 * 24
    assert weeks["2026-01-05"] == 7 * 24
    # with the start of daylight saving time on Sunday, 29 March 2026
    assert weeks["2026-03-23"] == 7 * 24 - 1


@pytest.mark.parametrize("frequency", ["2D", "1W", "3M", "1Y"])
def test_resample_has_no_center_for_intervals_whose_center_is_not_clear(frequency):
    with pytest.raises(ComponentInputValidationException) as exc_info:
        main(formula=f'resample(a, "{frequency}", "sum", at="center")', a=BOUNDARY_VALUES)

    assert exc_info.value.extra_information["invalid_component_inputs"] == ["formula"]
    assert f'not for the frequency "{frequency}", whose center is not clear' in str(exc_info.value)


@pytest.mark.parametrize(
    ("method", "expected"),
    [
        ('"sum"', [2.0, None, 4.0]),
        ('"mean"', [1.0, None, 4.0]),
        ('"count"', [2, 0, 1]),
        ("lambda values: values.max() - values.min()", [0.0, None, 0.0]),
    ],
)
def test_resample_intervals_without_values_have_no_value_except_for_counts(method, expected):
    a = pd.Series(
        [1.0, 1.0, 4.0],
        index=pd.DatetimeIndex(["2026-01-15T10:00Z", "2026-01-15T11:00Z", "2026-01-17T10:00Z"]),
    )

    result = main(formula=f'resample(a, "1D", {method})', a=a)["result"]

    assert list(by_time(result, time_format="%Y-%m-%d").values()) == expected
    assert list(by_time(result, time_format="%Y-%m-%d")) == [
        "2026-01-15",
        "2026-01-16",
        "2026-01-17",
    ]


@pytest.mark.parametrize(
    ("method", "expected"),
    [
        *[(method, 7.0) for method in ("sum", "SUM", "Summe", " summe ")],
        *[(method, 3.5) for method in ("mean", "Mean", "avg", "AVERAGE", "Mittelwert")],
        *[(method, 2) for method in ("count", "Anzahl")],
        *[(method, 1.0) for method in ("first", "erster", "Erste")],
        *[(method, 6.0) for method in ("last", "Letzter", "letztes")],
        ("std", np.std([1.0, 6.0], ddof=1)),
    ],
)
def test_resample_methods_have_english_and_german_names(method, expected):
    a = pd.Series([1.0, 6.0], index=pd.DatetimeIndex(["2026-01-15T10:00Z", "2026-01-15T11:00Z"]))

    result = main(formula=f'resample(a, "1D", "{method}")', a=a)["result"]

    assert result.iloc[0] == pytest.approx(expected)


@pytest.mark.parametrize(
    ("default_aggregation_method", "expected"),
    [("SUM", 7.0), ("MAX", 6.0), ("AVG", 3.5), (None, 3.5)],
)
def test_resample_aggregates_as_the_metadata_specify_by_default(
    default_aggregation_method, expected
):
    a = with_metadata(
        pd.Series([1.0, 6.0], index=pd.DatetimeIndex(["2026-01-01T10:00Z", "2026-01-01T11:00Z"])),
        {},
    )
    if default_aggregation_method is not None:
        a.attrs["metrics"][0]["default_aggregation_method"] = default_aggregation_method

    assert main(formula='resample(a, "1D")', a=a)["result"].tolist() == [expected]


def test_resample_aggregates_means_without_metadata():
    a = pd.Series([1.0, 6.0], index=pd.DatetimeIndex(["2026-01-15T10:00Z", "2026-01-15T11:00Z"]))

    assert main(formula='resample(a, "1D")', a=a)["result"].tolist() == [3.5]


def test_resample_aggregates_each_timeseries_of_a_list_as_its_own_metadata_specify():
    index = pd.DatetimeIndex(["2026-01-01T10:00Z", "2026-01-01T11:00Z"])
    a = with_metadata(pd.Series([1.0, 6.0], index=index), {})
    b = with_metadata(pd.Series([10.0, 60.0], index=index), {})
    a.attrs["metrics"][0]["default_aggregation_method"] = "SUM"
    b.attrs["metrics"][0]["default_aggregation_method"] = "MAX"

    # also with a tuple instead of a list, and in one line
    result = main(formula='a, b = resample((a, b), "1D"); a + b', a=a, b=b)["result"]

    assert result.tolist() == [7.0 + 60.0]


def without_half_an_hour(series, start):
    """Without the values after start up to half an hour later in German time"""
    after = in_german_time(start)
    return series[(series.index <= after) | (series.index > after + pd.Timedelta("30min"))]


def test_documented_code_resamples_several_timeseries_the_same_way():
    resampled = 'resample({}, "1D", "sum", at="center", whole_only="start", max_gap="15min")'
    (code,) = [code for code in documented_code(__doc__) if "resample([" in code]
    assert resampled.format("[a, b, c, d]") in code
    a, b, c, d = (five_minute_values_queried() * factor for factor in (1.0, 2.0, 3.0, 4.0))
    inputs = {
        "a": a,
        "b": without_half_an_hour(b, "2026-12-01 08:00"),
        "c": c,
        "d": without_half_an_hour(d, "2026-12-02 08:00"),
    }
    for name, series in inputs.items():
        series.attrs["metrics"][0]["name"] = name

    result = main(formula=code, **inputs)["result"]

    # without the incomplete first day and the days with gaps in b or d, with the current day up
    # to now at 14:37
    assert by_day(result) == {"30.11.": 648.0, "01.12.": None, "02.12.": None, "03.12.": 396.0}
    one_by_one = "({} + {}) * {} / {}".format(*(resampled.format(name) for name in "abcd"))
    pd.testing.assert_series_equal(result, main(formula=one_by_one, **inputs)["result"])


def test_resample_of_an_empty_list_checks_its_arguments():
    assert resample([], "1D", "sum") == []
    with pytest.raises(ResampleError):
        resample([], "1x", "sum")


def with_queried_interval(series, start, end, interval_type):
    """The series with metadata of a query of the interval, its days in UTC"""
    series = with_metadata(series, {})
    series.attrs["dataset_metadata"] |= {
        "ref_interval_start_timestamp": start,
        "ref_interval_end_timestamp": end,
        "ref_interval_type": interval_type,
        "default_timezone": "UTC",
    }
    return series


# 1.0 for each hour from 00:00 on 1 January to 00:00 on 3 January 2026 in UTC
TWO_DAYS_OF_HOURS = pd.Series(
    1.0, index=pd.date_range("2026-01-01T00:00:00Z", "2026-01-03T00:00:00Z", freq="1h")
)


@pytest.mark.parametrize(
    ("queried_interval", "interval_type", "expected"),
    [
        # the queried interval contains the start, but not the end of 3 January
        (
            ("2026-01-01T00:00:00Z", "2026-01-03T00:00:00Z", "closed"),
            "left_closed",
            {"2026-01-01 00:00": 24.0, "2026-01-02 00:00": 24.0},
        ),
        # it does not contain the start of 1 January, which an interval containing its start needs
        (
            ("2026-01-01T00:00:00Z", "2026-01-03T00:00:00Z", "left_open"),
            "left_closed",
            {"2026-01-02 00:00": 24.0},
        ),
        # but not an interval containing its end, stamped at its end
        (
            ("2026-01-01T00:00:00Z", "2026-01-03T00:00:00Z", "left_open"),
            "right_closed",
            {"2026-01-02 00:00": 24.0, "2026-01-03 00:00": 24.0},
        ),
        # e.g. the last 2 days up to now at 10:00
        (
            ("2026-01-01T10:00:00Z", "2026-01-03T10:00:00Z", "right_open"),
            "left_closed",
            {"2026-01-02 00:00": 24.0},
        ),
    ],
)
def test_resample_can_leave_out_intervals_the_queried_interval_does_not_contain_whole(
    queried_interval, interval_type, expected
):
    a = with_queried_interval(TWO_DAYS_OF_HOURS.copy(), *queried_interval)

    result = main(
        formula=f'resample(a, "1D", "sum", interval_type="{interval_type}", whole_only=True)', a=a
    )["result"]

    assert by_time(result, time_format="%Y-%m-%d %H:%M") == expected


@pytest.mark.parametrize(
    ("whole_only", "expected"),
    [
        # e.g. the last 2 days up to now at 10:00, with the current day
        ('"start"', {"2026-01-02 00:00": 24.0, "2026-01-03 00:00": 1.0}),
        ('"end"', {"2026-01-01 00:00": 24.0, "2026-01-02 00:00": 24.0}),
        ("True", {"2026-01-02 00:00": 24.0}),
        ("False", {"2026-01-01 00:00": 24.0, "2026-01-02 00:00": 24.0, "2026-01-03 00:00": 1.0}),
    ],
)
def test_resample_can_leave_out_intervals_not_whole_at_one_end_of_the_queried_interval(
    whole_only, expected
):
    a = with_queried_interval(
        TWO_DAYS_OF_HOURS.copy(), "2026-01-01T10:00:00Z", "2026-01-03T10:00:00Z", "right_open"
    )

    result = main(formula=f'resample(a, "1D", "sum", whole_only={whole_only})', a=a)["result"]

    assert by_time(result, time_format="%Y-%m-%d %H:%M") == expected


@pytest.mark.parametrize(
    ("variants", "expected"),
    [
        (("start", "Left", "begin", "beginning", "Anfang", "beginn", "links"), [24.0, 1.0]),
        (("end", "right", "Ende", "rechts"), [24.0, 24.0]),
    ],
)
def test_resample_whole_only_ends_have_english_and_german_names(variants, expected):
    a = with_queried_interval(
        TWO_DAYS_OF_HOURS.copy(), "2026-01-01T10:00:00Z", "2026-01-03T10:00:00Z", "right_open"
    )

    for whole_only in variants:
        result = main(formula=f'resample(a, "1D", "sum", whole_only="{whole_only}")', a=a)

        assert result["result"].tolist() == expected, whole_only


def test_resample_keeps_intervals_which_are_not_whole_by_default():
    a = with_queried_interval(
        TWO_DAYS_OF_HOURS.copy(), "2026-01-01T10:00:00Z", "2026-01-03T10:00:00Z", "right_open"
    )

    result = main(formula='resample(a, "1D", "sum")', a=a)["result"]

    assert result.tolist() == [24.0, 24.0, 1.0]


def test_resample_keeps_all_intervals_without_queried_interval():
    discrete = with_metadata(TWO_DAYS_OF_HOURS.copy(), {})
    discrete.attrs["dataset_metadata"] = {
        "metric_key": "id",
        "single_metric": "level",
        "queried_metrics": ["level"],
        "ref_dataset_discrete": True,
        "default_timezone": "UTC",
    }

    for a in [TWO_DAYS_OF_HOURS, discrete]:
        result = main(formula='resample(a, "1D", "sum", whole_only=True)', a=a)["result"]

        assert result.tolist() == [24.0, 24.0, 1.0]


@pytest.mark.parametrize("a", EMPTY_TIMESERIES)
def test_resample_of_a_timeseries_without_values_is_the_timeseries(a):
    pd.testing.assert_series_equal(main(formula='resample(a, "1D", "sum")', a=a)["result"], a)


def test_resample_of_points_in_time_without_time_zone():
    a = pd.Series(
        [1.0, 3.0, 2.0],
        index=pd.DatetimeIndex(["2026-03-29T01:00", "2026-03-29T23:00", "2026-03-30T08:00"]),
    )

    result = main(formula='resample(a, "1D", "sum", at="center")', a=a)["result"]

    pd.testing.assert_series_equal(
        result,
        pd.Series([4.0, 2.0], index=pd.DatetimeIndex(["2026-03-29T12:00", "2026-03-30T12:00"])),
        check_freq=False,
    )


def test_resample_can_be_combined_with_other_timeseries():
    a = quarter_hours(1.0, 2.0, 3.0, 4.0)
    b = pd.Series(
        [10.0, 20.0],
        index=pd.DatetimeIndex(["2026-01-15T00:00:00Z", "2026-01-15T00:30:00Z"]),
    )

    result = main(formula='resample(a, "30min", "sum") * b', a=a, b=b)["result"]

    assert by_time(result) == {"00:00": 30.0, "00:30": 140.0}


@pytest.mark.parametrize(
    ("formula", "message_part"),
    [
        ('resample(a, "1x", "sum")', 'resample does not know the frequency "1x"'),
        ('resample(a, "0h", "sum")', "Frequencies are greater than 0"),
        ('resample(a, "1H", "sum")', "Uppercase and lowercase letters matter"),
        ('resample(a, "1h", "summen")', '"summen" is no method of resample'),
        ('resample(a, "1h", "sum", at="mittags")', 'resample does not know at="mittags"'),
        ('resample(a, "1h", "sum", interval_type="halboffen")', 'interval_type="halboffen"'),
        ('resample(a, "1h", "sum", whole_only="both")', "resample does not know whole_only=both"),
        ('resample(a, "1h", "sum", whole_only=1)', "resample does not know whole_only=1"),
        ('resample(a, "1h", "sum", whole_only=None)', "resample does not know whole_only=None"),
        ('resample(abcde, "1h", "sum")', "resample aggregates a timeseries with points in time"),
        ('resample(a.index, "1h", "sum")', "resample aggregates a timeseries with points in time"),
        ('resample([a, 2], "1h", "sum")', 'or a list of them, e.g. resample(a, "1h", "mean") or'),
        (
            'resample(a, "1h", "sum", data_frequency="5min")',
            "resample uses data_frequency for gaps",
        ),
        # without a data frequency in the metadata
        (
            'resample(a, "1h", "sum", min_coverage=0.9)',
            'resample needs max_gap, e.g. max_gap="15min"',
        ),
        (
            'resample(a, "1h", "sum", max_gap="15min", min_coverage=90)',
            "min_coverage=90 is no share",
        ),
        ('resample(a, "1h", "sum", max_gap="1h", min_coverage=True)', "min_coverage=True is no"),
        ('resample(a, "1h", "sum", max_gap="1h", min_coverage="0.9")', "min_coverage=0.9 is no"),
        ('resample(a, "1h", "sum", max_gap="1M")', 'resample does not know max_gap="1M"'),
        ('resample(a, "1h", "sum", max_gap="0min")', 'resample does not know max_gap="0min"'),
        ('resample(a, "1h", "sum", max_gap="15 minutes")', 'max_gap="15 minutes"'),
        (
            'resample(a, "1h", "sum", data_frequency="5 minutes", max_gap="15min")',
            'resample does not know data_frequency="5 minutes"',
        ),
        ('resample(a, "1h", "integral")', 'The method "integral" of resample needs the time unit'),
        ('resample(a, "1h", "integral", time_unit="1")', 'resample does not know time_unit="1"'),
        (
            'resample(a, "1h", "integral", time_unit=3600)',
            'resample does not know time_unit="3600"',
        ),
        ('resample(a, "1h", "integral", time_unit="1M")', 'resample does not know time_unit="1M"'),
        ('resample(a, "1h", "integral", time_unit="0s")', 'resample does not know time_unit="0s"'),
        (
            'resample(a, "1h", "integral", time_unit="-1h")',
            'resample does not know time_unit="-1h"',
        ),
        (
            'resample(a, "1h", "integral", time_unit="1h", interpolation="spline")',
            'resample does not know interpolation="spline"',
        ),
        (
            'resample(a, "1h", "sum", time_unit="1h")',
            'time_unit is only meaningful for the method "integral"',
        ),
        (
            'resample(a, "1h", "mean", interpolation="step")',
            'interpolation is only meaningful for the method "integral"',
        ),
        (
            'resample(a, "1h", "integral", time_unit="1h", data_frequency="5 minutes")',
            'resample does not know data_frequency="5 minutes"',
        ),
        (
            'resample(a, "1h", "sum", data_frequency="15min", max_gap="1h", fill="zero")',
            'resample does not know fill="zero"',
        ),
        (
            'resample(a, "1h", "sum", data_frequency="15min", max_gap="1h", fill="0")',
            'resample does not know fill="0"',
        ),
        (
            'resample(a, "1h", "sum", data_frequency="15min", max_gap="1h", fill=True)',
            'resample does not know fill="True"',
        ),
        (
            'resample(a, "1h", "sum", data_frequency="15min", max_gap="1h", fill=np.nan)',
            'resample does not know fill="nan"',
        ),
        (
            'resample(a, "1h", "sum", data_frequency="15min", max_gap="1h", fill="step")',
            'resample does not know fill="step"',
        ),
        ('resample(a, "1h", "sum", fill=0)', "resample fills in gaps up to max_gap"),
        (
            'resample(a, "1h", "sum", data_frequency="15min", min_coverage=0.9, fill=0)',
            "resample fills in gaps up to max_gap",
        ),
        (
            'resample(a, "1h", "integral", time_unit="1h", fill="ffill")',
            "resample fills in gaps up to max_gap",
        ),
        # without a data frequency in the metadata
        (
            'resample(a, "1h", "sum", max_gap="1h", fill=0)',
            "resample fills in missing values in steps of the data frequency",
        ),
        # max_at_noon is resample with its parameters except those of the method "integral"
        ('max_at_noon(a, interval_type="rechts")', 'resample does not know interval_type="rechts"'),
        ('max_at_noon(a, whole_only="middle")', "resample does not know whole_only=middle"),
        (
            'max_at_noon(a, time_unit="1h")',
            "max_at_noon() got an unexpected keyword argument 'time_unit'",
        ),
    ],
)
def test_resample_errors_explain_what_to_change(formula, message_part):
    with pytest.raises(ComponentInputValidationException) as exc_info:
        main(formula=formula, a=BOUNDARY_VALUES)

    assert exc_info.value.extra_information["invalid_component_inputs"] == ["formula"]
    assert message_part in str(exc_info.value)


def in_german_time(text):
    return pd.Timestamp(text, tz="Europe/Berlin")


def values_every(frequency, first, last, *, without=(), dataset_frequency=None, **recording):
    """1.0 at the points in time of the frequency from first to last in German time

    Without those in the periods (after, until] of without, with metadata of German time, the
    recording of the values and the data frequency of the dataset.
    """
    index = pd.date_range(in_german_time(first), in_german_time(last), freq=frequency)
    kept = np.ones(len(index), dtype=bool)
    for after, until in without:
        kept &= (index <= in_german_time(after)) | (index > in_german_time(until))
    series = with_time_zone(pd.Series(1.0, index=index[kept].tz_convert("UTC")), "Europe/Berlin")
    series.attrs["dataset_metadata"]["ref_data_frequency"] = dataset_frequency
    series.attrs["metrics"][0] |= recording
    return series


# 5-minute values stamped at the end of their intervals from 27 to 30 March 2026, on which daylight
# saving time starts: On the 27th, one value is missing at 08:00 and two in a row at 12:30 and
# 12:35, on the 28th the 24 values from 10:05 to 12:00.
GAPS = [
    ("2026-03-27 07:55", "2026-03-27 08:00"),
    ("2026-03-27 12:25", "2026-03-27 12:35"),
    ("2026-03-28 10:00", "2026-03-28 12:00"),
]
DAYS_WITH_GAPS = ["27.03.", "28.03.", "29.03.", "30.03."]
DAILY_TOTALS = '"1D", "sum", at="center", interval_type="right_closed"'


def five_minute_values_with_gaps(**recording):
    return values_every("5min", "2026-03-27 00:05", "2026-03-31 00:00", without=GAPS, **recording)


def by_day(result):
    return by_time(result, "Europe/Berlin", "%d.%m.")


@pytest.mark.parametrize(
    ("gaps", "expected"),
    [
        # without handling gaps, the totals lack the missing values
        ("", [285.0, 264.0, 276.0, 288.0]),
        ('data_frequency="5min", max_gap="15min"', [288.0, None, 276.0, 288.0]),
        # the values there are, without the day with longer gaps
        ('data_frequency="5min", max_gap="15min", fill=0', [285.0, None, 276.0, 288.0]),
        # 12:25 and 12:40 are 15 minutes apart
        ('data_frequency="5min", max_gap="10min"', [None, None, 276.0, 288.0]),
        # 264 of 288 values
        ('data_frequency="5min", max_gap="15min", min_coverage=0.9', [288.0, 264.0, 276.0, 288.0]),
        ('data_frequency="5min", max_gap="15min", min_coverage=0.92', [288.0, None, 276.0, 288.0]),
        # 285 of 288 values, without filling in
        ('data_frequency="5min", min_coverage=0.98', [285.0, None, 276.0, 288.0]),
        ('data_frequency="5min", min_coverage=0.99', [None, None, 276.0, 288.0]),
    ],
)
def test_resample_fills_in_short_gaps_and_leaves_out_intervals_with_longer_ones(gaps, expected):
    formula = f"resample(a, {DAILY_TOTALS}, {gaps})" if gaps else f"resample(a, {DAILY_TOTALS})"

    result = main(formula=formula, a=five_minute_values_with_gaps())["result"]

    assert by_day(result) == dict(zip(DAYS_WITH_GAPS, expected, strict=True))


def test_resample_fills_in_gaps_on_a_straight_line_in_time():
    # the minutes since midnight, without those at 00:15, 00:20 and 00:40
    a = values_every(
        "5min",
        "2026-01-15 00:00",
        "2026-01-15 00:55",
        without=[
            ("2026-01-15 00:10", "2026-01-15 00:20"),
            ("2026-01-15 00:35", "2026-01-15 00:40"),
        ],
    )
    a[:] = ((a.index - a.index[0]).total_seconds() / 60).to_numpy()

    result = main(formula='resample(a, "1h", "sum", data_frequency="5min", max_gap="15min")', a=a)[
        "result"
    ]

    assert result.tolist() == [sum(range(0, 60, 5))]


def two_and_five_with_a_gap(*duplicates):
    """1, 2, 5, 6 and 7 every 5 minutes from 10:00 on 15 January 2026 without 10:10 and 10:15

    In German time, with further values at the same points in time as some of them, (time, value).
    """
    a = values_every(
        "5min",
        "2026-01-15 10:00",
        "2026-01-15 10:30",
        without=[("2026-01-15 10:05", "2026-01-15 10:15")],
    )
    a[:] = [1.0, 2.0, 5.0, 6.0, 7.0]
    for time, value in duplicates:
        a = pd.concat(
            [a, pd.Series([value], index=[in_german_time(f"2026-01-15 {time}").tz_convert("UTC")])]
        ).sort_index(kind="stable")
    a.attrs = values_every("5min", "2026-01-15 10:00", "2026-01-15 10:00").attrs
    return a


@pytest.mark.parametrize(
    ("fill", "expected"),
    [
        ("", [3.0, 4.0]),
        ('fill="linear"', [3.0, 4.0]),
        ('fill="ffill"', [2.0, 2.0]),
        ('fill="bfill"', [5.0, 5.0]),
        ("fill=0", [0.0, 0.0]),
        ("fill=-2.5", [-2.5, -2.5]),
        ("fill=np.int64(3)", [3.0, 3.0]),
    ],
)
def test_resample_fills_in_gaps_as_fill_specifies(fill, expected):
    gaps = ", ".join(part for part in ('data_frequency="5min", max_gap="15min"', fill) if part)

    result = main(formula=f'resample(a, "5min", "sum", {gaps})', a=two_and_five_with_a_gap())[
        "result"
    ]

    assert by_time(result, "Europe/Berlin") == {
        "10:00": 1.0,
        "10:05": 2.0,
        "10:10": expected[0],
        "10:15": expected[1],
        "10:20": 5.0,
        "10:25": 6.0,
        "10:30": 7.0,
    }


@pytest.mark.parametrize("fill", ["0", '"ffill"', '"bfill"'])
def test_resample_fills_in_only_gaps_up_to_max_gap_also_with_fill(fill):
    result = main(
        formula=(
            f'resample(a, "5min", "sum", data_frequency="5min", max_gap="10min", fill={fill})'
        ),
        a=two_and_five_with_a_gap(),
    )["result"]

    # 10:05 and 10:20 are 15 minutes apart
    assert (
        by_time(result, "Europe/Berlin")["10:10"],
        by_time(result, "Europe/Berlin")["10:15"],
    ) == (None, None)


@pytest.mark.parametrize(
    ("fill", "expected"),
    [
        # the last value before the gap
        ('"ffill"', 2.5),
        # the first value after the gap
        ('"bfill"', 5.0),
    ],
)
def test_resample_fills_in_the_value_next_to_the_gap_of_several_at_the_same_point_in_time(
    fill, expected
):
    a = two_and_five_with_a_gap(("10:05", 2.5), ("10:20", 5.5))

    result = main(
        formula=f'resample(a, "5min", "max", data_frequency="5min", max_gap="15min", fill={fill})',
        a=a,
    )["result"]

    assert (
        by_time(result, "Europe/Berlin")["10:10"],
        by_time(result, "Europe/Berlin")["10:15"],
    ) == (expected, expected)


@pytest.mark.parametrize(
    ("fill", "expected"),
    [
        ("Linear", 3.0),
        ("Interpolieren", 3.0),
        ("interpolate", 3.0),
        ("FFill", 2.0),
        ("pad", 2.0),
        ("forward", 2.0),
        ("Vorwärts", 2.0),
        ("vorwaerts", 2.0),
        ("bfill", 5.0),
        ("backfill", 5.0),
        ("Backward", 5.0),
        ("rückwärts", 5.0),
    ],
)
def test_resample_fills_have_english_and_german_names(fill, expected):
    result = main(
        formula=(
            f'resample(a, "5min", "sum", data_frequency="5min", max_gap="15min", fill="{fill}")'
        ),
        a=two_and_five_with_a_gap(),
    )["result"]

    assert by_time(result, "Europe/Berlin")["10:10"] == expected


@pytest.mark.parametrize(
    ("fill", "expected"),
    [
        # 1, 2, 3, 4, 5, 6 and 7, each for 5 minutes
        ('"linear"', 28.0),
        ('"ffill"', 25.0),
        ('"bfill"', 31.0),
        ("0", 21.0),
    ],
)
def test_resample_integral_integrates_the_values_filled_in(fill, expected):
    result = main(
        formula=(
            'resample(a, "1h", "integral", time_unit="5min", interpolation="step",'
            f' data_frequency="5min", max_gap="15min", min_coverage=0, fill={fill})'
        ),
        a=two_and_five_with_a_gap(),
    )["result"]

    assert result.tolist() == [expected]


def test_resample_fills_in_missing_values():
    a = values_every("5min", "2026-03-27 00:05", "2026-03-31 00:00")
    for after, until in GAPS:
        a[(a.index > in_german_time(after)) & (a.index <= in_german_time(until))] = np.nan

    result = main(
        formula=f'resample(a, {DAILY_TOTALS}, data_frequency="5min", max_gap="15min")', a=a
    )["result"]

    assert by_day(result) == dict(zip(DAYS_WITH_GAPS, [288.0, None, 276.0, 288.0], strict=True))


@pytest.mark.parametrize(
    ("recording", "gaps", "expected"),
    [
        (
            {"recording_mode": "periodic", "data_frequency": "5min"},
            'max_gap="15min"',
            [288.0, None, 276.0, 288.0],
        ),
        (
            {"recording_mode": "periodic", "dataset_frequency": "5min"},
            'max_gap="15min"',
            [288.0, None, 276.0, 288.0],
        ),
        (
            {"recording_mode": "periodic", "data_frequency": "5min"},
            "min_coverage=0.98",
            [285.0, None, 276.0, 288.0],
        ),
        # the time between values recorded on change is no frequency at which values are missing
        (
            {"recording_mode": "on_change", "data_frequency": "5min"},
            'max_gap="15min"',
            [285.0, None, 276.0, 288.0],
        ),
        # the longest time between two values without a recording mode, which is no gap
        ({"data_frequency": "15min"}, "min_coverage=1", [285.0, None, 276.0, 288.0]),
        ({"data_frequency": "5min"}, "min_coverage=1", [None, None, 276.0, 288.0]),
    ],
)
def test_resample_takes_the_data_frequency_of_periodic_values_from_the_metadata(
    recording, gaps, expected
):
    a = five_minute_values_with_gaps(**recording)

    result = main(formula=f"resample(a, {DAILY_TOTALS}, {gaps})", a=a)["result"]

    assert by_day(result) == dict(zip(DAYS_WITH_GAPS, expected, strict=True))


def test_resample_needs_max_gap_for_values_recorded_irregularly():
    a = five_minute_values_with_gaps(recording_mode="irregular", data_frequency="5min")

    with pytest.raises(ComponentInputValidationException, match="resample needs max_gap"):
        main(formula=f"resample(a, {DAILY_TOTALS}, min_coverage=0.9)", a=a)


def test_resample_needs_values_for_the_whole_first_and_last_interval():
    # stamped at the start of their intervals, up to 10:00 on the current day
    a = values_every("5min", "2026-03-27 00:00", "2026-03-30 10:00")

    result = main(formula='resample(a, "1D", "sum", data_frequency="5min", max_gap="15min")', a=a)[
        "result"
    ]

    assert by_day(result) == {"27.03.": 288.0, "28.03.": 288.0, "29.03.": 276.0, "30.03.": None}


@pytest.mark.parametrize(
    ("min_coverage", "expected"), [(0.95, [276.0, 276.0]), (0.96, [None, None])]
)
def test_resample_counts_gaps_in_the_intervals_they_lie_in(min_coverage, expected):
    # without the hour before and the hour after midnight
    a = values_every(
        "5min",
        "2026-01-15 00:05",
        "2026-01-17 00:00",
        without=[("2026-01-15 23:00", "2026-01-16 01:00")],
    )

    result = main(
        formula=(
            f'resample(a, {DAILY_TOTALS}, data_frequency="5min", min_coverage={min_coverage})'
        ),
        a=a,
    )["result"]

    assert by_day(result) == dict(zip(["15.01.", "16.01."], expected, strict=True))


@pytest.mark.parametrize(
    ("gaps", "expected"),
    [
        ('max_gap="15min"', 432.0),
        # covered from midnight to 06:00, between values one minute apart
        ('max_gap="10min"', None),
        ('max_gap="10min", min_coverage=0.25', 432.0),
        ('max_gap="10min", min_coverage=0.26', None),
    ],
)
def test_resample_of_timeseries_without_fixed_frequency_needs_values_at_most_max_gap_apart(
    gaps, expected
):
    # every minute up to 06:00 and every 15 minutes after, which is not filled in
    a = pd.concat(
        [
            values_every("1min", "2026-01-15 00:01", "2026-01-15 06:00"),
            values_every("15min", "2026-01-15 06:15", "2026-01-16 00:00"),
        ]
    )
    a.attrs = values_every("1min", "2026-01-15 00:01", "2026-01-15 00:01").attrs

    result = main(formula=f"resample(a, {DAILY_TOTALS}, {gaps})", a=a)["result"]

    assert by_day(result) == {"15.01.": expected}


@pytest.mark.parametrize(
    ("formula", "expected"),
    [
        (
            'resample(a, "1D", "count", data_frequency="1D", max_gap="2D")',
            dict.fromkeys(("28.03.", "29.03.", "30.03.", "25.10.", "26.10.", "27.10."), 1),
        ),
        # 10 to 12 November is too long a gap
        (
            'resample(a, "1M", "count", data_frequency="1D", max_gap="2D", min_coverage=0)',
            {"01.03.": 31, "01.10.": 31, "01.11.": 27},
        ),
        (
            'resample(a, "1M", "count", data_frequency="1D", max_gap="2D")',
            {"01.03.": 31, "01.10.": 31, "01.11.": None},
        ),
    ],
)
def test_resample_fills_in_daily_values_at_midnight_also_after_days_with_23_or_25_hours(
    formula, expected
):
    # without 29 March and 26 October, the days after daylight saving time starts and ends, and
    # 10 to 12 November
    a = values_every(
        "1D",
        "2026-03-01",
        "2026-11-30",
        without=[
            ("2026-03-28", "2026-03-29"),
            ("2026-10-25", "2026-10-26"),
            ("2026-11-09", "2026-11-12"),
        ],
    )

    result = main(formula=formula, a=a)["result"]

    assert {day: count for day, count in by_day(result).items() if day in expected} == expected


def test_resample_max_gap_in_days_follows_the_calendar_also_without_data_frequency():
    # daily values, 25 hours apart across 25 October, on which daylight saving time ends
    a = values_every("1D", "2026-10-24", "2026-10-27")

    result = main(formula='resample(a, "1D", "max", max_gap="1D")', a=a)["result"]

    assert by_day(result) == dict.fromkeys(("24.10.", "25.10.", "26.10.", "27.10."), 1.0)


def power_of_a_day():
    """A power of 10 kW every minute up to 05:59 and of 1 kW every 15 minutes from 06:00 on

    On 15 January 2026 in German time, up to midnight at its end. It has no fixed frequency.
    """
    a = pd.concat(
        [
            values_every("1min", "2026-01-15 00:00", "2026-01-15 05:59") * 10.0,
            values_every("15min", "2026-01-15 06:00", "2026-01-16 00:00"),
        ]
    )
    a.attrs = values_every("1min", "2026-01-15 00:00", "2026-01-15 00:00").attrs
    return a


@pytest.mark.parametrize(
    ("interpolation", "expected"),
    [
        # 10 kW for 6 hours and 1 kW for 18 hours
        ("step", 78.0),
        # from 10 kW at 05:59 to 1 kW at 06:00 on a straight line
        ("linear", 78.0 - 9.0 / 2 / 60),
    ],
)
def test_resample_integral_multiplies_each_value_by_the_time_it_holds(interpolation, expected):
    result = main(
        formula=f'resample(a, "1D", "integral", time_unit="1h", interpolation="{interpolation}")',
        a=power_of_a_day(),
    )["result"]

    # unlike the total of 360 values of 10 kW and 72 values of 1 kW, which is 3672
    assert by_day(result) == {"15.01.": pytest.approx(expected), "16.01.": None}


def six_at_23_and_0_at_1(**recording):
    """6.0 at 23:00 on 15 January 2026 and 0.0 at 01:00 on the next day in German time"""
    a = values_every("2h", "2026-01-15 23:00", "2026-01-16 01:00", **recording)
    a[:] = [6.0, 0.0]
    return a


@pytest.mark.parametrize(
    ("settings", "expected"),
    [
        # on a straight line from 6 at 23:00 to 3 at midnight and to 0 at 01:00
        ('interpolation="linear"', [4.5, 1.5]),
        ('interpolation="linear", interval_type="right_closed"', [4.5, 1.5]),
        # 6 until 01:00
        ('interpolation="step"', [6.0, 6.0]),
        # 0 since 23:00 for values stamped at the end of their intervals
        ('interpolation="step", interval_type="right_closed"', [0.0, 0.0]),
    ],
)
def test_resample_integral_splits_the_time_between_two_values_at_the_boundary_of_intervals(
    settings, expected
):
    result = main(
        formula=f'resample(a, "1D", "integral", at="start", time_unit="1h", {settings})',
        a=six_at_23_and_0_at_1(),
    )["result"]

    assert by_day(result) == dict(zip(["15.01.", "16.01."], expected, strict=True))


@pytest.mark.parametrize(
    ("recording", "interpolation", "expected"),
    [
        ({"recording_mode": "on_change"}, None, [6.0, 6.0]),
        (
            {
                "recording_mode": "periodic",
                "data_frequency": "2h",
                "recording_aggregation_method": "MEAN",
            },
            None,
            [6.0, 6.0],
        ),
        # samples
        ({"recording_mode": "periodic", "data_frequency": "2h"}, None, [4.5, 1.5]),
        ({"recording_mode": "irregular"}, None, [4.5, 1.5]),
        ({}, None, [4.5, 1.5]),
        ({"recording_mode": "on_change"}, "linear", [4.5, 1.5]),
        ({}, "step", [6.0, 6.0]),
    ],
)
def test_resample_integral_interpolates_as_the_metadata_specify_by_default(
    recording, interpolation, expected
):
    given = "" if interpolation is None else f', interpolation="{interpolation}"'

    result = main(
        formula=f'resample(a, "1D", "integral", time_unit="1h"{given})',
        a=six_at_23_and_0_at_1(**recording),
    )["result"]

    assert by_day(result) == dict(zip(["15.01.", "16.01."], expected, strict=True))


def test_resample_integral_lets_values_hold_over_intervals_without_values():
    # recorded on change around 29 March 2026, on which daylight saving time starts
    a = with_time_zone(
        pd.Series(
            [2.0, 4.0, 1.0],
            index=pd.DatetimeIndex(
                [
                    in_german_time("2026-03-28 06:00"),
                    in_german_time("2026-03-29 18:00"),
                    in_german_time("2026-03-31 00:00"),
                ]
            ).tz_convert("UTC"),
        ),
        "Europe/Berlin",
    )
    a.attrs["metrics"][0]["recording_mode"] = "on_change"
    # without a heartbeat, which the data frequency of the dataset would be
    a.attrs["dataset_metadata"]["ref_data_frequency"] = None

    result = main(formula='resample(a, "1D", "integral", time_unit="1h")', a=a)["result"]

    # 2 for the 17 hours up to 18:00 on 29 March and 4 for the 6 hours after
    assert by_day(result) == {"28.03.": 36.0, "29.03.": 58.0, "30.03.": 96.0, "31.03.": None}


@pytest.mark.parametrize(
    ("given", "recording"),
    [
        ('interpolation="step", data_frequency="5min"', {}),
        (
            "",
            {
                "recording_mode": "periodic",
                "data_frequency": "5min",
                "recording_aggregation_method": "MEAN",
            },
        ),
    ],
)
@pytest.mark.parametrize(
    ("gaps", "expected"),
    [
        ("", [285.0, 264.0, 276.0, 288.0]),
        ('max_gap="15min"', [288.0, None, 276.0, 288.0]),
        ('max_gap="15min", min_coverage=0.9', [288.0, 264.0, 276.0, 288.0]),
        ("min_coverage=0.99", [None, None, 276.0, 288.0]),
    ],
)
def test_resample_integral_of_values_with_a_data_frequency_is_their_total_times_the_period(
    given, recording, gaps, expected
):
    # in 5 minutes, so that the integrals of 5-minute values of 1.0 are their totals
    arguments = ", ".join(
        part
        for part in (DAILY_TOTALS.replace('"sum"', '"integral"'), 'time_unit="5min"', given, gaps)
        if part
    )

    result = main(formula=f"resample(a, {arguments})", a=five_minute_values_with_gaps(**recording))[
        "result"
    ]

    assert by_day(result) == dict(zip(DAYS_WITH_GAPS, expected, strict=True))


@pytest.mark.parametrize("interpolation", ["step", "linear"])
def test_resample_integral_lets_the_last_value_hold_for_one_period_of_the_data_frequency(
    interpolation,
):
    # stamped at the start of their intervals, up to 10:00 on the current day
    a = values_every("5min", "2026-03-27 00:00", "2026-03-30 10:00")

    result = main(
        formula=(
            f'resample(a, "1D", "integral", time_unit="5min", interpolation="{interpolation}",'
            ' data_frequency="5min")'
        ),
        a=a,
    )["result"]

    # including the 5 minutes from 10:00 on the current day
    assert by_day(result) == {"27.03.": 288.0, "28.03.": 288.0, "29.03.": 276.0, "30.03.": 121.0}


@pytest.mark.parametrize(
    ("gaps", "expected"),
    [
        ('max_gap="15min"', 78.0),
        # 10 kW from midnight to 06:00 between values one minute apart, a quarter of the day
        ('max_gap="10min"', None),
        ('max_gap="10min", min_coverage=0.25', 60.0),
        ('max_gap="10min", min_coverage=0.26', None),
    ],
)
def test_resample_integral_leaves_out_the_time_between_values_more_than_max_gap_apart(
    gaps, expected
):
    result = main(
        formula=f'resample(a, "1D", "integral", time_unit="1h", interpolation="step", {gaps})',
        a=power_of_a_day(),
    )["result"]

    assert by_day(result)["15.01."] == expected


@pytest.mark.parametrize(
    ("gaps", "expected"),
    [
        # from 00:10 to 23:50
        ("", 71.0),
        # also from midnight to 00:10 and from 23:50 to midnight
        (', max_gap="20min"', 72.0),
        (', max_gap="5min", min_coverage=0', None),
    ],
)
def test_resample_integral_lets_the_first_and_last_value_hold_up_to_max_gap_beyond_them(
    gaps, expected
):
    a = values_every("20min", "2026-01-15 00:10", "2026-01-15 23:50")
    a[:] = 3.0

    result = main(formula=f'resample(a, "1D", "integral", time_unit="1h"{gaps})', a=a)["result"]

    assert by_day(result) == {"15.01.": expected}


def power_recorded_on_change(
    last,
    *,
    first="2026-12-01 00:00",
    without=(),
    query_start="2026-12-01 00:00",
    query_end="2026-12-02 14:37",
    **dataset,
):
    """2 kW up to 08:00 and 4 kW from 09:00 on 2 December 2026 in German time, recorded on change

    With a heartbeat of an hour, i.e. a value each hour from first, by default midnight on 1
    December, up to last, without those in the periods (after, until] of without, queried from
    query_start up to query_end, with further metadata of the dataset.
    """
    a = values_every(
        "1h",
        first,
        last,
        without=without,
        recording_mode="on_change",
        data_frequency="1h",
    )
    a[:] = np.where(a.index >= in_german_time("2026-12-02 09:00"), 4.0, 2.0)
    a.attrs["dataset_metadata"] |= {
        "ref_interval_start_timestamp": in_utc(query_start),
        "ref_interval_end_timestamp": in_utc(query_end),
        **dataset,
    }
    return a


def in_utc(text):
    """The point in time in German time in explicit UTC isoformat, like the metadata specify"""
    return in_german_time(text).tz_convert("UTC").isoformat()


@pytest.mark.parametrize(
    ("last", "query_end", "expected"),
    [
        # 4 kW also for the 37 minutes from the last value up to the end of the query, e.g. now,
        # which is less than the heartbeat
        ("2026-12-02 14:00", "2026-12-02 14:37", 18.0 + 20.0 + 4.0 * 37 / 60),
        # no value since 09:00, although one was due at 10:00, so a gap up to the end of the query
        ("2026-12-02 09:00", "2026-12-02 14:37", 18.0),
        # up to the end of the day, which comes first
        ("2026-12-02 23:00", "2026-12-03 06:00", 18.0 + 60.0),
    ],
)
def test_resample_integral_lets_the_last_value_hold_up_to_the_end_of_the_query_within_max_gap(
    last, query_end, expected
):
    a = power_recorded_on_change(last, query_end=query_end)

    result = main(formula='resample(a, "1D", "integral", time_unit="1h")', a=a)["result"]

    assert by_day(result) == {"01.12.": 48.0, "02.12.": pytest.approx(expected)}


@pytest.mark.parametrize(
    ("last", "query_end", "dataset", "expected"),
    [
        # nothing after the last value
        ("2026-12-02 14:00", "2026-12-02 14:00", {}, 38.0),
        # before the last value, so not the query of these values: up to the end of the day
        ("2026-12-02 23:00", "2026-12-02 22:00", {}, 78.0),
        # points in time instead of an interval: not up to the end of the day, which is more than
        # the heartbeat after the last value
        ("2026-12-02 14:00", "2026-12-02 14:37", {"ref_dataset_discrete": True}, 38.0),
    ],
)
def test_resample_integral_takes_only_a_queried_interval_ending_after_the_last_value(
    last, query_end, dataset, expected
):
    a = power_recorded_on_change(last, query_end=query_end, **dataset)

    result = main(formula='resample(a, "1D", "integral", time_unit="1h")', a=a)["result"]

    assert by_day(result) == {"01.12.": 48.0, "02.12.": expected}


def test_resample_integral_takes_no_monthly_data_frequency_of_the_metadata_as_max_gap():
    # monthly values without a recording mode, whose data frequency is no duration, like with gap
    # handling
    a = values_every("1MS", "2026-01-01", "2026-03-01", dataset_frequency="1MS")

    result = main(
        formula='resample(a, "1MS", "integral", time_unit="1D", interpolation="step")', a=a
    )["result"]

    # without the time after the last value
    assert by_day(result) == {"01.01.": 31.0, "01.02.": 28.0, "01.03.": None}


def test_resample_integral_leaves_out_gaps_longer_than_the_heartbeat_of_values_recorded_on_change():
    # no values at 10:00, 11:00 and 12:00, although one is due each hour
    a = power_recorded_on_change(
        "2026-12-02 14:00", without=[("2026-12-02 09:00", "2026-12-02 12:00")]
    )

    result = main(formula='resample(a, "1D", "integral", time_unit="1h")', a=a)["result"]

    # 2 kW up to 09:00 and 4 kW from 13:00 up to the end of the query at 14:37
    assert by_day(result) == {"01.12.": 48.0, "02.12.": pytest.approx(18.0 + 4.0 * 97 / 60)}


@pytest.mark.parametrize(
    ("last", "formula", "expected"),
    [
        # covered up to the end of the query at 14:37, e.g. now: After it, there are no values
        # because none were queried, which is no gap.
        ("2026-12-02 14:00", 'resample(a, "1D", "sum", min_coverage=1)', 42.0),
        (
            "2026-12-02 14:00",
            'resample(a, "1D", "integral", time_unit="1h", min_coverage=1)',
            18.0 + 4.0 * 337 / 60,
        ),
        # no value since 09:00, so covered for 540 of the 877 minutes up to the end of the query
        ("2026-12-02 09:00", 'resample(a, "1D", "sum", min_coverage=0.61)', 22.0),
        ("2026-12-02 09:00", 'resample(a, "1D", "sum", min_coverage=0.62)', None),
        (
            "2026-12-02 09:00",
            'resample(a, "1D", "integral", time_unit="1h", min_coverage=0.61)',
            18.0,
        ),
        (
            "2026-12-02 09:00",
            'resample(a, "1D", "integral", time_unit="1h", min_coverage=0.62)',
            None,
        ),
    ],
)
def test_resample_measures_the_coverage_only_up_to_the_end_of_the_query(last, formula, expected):
    result = main(formula=formula, a=power_recorded_on_change(last))["result"]

    assert by_day(result) == {"01.12.": 48.0, "02.12.": pytest.approx(expected)}


@pytest.mark.parametrize(
    ("query_start", "formula", "expected"),
    [
        # from the start of the query at 10:00, before which there are no values because none
        # were queried, which is no gap, to the first value at 10:30 less than the heartbeat later
        ("2026-12-01 10:00", 'resample(a, "1D", "sum", min_coverage=1)', 28.0),
        ("2026-12-01 10:00", 'resample(a, "1D", "integral", time_unit="1h")', 28.0),
        # more than the heartbeat before the first value, so a gap
        ("2026-12-01 09:00", 'resample(a, "1D", "sum", min_coverage=1)', None),
        ("2026-12-01 09:00", 'resample(a, "1D", "integral", time_unit="1h")', 27.0),
    ],
)
def test_resample_measures_the_coverage_only_from_the_start_of_the_query(
    query_start, formula, expected
):
    a = power_recorded_on_change(
        "2026-12-02 14:00", first="2026-12-01 10:30", query_start=query_start
    )

    result = main(formula=formula, a=a)["result"]

    assert by_day(result)["01.12."] == expected


def five_minute_values_queried(
    first="2026-11-29 10:05",
    last="2026-12-03 14:35",
    *,
    query=("2026-11-29 10:00", "2026-12-03 14:37", "left_open"),
):
    """1.0 every 5 minutes from first to last in German time, as queried from the start to the end
    of query with its interval type, e.g. the last days up to now at 14:37"""
    a = values_every("5min", first, last, recording_mode="periodic", data_frequency="5min")
    start, end, interval_type = query
    a.attrs["dataset_metadata"] |= {
        "ref_interval_start_timestamp": in_utc(start),
        "ref_interval_end_timestamp": in_utc(end),
        "ref_interval_type": interval_type,
    }
    return a


FIVE_MINUTE_DAILY_TOTALS = f'resample(a, {DAILY_TOTALS}, max_gap="15min"'
GAPS_OF_FIVE_MINUTES = 'data_frequency="5min", max_gap="15min"'


@pytest.mark.parametrize(
    ("whole_only", "expected"),
    [
        # the first day from the start of the query at 10:00 on, the current day up to its end at
        # 14:37
        (
            "False",
            {"29.11.": 168.0, "30.11.": 288.0, "01.12.": 288.0, "02.12.": 288.0, "03.12.": 175.0},
        ),
        ('"start"', {"30.11.": 288.0, "01.12.": 288.0, "02.12.": 288.0, "03.12.": 175.0}),
        ('"end"', {"29.11.": 168.0, "30.11.": 288.0, "01.12.": 288.0, "02.12.": 288.0}),
        ("True", {"30.11.": 288.0, "01.12.": 288.0, "02.12.": 288.0}),
    ],
)
def test_resample_counts_no_time_outside_the_queried_interval_as_gap(whole_only, expected):
    result = main(
        formula=f"{FIVE_MINUTE_DAILY_TOTALS}, whole_only={whole_only})",
        a=five_minute_values_queried(),
    )["result"]

    assert by_day(result) == expected


@pytest.mark.parametrize(
    ("last", "query_end", "expected"),
    [
        # 12 minutes before the end of the query, so the two values due since are a short gap
        ("2026-12-03 14:25", "2026-12-03 14:37", 173.0),
        # 17 minutes before, so a longer gap
        ("2026-12-03 14:20", "2026-12-03 14:37", None),
        # 9 minutes before the end of the query in the last minute of the day
        ("2026-12-03 23:50", "2026-12-03 23:59", 286.0),
        # but the queried day lacks its values at 23:55 and midnight, which cannot be filled in
        ("2026-12-03 23:50", "2026-12-04 00:00", None),
    ],
)
def test_resample_covers_the_time_from_the_last_value_up_to_the_end_of_the_query_within_max_gap(
    last, query_end, expected
):
    a = five_minute_values_queried(last=last, query=("2026-11-29 10:00", query_end, "left_open"))

    result = main(formula=f"{FIVE_MINUTE_DAILY_TOTALS})", a=a)["result"]

    assert by_day(result)["03.12."] == expected


@pytest.mark.parametrize(
    ("first", "expected"),
    [
        # for values stamped at the start of their intervals: the value at the start of the query
        # at 10:00 is missing, which is a short gap
        ("2026-11-29 10:05", 167.0),
        # those from 10:00 to 10:15, which is a longer gap
        ("2026-11-29 10:20", None),
    ],
)
def test_resample_covers_the_time_from_the_start_of_the_query_up_to_the_first_value_within_max_gap(
    first, expected
):
    a = five_minute_values_queried(
        first=first, query=("2026-11-29 10:00", "2026-12-03 14:37", "left_closed")
    )

    result = main(formula=f'resample(a, "1D", "sum", {GAPS_OF_FIVE_MINUTES})', a=a)["result"]

    assert by_day(result)["29.11."] == expected


@pytest.mark.parametrize(
    ("gaps", "expected"),
    [
        # the value at midnight at the start of the query belongs to the day before, of which the
        # query contains no time
        (f", {GAPS_OF_FIVE_MINUTES}", None),
        ("", 1.0),
    ],
)
def test_resample_has_no_value_with_gap_handling_for_intervals_without_queried_time(gaps, expected):
    a = five_minute_values_queried(
        first="2026-11-30 00:00", query=("2026-11-30 00:00", "2026-12-03 14:37", "closed")
    )

    result = main(formula=f"resample(a, {DAILY_TOTALS}{gaps})", a=a)["result"]

    assert by_day(result)["29.11."] == expected
    assert by_day(result)["30.11."] == 288.0


@pytest.mark.parametrize(
    ("time_unit", "expected"),
    [
        ('"1h"', 6.0),
        ('" 1 hour "', 6.0),
        ('"60min"', 6.0),
        ("pd.Timedelta(hours=1)", 6.0),
        ('"1s"', 21600.0),
        # 24 hours
        ('"1D"', 0.25),
    ],
)
def test_resample_integral_is_in_the_time_unit(time_unit, expected):
    result = main(
        formula=f'resample(a, "1D", "integral", time_unit={time_unit}, interpolation="step")',
        a=six_at_23_and_0_at_1(),
    )["result"]

    assert by_day(result)["15.01."] == pytest.approx(expected)


@pytest.mark.parametrize(
    ("method", "interpolation", "expected"),
    [
        ("Integral", "Step", 6.0),
        ("integrate", "hold", 6.0),
        ("Integrieren", "Stufe", 6.0),
        ("integral", "Treppe", 6.0),
        ("integration", "Linear", 4.5),
        ("integral", "trapezoid", 4.5),
    ],
)
def test_resample_integral_and_its_interpolations_have_english_and_german_names(
    method, interpolation, expected
):
    result = main(
        formula=(f'resample(a, "1D", "{method}", time_unit="1h", interpolation="{interpolation}")'),
        a=six_at_23_and_0_at_1(),
    )["result"]

    assert by_day(result)["15.01."] == expected


@pytest.mark.parametrize(
    ("settings", "expected"),
    [
        ('interpolation="linear"', {"10:00": 3.0, "11:00": 8.0, "12:00": None}),
        ('interpolation="step"', {"10:00": 2.0, "11:00": 8.0, "12:00": None}),
        # the value at 10:00 ends the hour from 09:00, and the one at 12:00 the hour from 11:00
        (
            'interpolation="step", interval_type="right_closed", at="start"',
            {"09:00": None, "10:00": 4.0, "11:00": 8.0},
        ),
    ],
)
def test_resample_integral_jumps_between_values_at_the_same_point_in_time(settings, expected):
    # 2 at 10:00, 4 and 8 at 11:00 and 8 at 12:00
    a = values_every("1h", "2026-01-15 10:00", "2026-01-15 12:00").iloc[[0, 1, 1, 2]]
    a[:] = [2.0, 4.0, 8.0, 8.0]

    result = main(formula=f'resample(a, "1h", "integral", time_unit="1h", {settings})', a=a)[
        "result"
    ]

    assert by_time(result, "Europe/Berlin") == expected


A = (4.0, 16.0, 2.5, -2.5)
B = (2.0, 8.0, 0.0, 1.0)
C = (1.0, -1.0, 0.0, 1.0)


@pytest.mark.parametrize(
    ("formula", "expected"),
    [
        ("(a + b) / 2", [3.0, 12.0, 1.25, -0.75]),
        ("=a-b", [2.0, 8.0, 2.5, -3.5]),
        ("a * b / 2", [4.0, 64.0, 0.0, -1.25]),
        ("a / b", [2.0, 2.0, np.inf, -2.5]),
        ("a % 3", [1.0, 1.0, 2.5, 0.5]),
        ("a * 19 / 100", [0.76, 3.04, 0.475, -0.475]),
        ("a**2", [16.0, 256.0, 6.25, 6.25]),
        ("a**-1", [0.25, 0.0625, 0.4, -0.4]),
        ("sqrt(a)", [2.0, 4.0, np.sqrt(2.5), np.nan]),
        ("a**(1/b)", [2.0, np.sqrt(2.0), np.inf, -2.5]),
        ("log(a)", [np.log(4.0), np.log(16.0), np.log(2.5), np.nan]),
        ("log10(a * 25)", [2.0, np.log10(400.0), np.log10(62.5), np.nan]),
        ("log(a) / log(2)", [2.0, 4.0, np.log2(2.5), np.nan]),
        ("exp(1) * b", [2 * np.e, 8 * np.e, 0.0, np.e]),
        ("abs(a)", [4.0, 16.0, 2.5, 2.5]),
        ("floor(a)", [4.0, 16.0, 2.0, -3.0]),
        ("ceil(a)", [4.0, 16.0, 3.0, -2.0]),
        ("floor(a + 0.5)", [4.0, 16.0, 3.0, -2.0]),
        ("floor(a / 3 * 100 + 0.5) / 100", [1.33, 5.33, 0.83, -0.83]),
        ("sin(b * 45 * pi / 180)", [1.0, 0.0, 0.0, np.sqrt(0.5)]),
        (
            "arctan2(b, a) * 180 / pi",
            [np.degrees(np.arctan2(b, a)) for a, b in zip(A, B, strict=True)],
        ),
        ("a > 3", [True, True, False, False]),
        ("2 < a < 10 and b > 1", [True, False, False, False]),
        ("not a > 3 or b == 8", [False, True, True, True]),
        ("(c > 0) * a + (c <= 0) * b", [4.0, 8.0, 0.0, -2.5]),
        ("(a + b + abs(a - b)) / 2", [4.0, 16.0, 2.5, 1.0]),
        ("(a + b - abs(a - b)) / 2", [2.0, 8.0, 0.0, -2.5]),
        # pandas eval calculates & and | after comparisons, unlike Python
        ("a > 3 & b > 1", [True, True, False, False]),
        # e.g. copied from a text with line breaks
        ("(a +\n b) / 2\n", [3.0, 12.0, 1.25, -0.75]),
        ("a - a.mean()", [-1.0, 11.0, -2.5, -7.5]),
        ("(a - a.mean()) / a.std()", [(x - 5.0) / np.std(A, ddof=1) for x in A]),
        ("a.round()", [4.0, 16.0, 2.0, -2.0]),
        ("a.diff()", [np.nan, 12.0, -13.5, -5.0]),
        ("a.rolling(2).mean()", [np.nan, 10.0, 9.25, 0.0]),
        ('a.rolling("2h").max()', [4.0, 16.0, 16.0, 2.5]),
        ("a.where(c > 0, b)", [4.0, 8.0, 0.0, -2.5]),
        ("a.clip(lower=b)", [4.0, 16.0, 2.5, 1.0]),
        ("abcde.mean(axis=1)", [7.0 / 3, 23.0 / 3, 2.5 / 3, -0.5 / 3]),
        ("abcde.std(axis=1)", [np.std(values, ddof=1) for values in zip(A, B, C, strict=True)]),
        ('abcde["b"] + abcde.max(axis=1)', [6.0, 24.0, 2.5, 2.0]),
        ("np.sign(a)", [1.0, 1.0, 1.0, -1.0]),
        ("np.maximum(a, b)", [4.0, 16.0, 2.5, 1.0]),
        ('a.groupby(pd.Grouper(freq="2h")).cumsum()', [4.0, 20.0, 2.5, 0.0]),
    ],
)
def test_formulas(formula, expected):
    result = main(formula=formula, a=timeseries(*A), b=timeseries(*B), c=timeseries(*C))["result"]

    pd.testing.assert_series_equal(
        result, pd.Series(expected, index=timeseries(*A).index), check_dtype=False
    )


@pytest.mark.parametrize(
    ("formula", "expected"),
    [
        # built-in functions of Python
        ("a * len(a)", [16.0, 64.0, 10.0, -10.0]),
        ("round(a / 3, 2)", [1.33, 5.33, 0.83, -0.83]),
        ("a / max(a.max(), b.max())", [0.25, 1.0, 0.15625, -0.15625]),
        ("sum([a, b, c])", [7.0, 23.0, 2.5, -0.5]),
        # Python syntax which pandas eval does not calculate
        ("a + (0 if b.empty else b)", [6.0, 24.0, 2.5, -1.5]),
        ("a.apply(lambda x: x * 2 if x > 3 else 0)", [8.0, 32.0, 0.0, 0.0]),
        ("a * sum(x for x in [1, 2])", [12.0, 48.0, 7.5, -7.5]),
        ("a * sum([x for x in range(3)])", [12.0, 48.0, 7.5, -7.5]),
        ('a * {"double": 2}["double"]', [8.0, 32.0, 5.0, -5.0]),
        ("a * len({1, 2})", [8.0, 32.0, 5.0, -5.0]),
        ('a * int(f"{len(a)}")', [16.0, 64.0, 10.0, -10.0]),
        ("a * (b is not None)", [4.0, 16.0, 2.5, -2.5]),
        ("a.clip(*[0, 10])", [4.0, 10.0, 2.5, 0.0]),
        ('a.clip(**{"lower": 0})', [4.0, 16.0, 2.5, 0.0]),
        # outside of Python syntax, pandas eval calculates & after comparisons
        ("a > 3 & (b if b.empty else b) > 1", [True, True, False, False]),
        # lines of Python code before the formula
        ("x = 2; a * x", [8.0, 32.0, 5.0, -5.0]),
        ("factor = 2\na * factor", [8.0, 32.0, 5.0, -5.0]),
        ("# a doubled\na * 2", [8.0, 32.0, 5.0, -5.0]),
        ("\n    factor = 2\n    a * factor\n", [8.0, 32.0, 5.0, -5.0]),
        ("def double(x):\n    return 2 * x\n\ndouble(a)", [8.0, 32.0, 5.0, -5.0]),
        (
            "def root(x):\n    return sqrt(x)\n\nroot(a.clip(lower=0))",
            [2.0, 4.0, np.sqrt(2.5), 0.0],
        ),
        ("import math\nround(a * math.pi, 1)", [12.6, 50.3, 7.9, -7.9]),
        ("a = a.clip(lower=0)\na + b", [6.0, 24.0, 2.5, 1.0]),
        ("d = a * 2\nd + 1", [9.0, 33.0, 6.0, -4.0]),
        ("total = (a +\n    b)\ntotal / 2", [3.0, 12.0, 1.25, -0.75]),
        # names assigned with := (walrus operator), which the rest of the formula uses
        ("(s := a + b) / s.max()", [0.25, 1.0, 2.5 / 24, -1.5 / 24]),
        ("a / (m := a.max()) + m", [16.25, 17.0, 16.15625, 15.84375]),
        ("(s := a + b) * 2 + s", [18.0, 72.0, 7.5, -4.5]),
        # := in a comprehension assigns the name outside of it
        ("a * len([(n := x) for x in [1, 2, 3]]) + n", [15.0, 51.0, 10.5, -4.5]),
        ("0 if (n := len(b)) == 0 else a / n", [1.0, 4.0, 0.625, -0.625]),
        # a after it is twice a, like in Python
        ("(a := a * 2) + a", [16.0, 64.0, 10.0, -10.0]),
        # outside of Python syntax, pandas eval calculates & after comparisons
        ("(big := a > 3) & b > 1", [True, True, False, False]),
        ("(factor := 2)\na * factor", [8.0, 32.0, 5.0, -5.0]),
        ("factor = (two := 2) * 1\na * factor * two", [16.0, 64.0, 10.0, -10.0]),
    ],
)
def test_python_can_be_used(formula, expected):
    result = main(formula=formula, a=timeseries(*A), b=timeseries(*B), c=timeseries(*C))["result"]

    pd.testing.assert_series_equal(
        result, pd.Series(expected, index=timeseries(*A).index), check_dtype=False
    )


def test_inputs_used_only_in_lines_of_code_are_calculated_in_the_time_zone_of_the_metadata():
    a = with_time_zone(utc_timeseries_around_start_of_daylight_saving_time(), "Europe/Berlin")

    result = main(formula='daily_totals = a.resample("1D").sum()\ndaily_totals', a=a)["result"]

    assert_days(result, BERLIN_DAYS)


def test_unused_inputs_are_ignored():
    result = main(formula="a * 2", a=timeseries(1.0), b=pd.Series(["no number"]))["result"]

    assert result.tolist() == [2.0]


def test_inputs_are_calculated_as_floating_point_numbers():
    a = pd.Series([1, 2, 4], index=timeseries(0, 0, 0).index)
    b = pd.Series([True, False, True], index=a.index)

    assert main(formula="a**-1", a=a)["result"].tolist() == [1.0, 0.5, 0.25]
    assert main(formula="a % 0", a=a)["result"].isna().all()
    assert main(formula="a * b", a=a, b=b)["result"].tolist() == [1.0, 0.0, 4.0]


def test_values_are_combined_at_the_same_points_in_time():
    a = timeseries(1.0, 2.0, 3.0)
    b = timeseries(10.0, 20.0, 30.0, 40.0).iloc[1:]

    result = main(formula="a + b", a=a, b=b)["result"]

    pd.testing.assert_series_equal(result, timeseries(np.nan, 22.0, 33.0, np.nan))


@pytest.mark.parametrize(
    ("formula", "expected"),
    [
        ("a + b", [np.nan, 22.0, np.nan, np.nan]),
        ("a.add(b, fill_value=0)", [1.0, 22.0, np.nan, 40.0]),
        ("a.sub(b, fill_value=0)", [1.0, -18.0, np.nan, -40.0]),
        ("abcde.sum(axis=1, min_count=1)", [1.0, 22.0, np.nan, 40.0]),
        ("abcde.sum(axis=1)", [1.0, 22.0, 0.0, 40.0]),
    ],
)
def test_missing_values_can_count_as_zero(formula, expected):
    a = timeseries(1.0, 2.0, np.nan)
    b = timeseries(10.0, 20.0, np.nan, 40.0).iloc[1:]

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = main(formula=formula, a=a, b=b)["result"]

    pd.testing.assert_series_equal(result, timeseries(*expected), check_freq=False)


@pytest.mark.parametrize(
    "formula",
    [
        "a.add(b, fill_value=0)",
        "abcde.sum(axis=1, min_count=1)",
        'a.resample("1h").mean().add(b.resample("1h").mean(), fill_value=0)',
        'abcde.resample("1h").mean().sum(axis=1, min_count=1)',
    ],
)
def test_missing_values_count_as_zero_also_if_b_has_no_values(formula):
    a = timeseries(1.0, 2.0, 3.0)
    b = timeseries()

    result = main(formula=formula, a=a, b=b)["result"]

    pd.testing.assert_series_equal(result, a, check_freq=False)


def values_at_minutes(values_by_minute):
    start = timeseries(0.0).index[0]
    return pd.Series(
        list(values_by_minute.values()),
        index=pd.DatetimeIndex([start + pd.Timedelta(minutes=m) for m in values_by_minute]),
        dtype="float64",
    )


@pytest.mark.parametrize(
    ("formula", "expected"),
    [
        ('a.resample("1h").mean() + b.resample("1h").mean()', [17.0, np.nan, np.nan]),
        ('a.resample("1h").mean().add(b.resample("1h").mean(), fill_value=0)', [17.0, 40.0, 5.0]),
        ('abcde.resample("1h").mean().sum(axis=1, min_count=1)', [17.0, 40.0, 5.0]),
    ],
)
def test_timeseries_with_different_points_in_time_can_be_aggregated_first(formula, expected):
    # a has no value after 02:00 and b none in the hour from 01:00 to 02:00
    a = values_at_minutes({5: 10.0, 25: 20.0, 65: 40.0})
    b = values_at_minutes({10: 1.0, 50: 3.0, 150: 5.0})

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = main(formula=formula, a=a, b=b)["result"]

    pd.testing.assert_series_equal(result, timeseries(*expected), check_freq=False)


@pytest.mark.parametrize(
    ("formula", "expected"),
    [("1 / a", [np.inf, -1.0]), ("sqrt(a)", [0.0, np.nan]), ("log(a)", [-np.inf, np.nan])],
)
def test_impossible_calculations_do_not_stop_the_calculation(formula, expected):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = main(formula=formula, a=timeseries(0.0, -1.0))["result"]

    pd.testing.assert_series_equal(result, timeseries(*expected))


def utc_timeseries_around_start_of_daylight_saving_time():
    """1.0 every 2 hours from 20:00 UTC on 2026-03-28 to 00:00 UTC on 2026-03-30

    2026-03-29 has 23 hours in German time, from 23:00 UTC on 2026-03-28 to 22:00 UTC.
    """
    return pd.Series(
        1.0, index=pd.date_range("2026-03-28T20:00:00Z", "2026-03-30T00:00:00Z", freq="2h")
    )


def with_time_zone(series, time_zone):
    """The series with metadata specifying the time zone it should be evaluated in"""
    series = with_metadata(series, {})
    series.attrs["dataset_metadata"]["default_timezone"] = time_zone
    return series


@pytest.mark.parametrize(
    ("time_zone", "formula"),
    [
        ("Europe/Berlin", 'a.groupby(pd.Grouper(freq="D")).cumsum()'),
        (
            None,
            'a.tz_convert("Europe/Berlin").groupby(pd.Grouper(freq="D")).cumsum().tz_convert("UTC")',
        ),
        (None, 'modify_timezone(a, "Europe/Berlin").groupby(pd.Grouper(freq="D")).cumsum()'),
        ("UTC", 'modify_timezone(a, "Europe/Berlin").groupby(pd.Grouper(freq="D")).cumsum()'),
    ],
)
def test_running_totals_can_start_again_at_midnight_in_german_time(time_zone, formula):
    a = utc_timeseries_around_start_of_daylight_saving_time()
    if time_zone is not None:
        a = with_time_zone(a, time_zone)

    result = main(formula=formula, a=a)["result"]

    pd.testing.assert_series_equal(
        result,
        pd.Series(
            [1.0, 2.0, *range(1, 12), 1.0, 2.0],
            index=utc_timeseries_around_start_of_daylight_saving_time().index,
            dtype="float64",
        ),
        check_freq=False,
    )


BERLIN_DAYS = ("Europe/Berlin", [2.0, 11.0, 2.0])
UTC_DAYS = ("UTC", [2.0, 12.0, 1.0])
# daylight saving time started on 2026-03-08 in New York, so days start at 04:00 UTC
NEW_YORK_DAYS = ("America/New_York", [4.0, 11.0])


def inputs_with_time_zones(time_zones):
    """The inputs a, b, ... with metadata specifying the time zones, without metadata for None"""
    inputs = {
        name: utc_timeseries_around_start_of_daylight_saving_time()
        for name in SERIES_INPUT_NAMES[: len(time_zones)]
    }
    for (name, series), time_zone in zip(inputs.items(), time_zones, strict=True):
        if time_zone is not None:
            inputs[name] = with_time_zone(series, time_zone)
            series.attrs["metrics"][0]["inherited"] = {"max": 0.0}
    return inputs


def assert_days(result, days):
    """Assert that the result has the daily totals of the days in the time zone, in UTC"""
    time_zone, expected = days
    pd.testing.assert_series_equal(
        result,
        pd.Series(
            expected,
            index=pd.date_range(
                pd.Timestamp("2026-03-28T20:00:00Z").tz_convert(time_zone).normalize(),
                periods=len(expected),
                freq="D",
            ).tz_convert("UTC"),
        ),
        check_freq=False,
        check_names=False,
    )


@pytest.mark.parametrize(
    ("time_zones", "formula", "days"),
    [
        # the time zone of the metadata
        (["Europe/Berlin"], 'a.resample("1D").sum()', BERLIN_DAYS),
        (["America/New_York"], 'a.resample("1D").sum()', NEW_YORK_DAYS),
        (["UTC"], 'a.resample("1D").sum()', UTC_DAYS),
        ([None], 'a.resample("1D").sum()', UTC_DAYS),
        (["Europe/Berlin", "Europe/Berlin"], '(a + b).resample("1D").sum() / 2', BERLIN_DAYS),
        (["Europe/Berlin", "Europe/Berlin"], 'abcde.resample("1D").sum().a', BERLIN_DAYS),
        # inputs without metadata do not count
        (["Europe/Berlin", None], '(a + b).resample("1D").sum() / 2', BERLIN_DAYS),
        ([None, "Europe/Berlin"], 'abcde.resample("1D").sum().a', BERLIN_DAYS),
        # different time zones
        (["Europe/Berlin", "America/New_York"], '(a + b).resample("1D").sum() / 2', UTC_DAYS),
        (["Europe/Berlin", "America/New_York"], 'abcde.resample("1D").sum().a', UTC_DAYS),
        # unused inputs do not count
        (["Europe/Berlin", "America/New_York"], 'a.resample("1D").sum()', BERLIN_DAYS),
        (["Europe/Berlin", "America/New_York"], 'a.resample("1D").sum() + meta.b.max', BERLIN_DAYS),
        # other time zones in the formula
        (["UTC"], 'modify_timezone(a, "Europe/Berlin").resample("1D").sum()', BERLIN_DAYS),
        ([None], 'modify_timezone(a, "Europe/Berlin").resample("1D").sum()', BERLIN_DAYS),
        (["Europe/Berlin"], 'modify_timezone(a, "UTC").resample("1D").sum()', UTC_DAYS),
    ],
)
def test_days_are_days_in_the_time_zone_of_the_metadata(time_zones, formula, days):
    result = main(formula=formula, **inputs_with_time_zones(time_zones))["result"]

    assert_days(result, days)


def with_plot_target_time_zone(time_zone, function):
    """The result of the function, executed with the time zone in the plot target settings

    As the hetida platform provides it, e.g. the tenant's time zone. In a copy of the context, so
    that the time zone does not apply to other tests.
    """

    def execute():
        set_runtime_exec_context(
            RuntimeExecutionContext(plot_target_settings={"plot_target_timezone": time_zone})
        )
        return function()

    return contextvars.copy_context().run(execute)


@pytest.mark.parametrize(
    ("time_zones", "plot_target_time_zone", "formula", "days"),
    [
        # no time zone in the metadata
        ([None], "Europe/Berlin", 'a.resample("1D").sum()', BERLIN_DAYS),
        ([None, None], "America/New_York", '(a + b).resample("1D").sum() / 2', NEW_YORK_DAYS),
        ([None], "UTC", 'a.resample("1D").sum()', UTC_DAYS),
        ([None], " ", 'a.resample("1D").sum()', UTC_DAYS),
        # the time zone of the metadata first
        (["UTC"], "Europe/Berlin", 'a.resample("1D").sum()', UTC_DAYS),
        (["America/New_York"], "Europe/Berlin", 'a.resample("1D").sum()', NEW_YORK_DAYS),
        (
            ["Europe/Berlin", None],
            "America/New_York",
            '(a + b).resample("1D").sum() / 2',
            BERLIN_DAYS,
        ),
        # different time zones in the metadata
        (
            ["Europe/Berlin", "America/New_York"],
            "Europe/Berlin",
            '(a + b).resample("1D").sum() / 2',
            UTC_DAYS,
        ),
        # other time zones in the formula
        ([None], "Europe/Berlin", 'modify_timezone(a, "UTC").resample("1D").sum()', UTC_DAYS),
    ],
)
def test_without_time_zone_in_the_metadata_days_are_days_in_the_plot_target_time_zone(
    time_zones, plot_target_time_zone, formula, days
):
    inputs = inputs_with_time_zones(time_zones)

    result = with_plot_target_time_zone(
        plot_target_time_zone, lambda: main(formula=formula, **inputs)
    )["result"]

    assert_days(result, days)


def test_plot_target_time_zone_is_not_used_if_time_zone_from_metadata_is_switched_off():
    inputs = inputs_with_time_zones([None])

    result = with_plot_target_time_zone(
        "Europe/Berlin",
        lambda: main(formula='a.resample("1D").sum()', time_zone_from_metadata=False, **inputs),
    )["result"]

    assert_days(result, UTC_DAYS)


@pytest.mark.parametrize(
    ("time_zone_from_metadata", "formula", "days"),
    [
        (True, 'a.resample("1D").sum()', BERLIN_DAYS),
        (False, 'a.resample("1D").sum()', UTC_DAYS),
        (False, '(a + b).resample("1D").sum() / 2', UTC_DAYS),
        (False, 'abcde.resample("1D").sum().a', UTC_DAYS),
        (False, 'modify_timezone(a, "Europe/Berlin").resample("1D").sum()', BERLIN_DAYS),
    ],
)
def test_time_zone_from_metadata_can_be_switched_off(time_zone_from_metadata, formula, days):
    a, b = (
        with_time_zone(utc_timeseries_around_start_of_daylight_saving_time(), "Europe/Berlin")
        for _ in range(2)
    )

    result = main(formula=formula, a=a, b=b, time_zone_from_metadata=time_zone_from_metadata)[
        "result"
    ]

    assert_days(result, days)


def test_inputs_without_time_zone_are_not_converted():
    a = with_time_zone(timeseries(1.0, 2.0).tz_localize(None), "Europe/Berlin")

    result = main(formula='a.resample("1D").sum()', a=a)["result"]

    pd.testing.assert_series_equal(
        result, pd.Series([3.0], index=pd.DatetimeIndex(["2026-01-01"])), check_freq=False
    )


def test_points_in_time_without_time_zone_are_taken_as_german_time():
    # 00:30 and 23:30 in German time are on the same day, unlike 00:30 and 23:30 in UTC
    a = pd.Series(
        [1.0, 2.0], index=pd.DatetimeIndex(["2026-01-01T00:30:00", "2026-01-01T23:30:00"])
    )

    result = main(formula='modify_timezone(a, "Europe/Berlin").resample("1D").sum()', a=a)["result"]

    pd.testing.assert_series_equal(
        result,
        pd.Series(
            [3.0],
            index=pd.date_range("2026-01-01", periods=1, tz="Europe/Berlin").tz_convert("UTC"),
        ),
        check_freq=False,
    )


@pytest.mark.parametrize(
    "formula",
    [
        'modify_timezone(a, "Europe/Berlin")',
        'a.tz_convert("Asia/Kolkata") * 2',
        'modify_timezone(a, "Europe/Berlin") + b',
    ],
)
def test_result_is_in_utc(formula):
    a = timeseries(1.0, 2.0)
    b = timeseries(0.0, 0.0)

    result = main(formula=formula, a=a, b=b)["result"]

    assert str(result.index.tz) == "UTC"
    pd.testing.assert_series_equal(
        result, a * (2 if "* 2" in formula else 1), check_freq=False, check_names=False
    )


def test_result_without_time_zone_stays_without_time_zone():
    a = timeseries(1.0, 2.0).tz_localize(None)

    result = main(formula="a * 2", a=a)["result"]

    pd.testing.assert_series_equal(result, a * 2)


def test_result_has_neither_name_nor_metadata():
    a = timeseries(1.0, 2.0).rename("level")
    a.attrs = {"metrics": [{"id": "level", "value_dimensions": [{"unit": "m"}]}]}

    result = main(formula="a * 100", a=a)["result"]

    assert result.name is None
    assert result.attrs == {}
    assert a.attrs != {}


@pytest.mark.parametrize(
    ("formula", "invalid_input", "message_part"),
    [
        ("", "formula", "enter a formula"),
        (" = ", "formula", "enter a formula"),
        ("(a + b", "formula", "brackets"),
        ("2a", "formula", "2 * a"),
        ("a * 19%", "formula", "/ 100"),
        ("a <> b", "formula", "!="),
        ("a = b", "formula", "=="),
        ("a^2", "formula", "a**2"),
        ("a * 1,5", "formula", "1.5"),
        ("c * 2", "c", "no timeseries connected to the input c"),
        ("e * a", "e", "exp(1)"),
        ("A + B", "formula", "a instead of A"),
        ("a + x", "formula", "x is unknown"),
        ("a * sqrt", "formula", "sqrt(a)"),
        ("SQRT(a)", "formula", "sqrt(a)"),
        ("WURZEL(a)", "formula", "sqrt(a)"),
        ("LN(a)", "formula", "log(a)"),
        ("LOG(a)", "formula", "log10(a)"),
        ("ROUND(a, 2)", "formula", "a.round(2)"),
        ("MAX(a, b)", "formula", "abcde.max(axis=1)"),
        ("PI()", "formula", "Write for example pi instead"),
        ("ATAN2(a, b)", "formula", "arctan2(b, a)"),
        ("quadrat(a)", "formula", "Available functions: sqrt,"),
        ("MEDIAN(a, b)", "formula", "abcde.median(axis=1)"),
        ("IF(c > 0, a, b)", "formula", "a.where(c > 0, b)"),
        ("AND(a > 0, b > 0)", "formula", "(a > 0) & (b > 0)"),
        ("OR(a > 0, b > 0)", "formula", "(a > 0) | (b > 0)"),
        ("NOT(a > 0)", "formula", "~(a > 0)"),
        ("log(a, 2)", "formula", "log(a) / log(2)"),
        ("sqrt(1,5)", "formula", "1.5"),
        ("arctan2(a)", "formula", "two values"),
        ("a(b + 1)", "formula", "a * (b + c)"),
        ("2(a + 1)", "formula", "a * (b + c)"),
        ("a.mean()", "formula", "does not calculate a timeseries"),
        ("abcde * 2", "formula", "does not calculate a timeseries"),
        ("2 + 3", "formula", "does not calculate a timeseries"),
        ("a.Mean()", "formula", "could not be calculated: 'Series' object has no attribute"),
        ('a.rolling("one hour").mean()', "formula", "could not be calculated"),
        ("a.where(x > 0)", "formula", "x is unknown"),
        ("a + x", "formula", "the built-in functions of Python like len, the Python libraries"),
        (
            "quadrat(a)",
            "formula",
            ", arctan2, modify_timezone, max_at_noon, resample, the built-in",
        ),
        ("pd(a)", "formula", "The function pd does not exist here."),
        ('modify_timezone(a, "Mars/Olympus")', "formula", "could not be calculated"),
    ],
)
def test_errors_explain_what_to_change(formula, invalid_input, message_part):
    with pytest.raises(ComponentInputValidationException) as exc_info:
        main(formula=formula, a=timeseries(1.0), b=timeseries(2.0), d=timeseries(3.0))

    assert exc_info.value.extra_information["invalid_component_inputs"] == [invalid_input]
    assert message_part in str(exc_info.value)


@pytest.mark.parametrize(
    ("formula", "invalid_input", "message_part"),
    [
        ("# only a comment", "formula", "enter a formula"),
        ("def double(x):\n    return 2 * x\n", "formula", "The last line has to be the formula"),
        ("factor = 2\nfactor = 3", "formula", "The last line has to be the formula"),
        # the formula after ; belongs to the function or the condition
        (
            "def double(x): return x * 2; double(a)",
            "formula",
            "After the : of def, if, for, while or with, the rest of the line belongs to it",
        ),
        ("if b.empty: b = 0; a + b", "formula", "the rest of the line belongs to it, also the"),
        # in several lines, after a block in one line
        ("factor = 2\nif factor > 1: factor = 1; a * factor", "formula", "the rest of the line"),
        # without a formula after ;
        ("def double(x): return 2 * x", "formula", "The last line has to be the formula"),
        # the formula indented as part of the block
        ("for factor in [2]:\n    a * factor", "formula", "The last line has to be the formula"),
        ("a * 2\nb * 3", "formula", "only the last line is the formula"),
        ("def double(x)\n    return 2 * x\n\ndouble(a)", "formula", "in line 1: expected ':'."),
        ("factor = 2\nreturn factor\na", "formula", "in line 2: 'return' outside function."),
        (
            "def f(x):\n    return x.Mean()\n\nf(a)",
            "formula",
            "because of line 2: 'Series' object has no attribute 'Mean'",
        ),
        ("def f(x):\n    return x * c\n\nf(a)", "c", "no timeseries connected to the input c"),
        ("def f(x):\n    return x * B\n\nf(a)", "formula", "b instead of B"),
        ("a + (0 if c.empty else c)", "c", "no timeseries connected to the input c"),
        ("a.apply(lambda x: x * y)", "formula", "y is unknown"),
        # := in a lambda assigns a name only the lambda knows
        ("a.apply(lambda x: (y := x * 2)) + y", "formula", "y is unknown"),
        ("s.max() + (s := a)", "formula", "s is used in the formula before (s := ...) assigns it."),
        # a before := would be twice a otherwise, unlike in Python
        ("a + (a := a * 2)", "formula", "a is used in the formula before (a := ...) assigns it."),
        ("(s := a) + s + (s := b)", "formula", "s is used in the formula before (s := ...)"),
        (
            "factor = 2\nfactor + (factor := 3) * a",
            "formula",
            "factor is used in the formula before",
        ),
        ("sum(a, b)", "formula", "adds b to the sum of all values of a"),
        ("max(a, b)", "formula", "Write for example abcde.max(axis=1) instead."),
        ("int(a)", "formula", "Write for example floor(a) instead."),
        ("LEN(a)", "formula", "Write for example len(a) instead."),
    ],
)
def test_errors_in_python_explain_what_to_change(formula, invalid_input, message_part):
    with pytest.raises(ComponentInputValidationException) as exc_info:
        main(formula=formula, a=timeseries(1.0), b=timeseries(2.0), d=timeseries(3.0))

    assert exc_info.value.extra_information["invalid_component_inputs"] == [invalid_input]
    assert message_part in str(exc_info.value)


def test_abcde_contains_all_connected_inputs():
    a = timeseries(1.0, 2.0, 3.0)
    d = timeseries(10.0, 20.0, 30.0, 40.0).iloc[1:]

    result = main(formula="abcde.count(axis=1) + abcde.sum(axis=1)", a=a, d=d)["result"]

    pd.testing.assert_series_equal(result, timeseries(2.0, 24.0, 35.0, 41.0))


def test_abcde_needs_a_connected_input():
    with pytest.raises(ComponentInputValidationException, match="abcde"):
        main(formula="abcde.mean(axis=1)")


def test_values_which_are_not_numbers():
    with pytest.raises(ComponentInputValidationException) as exc_info:
        main(formula="a + b", a=timeseries(1.0), b=pd.Series(["no number"]))

    assert exc_info.value.extra_information["invalid_component_inputs"] == ["b"]


def with_metadata(series, inherited):
    """The series with metadata following the conventions, in their JSON form"""
    series.attrs = {
        "dataset_metadata": {
            "metric_key": "id",
            "single_metric": "level",
            "queried_metrics": ["level"],
            "ref_interval_start_timestamp": "2026-01-01T00:00:00+00:00",
            "ref_interval_end_timestamp": "2026-01-02T00:00:00+00:00",
            "ref_interval_type": "right_open",
            "ref_data_frequency": "1h",
            "default_timezone": "Europe/Berlin",
        },
        "metrics": [
            {
                "id": "level",
                "name": "Water level",
                "value_dimensions": [
                    {"column": "value", "unit": "m", "measurement": "level", "decimals": 1}
                ],
                "inherited": inherited,
            }
        ],
    }
    return series


PROPERTIES = {
    "max": 20.0,
    "min": -10.0,
    "upper limit": 15.0,
    "unit": "km",
    "description": "Plant North",
    "site": "North",
}


@pytest.mark.parametrize("attached", [False, True])
@pytest.mark.parametrize(
    ("formula", "expected"),
    [
        ("a > meta.a.max", [False, True, False]),
        ("a.where(a <= meta.a.max)", [12.34, np.nan, -20.0]),
        ("a.clip(lower=meta.a.min, upper=meta.a.max)", [12.34, 20.0, -10.0]),
        ('a.where(a <= meta.a["upper limit"])', [12.34, np.nan, -20.0]),
        ('a - meta.a["max"]', [-7.66, 10.0, -40.0]),
        ("a.round(meta.a.decimals)", [12.3, 30.0, -20.0]),
        ("a.resample(meta.a.data_frequency).sum()", [12.34, 30.0, -20.0]),
        ('a.resample("1D").agg(meta.a.default_aggregation_method.lower())', [22.34 / 3]),
        # the inputs keep their metadata for the functions of hdhelpers
        ('a > hdhelpers.metadata.get_series_info(a, "max")', [False, True, False]),
        ('a - hdhelpers.metadata.get_series_info(a, "upper limit")', [-2.66, 15.0, -35.0]),
        (
            'a.resample("1D").agg(hdhelpers.metadata.get_series_default_aggregation_method(a).lower())',
            [22.34 / 3],
        ),
        (
            (
                "a.reindex(pd.date_range(hdhelpers.metadata.get_queried_interval(a)[0],"
                " hdhelpers.metadata.get_queried_interval(a)[1], freq=meta.a.data_frequency,"
                ' inclusive="left"))'
            ),
            [12.34, 30.0, -20.0] + [np.nan] * 21,
        ),
    ],
)
def test_metadata_can_be_used(formula, expected, attached):
    a = with_metadata(timeseries(12.34, 30.0, -20.0), PROPERTIES)
    if attached:
        # like the runtime does for workflow inputs
        attach_metadata(a, "SERIES")

    result = main(formula=formula, a=a)["result"]

    np.testing.assert_allclose(result.to_numpy(dtype="float64"), expected)
    assert result.attrs == {}


def test_metadata_fields_are_looked_up_as_specified_by_the_conventions():
    a = with_metadata(timeseries(1.0), PROPERTIES)

    # fields of the conventions describing the timeseries itself are not inherited
    assert metadata_value(a, "unit") == "m"
    assert metadata_value(a, "description") is None
    assert metadata_value(a, "name") == "Water level"
    assert metadata_value(a, "site") == "North"
    # fallbacks to the dataset metadata
    assert metadata_value(a, "data_frequency") == "1h"
    assert metadata_value(a, "default_timezone") == "Europe/Berlin"


@pytest.mark.parametrize(
    ("formula", "invalid_input", "message_part"),
    [
        ("a > meta", "formula", "meta is followed by the input"),
        ("a > meta.x.max", "formula", "meta is followed by the input"),
        ('a > meta["a"].max', "formula", "meta is followed by the input"),
        ("a > meta.a", "formula", "meta.a is followed by the field"),
        ("a > meta.c.max", "c", "no timeseries connected to the input c"),
        (
            "a > meta.a.Max",
            "formula",
            (
                "The metadata of a contain no field Max. Available fields: column, data_frequency,"
                " decimals, default_aggregation_method, default_timezone, id, max, measurement,"
                " name, unit."
            ),
        ),
        ('a > meta.a["upper limit"]', "formula", "contain no field upper limit"),
        ("a > meta.b.max", "b", "The timeseries connected to the input b has no metadata"),
    ],
)
def test_metadata_errors_explain_what_to_change(formula, invalid_input, message_part):
    a = with_metadata(timeseries(1.0), {"max": 2.0})

    with pytest.raises(ComponentInputValidationException) as exc_info:
        main(formula=formula, a=a, b=timeseries(1.0))

    assert exc_info.value.extra_information["invalid_component_inputs"] == [invalid_input]
    assert message_part in str(exc_info.value)
