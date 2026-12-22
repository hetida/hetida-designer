"""Documentation for Flow Scheme Tile

# Flow Scheme Tile

## Description

Draws an animated tile of a water or wastewater plant, or of a network of plants, from a one-line
flow scheme like `C1 > 3*P > C2 > 2*O` and the current values of its elements. The scheme
describes arbitrary flows: elements in series and in parallel, splits, merges and cycles. Water
flows through the lines that carry water, and the impellers of running pumps turn.

The values are given directly or measured, see "Measurements" below. To get started, copy one
of the examples at the end of this documentation and change its scheme and data.

## Inputs

* **scheme** (*String*): The flow scheme, see "Scheme" below.
* **data** (*Any, optional*): JSON object with the values of the elements, like pump
  frequencies, tank levels, sensor values and inflows, or with the names of the metrics in
  **values** which measure them, see "Data" and "Measurements" below.
* **values** (*MultiTSFrame, optional*): Measurements of the metrics named in the data.
* **fallback_values** (*Any, optional*): JSON object of names of metrics and the values used
  if the metrics have none, e.g. `{"valve.open": true}`.
* **title** (*String, optional*): Title of the tile. Default: "Plant" or "Anlage" depending on
  the locale.
* **locale** (*String, optional*): A locale string like "de", "de-DE" or "en-US". If it starts
  with "de", texts and numbers are German, otherwise English. If not explicitly provided
  (null/None) the locale is inferred from the plot target settings.
* **target_timezone** (*String, optional*): Timezone in which the time of the measurements is
  shown, e.g. "Europe/Berlin". If not explicitly provided (null/None) it is inferred from the
  plot target settings, falling back to UTC.

## Outputs

* **tile** (*ANY*): The tile as self-contained HTML (`content_type: "text/html"`), which is
  rendered by the execution result view and the experimental dashboarding. It adapts to the
  available space.

## Scheme

At a glance:

```text
C1 > P1 > C2                water flows from the tank C1 through the pump P1 to the tank C2
C1 > (P1 | P2) > C2         two parallel branches
C1 > 3*P > C2               three pumps in parallel, P1 to P3
C1 > 8*P! > C2              eight pumps in parallel, drawn as one
C1 > P1 > C2; C2 > P2 > C1  further lines between the same elements
> P1 >                      inflow and outflow without name
C1 > P1:48:Hz:Lift pump     value, unit and label in the scheme
C2?shape=clarifier          a shape, here of a tank
C1.o > W1 > O2              further outlets of an element, here the overflow of a tank
@sludge C2.s > P3 > C1      something else than water in the lines
[Biology: C1 > C2]          a frame with a label
```

### Elements and operators

An element is written as its kind, a single letter, directly followed by an optional id, e.g.
`C1`, `P2` or `Pmain`. The same name means the same element everywhere in the scheme. An
element without id is a new element, which gets the lowest number not used so far, e.g.
`C > P > C` is `C1 > P1 > C2`. Later parts of the scheme can refer to it by this name.

Kinds of elements:

* `C`: container / tank
* `P`: pump
* `V`: valve
* `F`: filter
* `W`: overflow, a weir the water flows over, e.g. into a storm basin or a river
* `D`: separator, e.g. a thickener, decanter or centrifuge
* `G`: blower
* `R`: screen
* `S`: station, a plant as a whole like a pumping station, storm tank or tunnel, see "Stations"
  below
* `J`: junction, a point where lines meet
* `I`: inflow into the plant, also a lake or river
* `O`: outflow from the plant, also a lake or river
* `p`, `f`, `t`, `q`, `s`: sensors for pressure, flow, temperature, quality and others

Operators:

* `A > B`: Water flows from A to B.
* `(X | Y | Z)`: Parallel branches, each of them a chain like `V1 > P1`. The flow splits at
  the opening and merges at the closing parenthesis.
* `3*X`: Three parallel copies of X, e.g. `3*(V > P)` is `(V1 > P1 | V2 > P2 | V3 > P3)`.
* `3*X!`: Three parallel copies of X drawn as one, see "Repeated elements drawn once" below.
* `[Label: X]`: A frame with a label around X, see "Frames" below.
* `;`: Separates chains, all in one line.
* `> A` and `A >`: A chain starting or ending with `>` has an inflow or outflow without name.

`>` binds tighter than `|`, so only the parallel branches as a whole need parentheses. All ends
of a stage are connected to all starts of the next stage through one common junction, e.g.
`(P1 | P2) > (V1 | V2)` is a header fed by both pumps and feeding both valves. Lines leaving
from or arriving at the same element form one junction, too.

Thus with `P1 > V1; P1 > V2; P2 > V2` both pumps feed both valves. If P2 must only feed V2, a
junction keeps the lines apart: `P1 > V1; P1 > J1 > V2; P2 > V2`.

Arbitrary flows result from referring to elements by their names in further chains:
`C1 > 3*P; (P1 | P2) > V1 > C2; P3 > C3` lets two of the pumps feed C2 and the third one C3,
`C1 > P1 > C2 > P2 > C1` is a cycle. Note that a misspelled name creates a new element, which
shows up in the diagram with its name.

An element can have a value, a unit and a label in the scheme, used like the `value`, `unit`
and `label` in the data (see below), unless the data has them for the element:

* After colons, in this order: `P1:48:Hz:Pumpe 1`. Fields can be left out at the end or left
  empty, e.g. `P1:48`, `V:false`, `3*P:50`, `C1::m` or `P1:::Pumpe 1`.
* As query parameters after a `?`: `P1?value=48&unit=Hz&label=Pumpe 1`.
* Both combined, e.g. `P1:48:Hz?label=Pumpe 1`, the query parameters taking precedence.
* Query parameters can also have a `shape`, see "Shapes" below: `C1?shape=clarifier`.

The value is a number, true or false. Units and labels can contain spaces. The characters
`> | ( ) ; ]` and, in query parameters, `& =` are written percent encoded like in URLs, e.g.
`%28` and `%29` for parentheses. An empty query parameter like `unit=` means an empty unit or
label, e.g. to hide the default unit of a sensor.

### Further outlets and inlets

Besides the inlet and outlet of every element, some have further connections, written after
their name and a dot. They are used like elements at the start or end of a chain:

* Tanks: `C1.o` overflow at the top, `C1.s` sludge or other outlet at the bottom, `C1.g` gas
  outlet at the top, `C1.a` inlet for air or gas at the bottom, like in `G1 > C1.a`.
* Filters: `F1.s` sludge or backwash water. The filtrate leaves by `F1`.
* Separators: `D1.l` liquid. The solids leave by `D1`.
* Stations: `S1.o` overflow.

E.g. `C1 > P1 > O1; C1.s > P2 > O2` is a clarifier with its effluent and its sludge. An overflow
is dry unless its data says that it overflows, see `C1.o` in "Data". The other outlets carry
what is in their element. Air blown into a tank doesn't count as its inflow.

### What flows in the lines

Lines carry water unless a chain starts with another type: `@sludge`, `@air`, `@gas` or
`@chemical`, e.g. `@sludge C1.s > P1 > C2`. It applies to all lines of the chain, including the
branches in its parentheses unless these start with a type of their own, like in
`(I1 | @chemical I2) > C1`. Where lines of different types meet, they carry water from there on.
Lines of these types have colors of their own, and a thin line in this color while nothing
flows. A tank has the color of its inflow.

### Repeated elements drawn once

With an exclamation mark behind them, repeated elements like `8*P!` or `3*(V > P)!` are drawn as
one, with their number before the label and outlines of the others behind larger symbols. This
keeps large plants readable. The elements still have their own names, e.g. `P1` to `P8`, for
their data and for later parts of the scheme, and water flows as if they were drawn on their own.
A value, unit and label follow the exclamation mark, e.g. `8*P!?label=Lift pump`. The symbol
shows:

* how many of the elements are in operation, if their data says so, and how many are faulty,
  e.g. "4 of 5, 1 fault"
* the total of the flows of inflows, outflows and flow sensors, "–" if one is missing
* the lowest and the highest fill of tanks and stations, which are filled to the mean, and value
  of sensors
* if all tanks show the same of their `details`, its range instead of the one of the fills
* in its tooltip all elements with their data, by their labels if all of them have different
  ones, otherwise by their ids

It is red if one of the elements is faulty.

A diagram can have up to 200 elements, with repeated elements drawn once counting as one.

### Frames

`[Biology: C1 > C2]` is used like `(C1 > C2)` and draws a frame with the label "Biology" around
its elements. Colons and the characters mentioned above are percent encoded in the label.
Further chains in the frame, e.g. for the sludge, are separated by `;` like in
`I1 > [Biology: C1 > C2; @sludge C2.s > P1 > C1] > O1`. Only the first one is connected to what
is before and after the frame.

Frames can be within each other. An element can't be in two frames next to each other.

### Shapes

* Tanks: `basin` (open), `clarifier`, `digester`, `gas_holder`, `silo` and `tunnel`. Without
  shape they are rectangular, and can be `open_top` or `elevated`, see "Data".
* Valves: `check` for a check valve.

### Stations

An overview of a catchment or a network shows whole plants as one element each, e.g.
`(S1 | S2) > S3 > O1; S1.o > W1 > O2` for two pumping stations delivering to a third one, the
first one with an overflow. A station is drawn as a card with

* its label,
* its `state` with a point, which is green if it is running and red for a fault,
* its `level`, if it has one, as text and gauge,
* the first four of its `details`, e.g. the number of running pumps or the delivery.

Only what is in the data is shown. Texts too long for the card are shortened. Its tooltip has
all of them completely.

## Data

A JSON object with the ids of the elements as keys. Each element can have a `value`, which
stands for its most relevant property, a `unit`, a `label`, which is shown instead of its id,
and the following keys, all optional:

* `C`: `level` (the value), `min` (default 0), `max` (default 100), `decimals`, `open_top` and
  `elevated` (true or false), or a `shape`. The tank is filled up to
  (level - min) / (max - min), so that levels like meters above sea level work with min and max
  in the same unit. The level is shown with the unit in its tooltip. A tank without `level` in
  the data shows the first of its `details` instead, e.g. the oxygen of an aeration tank:
  `{"details": {"Oxygen": {"value": 1.9, "unit": "mg/l"}}}`. With the name of a detail as
  `show`, e.g. `"show": "Oxygen"`, a tank shows this one also if it has a level, up to which it
  is still filled. The level is in the tooltip then. Tanks can also have equipment:
  * `mixers`: their number, at most 8, or a list which says for each of them whether it is
    running, e.g. `[true, false]`
  * `aeration`, `scraper` and `heating`: whether they are running. Without `aeration` in the
    data, a tank is aerated while air flows into `C1.a`.

  All of them are running if they are true or a number greater than 0, e.g. a frequency.
* `P`: `frequency` in Hz (the value), `speed` in revolutions per minute or `running` (the value
  if it is true or false). A unit replaces Hz or revolutions per minute in the text of the
  pump. With the unit "%" the frequency or speed is relative to the nominal one.
* `G`: like `P`.
* `V`: `open` (the value), true or false, or a number which is open if greater than 0,
  `decimals` and `shape`.
* `F`, `D` and `R`: `active` (the value), whether they are in operation, true or false, or a
  number which is in operation if greater than 0, and `decimals`.
* `W`: `flow` (the value), `active` (the value if it is true or false), `level` and `crest`, and
  `decimals`. It overflows if it is active, otherwise if the flow is greater than 0, otherwise
  if the level reaches the crest. Without these data it doesn't overflow and shows "no data".

  With `level` and `crest` it also shows the overflow height, i.e. how far the water is above or
  below the crest, e.g. "0.12 m above crest", and both levels in its tooltip. Without `level`
  the one of the tank or station directly in front of it counts, like C1 in `C1 > W1` or
  `C1.o > W1`. With a flow, `unit` is the unit of the flow and `level_unit` the one of the
  levels.
* `S`: `level` (the value) with `min`, `max` and `decimals` like for `C`, and `active`, whether
  water leaves the station: true or false, or a number which is greater than 0 then, e.g. its
  delivery or the number of its running pumps. Without `active` its `state` decides.
* `C1.o` and `S1.o`, i.e. an overflow of a tank or station: like `W`, with its texts in the
  tooltip of the tank or station. If it only leads to elements `W`, these decide, and it needs
  no data.
* `C1.s`, `C1.g`, `F1.s` and `D1.l`: `flow` (the value) or `active` (the value if it is true or
  false), and `decimals`. They are only needed to stop the flow or to show a value, which is in
  the tooltip of the element, like that of an overflow.
* `J`: the value is shown at the junction, with `decimals`. With `bands` (true or false) the
  lines leading from the junction are bands as thick as their shares of the total flow. The
  flows are those of the outflows, flow sensors and overflows the lines lead to, which must have
  the same unit and show their shares in %, unless one of the flows is missing. The lines
  mustn't join others before.
* `I` and `O`: `flow` (the value) and `decimals`. With a `level` instead of the flow, they are
  drawn as a lake or river with its water level.
* sensors: the measured value and `decimals`. The unit defaults to "bar" for pressure and "°C"
  for temperature sensors.

Levels show up to two decimals without `decimals`, as small differences matter for levels like
413.45 m above sea level. Other numbers have fewer decimals the larger they are.

Elements of all kinds can have:

* `state`: their operating state, one of "running", "standby", "off", "fault",
  "maintenance" and "out_of_service". A fault is shown in red, maintenance and being out of
  service in grey, and these three are shown instead of the text of the element, which moves
  to its tooltip. Maintenance and being out of service stop the water. A pump without
  frequency, speed or running state runs if its state is "running". Otherwise the state is
  only shown in the tooltip.
* `details`: further values shown in the tooltip (for stations and some tanks also in their
  symbol, see `C` and `S`), as a JSON object of names and values, e.g.
  `{"Power": "21.4 kW", "Starts today": 12}`. Instead of a value there can be a JSON object
  with a `value` and optionally its `unit` and `decimals`, e.g. `{"Power": {"value": 21.4,
  "unit": "kW"}}`.

The data can also have a `_headline`, which replaces the total inflow shown by default:

* `elements` (required): the ids of the elements whose values are summed, e.g. the flows of
  two pressure mains. They must have the same unit. If one of the values is missing, the
  headline shows "no data", as the sum of the others would mislead.
* `label`: the text next to the value, e.g. "Delivery".
* `range`: `[lower, upper]` of the normal range, each a number or null for an open side. A
  badge next to the value shows whether it is in the range, below or above.
* `decimals`: of the value, otherwise depending on its size.

Valves, filters, separators and screens with a unit show their value, if it is a number, e.g. an
opening of 60 % with `{"open": 60, "unit": "%", "decimals": 0}`.
The respective property takes precedence over the `value`, e.g. `{"frequency": 50, "value":
48}` is 50 Hz. Instead of an object, an element can have just its value, e.g. `"P1": 48.5`.
Example: `{"C1": {"label": "Hochbehälter", "value": 3.4, "max": 5}, "P1": 48.5, "V2": false}`.
Values can be null for "no data", while a unit or label null counts as not given. Unknown ids
and keys are rejected, so that typos don't go unnoticed.

## Measurements

With the input **values**, the value and each property of an element in the data that is a
number, true or false, or a `state` can be the name of a metric instead, e.g.
`{"P1": "station.p1.speed", "C1": {"level": "station.well.level", "max": 5}}`. This also applies
to each of the `mixers` in a list, but not to `min`, `max` and `decimals`. In the `details` it is
the `value` of a JSON object, e.g. `{"Power": {"value": "station.p1.power", "unit": "kW"}}`,
while other texts are shown as they are.

**Time**: The tile shows the values at one time, which is given below the headline. It is the
last timestamp at which all metrics of measured numbers (`level`, `frequency`, `speed`, `flow`
and the values of sensors and junctions) have a value, so values of different times are never
mixed. Metrics not occurring in the values at all don't count. If the metrics have no timestamp
in common, it is their latest one.

**States**: Metrics of `state`, `running`, `open`, `active` and `crest`, of the equipment of
tanks, and of the values of valves and filters, are often only written when they change. They
have their last value at or before this time. The measurements must reach back far enough to
contain it. This also holds for metrics in `details`. If their value is older than the time of
the tile, its time is shown as well.

**Codes of states**: `_states` in the data says which state the codes of measured states mean,
e.g. `{"10": "standby", "20": "running", "90": "fault", "15": null}`. Codes are written as text,
whole numbers without decimals, true and false as "true" and "false". A code meaning null needs
no attention. If a state has no value or a code that isn't listed, the element looks like one
without state, and its tooltip shows the missing value or the code, as it could be faulty.

If codes don't mean the same everywhere, `_states` can have a mapping of its own for a kind of
elements or an element, e.g. `{"10": "standby", "90": "fault", "V": {"90": null}, "P7": {"1":
"running"}}`. Only the most specific mapping applies to an element: its own, else the one of
its kind, else the general one. So here the code 10 has no meaning for valves.

**No value**: A metric without a value at the time shown has its value from
**fallback_values**, otherwise it is "no data".

**Units and decimals** come from the metadata of the metrics unless the data or, for the unit,
the scheme has them.

## Details

**Water flow**: Water comes from inflows, tanks and lines starting without inflow. Elements let
water pass unless their data says otherwise: A pump lets water pass while it is running, a valve
unless it is closed, a filter while it is in operation, inflows and outflows unless their flow
is 0, and no element in maintenance or out of service. An overflow only lets water pass while
it overflows. Water flows on a line if it
comes from a source through elements letting it pass, and can go on through such elements to an
outflow, a tank or an open end. A tank with level 0 only passes on what flows into it.

**Stations**: Water leaves a station while `active` says so. Without `active` it does unless the
state is "standby" or "off". This includes a fault, as a station with a faulty pump can still
deliver. Without `active` and `state`, a station is like a tank if it has a level, otherwise it
passes on what flows into it. In maintenance or out of service neither water enters nor leaves
it. Its overflow only depends on the data of `S1.o`.

**Overflows**: Like a valve, an overflow is filled while it holds the water back and white while
water flows over it. Without data it is grey. Put an overflow on every line that only carries
water while something overflows, e.g. `C1 > W1 > O2` for an emergency overflow of the wet well
C1, as tanks with water supply all their lines.

**Pumps**: The impeller of a pump with frequency or speed greater than 0 turns once per second
at 50 Hz, 1500 revolutions per minute or 100 %, proportionally slower or faster otherwise, at
most four times per second. A pump with frequency, speed or running state 0 is shown as
standby. The subtitle shows how many pumps are running.

**Headline**: Without `_headline` in the data, the headline shows the total flow of the inflows
of water with a flow value, if they all have the same unit.

**Layout**: The elements are placed in columns from left to right in the direction of the flow,
from top to bottom in the order of the scheme where possible. Lines closing a cycle return below
the diagram. Lines leading to or from the same junction share one line where they pass other
elements. Lines crossing each other without being connected are drawn with a gap. Elements that
don't belong to a frame are above or below it, while lines can pass it.

## Examples

Each example is a complete input, which can be saved as a file and uploaded with
"Upload JSON Data" in the execution dialog.

Two tanks with three pumps in between, of which two are running, and two outflows:

```json
{
  "scheme": "C1 > 3*P > C2 > 2*O",
  "data": {
    "C1": {"label": "Saugbehälter", "level": 3.4, "max": 5, "open_top": true},
    "P1": 48.1,
    "P2": 44.3,
    "P3": 0,
    "C2": {"label": "Hochbehälter", "level": 3.1, "max": 4.5, "elevated": true},
    "O1": {"label": "Zone Nord", "flow": 212, "unit": "l/s"},
    "O2": {"label": "Zone Süd", "flow": 168, "unit": "l/s"}
  },
  "title": "Pumpwerk West",
  "locale": "de"
}
```

A water works with two wells, three filters, a booster with two pumps and a closed bypass
valve, and a return line from the clean water tank to the raw water tank, whose pump is off:

```json
{
  "scheme": "(I1 > P1 | I2 > P2) > C1 > 3*F > C2 > (P3 | P4 | V1) > p1 > C3 > 3*O; C2 > P5 > C1",
  "data": {
    "I1": {"label": "Brunnen 1", "flow": 62, "unit": "m³/h"},
    "I2": {"label": "Brunnen 2", "flow": 48, "unit": "m³/h"},
    "P1": 50,
    "P2": 46,
    "C1": {"label": "Rohwasser", "level": 55},
    "C2": {"label": "Reinwasser", "level": 80},
    "P3": 47,
    "P4": 0,
    "V1": {"label": "Bypass", "open": false},
    "p1": 5.1,
    "C3": {"label": "Hochbehälter", "level": 64, "elevated": true},
    "O1": {"label": "Nord", "flow": 41, "unit": "m³/h"},
    "O2": {"label": "Mitte", "flow": 37, "unit": "m³/h"},
    "O3": {"label": "Süd", "flow": 29, "unit": "m³/h"},
    "P5": {"label": "Rückführung", "running": false}
  },
  "title": "Wasserwerk Nord",
  "locale": "de"
}
```

An inflow split into three pump lines, of which the first one and the line through tank C1 are
joined behind the valve V9, while the line through tank C2 ends there. The values, labels and
the opening of the valve in % are given in the scheme, the data switches off pump P4:

```json
{
  "scheme": "> (P1:45 | P2:50 > (P3:40 > C1:40::Tank A | P4:40 > C2:20::Tank B)); (P1 | C1) > V9:60:%?label=Gate valve >",
  "data": {"P4": 0},
  "title": "Joining lines",
  "locale": "en"
}
```

A sewage pumping station with a faulty pump and an emergency overflow to a brook, which doesn't
overflow. The level of the wet well is given in meters above sea level, the speed of the
running pump in %, and the headline shows the delivered flow with its normal range:

```json
{
  "scheme": "I1 > C1 > (P1 | P2) > f1 > O1; C1 > W1 > O2",
  "data": {
    "I1": {"label": "Inflow"},
    "C1": {"label": "Wet well", "level": 411.95, "min": 410.2, "max": 414.2, "unit": "m a.s.l.", "open_top": true},
    "P1": {"value": 63, "unit": "%", "details": {"Power": "21.4 kW", "Starts today": 12}},
    "P2": {"value": 0, "state": "fault"},
    "f1": {"label": "Delivery", "value": 182, "unit": "l/s"},
    "O1": {"label": "Pressure main"},
    "W1": {"label": "Emergency overflow", "flow": 0, "unit": "l/s"},
    "O2": {"label": "Brook"},
    "_headline": {"elements": ["f1"], "label": "Delivery", "range": [50, 400]}
  },
  "title": "Brook Lane pumping station",
  "locale": "en"
}
```

A clarifier whose sludge partly returns to the aeration, while the excess sludge is digested. The
aeration gets air from a blower, the gas of the digester goes to a gas holder:

```json
{
  "scheme": "I1 > C1 > C2?shape=clarifier > O1; @air G1 > C1.a; @sludge C2.s > (P1 > C1 | P2 > C3?shape=digester > O2); @gas C3.g > C4?shape=gas_holder > O3",
  "data": {
    "I1": {"label": "Inflow", "flow": 120, "unit": "l/s"},
    "C1": {"label": "Aeration", "level": 85, "open_top": true, "details": {"Oxygen": {"value": 1.9, "unit": "mg/l", "decimals": 1}}, "show": "Oxygen"},
    "G1": {"label": "Blower", "value": 72, "unit": "%"},
    "C2": {"label": "Clarifier", "level": 90},
    "O1": {"label": "River"},
    "P1": {"label": "Return sludge", "value": 40},
    "P2": {"label": "Excess sludge", "value": 0},
    "C3": {"label": "Digester", "level": 80},
    "O2": {"label": "Dewatering", "flow": 0, "unit": "m³/h"},
    "C3.g": {"flow": 45, "unit": "m³/h"},
    "C4": {"label": "Gas holder", "level": 55},
    "O3": {"label": "CHP"}
  },
  "title": "Westfield treatment plant",
  "locale": "en"
}
```

A larger treatment plant with one symbol for all units of a stage, frames around its parts and
the equipment of its tanks. One of the aeration tanks is out of service, one of the return
sludge pumps faulty:

```json
{
  "scheme": "I1 > [Mechanical: 2*R!?label=Screen > 2*C!?label=Primary clarifier&shape=clarifier] > [Biology: C3 > 3*C!?label=Aeration > C7?shape=clarifier] > O1; @sludge C7.s > 3*P!?label=Return sludge > C3",
  "data": {
    "I1": {"label": "Inflow", "flow": 505, "unit": "l/s"},
    "R1": true,
    "R2": false,
    "C1": {"level": 91, "scraper": true},
    "C2": {"level": 88, "scraper": true},
    "C3": {"label": "Anoxic tank", "level": 85, "mixers": [true, true, false]},
    "C4": {"level": 82, "aeration": true},
    "C5": {"level": 84, "aeration": true},
    "C6": {"level": 0, "state": "out_of_service"},
    "C7": {"label": "Secondary clarifier", "level": 90, "scraper": true},
    "O1": {"label": "River"},
    "P1": 42,
    "P2": 38,
    "P3": {"value": 0, "state": "fault"}
  },
  "title": "Westfield treatment plant",
  "locale": "en"
}
```

The distribution of a flow to three zones as bands:

```json
{
  "scheme": "I1 > J1 > (O1 | O2 | O3)",
  "data": {
    "I1": {"label": "Network feed", "flow": 1284, "unit": "m³/h"},
    "J1": {"bands": true},
    "O1": {"label": "North", "flow": 512, "unit": "m³/h"},
    "O2": {"label": "Centre", "flow": 438, "unit": "m³/h"},
    "O3": {"label": "South", "flow": 334, "unit": "m³/h"}
  },
  "title": "Distribution",
  "locale": "en"
}
```

An overview of a catchment. Two pumping stations deliver to a third one, which is faulty but still
delivers with one of its pumps. The second one is in standby, so its line is dry. The first one
has an overflow to a lake, whose water level is shown:

```json
{
  "scheme": "(S1 | S2) > S3 > O1; S1.o > W1 > O2",
  "data": {
    "S1": {"label": "Mill Lane", "state": "running", "level": 1.32, "max": 3, "unit": "m", "details": {"Pumps running": "1 of 2", "Delivery": {"value": 64, "unit": "l/s"}}},
    "S2": {"label": "Harbour", "state": "standby", "level": 0.45, "max": 3, "unit": "m", "details": {"Pumps running": "0 of 2"}},
    "S3": {"label": "Station Road", "state": "fault", "level": 2.1, "max": 4, "unit": "m", "details": {"Pumps running": "1 of 3", "Delivery": {"value": 71, "unit": "l/s"}}},
    "W1": {"label": "Overflow", "active": false},
    "O1": {"label": "Westfield plant"},
    "O2": {"label": "Lake Merrow", "level": 413.45, "unit": "m a.s.l."},
    "_headline": {"elements": ["O2"], "label": "Lake level", "decimals": 2}
  },
  "title": "Catchment",
  "locale": "en"
}
```

A pumping station with measured values. The delivery lacks its value at 09:10, so the values of
09:05 are shown. The states of the pumps are only written when they change: P2 is faulty since
the evening before, while P1 starts after 09:05 and is still shown as standby:

```json
{
  "scheme": "C1 > (P1 | P2) > f1 > O1",
  "data": {
    "C1": {"label": "Wet well", "level": "brook.level", "max": 3, "unit": "m"},
    "P1": {"frequency": "brook.p1.frequency", "state": "brook.p1.state"},
    "P2": {"frequency": "brook.p2.frequency", "state": "brook.p2.state"},
    "f1": {"label": "Delivery", "value": "brook.flow", "unit": "l/s"},
    "_headline": {"elements": ["f1"], "label": "Delivery"},
    "_states": {"10": "standby", "20": "running", "90": "fault"}
  },
  "values": [
    {"timestamp": "2026-11-30T17:40:02Z", "metric": "brook.p2.state", "value": 90},
    {"timestamp": "2026-12-01T08:41:10Z", "metric": "brook.p1.state", "value": 10},
    {"timestamp": "2026-12-01T09:05:00Z", "metric": "brook.level", "value": 1.35},
    {"timestamp": "2026-12-01T09:05:00Z", "metric": "brook.p1.frequency", "value": 0},
    {"timestamp": "2026-12-01T09:05:00Z", "metric": "brook.p2.frequency", "value": 0},
    {"timestamp": "2026-12-01T09:05:00Z", "metric": "brook.flow", "value": 0},
    {"timestamp": "2026-12-01T09:07:31Z", "metric": "brook.p1.state", "value": 20},
    {"timestamp": "2026-12-01T09:10:00Z", "metric": "brook.level", "value": 1.21},
    {"timestamp": "2026-12-01T09:10:00Z", "metric": "brook.p1.frequency", "value": 44},
    {"timestamp": "2026-12-01T09:10:00Z", "metric": "brook.p2.frequency", "value": 0}
  ],
  "fallback_values": null,
  "title": "Brook Lane pumping station",
  "locale": "en",
  "target_timezone": "Europe/Berlin"
}
```
"""

import html
import json
import math
import re
from collections import defaultdict
from dataclasses import dataclass, field
from itertools import combinations, permutations
from string import Template
from urllib.parse import unquote

import numpy as np
import pandas as pd
from hdhelpers import get_locale, modify_timezone, resolve_color
from hdhelpers.metadata import read_metadata
from scipy.optimize import linprog
from scipy.sparse import coo_array

from hdutils import ComponentInputValidationException

TEXTS = {
    "en": {
        "title": "Plant",
        "pumps_running": "<b>{running} of {total}</b> {pumps} running",
        "pump": "pump",
        "pumps": "pumps",
        "running": "running",
        "standby": "standby",
        "speed_unit": "rpm",
        "valve_open": "open",
        "valve_closed": "closed",
        "no_data": "no data",
        "filter_active": "in operation",
        "filter_inactive": "out of operation",
        "percent": "{value}%",
        "inflow": "inflow",
        "overflowing": "overflowing",
        "not_overflowing": "no overflow",
        "level": "level",
        "crest": "crest",
        "above_crest": "{} above crest",
        "below_crest": "{} below crest",
        "off": "off",
        "fault": "fault",
        "maintenance": "maintenance",
        "out_of_service": "out of service",
        "yes": "yes",
        "no": "no",
        "in_range": "in range",
        "below_range": "below range",
        "above_range": "above range",
        "state": "state",
        "as_of": "as of {timestamp}",
        "no_measurements": "no measurements",
        "count": "{count} of {total}",
        "mixers": "mixers",
        "aeration": "aeration",
        "scraper": "scraper",
        "heating": "heating",
        "faults": "faults",
        "blower": "blower",
        "blowers": "blowers",
        "outlet_o": "overflow",
        "outlet_s": "sludge outlet",
        "outlet_g": "gas outlet",
        "outlet_l": "liquid outlet",
    },
    "de": {
        "title": "Anlage",
        "pumps_running": "<b>{running} von {total}</b> {pumps} in Betrieb",
        "pump": "Pumpe",
        "pumps": "Pumpen",
        "running": "in Betrieb",
        "standby": "Reserve",
        "speed_unit": "1/min",
        "valve_open": "offen",
        "valve_closed": "geschlossen",
        "no_data": "keine Daten",
        "filter_active": "in Betrieb",
        "filter_inactive": "außer Betrieb",
        "percent": "{value} %",
        "inflow": "Zufluss",
        "overflowing": "Überlauf",
        "not_overflowing": "kein Überlauf",
        "level": "Niveau",
        "crest": "Überfallkante",
        "above_crest": "{} über der Kante",
        "below_crest": "{} unter der Kante",
        "off": "aus",
        "fault": "Störung",
        "maintenance": "Wartung",
        "out_of_service": "außer Betrieb",
        "yes": "ja",
        "no": "nein",
        "in_range": "im Bereich",
        "below_range": "unter Bereich",
        "above_range": "über Bereich",
        "state": "Zustand",
        "as_of": "Stand {timestamp}",
        "no_measurements": "keine Messwerte",
        "count": "{count} von {total}",
        "mixers": "Rührwerke",
        "aeration": "Belüftung",
        "scraper": "Räumer",
        "heating": "Heizung",
        "faults": "Störungen",
        "blower": "Gebläse",
        "blowers": "Gebläse",
        "outlet_o": "Überlauf",
        "outlet_s": "Schlammabzug",
        "outlet_g": "Gasabzug",
        "outlet_l": "Flüssigkeitsablauf",
    },
}

TIMESTAMP_FORMATS = {"en": "%Y-%m-%d %H:%M", "de": "%d.%m.%Y %H:%M"}
TIME_FORMAT = "%H:%M"  # on the day of the time shown

NO_DATA = "–"


def mix(color, other_color, share):
    """Mix of two hex colors, keeping the given share of the first one"""
    rgb = [int(color[position : position + 2], 16) for position in (1, 3, 5)]
    other_rgb = [int(other_color[position : position + 2], 16) for position in (1, 3, 5)]
    return "#" + "".join(
        f"{round(share * value + (1 - share) * other_value):02x}"
        for value, other_value in zip(rgb, other_rgb, strict=True)
    )


# hetida platform colors. Only the grey tones are mixed, all other colors are used as they are.
BACKGROUND_COLOR = "#ffffff"
TEXT_COLOR = resolve_color("ki.contrast")
SECONDARY_TEXT_COLOR = mix(resolve_color("ki.shade"), resolve_color("ki.contrast"), 0.5)
MUTED_TEXT_COLOR = resolve_color("ki.shade")
IDLE_COLOR = mix(resolve_color("ki.shade"), BACKGROUND_COLOR, 0.4)
WATER_COLOR = resolve_color("ki.blue")
TANK_COLOR = resolve_color("ki.shade")
# Of the lines by what flows in them, and of the contents of tanks. Air is drawn as a light line
# between grey ones, as it would hardly be visible otherwise.
MEDIUM_COLORS = {
    "water": WATER_COLOR,
    "sludge": SECONDARY_TEXT_COLOR,
    "air": MUTED_TEXT_COLOR,
    "gas": resolve_color("ki.yellow"),
    "chemical": resolve_color("ki.purple"),
}
AIR_LINE_COLOR = resolve_color("ki.light")
FRAME_COLOR = resolve_color("ki.light")
FAULT_COLOR = resolve_color("ki.red")
STATUS_COLORS = {  # of the range badge of the headline
    "in_range": resolve_color("ki.green"),
    "below_range": resolve_color("ki.red"),
    "above_range": resolve_color("ki.red"),
    "no_data": MUTED_TEXT_COLOR,
}

# of the point next to the operating state of a station
STATE_COLORS = {
    "running": resolve_color("ki.green"),
    "standby": MUTED_TEXT_COLOR,
    "fault": FAULT_COLOR,
}

# Impeller rotation: one turn per second at nominal frequency / speed
NOMINAL_FREQUENCY = 50  # Hz
NOMINAL_SPEED = 1500  # revolutions per minute
NOMINAL_PERCENT = 100  # of the frequency or speed given with the unit "%"
MIN_SECONDS_PER_TURN = 0.25

# Layout (svg user units). All lines start on a grid of the length of the dash pattern of the
# flowing water (see .hd-flow), so that the dashes of adjacent lines continue each other.
GRID = 20
MARGIN = 20
PIPE_WIDTH = 10
CASING_WIDTH = 4  # gap on both sides of a line crossing another one
PUMP_RADIUS = 20
LABEL_ROW_HEIGHT = 18  # of texts below each other in a tank
TANK_WIDTH = 100
TANK_HEIGHT = 140  # of a tank on the line, which enters it 20 above its bottom
ELEVATED_TANK_HEIGHT = 140
MIN_STATION_WIDTH = 120
MAX_STATION_WIDTH = 300  # longer texts are shortened
MAX_STATION_FIGURES = 4  # from the details, all of them are in the tooltip
STATION_ROW_HEIGHT = 20
STATION_PADDING = 14
GAUGE_WIDTH = 12  # of the level of a station
LAKE_WIDTH = 60
ELEVATED_TANK_LIFT = 60  # bottom of an elevated tank above the line
INLET_DEPTH = 40  # inlet of an elevated tank below its top
ARROW_LENGTH = 20
LABEL_FONT_SIZE = 15
STRONG_FONT_SIZE = 17
FONT_SIZES = {  # of the label classes in TILE_TEMPLATE
    "hd-label": LABEL_FONT_SIZE,
    "hd-label--strong": STRONG_FONT_SIZE,
    "hd-label--inside": LABEL_FONT_SIZE,
    "hd-label--fault": LABEL_FONT_SIZE,
    "hd-label--contents": LABEL_FONT_SIZE,
    "hd-label--frame": LABEL_FONT_SIZE,
}
CHAR_WIDTH_FACTOR = 0.6  # rough width of a character relative to the font size
# more precisely for texts which must fit into a space, by kinds of characters
NARROW_CHARACTERS, NARROW_WIDTH_FACTOR = frozenset("fijlrtI .,:;!|'()[]/-·"), 0.36
WIDE_CHARACTERS, WIDE_WIDTH_FACTOR = frozenset("mwMW%@"), 0.92
CAPITAL_WIDTH_FACTOR = 0.74
DIAGRAM_PADDING = 4  # around the drawn parts of the diagram
STACK_SHIFT = 5  # between the outlines of the elements of a compact repetition
BAND_HEIGHT = 40  # of all bands behind a junction together, for each of them
BAND_GAP = 8 * GRID  # between the junction and the elements behind it
BAND_SEPARATOR = 2
FRAME_LABEL_HEIGHT = 30  # above the elements of a frame
FRAME_PADDING = 10  # below them
FRAME_INSET = 5  # of the sides of a frame from those of its columns or the frame around it
STAY_WEIGHT = 0.001  # of the heights of the items, relative to straight lines between them
ORDER_SWEEPS = 8  # of reordering the columns to reduce crossings
POSITION_SWEEPS = 30  # of moving the items of the columns towards their neighbors
LINE_WEIGHT = 2  # lines passing a column keep their height more than elements
PORT_WEIGHT = 0.1  # lines and elements at ports give way to the lines through the elements
JUNCTION_PULL = 0.05  # of items connected via a junction, relative to a single line
MAX_PERMUTED_TRACKS = 7  # vertical lines in a gap, whose order is optimized exhaustively
TRACK_SHARING_GAP = 3 * GRID  # between vertical lines one above the other on the same track
MAX_MOVES = 50  # of items to separate lines of unrelated items
TOUCH_COST = 1000  # of a line touching another one, which looks like a connection

TILE_TEMPLATE = Template("""<style>
  html, body { height: 100%; margin: 0; padding: 0; background: $background_color; }
  /*
   * The texts have fixed heights, so that the height left for the diagram is known. It
   * determines the width of the tile: the diagram fills the frame in width or height, and the
   * texts start right above it.
   */
  .hd-tile {
    --hd-padding-x: 3vmin;
    --hd-padding-y: 2vmin;
    --hd-gap: 1.5vmin;
    --hd-title-size: clamp(12px, 4.2vmin, 24px);
    --hd-value-size: clamp(32px, 16vmin, 112px);
    --hd-subtitle-size: clamp(12px, 3.8vmin, 21px);
    --hd-diagram-height: max(0px, calc(100vh - 2 * var(--hd-padding-y) - ($header_height)));
    box-sizing: border-box;
    width: clamp(
      min(100%, 240px),
      calc(var(--hd-diagram-height) * $diagram_aspect_ratio + 2 * var(--hd-padding-x)),
      100%
    );
    margin: 0 auto;
    padding: var(--hd-padding-y) var(--hd-padding-x);
    overflow: hidden;
    font-family: Roboto, "Helvetica Neue", Arial, sans-serif;
    color: $text_color;
    background: $background_color;
  }
  .hd-tile__title, .hd-tile__subtitle {
    line-height: 1.3;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .hd-tile__title { height: calc(1.3 * var(--hd-title-size)); font-size: var(--hd-title-size); }
  .hd-tile__kpi {
    height: var(--hd-value-size);
    margin-top: var(--hd-gap);
    font-size: var(--hd-value-size);
    line-height: 1;
    white-space: nowrap;
  }
  .hd-tile__value { font-weight: 600; letter-spacing: -0.02em; }
  .hd-tile__unit {
    margin-left: 0.3em;
    font-size: clamp(14px, 5.2vmin, 32px);
    color: $secondary_text_color;
  }
  .hd-tile__caption {
    margin-left: 0.5em;
    font-size: var(--hd-subtitle-size);
    color: $secondary_text_color;
  }
  .hd-tile__subtitle {
    height: calc(1.3 * var(--hd-subtitle-size));
    margin-top: var(--hd-gap);
    font-size: var(--hd-subtitle-size);
    color: $secondary_text_color;
  }
  .hd-tile__subtitle b { font-weight: 600; color: $text_color; }
  .hd-tile__diagram {
    display: block;
    width: 100%;
    height: auto;
    aspect-ratio: $diagram_width / $diagram_height;
    max-height: var(--hd-diagram-height);
    margin-top: var(--hd-gap);
    /* labels slightly wider than estimated aren't cut */
    overflow: visible;
  }
  .hd-label { font-size: 15px; fill: $muted_text_color; }
  .hd-label--strong { font-size: 17px; font-weight: 600; fill: $text_color; }
  .hd-label--inside { font-size: 15px; fill: $text_color; }
  .hd-flow {
    fill: none;
    stroke: $background_color;
    stroke-width: 3;
    stroke-dasharray: 12 8;
    animation: hd-flow 0.6s linear infinite;
  }
  .hd-impeller { animation: hd-turn 1s linear infinite; }
  @keyframes hd-flow { to { stroke-dashoffset: -20; } }
  @keyframes hd-turn { to { transform: rotate(360deg); } }
$optional_styles</style>
<div class="hd-tile">
  $header
  $diagram
</div>
""")

# Styles of parts not every tile has, included only when used
OPTIONAL_STYLES = {
    "badge": Template("""  .hd-tile__badge {
    display: inline-flex;
    align-items: center;
    gap: 0.5em;
    margin-left: 0.8em;
    padding: 0.35em 0.9em;
    border: 1px solid var(--hd-status-color);
    border-radius: 999px;
    font-size: clamp(11px, 3.4vmin, 18px);
    font-weight: 500;
    letter-spacing: 0;
    line-height: 1;
    vertical-align: middle;
    color: $text_color;
  }
  .hd-tile__badge::before {
    content: "";
    width: 0.55em;
    height: 0.55em;
    border-radius: 50%;
    background: var(--hd-status-color);
  }
"""),
    "frame": Template(
        # readable above lines passing the frame
        "  .hd-label--frame { font-size: 15px; font-weight: 600; fill: $secondary_text_color;"
        " stroke: $frame_color; stroke-width: 4px; paint-order: stroke; }\n"
    ),
    "bubbles": Template("""  .hd-bubble { animation: hd-rise 2.4s linear infinite; }
  @keyframes hd-rise {
    0% { transform: translateY(0); opacity: 0; }
    15%, 80% { opacity: 1; }
    100% { transform: translateY(var(--hd-rise)); opacity: 0; }
  }
"""),
    "scraper": Template("""  .hd-scraper { animation: hd-scrape 9s ease-in-out infinite alternate; }
  @keyframes hd-scrape { to { transform: translateX(var(--hd-way)); } }
"""),
    # readable on contents of every color
    "contents": Template("""  .hd-label--contents {
    font-size: 15px;
    fill: $text_color;
    stroke: $background_color;
    stroke-width: 4px;
    paint-order: stroke;
  }
"""),
    "fault": Template(
        "  .hd-label--fault { font-size: 15px; font-weight: 600; fill: $fault_color; }\n"
    ),
}

SUBTITLE_TEMPLATE = Template('<div class="hd-tile__subtitle">$subtitle</div>')

# heights of the parts of the header, matching the styles above
TITLE_HEIGHT = "1.3 * var(--hd-title-size)"
KPI_HEIGHT = "var(--hd-gap) + var(--hd-value-size)"
SUBTITLE_HEIGHT = "var(--hd-gap) + 1.3 * var(--hd-subtitle-size)"
DIAGRAM_GAP = "var(--hd-gap)"

KPI_TEMPLATE = Template(
    '<div class="hd-tile__kpi"><span class="hd-tile__value">$value</span>'
    '<span class="hd-tile__unit">$unit</span><span class="hd-tile__caption">$caption</span>'
    "$badge</div>"
)
BADGE_TEMPLATE = Template(
    '<span class="hd-tile__badge" style="--hd-status-color: $color">$text</span>'
)


# ---------------------------------------------------------------------------
# Scheme
# ---------------------------------------------------------------------------

KINDS = {
    "C": "container",
    "P": "pump",
    "V": "valve",
    "F": "filter",
    "W": "overflow",
    "D": "separator",
    "G": "blower",
    "R": "screen",
    "S": "station",
    "J": "junction",
    "I": "inflow",
    "O": "outflow",
    "p": "pressure sensor",
    "f": "flow sensor",
    "t": "temperature sensor",
    "q": "quality sensor",
    "s": "sensor",
}
SENSOR_KINDS = ("p", "f", "t", "q", "s")
TURNING_KINDS = ("P", "G")  # with an impeller
TREATING_KINDS = ("F", "D", "R")  # in operation or not

# Further connections of elements besides their inlet and outlet, by kind. They are elements of
# the graph themselves, named like "C1.o", which belong to their element.
PORT = "port"
PORTS = {
    "C": {"o": "overflow", "s": "sludge or bottom outlet", "g": "gas outlet", "a": "air inlet"},
    "F": {"s": "sludge or backwash water outlet"},
    "D": {"l": "liquid outlet"},
    "S": {"o": "overflow"},
}
INLET_PORTS = ("a",)

SHAPES = {
    "C": ("basin", "clarifier", "digester", "gas_holder", "silo", "tunnel"),
    "V": ("check",),
}

# What flows in the lines of a chain, given like "@sludge" at its start
WATER_MEDIUM = "water"
MEDIA = (WATER_MEDIUM, "sludge", "air", "gas", "chemical")
MAX_COUNT = 50
MAX_ELEMENTS = 200  # drawn, compact repetitions counting once
MAX_GENERATED_ELEMENTS = 2000

# The value of an element stands for the first of its properties here (for pumps "running" if
# it is true or false), unless one of them is given explicitly. Junctions and sensors show
# their value as it is.
VALUE_KEYS = {
    "C": ("level",),
    "P": ("frequency", "speed", "running"),
    "V": ("open",),
    **dict.fromkeys(TREATING_KINDS, ("active",)),
    "G": ("frequency", "speed", "running"),
    "W": ("flow", "active"),
    PORT: ("flow", "active"),
    "S": ("level",),
    "I": ("flow", "level"),
    "O": ("flow", "level"),
}
# with values that can be true or false
STATE_KINDS = (*TURNING_KINDS, *TREATING_KINDS, "V", "W", PORT)

# Operating states of all kinds of elements, the ones that block the water last
OPERATING_STATES = ("running", "standby", "off", "fault", "maintenance", "out_of_service")
BLOCKING_STATES = ("maintenance", "out_of_service")
# shown instead of the text of the element, which moves to the tooltip
SHOWN_STATES = ("fault", *BLOCKING_STATES)

UNSET = object()  # no value in the scheme

# Defaults of an element in the scheme, after colons in this order like in "P1:48:Hz:Pumpe 1",
# and as query parameters like in "P1?label=Pumpe 1", which take precedence.
ANNOTATION_KEYS = ("value", "unit", "label")
QUERY_KEYS = (*ANNOTATION_KEYS, "shape")
ANNOTATION_END = ">|();]"  # characters ending an annotation, to be percent encoded within it
VALUE_PATTERN = re.compile(r"[-+]?[0-9]+(\.[0-9]+)?")


def kind_name(kind):
    return "outlet" if kind == PORT else KINDS[kind]


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def value_error(kind, value):
    """What the value of an element of the kind must be, None if it is fine"""
    if value is None or is_number(value) or (isinstance(value, bool) and kind in STATE_KINDS):
        return None
    return "true, false, a number or null" if kind in STATE_KINDS else "a number or null"


def value_key(kind, value):
    """The property the value of an element stands for"""
    if kind in TURNING_KINDS and isinstance(value, bool):
        return "running"
    if kind in ("W", PORT) and isinstance(value, bool):
        return "active"
    return VALUE_KEYS[kind][0] if kind in VALUE_KEYS else "value"


TOKEN_PATTERN = re.compile(
    r"(?P<name>[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)?)|(?P<medium>@[A-Za-z]*)"
    r"|(?P<number>[0-9]+(?:\.[0-9]+)?)|(?P<symbol>[>()|;*!\]])"
)


@dataclass
class Token:
    kind: str  # "name", "number", "annotation" or the symbol itself
    text: str
    position: int  # index in the scheme


@dataclass
class ElementRef:
    kind: str
    id: str  # empty for an element numbered automatically
    position: int
    defaults: dict = field(default_factory=dict)  # value, unit, label and shape in the scheme
    port: str = ""
    compact: bool = False  # followed by "!"


@dataclass
class Group:
    branches: list  # of chains
    position: int
    compact: bool = False
    label: str | None = None  # of a frame
    further_chains: list = field(default_factory=list)  # of a frame


@dataclass
class Repetition:
    count: int
    stage: object
    position: int
    compact: bool = False  # drawn once


@dataclass
class Chain:
    inflow: bool  # starts with ">"
    stages: list
    outflow: bool  # ends with ">"
    position: int
    medium: str | None = None  # None: of the chain around it


def invalid_scheme(message):
    return ComponentInputValidationException(
        f"Invalid scheme: {message}",
        error_code="InvalidScheme",
        invalid_component_inputs=["scheme"],
    )


def where(scheme, position):
    """Position in the scheme for error messages"""
    if position >= len(scheme):
        return "at the end"
    if position == 0:
        return "at the start"
    return f"at position {position + 1}, after '{scheme[:position].strip()}'"


def tokenize(scheme):
    tokens, position = [], 0
    while position < len(scheme):
        if scheme[position].isspace():
            position += 1
            continue
        if scheme[position] in ":?":
            # free text like units and labels with spaces, up to the next operator
            end = position
            while end < len(scheme) and scheme[end] not in ANNOTATION_END:
                end += 1
            tokens.append(Token("annotation", scheme[position:end], position))
            position = end
            continue
        if scheme[position] == "[":
            # the label of a frame up to the colon
            end = scheme.find(":", position)
            label = scheme[position + 1 : end].strip()
            if end < 0 or not label or any(symbol in label for symbol in ANNOTATION_END):
                raise invalid_scheme(
                    f"a frame needs a label like in [Biology: C1 > C2] {where(scheme, position)}"
                )
            tokens.append(Token("[", unquote(label), position))
            position = end + 1
            continue
        match = TOKEN_PATTERN.match(scheme, position)
        if match is None:
            raise invalid_scheme(
                f"unexpected character '{scheme[position]}' {where(scheme, position)}"
            )
        kind = match.lastgroup
        tokens.append(Token(match.group() if kind == "symbol" else kind, match.group(), position))
        position = match.end()
    return tokens


class SchemeParser:
    """Recursive descent parser of the scheme into chains of stages"""

    def __init__(self, scheme):
        self.scheme = scheme
        self.tokens = tokenize(scheme)
        self.index = 0

    def peek(self):
        return self.tokens[self.index] if self.index < len(self.tokens) else None

    def accept(self, kind):
        token = self.peek()
        if token is not None and token.kind == kind:
            self.index += 1
            return token
        return None

    def error(self, message):
        token = self.peek()
        position = len(self.scheme) if token is None else token.position
        return invalid_scheme(f"{message} {where(self.scheme, position)}")

    def starts_stage(self):
        token = self.peek()
        return token is not None and token.kind in ("name", "number", "(", "[")

    def parse(self):
        chains = []
        while (token := self.peek()) is not None:
            if self.accept(";"):
                continue
            chains.append(self.parse_chain())
            token = self.peek()
            if token is not None and token.kind != ";":
                raise self.unexpected(token, f"unexpected '{token.text}'")
        if not chains:
            raise invalid_scheme("the scheme is empty")
        return chains

    def unexpected(self, token, message):
        if token.kind == "annotation":
            message = f"'{token.text[0]}' must directly follow an element"
        if token.kind == "medium":
            message = f"'{token.text}' must be at the start of a chain"
        return self.error(message)

    def parse_chain(self):
        token = self.peek()
        position = len(self.scheme) if token is None else token.position
        medium = self.parse_medium()
        inflow = self.accept(">") is not None
        stages = [self.parse_stage()]
        outflow = False
        while self.accept(">"):
            if self.starts_stage():
                stages.append(self.parse_stage())
                continue
            token = self.peek()
            if token is not None and token.kind not in (")", "|", ";", "]"):
                raise self.error("expected an element or '(' after '>'")
            outflow = True
            break
        return Chain(inflow, stages, outflow, position, medium)

    def parse_medium(self):
        token = self.accept("medium")
        if token is None:
            return None
        medium = token.text[1:]
        if medium not in MEDIA:
            known = ", ".join(f"@{name}" for name in MEDIA)
            raise invalid_scheme(
                f"unknown type of lines '{token.text}' {where(self.scheme, token.position)}."
                f" Known types are {known}"
            )
        return medium

    def parse_stage(self):
        token = self.accept("number")
        if token is None:
            stage = self.parse_element_or_group()
            if stage.compact:
                raise invalid_scheme(
                    "'!' must follow a repeated element or group like in 3*P!"
                    f" {where(self.scheme, stage.position)}"
                )
            return stage
        if not self.accept("*"):
            raise self.error(f"a count must be followed by '*' like in {token.text}*P")
        if "." in token.text:
            raise self.error(f"the count must be a whole number, not {token.text}")
        count = int(token.text)
        if not 1 <= count <= MAX_COUNT:
            raise self.error(f"the count must be between 1 and {MAX_COUNT}, not {count}")
        stage = self.parse_element_or_group()
        return Repetition(count, stage, token.position, stage.compact)

    def parse_element_or_group(self):
        token = self.peek()
        if token is not None and token.kind == "name":
            self.index += 1
            name, _, port = token.text.partition(".")
            kind, element_id = name[0], name[1:]
            if kind not in KINDS:
                known = ", ".join(f"{kind} ({name})" for kind, name in KINDS.items())
                raise invalid_scheme(
                    f"unknown kind '{kind}' of '{token.text}'"
                    f" {where(self.scheme, token.position)}. Known kinds are {known}"
                )
            if port:
                self.check_port(token, kind, element_id, port)
            compact = self.accept("!") is not None
            annotation = self.accept("annotation")
            defaults = {} if annotation is None else self.parse_annotation(annotation)
            return ElementRef(kind, element_id, token.position, defaults, port, compact)
        if token is not None and token.kind in ("(", "["):
            self.index += 1
            branches = [self.parse_chain()]
            while self.accept("|"):
                branches.append(self.parse_chain())
            group = Group(branches, token.position)
            if token.kind == "[":
                group.label = token.text
                while self.accept(";"):
                    if self.peek() is not None and self.peek().kind not in ("]", ";"):
                        group.further_chains.append(self.parse_chain())
            closing = ")" if token.kind == "(" else "]"
            if not self.accept(closing):
                raise self.error(
                    f"missing '{closing}' for the '{token.kind}' at position {token.position + 1}"
                )
            group.compact = self.accept("!") is not None
            return group
        if token is None:
            raise self.error("expected an element or '('")
        raise self.unexpected(token, f"expected an element or '(' instead of '{token.text}'")

    def check_port(self, token, kind, element_id, port):
        position = where(self.scheme, token.position)
        ports = PORTS.get(kind, {})
        if port not in ports:
            known = ", ".join(f"{name} ({text})" for name, text in ports.items())
            raise invalid_scheme(
                f"unknown connection '.{port}' of '{token.text}' {position}."
                + (
                    f" A {KINDS[kind]} has the connections {known}"
                    if ports
                    else f" A {KINDS[kind]} has no further connections"
                )
            )
        if not element_id:
            raise invalid_scheme(
                f"'{token.text}' needs the id of its element like in {kind}1.{port} {position}"
            )

    def parse_annotation(self, token):
        """Value, unit and label after colons, overridden by query parameters

        E.g. ":48:Hz:Pumpe 1?label=Pumpe 2" is {"value": 48, "unit": "Hz", "label": "Pumpe 2"}.
        Empty fields after colons are left out, the texts are percent decoded.
        """
        position = where(self.scheme, token.position)
        fields, has_query, query = token.text.partition("?")
        defaults = {
            key: unquote(text.strip())
            for key, text in zip(ANNOTATION_KEYS, fields[1:].split(":", 2), strict=False)
            if text.strip()
        }
        parameters = {}
        for parameter in query.split("&") if has_query else []:
            if not parameter.strip():
                continue
            key, has_equals, text = (part.strip() for part in parameter.partition("="))
            if not has_equals:
                raise invalid_scheme(f"expected key=value instead of '{parameter}' {position}")
            if key not in QUERY_KEYS:
                raise invalid_scheme(
                    f"unknown parameter '{key}' {position}, allowed are {', '.join(QUERY_KEYS)}"
                )
            if key in parameters:
                raise invalid_scheme(f"the parameter '{key}' is given twice {position}")
            parameters[key] = unquote(text)
        defaults.update(parameters)
        if "value" in defaults:
            text = defaults["value"]
            if VALUE_PATTERN.fullmatch(text):
                defaults["value"] = float(text) if "." in text else int(text)
            elif text in ("true", "false"):
                defaults["value"] = text == "true"
            else:
                raise invalid_scheme(
                    f"expected a number, true or false as value instead of '{text}' {position}"
                )
        return defaults


@dataclass
class Node:
    key: str
    kind: str
    order: float  # of the first appearance in the scheme
    anonymous: bool = False  # an inflow or outflow written as ">"
    parent: Node | None = None  # of a port: the element it belongs to
    port: str = ""
    ports: list = field(default_factory=list)  # of an element: the nodes of its ports
    count: int = 1  # of elements drawn as this one
    band: float = 0  # thickness of the band leading to the element, or through a junction
    defaults: dict = field(default_factory=dict)  # value, unit and label given in the scheme
    spec: dict = field(default_factory=dict)  # from the data, with the defaults resolved later
    state: dict = field(default_factory=dict)
    measured_format: dict = field(default_factory=dict)  # unit, decimals from the metadata
    unknown_state: str | None = None  # measured state without meaning, shown in the tooltip
    detail_times: dict = field(default_factory=dict)  # of measured details, by name

    @property
    def label(self):
        if self.spec.get("label") is not None:
            return self.spec["label"]
        return "" if self.anonymous or self.kind == "J" else self.key


@dataclass
class Bus:
    """A junction connecting the outlets of its sources to the inlets of its targets"""

    index: int
    sources: list
    targets: list


@dataclass
class Graph:
    nodes: dict  # key -> node, in the order of the first appearance
    buses: list
    inlet: dict  # node key -> index of the bus feeding the node
    outlet: dict  # node key -> index of the bus fed by the node
    source_media: dict  # node key -> what flows on the line from its outlet to the junction
    target_media: dict  # node key -> what flows on the line from the junction to its inlet
    connections: list = field(default_factory=list)  # see GraphBuilder
    compact: dict = field(default_factory=dict)  # node key -> keys of the elements drawn as one
    frames: list = field(default_factory=list)  # around the elements drawn
    headline: dict | None = None  # from the data, see HEADLINE_KEYS


@dataclass
class Frame:
    label: str
    keys: list  # of the elements in it


def owner_of(key):
    """The element itself, or the one a connection like C1.o belongs to"""
    return key.partition(".")[0]


def shape_error(key, kind, shape):
    known = ", ".join(SHAPES.get(kind, ()))
    return f"unknown shape '{shape}' of {key} ({kind_name(kind)}), " + (
        f"known shapes are {known}" if known else "only containers and valves have shapes"
    )


class GraphBuilder:
    """Elements and their connections from the parsed chains"""

    def __init__(self, scheme):
        self.scheme = scheme
        self.nodes = {}
        self.connections = []  # (sources and what flows out of them, targets)
        self.numbered = set()  # keys of the elements numbered automatically
        self.compact = {}  # node key -> keys of the elements drawn as one
        self.frames = []
        self.visited = []  # keys in the order they occur in the scheme

    def node(self, key, kind, anonymous=False):
        if key not in self.nodes:
            if len(self.nodes) == MAX_GENERATED_ELEMENTS:
                raise invalid_scheme(
                    f"more than {MAX_GENERATED_ELEMENTS} elements, e.g. because of nested"
                    " repetitions"
                )
            self.nodes[key] = Node(key, kind, len(self.nodes), anonymous)
        return key

    def new_node(self, kind, anonymous=False):
        """Element numbered with the lowest number not used so far, to be referred to later"""
        number = 1
        while f"{kind}{number}" in self.nodes:
            number += 1
        self.numbered.add(f"{kind}{number}")
        return self.node(f"{kind}{number}", kind, anonymous)

    def port_node(self, element, port):
        """Connection of an element like C1.o, created with its element if necessary"""
        key = f"{element}.{port}"
        if key not in self.nodes:
            parent = self.nodes[self.node(element, element[0])]
            self.node(key, PORT)
            node = self.nodes[key]
            node.parent, node.port = parent, port
            # lines from the top start above those from the bottom
            node.order = parent.order + (-0.3 if port in ("o", "g") else 0.3)
            parent.ports.append(node)
        return key

    def draw_as_one(self, copies):
        """The corresponding elements of the copies of a repeated stage are drawn as one"""
        for keys in zip(*copies, strict=True):
            members = {
                member: None
                for key in dict.fromkeys(owner_of(key) for key in keys)
                for member in self.compact.get(key, [key])
            }
            if len(members) > 1:
                members = sorted(members, key=lambda key: self.nodes[key].order)
                self.compact.update(dict.fromkeys(members, members))

    def connect(self, sources, targets, position):
        target_owners = {owner_of(key) for key in targets}
        looping = [key for key in sources if owner_of(key) in target_owners]
        if looping:
            key = looping[0]
            hint = (
                f" ({key} is the name given to an element without id before)"
                if key in self.numbered
                else ""
            )
            raise invalid_scheme(f"{key} flows into itself {where(self.scheme, position)}{hint}")
        self.connections.append((sources, targets))

    def chain(self, chain, medium=WATER_MEDIUM):
        """Elements at the start of a chain, and at its end with what flows out of them

        Its lines have the type given at its start, else the one of the chain around it.
        """
        medium = chain.medium or medium
        starts, ends = None, None
        if chain.inflow:
            starts = [self.new_node("I", anonymous=True)]
            self.visited.append(starts[0])
            ends = {starts[0]: medium}
        for stage in chain.stages:
            stage_starts, stage_ends = self.stage(stage, medium)
            if ends is None:
                starts = stage_starts
            else:
                self.connect(ends, stage_starts, stage.position)
            ends = stage_ends
        if chain.outflow:
            outflow = self.new_node("O", anonymous=True)
            self.visited.append(outflow)
            self.connect(ends, [outflow], chain.position)
            ends = {outflow: medium}
        return starts, ends

    def stage(self, stage, medium):
        """Elements at the start of a stage, and at its end with what flows out of them"""
        if isinstance(stage, ElementRef):
            if stage.port:
                key = self.port_node(stage.kind + stage.id, stage.port)
            elif stage.id:
                key = self.node(stage.kind + stage.id, stage.kind)
            else:
                key = self.new_node(stage.kind)
            self.set_defaults(key, stage.defaults, stage.position)
            self.visited.append(key)
            return [key], {key: medium}
        first_visited = len(self.visited)
        if isinstance(stage, Group):
            parts = [self.chain(branch, medium) for branch in stage.branches]
            for chain in stage.further_chains:
                self.chain(chain, medium)
            if stage.label is not None:
                keys = dict.fromkeys(owner_of(key) for key in self.visited[first_visited:])
                self.frames.append(Frame(stage.label, list(keys)))
        else:
            parts, starts_of_copies = [], []
            for _ in range(stage.count):
                starts_of_copies.append(len(self.visited))
                parts.append(self.stage(stage.stage, medium))
            if stage.compact:
                ends_of_copies = [*starts_of_copies[1:], len(self.visited)]
                self.draw_as_one(
                    [
                        self.visited[start:end]
                        for start, end in zip(starts_of_copies, ends_of_copies, strict=True)
                    ]
                )
        starts = list(dict.fromkeys(key for part_starts, _ in parts for key in part_starts))
        end_media = defaultdict(set)
        for _, part_ends in parts:
            for key, end_medium in part_ends.items():
                end_media[key].add(end_medium)
        return starts, {key: common_medium(media) for key, media in end_media.items()}

    def set_defaults(self, key, defaults, position):
        """Defaults of an element, which must be the same wherever the scheme gives them"""
        node = self.nodes[key]
        error = value_error(node.kind, defaults.get("value"))
        if error is not None:
            raise invalid_scheme(
                f"the value of {key} ({kind_name(node.kind)}) must be"
                f" {error.removesuffix(' or null')}"
                f" {where(self.scheme, position)}"
            )
        if "shape" in defaults and defaults["shape"] not in SHAPES.get(node.kind, ()):
            raise invalid_scheme(
                f"{shape_error(key, node.kind, defaults['shape'])} {where(self.scheme, position)}"
            )
        for name, value in defaults.items():
            previous = node.defaults.get(name, UNSET)
            # comparing the types too, since True == 1
            if previous is not UNSET and (previous, type(previous)) != (value, type(value)):
                values = " and ".join(
                    json.dumps(each, ensure_ascii=False) for each in (previous, value)
                )
                raise invalid_scheme(
                    f"{key} has the {name}s {values} {where(self.scheme, position)}"
                )
            node.defaults[name] = value

    def check_ends(self):
        fed = {key for _, targets in self.connections for key in targets}
        feeding = {key for sources, _ in self.connections for key in sources}
        for key, node in self.nodes.items():
            if node.kind == PORT and node.port in INLET_PORTS and key in feeding:
                raise invalid_scheme(f"{key} is an inlet and can't feed other elements")
            if node.kind == PORT and node.port not in INLET_PORTS and key in fed:
                raise invalid_scheme(f"{key} is an outlet and can't be fed by other elements")
            name = f"{key} (of a chain starting with '>')" if node.anonymous else key
            if node.kind == "I" and key in fed:
                raise invalid_scheme(f"the inflow {name} can't be fed by other elements")
            name = f"{key} (of a chain ending with '>')" if node.anonymous else key
            if node.kind == "O" and key in feeding:
                raise invalid_scheme(f"the outflow {name} can't feed other elements")

    def drawn_frames(self):
        """Frames around the elements drawn, those of the copies of a compact repetition once"""
        frames = []
        for frame in self.frames:
            keys = dict.fromkeys(self.compact.get(key, [key])[0] for key in frame.keys)
            drawn = Frame(frame.label, list(keys))
            if drawn not in frames:
                frames.append(drawn)
        for frame, other in combinations(frames, 2):
            keys, other_keys = set(frame.keys), set(other.keys)
            shared = keys & other_keys
            if shared and shared not in (keys, other_keys):
                key = next(key for key in frame.keys if key in shared)
                raise invalid_scheme(
                    f"{key} is in the frames {frame.label!r} and {other.label!r}, but none of"
                    " them is within the other"
                )
        return frames

    def graph(self):
        return build_graph(
            self.nodes, self.connections, compact=self.compact, frames=self.drawn_frames()
        )


def common_medium(media):
    """What flows on a line, water if different things flow together"""
    media = set(media)
    return media.pop() if len(media) == 1 else WATER_MEDIUM


def build_graph(nodes, connections, **further_fields):
    """Connections sharing an outlet or an inlet are merged into one junction (bus)"""
    parent = list(range(len(connections)))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    first_connection = {}
    for index, (sources, targets) in enumerate(connections):
        for end in [("outlet", key) for key in sources] + [("inlet", key) for key in targets]:
            if end in first_connection:
                parent[find(index)] = find(first_connection[end])
            else:
                first_connection[end] = index
    groups = defaultdict(list)
    for index in range(len(connections)):
        groups[find(index)].append(index)

    def ordered(keys):
        return sorted(set(keys), key=lambda key: nodes[key].order)

    # each element feeds one junction, so the first sources order the junctions
    ends = sorted(
        (
            (
                ordered(key for index in indices for key in connections[index][0]),
                ordered(key for index in indices for key in connections[index][1]),
            )
            for indices in groups.values()
        ),
        key=lambda bus_ends: nodes[bus_ends[0][0]].order,
    )
    buses = [Bus(number, sources, targets) for number, (sources, targets) in enumerate(ends)]
    source_media, target_media = defaultdict(set), defaultdict(set)
    for sources, targets in connections:
        for key, medium in sources.items():
            source_media[key].add(medium)
        for key in targets:
            target_media[key].update(sources.values())
    return Graph(
        nodes,
        buses,
        {key: bus.index for bus in buses for key in bus.targets},
        {key: bus.index for bus in buses for key in bus.sources},
        {key: common_medium(media) for key, media in source_media.items()},
        {key: common_medium(media) for key, media in target_media.items()},
        connections,
        **further_fields,
    )


def parse_scheme(scheme):
    if scheme is None or not scheme.strip():
        raise invalid_scheme("the scheme is empty")
    chains = SchemeParser(scheme).parse()
    builder = GraphBuilder(scheme)
    for chain in chains:
        builder.chain(chain)
    builder.check_ends()
    graph = builder.graph()
    if len({drawn_key(graph, key) for key in graph.nodes}) > MAX_ELEMENTS:
        raise invalid_scheme(
            f"more than {MAX_ELEMENTS} elements, e.g. because of nested repetitions. Repetitions"
            " like 9*P! are drawn as one element"
        )
    return graph


def drawn_key(graph, key):
    """The key of the element an element is drawn as, the first one of a compact repetition"""
    owner = owner_of(key)
    return graph.compact.get(owner, [owner])[0] + key[len(owner) :]


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

COMMON_KEYS = {"state", "details"}  # of all kinds
EQUIPMENT_KEYS = ("aeration", "scraper", "heating")  # of tanks, besides their mixers
DATA_KEYS = {
    kind: keys | COMMON_KEYS
    for kind, keys in {
        "C": {
            *("label", "value", "level", "min", "max", "unit", "decimals"),
            *("open_top", "elevated", "shape", "show", "mixers", *EQUIPMENT_KEYS),
        },
        **dict.fromkeys(TURNING_KINDS, {"label", "value", "unit", "frequency", "speed", "running"}),
        "V": {"label", "value", "unit", "decimals", "open", "shape"},
        **dict.fromkeys(TREATING_KINDS, {"label", "value", "unit", "decimals", "active"}),
        "W": {
            *("label", "value", "unit", "flow", "active"),
            *("level", "crest", "level_unit", "decimals"),
        },
        "S": {"label", "value", "level", "min", "max", "unit", "decimals", "active"},
        "J": {"label", "value", "unit", "decimals", "bands"},
        "I": {"label", "value", "flow", "level", "unit", "decimals"},
        "O": {"label", "value", "flow", "level", "unit", "decimals"},
        **dict.fromkeys(SENSOR_KINDS, {"label", "value", "unit", "decimals"}),
    }.items()
}
NUMBER_KEYS = {"level", "frequency", "speed", "flow", "crest"}
STATE_KEYS = {"running", "open", "active", *EQUIPMENT_KEYS}  # true / false or a number
MAX_MIXERS = 8  # drawn in a tank
PORT_KEYS = {"label", "value", "unit", "flow", "active", "decimals"}
OVERFLOW_PORT_KEYS = PORT_KEYS | {"level", "crest", "level_unit"}
DEFAULT_SENSOR_UNITS = {"p": "bar", "t": "°C"}
DEFAULT_MAX = 100  # of the level of a tank
# Keys of the data that aren't elements start with "_", which no element id can.
HEADLINE_KEYS = {"elements", "label", "range", "decimals"}
DETAIL_KEYS = {"value", "unit", "decimals"}
RESERVED_KEYS = ("_headline", "_states")


def invalid_data(message):
    return ComponentInputValidationException(
        f"Invalid data: {message}",
        error_code="InvalidData",
        invalid_component_inputs=["data"],
    )


def data_keys(node):
    if node.kind == PORT:
        return OVERFLOW_PORT_KEYS if node.port == "o" else PORT_KEYS
    return DATA_KEYS[node.kind]


def check_spec(node, spec):
    for name, value in spec.items():
        path = f"{node.key}.{name}"
        if name == "value":
            error = value_error(node.kind, value)
            if error is not None:
                raise invalid_data(f"{path} must be {error}")
        elif name in ("label", "unit", "level_unit"):
            if value is not None and not isinstance(value, str):
                raise invalid_data(f"{path} must be a string")
        elif name in NUMBER_KEYS:
            if value is not None and not is_number(value):
                raise invalid_data(f"{path} must be a number or null")
        elif name in STATE_KEYS:
            if value is not None and not isinstance(value, (bool, int, float)):
                raise invalid_data(f"{path} must be true, false, a number or null")
        elif name in ("min", "max"):
            if not is_number(value):
                raise invalid_data(f"{path} must be a number")
        elif name == "decimals":
            if not is_decimals(value):
                raise invalid_data(f"{path} must be a non-negative integer")
        elif name == "state":
            if value is not None and value not in OPERATING_STATES:
                raise invalid_data(f"{path} must be one of {', '.join(OPERATING_STATES)} or null")
        elif name == "details":
            check_details(path, value)
        elif name == "mixers":
            count = len(value) if isinstance(value, list) else value
            if (
                not isinstance(count, int)
                or isinstance(count, bool)
                or not 0 <= count <= MAX_MIXERS
                or (
                    isinstance(value, list)
                    and not all(isinstance(each, (bool, int, float, type(None))) for each in value)
                )
            ):
                raise invalid_data(
                    f"{path} must be the number of mixers, at most {MAX_MIXERS}, or a list with"
                    " true, false, a number or null for each one"
                )
        elif name == "shape":
            if value is not None and value not in SHAPES[node.kind]:
                raise invalid_data(shape_error(node.key, node.kind, value))
        elif name == "show":
            details = spec.get("details")
            names = list(details) if isinstance(details, dict) else []
            if value is not None and value not in names:
                known = f": {', '.join(names)}" if names else ", but it has none"
                raise invalid_data(f"{path} must be the name of one of its details or null{known}")
        elif not isinstance(value, bool):  # open_top, elevated, bands
            raise invalid_data(f"{path} must be true or false")
    if node.kind in ("I", "O") and {"flow", "level"} <= spec.keys():
        raise invalid_data(
            f"{node.key} can't have a flow and a level, as they have different units. The flow can"
            " be shown by a flow sensor f or an overflow W next to it"
        )
    if node.kind in ("C", "S") and spec.get("max", DEFAULT_MAX) <= spec.get("min", 0):
        if "max" not in spec:
            raise invalid_data(f"{node.key}.min must be less than the default max {DEFAULT_MAX}")
        lower = f"{node.key}.min" if "min" in spec else "0"
        raise invalid_data(f"{node.key}.max must be a number greater than {lower}")


def is_scalar(value):
    return value is None or isinstance(value, (str, int, float))


def check_details(path, details):
    if not isinstance(details, dict) or not all(
        is_scalar(detail) or isinstance(detail, dict) for detail in details.values()
    ):
        raise invalid_data(
            f"{path} must be a JSON object of names and numbers, texts, true, false, null or"
            " JSON objects with a value"
        )
    for name, detail in details.items():
        if not isinstance(detail, dict):
            continue
        unknown = set(detail) - DETAIL_KEYS
        if unknown or "value" not in detail:
            raise invalid_data(
                f"{path}.{name} must have a value and can have a unit and decimals"
                + (f", unknown keys {sorted(unknown)}" if unknown else "")
            )
        if not is_scalar(detail["value"]):
            raise invalid_data(f"{path}.{name}.value must be a number, text, true, false or null")
        if not isinstance(detail.get("unit"), (str, type(None))):
            raise invalid_data(f"{path}.{name}.unit must be a string")
        if not is_decimals(detail.get("decimals")):
            raise invalid_data(f"{path}.{name}.decimals must be a non-negative integer")


def is_decimals(value):
    return value is None or (isinstance(value, int) and not isinstance(value, bool) and value >= 0)


def check_headline(graph, headline):
    """The headline from the data: the sum of the values of elements, with a range badge"""
    if not isinstance(headline, dict):
        raise invalid_data(
            "_headline must be a JSON object with the keys elements, label, range and decimals"
        )
    unknown = set(headline) - HEADLINE_KEYS
    if unknown:
        raise invalid_data(
            f"unknown keys {sorted(unknown)} for _headline, allowed are {sorted(HEADLINE_KEYS)}"
        )
    elements = headline.get("elements")
    if (
        not isinstance(elements, list)
        or not elements
        or not all(isinstance(key, str) for key in elements)
    ):
        raise invalid_data("_headline.elements must be a list of ids of elements")
    for key in elements:
        if key not in graph.nodes:
            raise invalid_data(
                f"unknown element '{key}' in _headline.elements, the scheme has the elements"
                f" {', '.join(graph.nodes)}"
            )
    label = headline.get("label")
    if label is not None and not isinstance(label, str):
        raise invalid_data("_headline.label must be a string")
    limits = headline.get("range")
    if limits is not None and (
        not isinstance(limits, list)
        or len(limits) != 2
        or not all(limit is None or is_number(limit) for limit in limits)
    ):
        raise invalid_data("_headline.range must be [lower, upper], each a number or null")
    if limits is not None and None not in limits and limits[0] > limits[1]:
        raise invalid_data("_headline.range must have the lower limit first")
    if not is_decimals(headline.get("decimals")):
        raise invalid_data("_headline.decimals must be a non-negative integer")
    return headline


def check_states(graph, states):
    """The operating states which the codes of measured states mean

    Besides codes for all elements there can be a mapping of its own for a kind of elements or
    an element.
    """
    if not isinstance(states, dict):
        raise invalid_data("_states must be a JSON object of codes and their states")
    for key, state in states.items():
        if isinstance(state, dict) and key not in KINDS and key not in graph.nodes:
            raise invalid_data(
                f"_states.{key} must be the mapping of a kind of elements"
                f" ({', '.join(KINDS)}) or of an element of the scheme"
            )
        for code, meaning in state.items() if isinstance(state, dict) else [(None, state)]:
            if meaning is not None and meaning not in OPERATING_STATES:
                raise invalid_data(
                    f"_states.{key}{'' if code is None else f'.{code}'} must be one of"
                    f" {', '.join(OPERATING_STATES)} or null"
                )
    return states


def states_of(node, states):
    """The mapping for the element: its own, else the one of its kind, else the general one

    They aren't combined, so that an unlisted code never gets a meaning from other equipment.
    """
    for key in (node.key, node.kind):
        if isinstance(states.get(key), dict):
            return states[key]
    return {code: state for code, state in states.items() if not isinstance(state, dict)}


def apply_data(graph, data):
    if data is None:
        return
    if not isinstance(data, dict):
        raise invalid_data("must be a JSON object with the ids of the elements as keys")
    for key, value in data.items():
        if key.startswith("_"):
            if key not in RESERVED_KEYS:
                raise invalid_data(f"unknown key '{key}', allowed are {', '.join(RESERVED_KEYS)}")
            if key == "_headline":
                graph.headline = check_headline(graph, value)
            else:
                check_states(graph, value)
            continue
        node = graph.nodes.get(key)
        if node is None:
            raise invalid_data(
                f"unknown element '{key}', the scheme has the elements {', '.join(graph.nodes)}"
            )
        allowed = data_keys(node)
        if isinstance(value, dict):
            unknown = set(value) - allowed
            if unknown:
                raise invalid_data(
                    f"unknown keys {sorted(unknown)} for {key} ({kind_name(node.kind)}),"
                    f" allowed are {sorted(allowed)}"
                )
            spec = dict(value)
        elif value is None or isinstance(value, (bool, int, float)):
            spec = {"value": value}
        else:
            raise invalid_data(
                f"the value of {key} must be a number, true, false, null or a JSON object"
            )
        check_spec(node, spec)
        node.spec = spec


def resolve_values(graph):
    """The data completed by the defaults in the scheme, and the properties values stand for

    For the value, an explicit property takes precedence over the value in the data, which
    takes precedence over the value in the scheme. The unit and label in the data take
    precedence over those in the scheme, unless they are null, and both over the unit from the
    metadata of a measurement.
    """
    for node in graph.nodes.values():
        spec = dict(node.spec)
        for key in ("unit", "label", "shape"):
            if spec.get(key) is None and key in node.defaults:
                spec[key] = node.defaults[key]
        for key, value in node.measured_format.items():
            if spec.get(key) is None and key in data_keys(node):
                spec[key] = value
        default = node.defaults.get("value", UNSET)
        if node.kind in VALUE_KEYS:
            value = spec.pop("value", default)
            explicit = any(key in spec for key in VALUE_KEYS[node.kind])
        else:  # shown as it is
            value, explicit = spec.get("value", default), False
        if value is not UNSET and not explicit:
            spec[value_key(node.kind, value)] = value
        if spec.get("shape") is not None and (spec.get("open_top") or spec.get("elevated")):
            raise invalid_data(
                f"{node.key} can't have the shape {spec['shape']} and be open_top or elevated"
            )
        node.spec = spec


# ---------------------------------------------------------------------------
# Measurements
# ---------------------------------------------------------------------------

# Properties that can be measured, i.e. be given as name of a metric
MEASURABLE_KEYS = NUMBER_KEYS | STATE_KEYS | {"value", "state"}
# Measured numbers, whose metrics decide the time of the values shown. Metrics of the other
# properties, like states, are often only written when they change.
TIMED_KEYS = {"level", "frequency", "speed", "flow"}


@dataclass
class Measured:
    """A property of an element in the data given as name of a metric"""

    key: str  # of the element
    name: str  # of the property or, in the details, of the detail
    metric: str
    timed: bool = False
    is_detail: bool = False
    index: int | None = None  # in the list of mixers

    @property
    def path(self):
        index = "" if self.index is None else f"[{self.index}]"
        return f"{self.key}.{'details.' if self.is_detail else ''}{self.name}{index}"


def measured_properties(graph, data):
    """The properties in the data given as names of metrics

    Everything else in the data is left to apply_data, including what is invalid.
    """
    measured = []
    for key, value in data.items() if isinstance(data, dict) else []:
        node = graph.nodes.get(key)
        if node is None:
            continue
        for name, metric in (value if isinstance(value, dict) else {"value": value}).items():
            if (
                name not in MEASURABLE_KEYS
                or not isinstance(metric, str)
                or (name == "state" and metric in OPERATING_STATES)
            ):
                continue
            timed = name in TIMED_KEYS or (
                name == "value" and node.kind not in ("V", *TREATING_KINDS)
            )
            measured.append(Measured(key, name, metric, timed))
        details = value.get("details") if isinstance(value, dict) else None
        for name, detail in details.items() if isinstance(details, dict) else []:
            # other texts in the details are shown as they are
            if isinstance(detail, dict) and isinstance(detail.get("value"), str):
                measured.append(Measured(key, name, detail["value"], is_detail=True))
        mixers = value.get("mixers") if isinstance(value, dict) else None
        for index, mixer in enumerate(mixers) if isinstance(mixers, list) else []:
            if isinstance(mixer, str):
                measured.append(Measured(key, "mixers", mixer, index=index))
    for each in measured:
        if not each.metric:
            raise invalid_data(f"the name of the metric of {each.path} must not be empty")
    return measured


def check_fallback_values(fallback_values):
    if fallback_values is None:
        return {}
    if not isinstance(fallback_values, dict) or not all(
        value is None or isinstance(value, (bool, int, float, str))
        for value in fallback_values.values()
    ):
        raise ComponentInputValidationException(
            "The fallback values must be a JSON object of names of metrics and their values.",
            error_code="InvalidFallbackValues",
            invalid_component_inputs=["fallback_values"],
        )
    return fallback_values


def get_value_column(values):
    value_columns = [column for column in values.columns if column not in ("timestamp", "metric")]
    if "value" in value_columns:
        return "value"
    if len(value_columns) == 1:
        return value_columns[0]
    raise ComponentInputValidationException(
        'The values must have a "value" column or exactly one value column.'
        f" Found value columns: {value_columns}",
        error_code="AmbiguousValueColumn",
        invalid_component_inputs=["values"],
    )


def get_metadata_formats(values, value_column):
    """Unit and decimals of the metrics from the metadata, by metric"""
    meta = read_metadata(values, "MULTITSFRAME")
    formats = defaultdict(dict)
    if meta is not None:
        for name, infos in (
            ("unit", meta.units()),
            ("decimals", meta.value_dimension_infos("decimals")),
        ):
            for metric, by_column in infos.items():
                if by_column.get(value_column) is not None:
                    formats[metric][name] = by_column[value_column]
    return formats


def get_snapshot(values, value_column, timed, changing):
    """The time of the values shown, the values of the metrics at this time and their times

    The time is the last one at which all timed metrics occurring in the values have a value,
    or their latest one if they have no time in common. The changing metrics have their last
    value at or before this time. Without timed metrics it is the latest time of the others.
    """
    data = pd.DataFrame(
        {
            "timestamp": values["timestamp"],
            "metric": values["metric"].astype(str),
            "value": values[value_column].astype(object),
        }
    )
    data = data[data["metric"].isin([*timed, *changing])].dropna(subset=["value"])
    if data.empty:
        return None, {}, {}
    data = data.sort_values("timestamp", kind="stable")
    is_timed = data["metric"].isin(list(timed))
    measured = data[is_timed]
    if measured.empty:
        time = data["timestamp"].max()
    else:
        metric_counts = measured.groupby("timestamp")["metric"].nunique()
        common = metric_counts.index[metric_counts == measured["metric"].nunique()]
        time = common.max() if len(common) else measured["timestamp"].max()
    shown = data[
        (is_timed & (data["timestamp"] == time)) | (~is_timed & (data["timestamp"] <= time))
    ]
    # the last of several values of a metric remains
    shown_values = {
        metric: value.item() if isinstance(value, np.generic) else value
        for metric, value in zip(shown["metric"], shown["value"], strict=True)
    }
    return time, shown_values, dict(zip(shown["metric"], shown["timestamp"], strict=True))


def measured_value(kind, name, value):
    """The value of a metric as property of an element, None if it isn't a number"""
    if isinstance(value, bool):
        can_be_state = name in STATE_KEYS or (name == "value" and kind in STATE_KINDS)
        return value if can_be_state else float(value)
    try:
        number = value if is_number(value) else float(value)
    except TypeError, ValueError:
        return None
    return None if math.isnan(number) else number


def measured_state(value, states):
    """The operating state a measured code means and the code if it has no meaning"""
    if value is None:
        return None, NO_DATA
    if isinstance(value, bool):
        code = "true" if value else "false"
    elif is_number(value) and float(value).is_integer():
        code = str(int(value))
    else:
        code = str(value)
    if code in states:
        return states[code], None
    return (code, None) if code in OPERATING_STATES else (None, code)


def insert_measurements(graph, data, measured, values, fallback_values):
    """The data with the values of the metrics instead of their names, and their time"""
    fallback_values = check_fallback_values(fallback_values)
    states = check_states(graph, data.get("_states", {})) if isinstance(data, dict) else {}
    value_column = get_value_column(values)
    timed = {each.metric for each in measured if each.timed}
    changing = {each.metric for each in measured} - timed
    time, snapshot, times = get_snapshot(values, value_column, timed, changing)
    formats = get_metadata_formats(values, value_column)

    data = dict(data) if measured else data
    for each in measured:
        node, spec = graph.nodes[each.key], data[each.key]
        spec = dict(spec) if isinstance(spec, dict) else {"value": spec}
        value = snapshot.get(each.metric, fallback_values.get(each.metric))
        if each.is_detail:
            detail = {**spec["details"][each.name], "value": value}
            for key, metadata_value in formats[each.metric].items():
                if detail.get(key) is None:
                    detail[key] = metadata_value
            spec["details"] = {**spec["details"], each.name: detail}
            if each.metric in times:
                node.detail_times[each.name] = times[each.metric]
        elif each.index is not None:
            spec["mixers"] = list(spec["mixers"])
            spec["mixers"][each.index] = measured_value(node.kind, "running", value)
        elif each.name == "state":
            spec["state"], node.unknown_state = measured_state(value, states_of(node, states))
        else:
            spec[each.name] = measured_value(node.kind, each.name, value)
            if (
                node.kind in ("W", PORT)
                and each.name in ("level", "crest")
                and {"flow", "value"} & spec.keys()
            ):
                # the unit and decimals of the overflow are those of its flow
                if spec.get("level_unit") is None and "unit" in formats[each.metric]:
                    spec["level_unit"] = formats[each.metric]["unit"]
            elif each.name not in ("running", *EQUIPMENT_KEYS) and (
                # the unit and decimals of a station are those of its level
                node.kind != "S" or each.name != "active"
            ):
                node.measured_format = node.measured_format or formats[each.metric]
        data[each.key] = spec
    return data, time


def check_no_measurements_needed(measured):
    """Names of metrics need values, apart from states, which can just be misspelled"""
    for each in measured:
        if each.is_detail or each.name != "state":
            raise invalid_data(
                f'{each.path} is the text "{each.metric}". Names of metrics need'
                " their measurements in the input values"
            )


def get_timezone(target_timezone):
    """Explicit timezone, else the one from the plot target settings, else UTC"""
    try:
        return modify_timezone(pd.Timestamp.now(tz="UTC"), to_timezone=target_timezone).tz
    except ValueError as e:
        raise ComponentInputValidationException(
            str(e),
            error_code="InvalidTargetTimezone",
            invalid_component_inputs=["target_timezone"],
        ) from e


# ---------------------------------------------------------------------------
# Texts and states
# ---------------------------------------------------------------------------


def get_language(locale):
    """German if the locale (explicit or from plot target settings) is German, else English"""
    locale_to_use = get_locale(locale)
    if locale_to_use is not None and locale_to_use.lower().startswith("de"):
        return "de"
    return "en"


def to_number(value):
    """Float of a number or boolean, NaN for no data"""
    return math.nan if value is None else float(value)


def is_missing(value):
    return value is None or math.isnan(value)


def auto_decimals(value):
    """Decimals fitting the size of a value: none from 100 and for 0, one from 10, otherwise two"""
    if is_missing(value) or value == 0 or abs(value) >= 100:
        return 0
    if abs(value) >= 10:
        return 1
    return 2


def format_number(value, decimals, language):
    if is_missing(value):
        return NO_DATA
    if decimals is None:
        decimals = auto_decimals(value)
    # adding 0.0 avoids "-0"
    text = f"{round(value, decimals) + 0.0:,.{decimals}f}"
    if language == "de":
        text = text.replace(",", "_").replace(".", ",").replace("_", ".")
    return text


def format_level(level, decimals, language):
    """Like format_number, but large levels keep up to two decimals, e.g. 413.4 m above sea level

    What matters is their difference to other levels, not their size.
    """
    if decimals is None and not is_missing(level):
        decimals = max(auto_decimals(level), given_decimals(level))
    return format_number(level, decimals, language)


def given_decimals(value):
    """Decimals needed to show the value, at most two"""
    return len(f"{value:.2f}".rstrip("0").partition(".")[2])


def with_unit(text, unit):
    return f"{text} {unit or ''}".strip()


def unit_of(node, default=None):
    """The unit of the element in the data or the scheme, else the default"""
    return node.spec["unit"] if node.spec.get("unit") is not None else default


def pump_state(node, texts, language):
    """Whether the pump is running, lets water pass, and its text below the pump

    A unit replaces Hz or revolutions per minute in the text. With the unit "%" the frequency or
    speed is relative to the nominal one.
    """
    for key, unit, nominal_value in (
        ("frequency", "Hz", NOMINAL_FREQUENCY),
        ("speed", texts["speed_unit"], NOMINAL_SPEED),
        ("running", None, None),
    ):
        if key not in node.spec:
            continue
        value = to_number(node.spec[key])
        if is_missing(value):
            return {"known": False, "running": False, "passes": True, "text": NO_DATA}
        if value <= 0:
            return {"known": True, "running": False, "passes": False, "text": texts["standby"]}
        decimals = 0 if unit_of(node) is None else None
        nominal = NOMINAL_PERCENT if unit_of(node) == "%" else nominal_value
        return {
            "known": True,
            "running": True,
            "passes": True,
            "text": texts["running"]
            if unit is None
            else with_unit(format_number(value, decimals, language), unit_of(node, unit)),
            "seconds_per_turn": 1.0 if unit is None else max(nominal / value, MIN_SECONDS_PER_TURN),
        }
    return {"known": False, "running": False, "passes": True, "text": ""}


def state_value_text(node, key, language):
    """Text of a number as state of a valve or filter with a unit, e.g. an opening of 60 %"""
    value = node.spec.get(key)
    if unit_of(node) is None or not is_number(value):
        return ""
    return with_unit(format_number(value, node.spec.get("decimals"), language), unit_of(node))


def valve_state(node, texts, language):
    value_text = state_value_text(node, "open", language)
    if "open" not in node.spec:
        return {"state": "valve_open", "passes": True, "text": texts["valve_open"]}
    value = to_number(node.spec["open"])
    if is_missing(value):
        return {"state": "valve_unknown", "passes": True, "text": texts["no_data"]}
    if value > 0:
        state = {"state": "valve_open", "passes": True, "text": texts["valve_open"]}
    else:
        state = {"state": "valve_closed", "passes": False, "text": texts["valve_closed"]}
    return {**state, "value_text": value_text}


def filter_state(node, texts, language):
    """Whether the filter is in operation, otherwise it stops the water"""
    value = to_number(node.spec.get("active"))
    if is_missing(value):
        text = texts["no_data"] if "active" in node.spec else ""
        return {"active": True, "passes": True, "text": text}
    value_text = state_value_text(node, "active", language)
    if value > 0:
        return {
            "active": True,
            "passes": True,
            "text": texts["filter_active"],
            "value_text": value_text,
        }
    return {
        "active": False,
        "passes": False,
        "text": texts["filter_inactive"],
        "value_text": value_text,
    }


def is_running(value):
    """Whether equipment runs, None if this isn't known"""
    return None if is_missing(to_number(value)) else value > 0


def equipment_state(node):
    """Whether the equipment of a tank runs, with a list for its mixers"""
    mixers = node.spec.get("mixers") or []
    if not isinstance(mixers, list):
        mixers = [None] * mixers
    equipment = {key: is_running(node.spec[key]) for key in EQUIPMENT_KEYS if key in node.spec}
    return equipment | ({"mixers": [is_running(each) for each in mixers]} if mixers else {})


def format_equipment(node, texts):
    """Lines of the tooltip about the equipment of a tank"""
    lines = []
    for name, running in node.state.get("equipment", {}).items():
        if name == "mixers":
            known = any(each is not None for each in running)
            text = texts["count"].format(count=running.count(True), total=len(running))
            lines.append(f"{texts[name]}: {text if known else len(running)}")
        else:
            state = {True: "running", False: "off", None: "no_data"}[running]
            lines.append(f"{texts[name]}: {texts[state]}")
    return lines


def tank_state(node, texts, language):
    """Fill of the tank between its min (default 0) and max (default 100)"""
    level = to_number(node.spec.get("level"))
    lower, upper = node.spec.get("min", 0), node.spec.get("max", DEFAULT_MAX)
    fill = None if is_missing(level) else min(max((level - lower) / (upper - lower), 0.0), 1.0)
    text = (
        NO_DATA
        if fill is None
        else texts["percent"].format(value=format_number(100 * fill, 0, language))
    )
    tooltip = text
    if fill is not None and unit_of(node):
        level_text = format_level(level, node.spec.get("decimals"), language)
        tooltip = f"{text} ({with_unit(level_text, unit_of(node))})"
    # A tank with water is a source, an empty one only passes on what flows into it.
    return {
        "equipment": equipment_state(node),
        "passes": True,
        "reservoir": fill is None or fill > 0,
        "fill": fill,
        "text": text,
        "tooltip": tooltip,
    }


def station_state(node, texts, language):
    """Whether water flows out of a station, and its level

    Without the property "active" its operating state decides. A faulty station can still work.
    """
    tank = tank_state(node, texts, language)
    active, delivers = to_number(node.spec.get("active")), None
    if not is_missing(active):
        delivers = active > 0
    elif node.spec.get("state") is not None:
        delivers = node.spec["state"] not in ("standby", "off")
    has_level = "level" in node.spec
    state = {
        "passes": True,
        "known": delivers is not None,
        "delivers": delivers is not False,
        "fill": tank["fill"],
        "tooltip": tank["tooltip"] if has_level else "",
        "level_text": tank["tooltip"] if has_level else "",
    }
    if delivers is None and not has_level:
        return state  # it only passes on what flows into it
    return state | {"reservoir": bool(delivers) or tank["reservoir"]}


def tank_in_front(node, graph):
    """The tank or station an overflow belongs to, if it is the only element in front of it"""
    if node.kind == PORT:
        return node.parent
    sources = graph.buses[graph.inlet[node.key]].sources if node.key in graph.inlet else []
    if len(sources) != 1:
        return None
    source = graph.nodes[sources[0]]
    if source.kind == PORT and source.port == "o":
        return source.parent
    return source if source.kind in ("C", "S") else None


def height_at_crest(node, graph, texts, language):
    """Whether the level reaches the crest of an overflow, and texts on it

    The texts are the height of the level above or below the crest, and both levels. All are
    None if one of the levels isn't known. Without a level, the one of the tank in front counts.
    """
    spec, parent = node.spec, None
    if "crest" in spec and "level" not in spec:
        parent = tank_in_front(node, graph)
    level = to_number((parent or node).spec.get("level"))
    crest = to_number(spec.get("crest"))
    if is_missing(level) or is_missing(crest):
        return None, None, None
    # the unit and decimals of an overflow with a flow are those of the flow
    unit, decimals = spec.get("level_unit"), None
    if "flow" not in spec:
        unit, decimals = unit or unit_of(node), spec.get("decimals")
    if parent is not None:
        unit = unit or unit_of(parent)
    levels = ", ".join(
        f"{texts[name]} {with_unit(format_level(value, decimals, language), unit)}"
        for name, value in (("level", level), ("crest", crest))
    )
    if decimals is None:
        decimals = max(given_decimals(level), given_decimals(crest))
    height = with_unit(format_number(abs(level - crest), decimals, language), unit)
    is_reached = level >= crest
    return is_reached, texts["above_crest" if is_reached else "below_crest"].format(height), levels


def overflow_state(node, graph, texts, language):
    """Whether the overflow is active, which lets water pass, and its text below it

    Without data it isn't active, so that lines don't look like overflowing in dry weather.
    """
    spec, text = node.spec, None
    overflowing, height_text, levels = height_at_crest(node, graph, texts, language)
    if "active" in spec:
        active = to_number(spec["active"])
        overflowing = None if is_missing(active) else active > 0
    elif "flow" in spec:
        flow = to_number(spec["flow"])
        overflowing = None if is_missing(flow) else flow > 0
        if overflowing is not None:
            text = with_unit(format_number(flow, spec.get("decimals"), language), unit_of(node))
    if overflowing is None:
        text = texts["no_data"]
    elif text is None:
        text = texts["overflowing"] if overflowing else texts["not_overflowing"]
    state = {"passes": bool(overflowing), "overflowing": overflowing, "text": text}
    if height_text:
        state["height_text"] = height_text
        state["tooltip"] = f"{text} ({height_text}, {levels})"
    return state


def port_state(node, graph, texts, language):
    """Whether something flows out of a further outlet of an element, or into its air inlet

    It does unless the data says otherwise, apart from overflows: Like the element W, they are
    dry without data. If an overflow only leads to elements W, these decide. With a crest, but
    no level, the level of the tank counts.
    """
    if node.port != "o":
        if not {"flow", "active"} & node.spec.keys():
            return {"passes": True, "text": ""}
        state = overflow_state(node, graph, texts, language)
        if state["overflowing"] is None:
            return {"passes": True, "text": state["text"]}
        if "flow" not in node.spec:
            state["text"] = texts["yes"] if state["overflowing"] else texts["no"]
        return state
    if not {"flow", "active", "level", "crest"} & node.spec.keys():
        targets = graph.buses[graph.outlet[node.key]].targets if node.key in graph.outlet else []
        if targets and all(graph.nodes[key].kind == "W" for key in targets):
            return {"passes": True, "text": ""}
    return overflow_state(node, graph, texts, language)


def format_ports(node, texts):
    """Lines of the tooltip about the further connections of the element with data"""
    return [
        f"{port.spec.get('label') or texts[f'outlet_{port.port}']}: "
        + port.state.get("tooltip", port.state["text"])
        for port in node.ports
        if port.state["text"] and port.port not in INLET_PORTS
    ]


def end_state(node, language):
    """State of an inflow or outflow, which can have the level of a lake or river instead"""
    has_level = "level" in node.spec
    name = "level" if has_level else "flow"
    number, text = to_number(node.spec.get(name)), ""
    if name in node.spec:
        format_text = format_level if has_level else format_number
        text = with_unit(format_text(number, node.spec.get("decimals"), language), unit_of(node))
    flow = math.nan if has_level else number
    passes = is_missing(flow) or flow > 0
    return {"passes": passes, "flow": flow, "has_level": has_level, "text": text}


def sensor_state(node, language):
    """Text of the value of a sensor, or of a junction if it has a value"""
    if node.kind == "J" and "value" not in node.spec:
        return {"passes": True, "text": ""}
    value = to_number(node.spec.get("value"))
    unit = unit_of(node, DEFAULT_SENSOR_UNITS.get(node.kind))
    text = with_unit(format_number(value, node.spec.get("decimals"), language), unit)
    return {"passes": True, "text": text}


def apply_operating_state(node, texts):
    """The state from the data, e.g. a fault

    A fault, maintenance or being out of service is shown instead of the text of the element,
    which moves to its tooltip. Maintenance and being out of service also stop the water. For a
    pump without frequency, speed or running state the operating state says whether it runs.
    """
    operating_state = node.spec.get("state")
    state = node.state
    state["operating_state"] = operating_state
    if operating_state is None:
        return
    name = texts[operating_state]
    if node.kind in TURNING_KINDS and not state["known"]:
        running = operating_state == "running"
        state.update(known=True, running=running, passes=running, text=name)
        if running:
            state["seconds_per_turn"] = 1.0
    if operating_state in BLOCKING_STATES:
        state["passes"] = False
        if node.kind in TURNING_KINDS:
            state["running"] = False
    plain = state.get("tooltip", state.get("text", ""))
    if operating_state in SHOWN_STATES:
        state.pop("height_text", None)
        # valves and filters show their value, e.g. an opening of 60 %, instead of their state
        key = "value_text" if node.kind in ("V", *TREATING_KINDS) else "text"
        if key == "value_text" and state.get(key):
            plain = f"{plain}, {state[key]}" if plain else state[key]
        state[key] = name
        state["tooltip"] = f"{name} ({plain})" if plain and plain != name else name
    elif plain != name:
        state["tooltip"] = f"{plain} ({name})" if plain else name


def format_time(time, shown_time, language):
    """A time without its date if it is on the day of the time shown"""
    same_day = time.date() == shown_time.date()
    return time.strftime(TIME_FORMAT if same_day else TIMESTAMP_FORMATS[language])


def format_detail(detail, texts, language):
    """The text of the value and its unit"""
    detail = detail if isinstance(detail, dict) else {"value": detail}
    value, decimals = detail["value"], detail.get("decimals")
    if isinstance(value, bool):
        return texts["yes"] if value else texts["no"], ""
    if value is None or is_number(value):
        if decimals is None and isinstance(value, int):
            decimals = 0  # whole numbers like counts
        text = format_number(value, decimals, language)
        return text, "" if is_missing(value) else detail.get("unit") or ""
    return value, ""


@dataclass
class Detail:
    """One of the details of an element as shown"""

    name: str
    number: str
    unit: str = ""
    time: str = ""  # of a value measured before the time shown

    @property
    def value(self):
        return with_unit(self.number, self.unit)

    @property
    def text(self):
        return f"{self.value} {self.time}".rstrip()


def format_details(node, texts, language, time=None):
    details = []
    for name, detail in (node.spec.get("details") or {}).items():
        shown = Detail(name, *format_detail(detail, texts, language))
        if name in node.detail_times:
            detail_time = node.detail_times[name].tz_convert(time.tz)
            if detail_time.floor("min") < time.floor("min"):
                shown.time = f"({format_time(detail_time, time, language)})"
        details.append(shown)
    return details


def shown_detail(node, details):
    """The detail shown in a tank instead of its level, e.g. the oxygen of an aeration tank"""
    if node.kind != "C":
        return None
    name = node.spec.get("show")
    if name is not None:
        return next(detail for detail in details if detail.name == name)
    return details[0] if details and "level" not in node.spec else None


def station_figures(level_text, details, texts):
    """Names and texts of the figures in the symbol of a station"""
    level = [(texts["level"].capitalize(), level_text)] if level_text else []
    return level + [(detail.name, detail.text) for detail in details[:MAX_STATION_FIGURES]]


def resolve_states(graph, texts, language, time=None):
    for node in graph.nodes.values():
        if node.kind in TURNING_KINDS:
            node.state = pump_state(node, texts, language)
        elif node.kind == "V":
            node.state = valve_state(node, texts, language)
        elif node.kind == "C":
            node.state = tank_state(node, texts, language)
        elif node.kind == "S":
            node.state = station_state(node, texts, language)
        elif node.kind in ("I", "O"):
            node.state = end_state(node, language)
        elif node.kind in TREATING_KINDS:
            node.state = filter_state(node, texts, language)
        elif node.kind == PORT:
            node.state = port_state(node, graph, texts, language)
        elif node.kind == "W":
            node.state = overflow_state(node, graph, texts, language)
        else:  # junctions and sensors
            node.state = sensor_state(node, language)
        details = format_details(node, texts, language, time)
        lines = [f"{detail.name}: {detail.text}" for detail in details]
        if node.unknown_state is not None:
            # comes first, as the element could be faulty without looking like it
            lines.insert(0, f"{texts['state']}: {node.unknown_state}")
        detail = shown_detail(node, details)
        if detail is not None:
            node.state.update(text=detail.value, shown_detail=detail)
            if "level" not in node.spec:
                node.state["tooltip"] = ""  # instead of "no data"
        apply_operating_state(node, texts)
        node.state["details"] = lines
        if node.kind == "S":
            operating_state = node.state["operating_state"]
            status = texts[operating_state] if operating_state else ""
            if node.unknown_state is not None:
                status = lines[0]
            node.state["status"] = status
            node.state["figures"] = station_figures(node.state["level_text"], details, texts)
    for node in graph.nodes.values():
        node.state["details"] = [
            *format_ports(node, texts),
            *format_equipment(node, texts),
            *node.state["details"],
        ]


# ---------------------------------------------------------------------------
# Water
# ---------------------------------------------------------------------------


@dataclass
class Water:
    """Where water flows

    out_wet: water comes out of the element, i.e. it lets water pass and gets water or is a source
    accepts: the element lets water pass and can get rid of it downstream
    """

    graph: Graph
    out_wet: dict
    accepts: dict

    def source_line(self, key):
        """Water flows on the line from the outlet of the element to its junction"""
        bus = self.graph.buses[self.graph.outlet[key]]
        return self.out_wet[key] and any(self.accepts[target] for target in bus.targets)

    def target_line(self, key):
        """Water flows on the line from the junction to the inlet of the element"""
        bus = self.graph.buses[self.graph.inlet[key]]
        return any(self.out_wet[source] for source in bus.sources) and self.accepts[key]

    def through(self, key):
        """Water flows through the element"""
        return self.out_wet[key] and self.accepts[key]


def compute_water(graph):
    out_wet = dict.fromkeys(graph.nodes, False)
    accepts = dict.fromkeys(graph.nodes, False)

    def fed(key):
        return key in graph.inlet and any(
            out_wet[source] for source in graph.buses[graph.inlet[key]].sources
        )

    def drained(key):
        return key in graph.outlet and any(
            accepts[target] for target in graph.buses[graph.outlet[key]].targets
        )

    def port_out_wet(node):
        """What comes in by a further inlet, e.g. air, isn't passed on by the element

        A station can overflow without delivering water.
        """
        if node.port in INLET_PORTS:
            return fed(node.key)
        return node.parent.kind == "S" or out_wet[node.parent.key]

    def port_accepts(node):
        return node.parent.state["passes"] if node.port in INLET_PORTS else drained(node.key)

    changed = True
    while changed:
        changed = False
        for key, node in graph.nodes.items():
            if not node.state["passes"]:
                continue
            is_port = node.kind == PORT
            # tanks are sources if they hold water, other elements if their line starts there
            if not out_wet[key] and (
                port_out_wet(node)
                if is_port
                else node.state.get("delivers", True)
                and (node.state.get("reservoir", key not in graph.inlet) or fed(key))
            ):
                out_wet[key] = changed = True
            outlets = [port for port in node.ports if port.port not in INLET_PORTS]
            if not accepts[key] and (
                port_accepts(node)
                if is_port
                else node.kind in ("C", "S")
                or (key not in graph.outlet and not outlets)
                or drained(key)
                or any(accepts[port.key] for port in outlets)
            ):
                accepts[key] = changed = True
    return Water(graph, out_wet, accepts)


# ---------------------------------------------------------------------------
# Compact repetitions
# ---------------------------------------------------------------------------


@dataclass
class DrawnWater:
    """Where water flows on lines standing for those of several elements: if it does on one"""

    water: Water
    members: dict  # drawn node key -> node keys

    def source_line(self, key):
        outlets = self.water.graph.outlet
        return any(self.water.source_line(each) for each in self.members[key] if each in outlets)

    def target_line(self, key):
        inlets = self.water.graph.inlet
        return any(self.water.target_line(each) for each in self.members[key] if each in inlets)

    def through(self, key):
        return any(self.water.through(each) for each in self.members[key])


def draw_repetitions_once(graph, water, texts, language):
    """The graph with one element for each compact repetition, and its water

    The states of the elements and where water flows are those of the single elements. So water
    flows behind repeated valves and pumps only if one of the lines has an open valve and a
    running pump.
    """
    if not graph.compact:
        return graph, water
    members = defaultdict(list)
    for key in graph.nodes:
        members[drawn_key(graph, key)].append(key)
    nodes = {}
    for key, keys in members.items():
        first = graph.nodes[keys[0]]
        if owner_of(key) not in graph.compact:
            nodes[key] = first
            continue
        repeated = [graph.nodes[each] for each in keys]
        nodes[key] = node = Node(key, first.kind, first.order, first.anonymous, port=first.port)
        node.count = len(repeated)
        if first.kind == PORT:
            node.parent = nodes[owner_of(key)]
            node.parent.ports.append(node)
        else:
            common_state(node, repeated, texts, language)
    connections = []
    for sources, targets in graph.connections:
        drawn_sources = {drawn_key(graph, key): medium for key, medium in sources.items()}
        for target in dict.fromkeys(drawn_key(graph, key) for key in targets):
            # connections between the repeated elements aren't visible
            visible_sources = {
                key: medium
                for key, medium in drawn_sources.items()
                if owner_of(key) != owner_of(target) or owner_of(key) not in graph.compact
            }
            if visible_sources:
                connections.append((visible_sources, [target]))
    connected = {key for ends in connections for keys in ends for key in keys}
    for node in nodes.values():
        node.ports = [port for port in node.ports if port.key in connected]
    nodes = {key: node for key, node in nodes.items() if node.kind != PORT or key in connected}
    return build_graph(nodes, connections, frames=graph.frames), DrawnWater(water, members)


def is_in_operation(node):
    """Whether an element does its job, None if this isn't known"""
    state = node.state
    if state["operating_state"] in BLOCKING_STATES:
        return False
    if node.kind in TURNING_KINDS:
        is_known, works = state["known"], state["running"]
    elif node.kind in TREATING_KINDS:
        is_known, works = node.spec.get("active") is not None, state["active"]
    elif node.kind == "V":
        is_known, works = node.spec.get("open") is not None, state["state"] == "valve_open"
    elif node.kind == "W":
        is_known, works = state["overflowing"] is not None, state["overflowing"]
    elif node.kind == "S":
        is_known, works = state["known"], state["delivers"]
    else:
        is_known, works = state["operating_state"] is not None, True
    return works if is_known else None


def number_range(numbers, decimals, unit, language, format_text=format_number):
    """The number, or the lowest and highest one if they aren't shown as the same"""
    low, high = (format_text(number, decimals, language) for number in (min(numbers), max(numbers)))
    return with_unit(low if low == high else f"{low}–{high}", unit)


def count_in_operation(repeated, texts):
    """E.g. "4 of 5, 1 fault", empty if nothing is known about them"""
    kind, count = repeated[0].kind, len(repeated)
    in_operation = [is_in_operation(each) for each in repeated]
    faults = sum(each.state["operating_state"] == "fault" for each in repeated)
    parts = []
    if any(each is not None for each in in_operation):
        # tanks and others are in operation unless their data says otherwise
        assumed = kind not in (*TURNING_KINDS, *TREATING_KINDS, "V", "W")
        working = sum(assumed if each is None else each for each in in_operation)
        parts.append(texts["count"].format(count=working, total=count))
    if faults:
        parts.append(f"{faults} {texts['fault'] if faults == 1 else texts['faults']}")
    return ", ".join(parts)


def common_numbers(repeated, language):
    """The state with the total flow of repeated elements, or the range of their values"""
    kind = repeated[0].kind
    has_level = any(each.state.get("has_level") for each in repeated)
    state = {"text": "", "flow": math.nan, "has_level": has_level}
    if not any(each.state["text"] for each in repeated):
        return state
    numbers = [headline_number(each) for each in repeated]
    units = {unit_of(each, DEFAULT_SENSOR_UNITS.get(kind)) for each in repeated}
    known = [number for number in numbers if not is_missing(number)]
    decimals = repeated[0].spec.get("decimals")
    has_flow = any("flow" in each.spec for each in repeated)
    if len(units) > 1 or not known or (has_level and has_flow):
        return state | {"text": NO_DATA}
    unit = units.pop()
    if has_level:
        return state | {"text": number_range(known, decimals, unit, language, format_level)}
    if kind not in ("I", "O", "f"):
        return state | {"text": number_range(known, decimals, unit, language)}
    # a missing flow makes the total unknown
    flow = sum(numbers)
    text = with_unit(format_number(flow, decimals, language), unit)
    return state | {"text": text, "flow": flow, "unit": unit}


def common_fill(repeated, texts, language):
    """The mean fill of repeated tanks or stations in service, and the range of the fills"""
    fills = [
        each.state["fill"]
        for each in repeated
        if each.state["fill"] is not None and each.state["operating_state"] not in BLOCKING_STATES
    ]
    if not fills:
        return None, NO_DATA
    percents = number_range([100 * fill for fill in fills], 0, None, language)
    return sum(fills) / len(fills), texts["percent"].format(value=percents)


def common_detail(repeated, language):
    """The range of the detail shown in repeated tanks, None if they don't show the same one

    Like for their fill, only the tanks in service count.
    """
    repeated = [each for each in repeated if each.state["operating_state"] not in BLOCKING_STATES]
    details = [each.state.get("shown_detail") for each in repeated]
    names = {detail.name if detail else None for detail in details}
    if len(names) != 1 or None in names:
        return None
    (name,) = names
    specs = [each.spec["details"][name] for each in repeated]
    specs = [spec if isinstance(spec, dict) else {"value": spec} for spec in specs]
    known = [spec["value"] for spec in specs if is_number(spec["value"])]
    if not all(spec["value"] is None or is_number(spec["value"]) for spec in specs):
        texts = {detail.value for detail in details}
        return Detail(name, texts.pop()) if len(texts) == 1 else None
    if len({spec.get("unit") for spec in specs}) > 1 or not known:
        return None
    decimals = specs[0].get("decimals")
    if decimals is None and all(isinstance(number, int) for number in known):
        decimals = 0  # whole numbers like counts
    return Detail(name, number_range(known, decimals, None, language), specs[0].get("unit") or "")


def common_working_state(repeated, count_text):
    """The common state of pumps, valves and other equipment"""
    kind, states = repeated[0].kind, [each.state for each in repeated]
    if kind in TURNING_KINDS:
        turns = [state["seconds_per_turn"] for state in states if state["running"]]
        return {
            "text": count_text,
            "known": any(state["known"] for state in states),
            "running": bool(turns),
            "seconds_per_turn": sum(turns) / len(turns) if turns else 1.0,
        }
    if kind == "V":
        valve_states = {state["state"] for state in states}
        valve_state = next(
            state
            for state in ("valve_open", "valve_closed", "valve_unknown")
            if state in valve_states
        )
        return {"text": "", "value_text": count_text, "state": valve_state}
    active = any(state["active"] for state in states)
    return {"text": "", "value_text": count_text, "active": active}


def common_kind_state(repeated, texts, language):
    """What the state of an element standing for several ones has depending on its kind"""
    kind, states = repeated[0].kind, [each.state for each in repeated]
    count_text = count_in_operation(repeated, texts)
    if kind == "V" or kind in TURNING_KINDS or kind in TREATING_KINDS:
        return common_working_state(repeated, count_text)
    if kind == "W":
        known = [state["overflowing"] for state in states if state["overflowing"] is not None]
        return {
            "text": count_text or texts["no_data"],
            "overflowing": any(known) if known else None,
        }
    if kind == "C":
        fill, fill_text = common_fill(repeated, texts, language)
        equipment = common_equipment([state["equipment"] for state in states])
        state = {"text": count_text or fill_text, "fill": fill, "equipment": equipment}
        detail = common_detail(repeated, language)
        if detail is None:
            return state
        text = count_text or detail.value
        return state | {"text": text, "shown_detail": detail, "count_text": count_text}
    if kind == "S":
        fill, fill_text = common_fill(repeated, texts, language)
        level_text = fill_text if any(state["level_text"] for state in states) else ""
        state = {"fill": fill, "level_text": level_text, "status": count_text}
        return state | {"figures": station_figures(level_text, [], texts), "text": count_text}
    state = common_numbers(repeated, language)
    return state | {"text": count_text} if count_text else state


def common_equipment(equipment):
    """The equipment of an element standing for several tanks: running if it does in one"""

    def common(states):
        return any(states) if any(each is not None for each in states) else None

    names = dict.fromkeys(name for each in equipment for name in each)
    states = {name: [each[name] for each in equipment if name in each] for name in names}
    return {
        name: [common([mixer for mixers in each for mixer in mixers])]
        if name == "mixers"
        else common(each)
        for name, each in states.items()
    }


def tooltip_names(repeated):
    """The labels of repeated elements if all of them differ, otherwise their ids"""
    labels = [each.label or each.key for each in repeated]
    return labels if len(set(labels)) == len(labels) else [each.key for each in repeated]


def common_state(node, repeated, texts, language):
    """The label and state of an element standing for several ones, with their mean fill"""
    first = repeated[0]
    labels = list(dict.fromkeys(each.label for each in repeated))
    label = labels[0] if len(labels) == 1 else f"{labels[0]} – {labels[-1]}"
    node.spec = {
        **{key: first.spec[key] for key in ("shape", "open_top", "elevated") if key in first.spec},
        "label": f"{len(repeated)}× {label}".strip(),
    }
    operating_states = {each.state["operating_state"] for each in repeated}
    operating_state = None
    if "fault" in operating_states:
        operating_state = "fault"
    elif operating_states <= set(BLOCKING_STATES):
        operating_state = sorted(operating_states)[0]
    node.state = {
        **common_kind_state(repeated, texts, language),
        "operating_state": operating_state,
        # the elements with their texts, as far as they have any
        "details": [
            line.replace("\n", ", ")
            for each, name in zip(repeated, tooltip_names(repeated), strict=True)
            if (line := tooltip_text(each, name)) not in (name, f"{name}: {NO_DATA}")
        ],
    }


# ---------------------------------------------------------------------------
# Bands
# ---------------------------------------------------------------------------


@dataclass
class FlowBehind:
    """The flow on a line, given by the elements it leads to"""

    node: Node  # the element whose flow it is, or a junction whose lines have it in total
    value: float  # NaN without data, negative flows count as 0 in a total
    units: set
    is_complete: bool  # no flow is missing


def flow_behind(graph, key, visited=()):
    """The flow of an element, or the one of the first elements behind it with a flow

    This only applies as long as the line doesn't join others.
    """
    node = graph.nodes[key]
    if node.kind in ("O", "f", "W"):
        if node.count > 1:
            flow, unit = node.state.get("flow", math.nan), node.state.get("unit")
        else:
            name = "value" if node.kind == "f" else "flow"
            flow, unit = to_number(node.spec.get(name)), unit_of(node)
        missing = is_missing(flow)
        return FlowBehind(node, flow, set() if missing else {unit}, not missing)
    bus = graph.buses[graph.outlet[key]] if key in graph.outlet else None
    if bus is None or bus.sources != [key] or node.ports or key in visited:
        return FlowBehind(node, math.nan, set(), False)
    behind = [flow_behind(graph, target, (*visited, key)) for target in bus.targets]
    if len(behind) == 1:
        return behind[0]
    flows = [max(flow.value, 0) for flow in behind if not is_missing(flow.value)]
    return FlowBehind(
        node,
        sum(flows) if flows else math.nan,
        set().union(*(flow.units for flow in behind)),
        all(flow.is_complete for flow in behind),
    )


def has_bands(node):
    return node.kind == "J" and node.spec.get("bands", False)


def prepare_bands(graph, texts, language):
    """Thicknesses of the bands behind junctions by the flows, and their shares as texts"""
    junctions = {
        node.key: graph.buses[graph.outlet[node.key]].targets if node.key in graph.outlet else []
        for node in graph.nodes.values()
        if has_bands(node)
    }
    for key, targets in junctions.items():
        if not targets or graph.buses[graph.outlet[key]].sources != [key]:
            raise invalid_data(
                f"{key} can only have bands if lines lead from it to further elements, which"
                " don't join lines of others"
            )
    behind_others = {target for targets in junctions.values() for target in targets}
    remaining = [key for key in junctions if key not in behind_others]
    while remaining:
        key = remaining.pop(0)
        junction, targets = graph.nodes[key], junctions[key]
        flows = {target: flow_behind(graph, target) for target in targets}
        units = set().union(*(flow.units for flow in flows.values()))
        if len(units) > 1:
            listed = ", ".join(sorted("no unit" if unit is None else unit for unit in units))
            raise invalid_data(
                f"the flows behind {key} must have the same unit for its bands, not {listed}"
            )
        total = sum(flow.value for flow in flows.values() if flow.value > 0)
        if total <= 0:
            continue
        # as thick as the band leading to it from another junction
        height = junction.band or BAND_HEIGHT * len(targets)
        junction.band = height
        # shares of a total without the missing flows would mislead
        has_shares = all(flow.is_complete for flow in flows.values())
        for target, flow in flows.items():
            if not flow.value > 0:
                continue
            graph.nodes[target].band = height * flow.value / total
            if has_shares:
                share = texts["percent"].format(
                    value=format_number(100 * flow.value / total, 0, language)
                )
                text = flow.node.state["text"]
                flow.node.state["text"] = f"{text} · {share}" if text else share
        feed = graph.buses[graph.inlet[key]] if key in graph.inlet else None
        if feed is not None and len(feed.sources) == len(feed.targets) == 1:
            source = graph.nodes[feed.sources[0]]
            if source.kind == "I":
                source.band = height
        remaining.extend(target for target in targets if target in junctions)


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------


def grid_up(value):
    return GRID * math.ceil(value / GRID - 1e-9)


def grid_down(value):
    return GRID * math.floor(value / GRID + 1e-9)


def text_width(text, font_size=LABEL_FONT_SIZE):
    return len(text) * font_size * CHAR_WIDTH_FACTOR


def fitting_width(text, font_size=LABEL_FONT_SIZE):
    """Like text_width, but more precise"""

    def factor(character):
        if character in NARROW_CHARACTERS:
            return NARROW_WIDTH_FACTOR
        if character in WIDE_CHARACTERS:
            return WIDE_WIDTH_FACTOR
        return CAPITAL_WIDTH_FACTOR if character.isupper() else CHAR_WIDTH_FACTOR

    return font_size * sum(factor(character) for character in text)


def shorten(text, width, font_size=LABEL_FONT_SIZE):
    """The text, or as much of its start as fits into the width"""
    if fitting_width(text, font_size) <= width:
        return text
    end = len(text) - 1
    while end > 1 and fitting_width(text[:end] + "…", font_size) > width:
        end -= 1
    return text[:end].rstrip() + "…"


@dataclass
class Size:
    width: float
    up: float  # extent above the line through the item
    down: float  # extent below the line


LINE_SIZE = Size(0, GRID, GRID)


def labels_width(*texts_and_sizes, minimum):
    """Width of an element: at least minimum, and its labels fit into it"""
    widest = max((text_width(text, size) for text, size in texts_and_sizes if text), default=0)
    return grid_up(max(minimum, widest + GRID))


@dataclass
class Body:
    """Shape of a tank, relative to the line through it, which is at height 0"""

    width: float
    top: float
    bottom: float
    profile: list  # (height above the bottom, half of the width there), straight in between
    overflow: float  # height of the line of the overflow
    is_open: bool = False

    @property
    def base(self):
        """The lowest height at which it has nearly its full width, i.e. above its cone"""
        return next(height for height, half in self.profile if half > 0.4 * self.width)

    def half_width(self, height):
        for (low, low_width), (high, high_width) in zip(
            self.profile, self.profile[1:], strict=False
        ):
            if low <= height <= high:
                return low_width + (high_width - low_width) * (height - low) / (high - low)
        return self.profile[-1][1]


# of an aerated tank: (position between the walls, radius, delay in seconds)
BUBBLES = (
    *((-0.75, 3, -0.3), (-0.5, 4, -1.5), (-0.28, 3, -0.8), (-0.05, 4, -2.1)),
    *((0.2, 3, -1.2), (0.42, 4, -0.1), (0.62, 3, -1.8), (0.8, 3, -0.9)),
)
GAS_HOLDER_RADIUS = 60
# The widths are multiples of two grid steps, so that lines can start at the center.
BODIES = {
    "basin": Body(160, -60, 20, [(0, 80), (80, 80)], -40, is_open=True),
    "clarifier": Body(160, -60, 60, [(0, 12), (40, 80), (120, 80)], -40, is_open=True),
    "digester": Body(120, -120, 40, [(0, 12), (40, 60), (120, 60), (160, 16)], -60),
    "gas_holder": Body(
        2 * GAS_HOLDER_RADIUS,
        -80,
        20,
        # a sphere on a flat base
        [
            (height, math.sqrt(GAS_HOLDER_RADIUS**2 - (height - 40) ** 2))
            for height in (0, 10, 20, 30, 40, 50, 60, 70, 80, 88, 94, 98, 100)
        ],
        -60,
    ),
    "silo": Body(80, -140, 40, [(0, 10), (40, 40), (180, 40)], -120),
    "tunnel": Body(240, -20, 20, [(0, 120), (40, 120)], -40),
}


def body_of(node):
    """The body of a tank, as rectangle unless it has a shape"""
    shape = node.spec.get("shape")
    if shape is not None:
        return BODIES[shape]
    profile = [(0, TANK_WIDTH / 2), (TANK_HEIGHT, TANK_WIDTH / 2)]
    bottom = -ELEVATED_TANK_LIFT if node.spec.get("elevated", False) else GRID
    top = bottom - TANK_HEIGHT
    return Body(TANK_WIDTH, top, bottom, profile, top + GRID, node.spec.get("open_top", False))


@dataclass
class Card:
    """The symbol of a station: its name, status and figures in rows"""

    width: float
    half_height: float
    text_width: float  # of the rows


def card_of(node):
    state = node.state
    widths = [fitting_width(node.label, STRONG_FONT_SIZE)]
    if state["status"]:
        widths.append(fitting_width(state["status"]) + 16)  # with the point before it
    widths += [fitting_width(f"{name}   {text}") for name, text in state["figures"]]
    margins = 2 * STATION_PADDING + (GAUGE_WIDTH + 8 if state["level_text"] else 0)
    width = min(grid_up(max(max(widths) + margins, MIN_STATION_WIDTH)), MAX_STATION_WIDTH)
    rows = 1 + bool(state["status"]) + len(state["figures"])
    # with its top and bottom on the grid, and room for the overflow above the line
    half_height = max(grid_up((rows * STATION_ROW_HEIGHT + STATION_PADDING) / 2), 2 * GRID)
    return Card(width, half_height, width - margins)


def port_offsets(node):
    """Heights of the lines of the further connections of an element, relative to its line"""
    if node.kind == "S":
        return {port.port: GRID - card_of(node).half_height for port in node.ports}
    if node.kind != "C":
        return {port.port: 2 * GRID for port in node.ports}
    body = body_of(node)
    below = max(body.bottom, GRID) + GRID
    has_sludge = any(port.port == "s" for port in node.ports)
    has_overflow = any(port.port == "o" for port in node.ports)
    offsets = {
        "o": body.overflow,
        # the overflow of a tunnel leaves it at the top, too
        "g": min(body.top, body.overflow if has_overflow else 0) - GRID,
        "s": below,
        "a": below + (GRID if has_sludge else 0),
    }
    return {port.port: offsets[port.port] for port in node.ports}


def stack_height(node):
    """Of the outlines of the further elements of a compact repetition, at most two"""
    return STACK_SHIFT * min(node.count - 1, 2)


def element_size(node):
    size = plain_element_size(node)
    size.up += stack_height(node)
    if node.band:
        size.up = max(size.up, node.band / 2 + 30)
        size.down = max(size.down, node.band / 2 + (30 if node.state.get("text") else 10))
    offsets = port_offsets(node).values()
    if not offsets:
        return size
    # the labels are above the lines from the top
    up = max(size.up, 30 - min(offsets)) if node.kind == "C" else size.up
    return Size(size.width, up, max(size.down, max(offsets) + GRID))


def plain_element_size(node):
    label, text = node.label, node.state.get("text", "")
    labels = [(label, LABEL_FONT_SIZE)]
    if node.kind in TURNING_KINDS:
        labels, minimum, up, down = [(label, STRONG_FONT_SIZE), (text, LABEL_FONT_SIZE)], 80, 50, 50
    elif node.kind in TREATING_KINDS and node.ports:
        # with the value above, as the line of the further outlet is below
        value_text = node.state.get("value_text", "")
        labels.append((value_text, LABEL_FONT_SIZE))
        minimum, up, down = 80, 50 + (20 if value_text else 0), 30
    elif node.kind in ("V", *TREATING_KINDS):
        # with the value below if it has a unit
        value_text = node.state.get("value_text", "")
        labels.append((value_text, LABEL_FONT_SIZE))
        minimum = 60 if node.kind == "V" else 80
        up, down = 50, (20 if node.kind == "V" else 30) + (20 if value_text else 0)
    elif node.kind == "W":
        height_text = node.state.get("height_text", "")
        labels += [(text, LABEL_FONT_SIZE), (height_text, LABEL_FONT_SIZE)]
        minimum, up, down = 60, 50, 60 if height_text else 40
    elif node.kind == "J" and text:
        labels.append((text, STRONG_FONT_SIZE))
        minimum, up, down = GRID, 60, 20
    elif node.kind == "J":
        minimum, up, down = GRID, 40 if label else 20, 20
    elif node.kind == "S":
        card = card_of(node)
        return Size(card.width + 2 * GRID, card.half_height + 10, card.half_height + 10)
    elif node.kind in ("I", "O") and node.state["has_level"]:
        labels.append((text, STRONG_FONT_SIZE))
        minimum, up, down = LAKE_WIDTH + 2 * GRID, 50, 50
    elif node.kind in ("I", "O"):
        labels.append((text, STRONG_FONT_SIZE))
        minimum, up, down = 60, 40 if label else 20, 40 if text else 20
    elif node.kind == "C" and node.spec.get("elevated", False):
        width = labels_width(*labels, minimum=TANK_WIDTH + 40) + 2 * GRID  # with the riser
        return Size(width, ELEVATED_TANK_LIFT + ELEVATED_TANK_HEIGHT + 30, 20)
    elif node.kind == "C":
        body = body_of(node)
        minimum, up, down = body.width + 40, 30 - body.top, body.bottom + 10
    else:  # sensors
        labels.append((text, STRONG_FONT_SIZE))
        minimum, up, down = 60, 60, 20
    return Size(labels_width(*labels, minimum=minimum), up, down)


def find_feedback(graph):
    """Connections closing cycles, found by a depth-first search in the order of the scheme

    The search runs on the elements and junctions as vertices ("node", key) and ("bus", index),
    where an element has the lines of its further connections, too. Returns the connections
    closing cycles as pairs of vertices, with the further connections as vertices of their own,
    and a topological order of the elements and junctions without these connections.
    """

    def owner(key):
        node = graph.nodes[key]
        return key if node.parent is None else node.parent.key

    def successors(vertex):
        """Pairs of the connection and the vertex it leads to"""
        kind, value = vertex
        if kind == "node":
            keys = [value, *(port.key for port in graph.nodes[value].ports)]
            return [
                ((("node", key), ("bus", graph.outlet[key])), ("bus", graph.outlet[key]))
                for key in keys
                if key in graph.outlet
            ]
        return [
            ((vertex, ("node", key)), ("node", owner(key))) for key in graph.buses[value].targets
        ]

    state, feedback, finished = {}, set(), []
    elements = [key for key, node in graph.nodes.items() if node.parent is None]
    fed = {owner(key) for key in graph.inlet}
    roots = [key for key in elements if key not in fed] + elements
    for root in roots:
        if ("node", root) in state:
            continue
        state["node", root] = "active"
        stack = [(("node", root), iter(successors(("node", root))))]
        while stack:
            vertex, children = stack[-1]
            connection, child = next(children, (None, None))
            if child is None:
                state[vertex] = "done"
                finished.append(vertex)
                stack.pop()
            elif state.get(child) == "active":
                feedback.add(connection)
            elif child not in state:
                state[child] = "active"
                stack.append((child, iter(successors(child))))
    return feedback, finished[::-1]


def isotonic(targets, weights):
    """Non-decreasing values closest to the targets (weighted least squares, pool adjacent violators)"""
    blocks = []  # [value, weight, count]
    for target, target_weight in zip(targets, weights, strict=True):
        blocks.append([target, target_weight, 1])
        # pool the last two blocks while they violate the order
        while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
            value, weight, count = blocks.pop()
            previous_value, previous_weight, previous_count = blocks.pop()
            total = previous_weight + weight
            value = (previous_value * previous_weight + value * weight) / total
            blocks.append([value, total, previous_count + count])
    return [value for value, _, count in blocks for _ in range(count)]


@dataclass
class Item:
    """Something in a column: an element, or a line passing it"""

    key: tuple  # ("node", key), or ("out", key, column) / ("in", key, column) for lines
    node: str
    column: int
    size: Size
    weight: float
    order: int
    y: float = 0.0
    left: list = field(default_factory=list)  # connected items in the column before
    right: list = field(default_factory=list)  # connected items in the column after
    # (connected item, weight of its pull, the item itself or its port with the line)
    pulls: list = field(default_factory=list)
    ports: list = field(default_factory=list)

    @property
    def element(self):
        """The key of the element, None for a line"""
        return self.node if self.key[0] == "node" else None

    @property
    def owner(self):
        return self

    @property
    def points(self):
        """Where lines can meet the item"""
        return [self, *self.ports]


@dataclass
class PortItem:
    """Further connection of an element, at a fixed distance from the line through it"""

    key: tuple  # ("node", key)
    owner: Item
    offset: float
    left: list = field(default_factory=list)
    right: list = field(default_factory=list)

    @property
    def y(self):
        return self.owner.y + self.offset

    @property
    def column(self):
        return self.owner.column


@dataclass
class Joint:
    """Lines between the columns gap and gap + 1: a junction, or a line passing on"""

    gap: int
    left: list  # item keys
    right: list
    bus: int | None


SOURCE, TARGET = "source", "target"
STILL = "still"  # water without a definite direction


@dataclass
class Connector:
    """Lines in a gap between columns, joined by a vertical line unless straight"""

    gap: int
    left: list  # (y, wet, medium) of the lines from the column before
    right: list  # (y, wet, medium) of the lines to the column after
    # (y, SOURCE or TARGET, wet, medium): where water enters and leaves the vertical line
    ends: list
    # (y at the left, y at the right, thickness, wet, medium) of bands instead of the lines
    bands: list = field(default_factory=list)
    track: int = 0
    x: float = 0.0

    @property
    def straight(self):
        return (
            len(self.left) == 1
            and len(self.right) == 1
            and len(self.ends) == 2
            and self.left[0][0] == self.right[0][0]
        )

    @property
    def low(self):
        return min(end[0] for end in self.ends)

    @property
    def high(self):
        return max(end[0] for end in self.ends)


@dataclass
class Lane:
    """Line below the diagram, returning against the direction of the columns"""

    y: float
    start: Connector
    end: Connector
    wet: bool
    medium: str = WATER_MEDIUM


def overlap(connector, other):
    """Whether the vertical lines would be too close on the same track"""
    return (
        connector.low < other.high + TRACK_SHARING_GAP
        and other.low < connector.high + TRACK_SHARING_GAP
    )


def track_cost(connector, other):
    """Crossings, and much more for touching lines, with the vertical of connector left of other's"""
    cost = 0
    left_ys = {line[0] for line in other.left}
    for y, *_ in connector.right:
        # from connector's vertical line to the right, passing other's
        if other.low < y < other.high:
            cost += 1
        elif y in (other.low, other.high) or y in left_ys:
            cost += TOUCH_COST
    for y, *_ in other.left:
        # from the left to other's vertical line, passing connector's
        if connector.low < y < connector.high:
            cost += 1
        elif y in (connector.low, connector.high):
            cost += TOUCH_COST
    return cost


def assign_tracks(connectors):
    """Tracks of the vertical lines in a gap, ordered to avoid crossing and touching lines

    Returns the number of tracks.
    """
    connectors = sorted(connectors, key=lambda connector: (connector.low, connector.high))
    count = len(connectors)
    costs = [[track_cost(connector, other) for other in connectors] for connector in connectors]

    def total(order):
        return sum(costs[first][second] for first, second in combinations(order, 2))

    def insertion_cost(order, index, position):
        return sum(costs[before][index] for before in order[:position]) + sum(
            costs[index][after] for after in order[position:]
        )

    if count <= MAX_PERMUTED_TRACKS:
        order = min(permutations(range(count)), key=total)
    else:
        # inserting each one where it adds the least cost
        order = []
        for index in range(count):
            position = min(
                range(len(order) + 1),
                key=lambda position, index=index: insertion_cost(order, index, position),
            )
            order.insert(position, index)
    for position, index in enumerate(order):
        connector = connectors[index]
        connector.track = 1 + max(
            (
                connectors[before].track
                for before in order[:position]
                if overlap(connectors[before], connector)
            ),
            default=-1,
        )
    return 1 + max(connector.track for connector in connectors)


class Layout:
    """Columns from left to right in the direction of the flow, and the lines between them"""

    def __init__(self, graph, water):
        self.graph = graph
        self.water = water
        self.feedback, topological_order = find_feedback(graph)
        self.ranks = self.rank(topological_order)
        self.bus_gaps = {
            bus.index: max(self.ranks[key] for key in self.forward_sources(bus))
            for bus in graph.buses
        }
        self.columns, self.items, self.joints = self.build_columns()
        self.crossings = self.order_columns()
        # from the inner to the outer ones
        self.frames = sorted(graph.frames, key=lambda frame: len(frame.keys))
        # (item, item below it, distance in grid units) around the frames
        self.clearances = []
        self.place_vertically()
        self.straighten_lines()
        self.separate_aligned_lines()
        self.connectors, self.lanes = self.build_connectors()
        self.place_horizontally()

    def forward_sources(self, bus):
        return [
            key for key in bus.sources if (("node", key), ("bus", bus.index)) not in self.feedback
        ]

    def forward_targets(self, bus):
        return [
            key for key in bus.targets if (("bus", bus.index), ("node", key)) not in self.feedback
        ]

    def forward_inlet(self, key):
        bus = self.graph.inlet.get(key)
        return None if bus is None or (("bus", bus), ("node", key)) in self.feedback else bus

    def forward_outlet(self, key):
        bus = self.graph.outlet.get(key)
        return None if bus is None or (("node", key), ("bus", bus)) in self.feedback else bus

    def connections_of(self, key):
        """The element and its further connections"""
        return [key, *(port.key for port in self.graph.nodes[key].ports)]

    def inlets(self, key):
        """Pairs of the element or its further inlets and the junctions feeding them"""
        inlets = [(each, self.forward_inlet(each)) for each in self.connections_of(key)]
        return [(each, bus) for each, bus in inlets if bus is not None]

    def rank(self, topological_order):
        """Columns of the elements: each one right of all elements flowing into it"""
        buses, nodes = self.graph.buses, self.graph.nodes
        ranks, bus_ranks = {}, {}

        def rank_all_connections(key, rank):
            for each in self.connections_of(key):
                ranks[each] = rank

        for kind, value in topological_order:
            if kind == "bus":
                bus_ranks[value] = max(ranks[key] for key in self.forward_sources(buses[value]))
            else:
                rank_all_connections(
                    value, max((bus_ranks[bus] + 1 for _, bus in self.inlets(value)), default=0)
                )
        # Lines starting without inflow, like a further inflow joining later, start right before
        # where they join, instead of running all along from the left.
        pullable = {}
        for kind, key in topological_order:
            if kind == "node":
                pullable[key] = all(
                    self.forward_targets(buses[bus]) == [inlet]
                    and all(
                        pullable[(nodes[source].parent or nodes[source]).key]
                        for source in self.forward_sources(buses[bus])
                    )
                    for inlet, bus in self.inlets(key)
                )
        for kind, key in reversed(topological_order):
            if kind == "node" and pullable[key]:
                targets = [
                    target
                    for outlet in map(self.forward_outlet, self.connections_of(key))
                    if outlet is not None
                    for target in self.forward_targets(buses[outlet])
                ]
                if targets:
                    rank_all_connections(
                        key, max(ranks[key], min(ranks[target] for target in targets) - 1)
                    )
        used = {rank: index for index, rank in enumerate(sorted(set(ranks.values())))}
        return {key: used[rank] for key, rank in ranks.items()}

    def bundles(self, keys, media):
        """Lines of a junction from or to the same column, which can share one, by their medium"""
        if any(self.graph.nodes[key].band for key in keys):
            return [[key] for key in keys]
        bundles = defaultdict(list)
        for key in keys:
            bundles[self.ranks[key], media[key]].append(key)
        return list(bundles.values())

    def build_columns(self):
        """Items of the columns, with lines passing columns, and the joints between them

        Lines of a junction from or to the same column pass the columns in between as one line.
        """
        graph = self.graph
        columns = [[] for _ in range(max(self.ranks.values()) + 1)]
        items, joints = {}, []
        self.carried = {}  # ("out" or "in", key) of a line passing columns -> elements it is of

        def add(key, node_key, column, size, weight):
            items[key] = Item(key, node_key, column, size, weight, graph.nodes[node_key].order)
            columns[column].append(items[key])
            return key

        port_buses = {
            bus.index
            for bus in graph.buses
            if any(graph.nodes[key].kind == PORT for key in bus.sources + bus.targets)
        }
        for key, node in graph.nodes.items():
            if node.parent is not None:
                continue
            at_port = graph.inlet.get(key) in port_buses or graph.outlet.get(key) in port_buses
            weight = PORT_WEIGHT if at_port else 1
            element = items[add(("node", key), key, self.ranks[key], element_size(node), weight)]
            for port, offset in port_offsets(node).items():
                # in grid units like all heights until they are final
                item = PortItem(("node", f"{key}.{port}"), element, offset / GRID)
                element.ports.append(item)
                items[item.key] = item
        for bus in graph.buses:
            gap = self.bus_gaps[bus.index]
            line_weight = PORT_WEIGHT if bus.index in port_buses else LINE_WEIGHT
            left, right = [], []
            for keys in self.bundles(self.forward_sources(bus), graph.source_media):
                key, previous = keys[0], [("node", key) for key in keys]
                self.carried["out", key] = keys
                for column in range(self.ranks[key] + 1, gap + 1):
                    line = add(("out", key, column), key, column, LINE_SIZE, line_weight)
                    joints.append(Joint(column - 1, previous, [line], None))
                    previous = [line]
                left.extend(previous)
            for keys in self.bundles(self.forward_targets(bus), graph.target_media):
                key, following = keys[0], [("node", key) for key in keys]
                self.carried["in", key] = keys
                for column in range(self.ranks[key] - 1, gap, -1):
                    line = add(("in", key, column), key, column, LINE_SIZE, line_weight)
                    joints.append(Joint(column, [line], following, None))
                    following = [line]
                right.extend(following)
            joints.append(Joint(gap, left, right, bus.index))
        for joint in joints:
            # A line between two items is straight if they are at the same height, while the
            # items of a junction are connected by its vertical line anyway.
            pull = 1 if len(joint.left) == len(joint.right) == 1 else JUNCTION_PULL
            for keys, other_keys, side in (
                (joint.left, joint.right, "right"),
                (joint.right, joint.left, "left"),
            ):
                for key in keys:
                    item, others = items[key], [items[other] for other in other_keys]
                    getattr(item, side).extend(others)
                    if item.owner is not item:
                        # elements follow the line through them rather than the others
                        getattr(item.owner, side).extend(others)
                        item.owner.pulls.extend((other, JUNCTION_PULL, item) for other in others)
                    else:
                        item.pulls.extend((other, pull, item) for other in others)
        return columns, items, joints

    def count_crossings(self):
        """Crossings of lines of different joints, approximated by direct lines between items"""
        positions = {}
        for column in self.columns:
            positions.update(positions_in(column))
        lines_by_gap = defaultdict(list)
        for number, joint in enumerate(self.joints):
            lines_by_gap[joint.gap].extend(
                (positions[left], positions[right], number)
                for left in joint.left
                for right in joint.right
            )
        return sum(
            1
            for lines in lines_by_gap.values()
            for (left, right, joint), (other_left, other_right, other_joint) in combinations(
                lines, 2
            )
            if joint != other_joint and (left - other_left) * (right - other_right) < 0
        )

    def reorder_column(self, index, forward):
        """Sort a column by the mean positions of its neighbors in the column before / after"""
        neighbor_column = self.columns[index - 1 if forward else index + 1]
        positions = positions_in(neighbor_column)
        current = {item.key: position for position, item in enumerate(self.columns[index])}

        def barycenter(item):
            neighbors = item.left if forward else item.right
            if not neighbors:
                return current[item.key]
            return sum(positions[neighbor.key] for neighbor in neighbors) / len(neighbors)

        self.columns[index].sort(key=lambda item: (barycenter(item), current[item.key]))

    def order_columns(self):
        """Order of the items from top to bottom: as in the scheme, unless that causes crossings"""
        for column in self.columns:
            column.sort(key=lambda item: item.order)
        best, best_columns = self.count_crossings(), [list(column) for column in self.columns]
        count = len(self.columns)
        for sweep in range(ORDER_SWEEPS):
            if best == 0:
                break
            forward = sweep % 2 == 0
            for index in range(1, count) if forward else range(count - 2, -1, -1):
                self.reorder_column(index, forward)
            crossings = self.count_crossings()
            if crossings < best:
                best, best_columns = crossings, [list(column) for column in self.columns]
        self.columns = best_columns
        return best

    def place_vertically(self):
        """Heights of the lines through the items

        Each item is pulled to the mean height of its neighbors, keeping the order and the
        distances of the items in its column. Positions are in grid units until the end.
        """
        self.relax()
        if self.frames:
            self.arrange_frames()
            self.relax()
        if self.frames or any(node.band for node in self.graph.nodes.values()):
            self.straighten()
        placed = [item for column in self.columns for item in column]
        top = min(item.y * GRID - item.size.up for item in placed)
        shift = grid_up(MARGIN - top)
        for item in placed:
            item.y = item.y * GRID + shift
            for port in item.ports:
                port.offset *= GRID

    def relax(self):
        for column in self.columns:
            for item, offset in zip(column, column_offsets(column), strict=True):
                item.y = offset
        for sweep in range(POSITION_SWEEPS + 1):
            for column in self.columns if sweep % 2 == 0 else self.columns[::-1]:
                place_column(column, on_grid=sweep == POSITION_SWEEPS)

    def frame_columns(self, frame):
        ranks = [self.ranks[key] for key in frame.keys]
        return range(min(ranks), max(ranks) + 1)

    def frame_heights(self, frame):
        """Top and bottom of a frame around its elements and the frames within it"""
        elements = [self.items["node", key] for key in frame.keys]
        top = min(item.y - item.size.up for item in elements)
        bottom = max(item.y + item.size.down for item in elements)
        for inner in self.frames[: self.frames.index(frame)]:
            if set(inner.keys) <= set(frame.keys):
                inner_top, inner_bottom = self.frame_heights(inner)
                top, bottom = min(top, inner_top), max(bottom, inner_bottom)
        return top - FRAME_LABEL_HEIGHT, bottom + FRAME_PADDING

    def arrange_frames(self):
        """Orders the items such that a frame is above or below everything else in its columns"""
        clearances = {}
        columns = self.arrange(dict(enumerate(self.columns)), self.frames, clearances)
        self.columns = [columns[index] for index in range(len(self.columns))]
        self.clearances = [(*items, distance) for items, distance in clearances.values()]

    def arrange(self, columns, frames, clearances):
        """(Parts of) columns ordered by the heights of their items, with each frame in one piece

        Frames have the same order in all columns they share, so there always are heights with
        the distances between the elements in and around the frames, which are collected.
        """
        outer = [
            frame
            for index, frame in enumerate(frames)
            if not any(set(frame.keys) <= set(other.keys) for other in frames[index + 1 :])
        ]
        blocks = []
        for frame in outer:
            inner = [other for other in frames if other is not frame]
            inner = [other for other in inner if set(other.keys) <= set(frame.keys)]
            parts = {
                index: [item for item in columns[index] if item.element in frame.keys]
                for index in self.frame_columns(frame)
            }
            blocks.append((mean_height(parts.values()), self.arrange(parts, inner, clearances)))
        blocks.sort(key=lambda block: block[0])
        framed = {key for frame in outer for key in frame.keys}
        arranged = {}
        for index, column in columns.items():
            spanning = [(height, parts) for height, parts in blocks if index in parts]
            heights = isotonic(
                [mean_height([parts[index]]) if parts[index] else y for y, parts in spanning],
                [1] * len(spanning),
            )
            entries = [
                (height, False, number, parts)
                for number, (height, (_, parts)) in enumerate(zip(heights, spanning, strict=True))
            ]
            entries += [
                (item.y, True, number, {index: [item]})
                for number, item in enumerate(column)
                if item.element not in framed
            ]
            entries.sort(key=lambda entry: entry[:3])
            arranged[index] = [item for *_, parts in entries for item in parts[index]]
            # lines can pass frames
            solid = [
                [item for items in parts.values() for item in items]
                for *_, parts in entries
                if any(item.element for items in parts.values() for item in items)
            ]
            for above, below in zip(solid, solid[1:], strict=False):
                self.keep_apart(above, below, frames, clearances)
        return arranged

    def keep_apart(self, above, below, frames, clearances):
        """Distances between all elements above and below the border of at least one frame"""

        def borders(item):
            return sum(item.element in frame.keys for frame in frames)

        if not any(borders(item) for item in above + below):
            return
        for item in above:
            down = item.size.down + FRAME_PADDING * (borders(item) + 1)
            for other in below:
                up = other.size.up + FRAME_LABEL_HEIGHT * borders(other)
                clearances[item.key, other.key] = (item, other), grid_up(down + up) // GRID

    def straighten(self):
        """Heights with the least bends of the lines, keeping frames and everything else apart

        The solution of a linear program: the differences between the heights of connected items
        are minimal in total, and items stay where they are if that is just as good.
        """
        items = [item for column in self.columns for item in column]
        number = {item.key: index for index, item in enumerate(items)}
        # (weight, item, other item, difference of their heights for a straight line)
        lines = [
            (pull, item, other.owner, other.owner.y - other.y + own.y - item.y)
            for item in items
            for other, pull, own in item.pulls
            if other.owner.column > item.column
        ]
        distances = [
            (above, below, separation(above, below) // GRID)
            for column in self.columns
            for above, below in zip(column, column[1:], strict=False)
        ] + self.clearances
        # variables: heights, how far lines are from being straight, and how far items move
        moves, bends = len(items), 2 * len(items)
        rows = [
            ({number[above.key]: 1, number[below.key]: -1}, -distance)
            for above, below, distance in distances
        ]
        for index, item in enumerate(items):
            rows += [({index: s, moves + index: -1}, s * item.y) for s in (1, -1)]
        for index, (_, item, other, difference) in enumerate(lines, bends):
            ends = number[item.key], number[other.key]
            rows += [({ends[1]: s, ends[0]: -s, index: -1}, s * difference) for s in (1, -1)]
        cells = [
            (value, row, column)
            for row, (values, _) in enumerate(rows)
            for column, value in values.items()
        ]
        values, row_numbers, column_numbers = zip(*cells, strict=True)
        solution = linprog(
            [0] * moves + [STAY_WEIGHT] * len(items) + [line[0] for line in lines],
            A_ub=coo_array(
                (values, (row_numbers, column_numbers)), shape=(len(rows), bends + len(lines))
            ).tocsr(),
            b_ub=[limit for _, limit in rows],
            bounds=(None, None),
            method="highs-ipm",  # faster than the default with many elements side by side
        )
        # rounding all heights in the same way keeps the distances
        for item, y in zip(items, solution.x, strict=False):
            item.y = math.floor(y + 0.5)

    def free_range(self, item):
        """Heights the item can take without getting too close to its neighbors in the column"""
        column = self.columns[item.column]
        position = column.index(item)
        low, high = -math.inf, math.inf
        if position > 0:
            low = column[position - 1].y + separation(column[position - 1], item)
        if position + 1 < len(column):
            high = column[position + 1].y - separation(item, column[position + 1])
        for above, below, distance in self.clearances:
            if below is item:
                low = max(low, above.y + distance * GRID)
            elif above is item:
                high = min(high, below.y - distance * GRID)
        return low, high

    def straighten_lines(self):
        """Lines passing columns at one height, straight from their element if possible

        Placed like the elements, such a line would bend in steps between the heights of its
        ends, while it only needs to bend once, if at all.
        """
        lines = defaultdict(list)
        for item in self.items.values():
            if item.key[0] != "node":
                lines[item.key[:2]].append(item)
        for line, items in lines.items():
            ranges = [self.free_range(item) for item in items]
            low, high = max(low for low, _ in ranges), min(high for _, high in ranges)
            if low <= high:
                ys = sorted(self.items["node", key].y for key in self.carried[line])
                y = min(max(ys[len(ys) // 2], low), high)
                for item in items:
                    item.y = y

    def separate_aligned_lines(self):
        """Moves items by a grid step, whose line would continue the one of an unrelated item

        An item at the height of an item in the neighboring column, which it isn't connected to,
        would have a line in the gap in between at the same height as the other item, looking
        connected to it, or blocking the order of the vertical lines in the gap.
        """
        right_lines, left_lines = {}, {}  # item key -> the joint or return line it is part of
        for number, joint in enumerate(self.joints):
            right_lines.update(dict.fromkeys(joint.left, number))
            left_lines.update(dict.fromkeys(joint.right, number))
        for vertex, child in self.feedback:
            if vertex[0] == "node":
                right_lines[vertex] = vertex
            else:
                left_lines[child] = child

        def aligned(item, y):
            """Unrelated items in the neighboring columns with lines at height y"""
            found = []
            if item.key in left_lines and item.column > 0:
                line = left_lines[item.key]
                found += [
                    other
                    for other in points_in(self.columns[item.column - 1])
                    if other.y == y and right_lines.get(other.key, line) != line
                ]
            if item.key in right_lines and item.column + 1 < len(self.columns):
                line = right_lines[item.key]
                found += [
                    other
                    for other in points_in(self.columns[item.column + 1])
                    if other.y == y and left_lines.get(other.key, line) != line
                ]
            return found

        def own(item):
            """Connected items of the line through the item, without those of its ports"""
            of_ports = {id(other) for port in item.ports for other in [*port.left, *port.right]}
            return [other for other in item.left + item.right if id(other) not in of_ports]

        def fits(item, y):
            low, high = self.free_range(item)
            return low <= y <= high

        unresolved = set()
        for _ in range(MAX_MOVES):
            conflict = next(
                (
                    (item, other)
                    for item in self.items.values()
                    for other in aligned(item, item.y)
                    if (item.key, other.key) not in unresolved
                ),
                None,
            )
            if conflict is None:
                return
            moves = [
                (item, item.y + step)
                for item in dict.fromkeys(conflicting.owner.key for conflicting in conflict)
                for item in [self.items[item]]
                for step in (GRID, -GRID)
                if fits(item, item.y + step)
                and not any(aligned(point, point.y + step) for point in item.points)
            ]
            if not moves:
                unresolved.add((conflict[0].key, conflict[1].key))
                continue
            # preferably without bending a straight line
            item, y = min(
                moves,
                key=lambda move: sum(
                    neighbor.y == point.y
                    for point in move[0].points
                    for neighbor in (
                        [*point.left, *point.right] if point.owner is not point else own(point)
                    )
                ),
            )
            item.y = y

    def line_wet(self, item_key, side):
        """Whether water flows on the line of an item, on the given side of a joint"""
        kind, key = item_key[0], item_key[1]
        if kind == "node":
            return self.water.source_line(key) if side == "left" else self.water.target_line(key)
        line_wet = self.water.source_line if kind == "out" else self.water.target_line
        return any(line_wet(each) for each in self.carried[kind, key])

    def line_medium(self, item_key, side):
        """What flows on the line of an item, on the given side of a joint"""
        kind, key = item_key[0], item_key[1]
        if kind == "out" or (kind == "node" and side == "left"):
            return self.graph.source_media[key]
        return self.graph.target_media[key]

    def build_connectors(self):
        """Lines in the gaps, and lines returning below the diagram to close cycles"""
        connectors, bus_connectors = [], {}
        for joint in self.joints:
            left, right = (
                [
                    (self.items[key].y, self.line_wet(key, side), self.line_medium(key, side))
                    for key in keys
                ]
                for keys, side in ((joint.left, "left"), (joint.right, "right"))
            )
            ends = [(y, SOURCE, *line) for y, *line in left]
            ends += [(y, TARGET, *line) for y, *line in right]
            connector = Connector(joint.gap, left, right, ends)
            connectors.append(connector)
            if joint.bus is not None:
                bus_connectors[joint.bus] = connector
                connector.bands = self.bands_of(joint, left, right)
        # (connector at the elements, connector of the junction, flowing to it, wet, medium)
        returns = []
        graph, water = self.graph, self.water
        for bus in graph.buses:
            sources = [
                key for key in bus.sources if (("node", key), ("bus", bus.index)) in self.feedback
            ]
            targets = [
                key for key in bus.targets if (("bus", bus.index), ("node", key)) in self.feedback
            ]
            for to_bus, returning, media, line_wet in (
                (True, sources, graph.source_media, water.source_line),
                (False, targets, graph.target_media, water.target_line),
            ):
                for keys in self.bundles(returning, media):
                    rank, medium = self.ranks[keys[0]], media[keys[0]]
                    lines = [(self.items["node", key].y, line_wet(key), medium) for key in keys]
                    role = SOURCE if to_bus else TARGET
                    connector = Connector(
                        rank if to_bus else rank - 1,
                        lines if to_bus else [],
                        [] if to_bus else lines,
                        [(y, role, *line) for y, *line in lines],
                    )
                    wet = any(wet for _, wet, _ in lines)
                    returns.append((connector, bus_connectors[bus.index], to_bus, wet, medium))
        bottom = grid_up(self.bottom())
        lanes = []
        # the shortest returning line nearest to the diagram
        returns.sort(key=lambda entry: abs(entry[0].gap - entry[1].gap))
        for number, (connector, bus_connector, to_bus, *line) in enumerate(returns):
            y = bottom + GRID * (number + 1)
            start, end = (connector, bus_connector) if to_bus else (bus_connector, connector)
            start.ends.append((y, TARGET, *line))
            end.ends.append((y, SOURCE, *line))
            lanes.append(Lane(y, start, end, *line))
            connectors.append(connector)
        return connectors, lanes

    def bands_of(self, joint, left, right):
        """The bands behind a junction, stacked on each other at it, or the one leading to it"""
        bus = self.graph.buses[joint.bus]
        source = self.graph.nodes[bus.sources[0]]
        if not source.band or source.kind not in ("J", "I"):
            return []
        if source.kind == "I":
            return [(left[0][0], right[0][0], source.band, *right[0][1:])]
        nodes = [self.graph.nodes[self.carried_node(key)] for key in joint.right]
        if not any(water for _, water, _ in right):  # thin lines from the one of the junction
            return [(left[0][0], y, 0, *line) for y, *line in right]
        bands, top = [], left[0][0] - source.band / 2
        for (y, *line), node in sorted(zip(right, nodes, strict=True), key=lambda band: band[0][0]):
            bands.append((top + node.band / 2, y, node.band, *line))
            top += node.band
        return bands

    def carried_node(self, item_key):
        kind, key = item_key[0], item_key[1]
        return key if kind == "node" else self.carried[kind, key][0]

    def bottom(self):
        """Lower end of the elements and frames"""
        return max(
            *(item.y + item.size.down for column in self.columns for item in column),
            *(self.frame_heights(frame)[1] for frame in self.frames),
            -math.inf,
        )

    def place_horizontally(self):
        gaps = defaultdict(list)
        for connector in self.connectors:
            if not connector.straight and not connector.bands:
                gaps[connector.gap].append(connector)
        tracks = {gap: assign_tracks(connectors) for gap, connectors in gaps.items()}
        band_gaps = {
            connector.gap
            for connector in self.connectors
            if connector.bands and not connector.straight
        }

        def gap_width(gap):
            width = GRID * (tracks[gap] + 1) if gap in tracks else 0
            return max(width, BAND_GAP) if gap in band_gaps else width

        widths = [max(item.size.width for item in column) for column in self.columns]
        for frame in self.frames:
            # its label fits into it
            columns = self.frame_columns(frame)
            missing = text_width(frame.label) + 2 * GRID - sum(widths[index] for index in columns)
            widths[columns[-1]] += grid_up(max(missing, 0))
        x = MARGIN
        self.gap_starts, self.gap_ends = {-1: x}, {}
        x += gap_width(-1)
        self.gap_ends[-1] = x
        self.column_lefts, self.column_widths = [], []
        for index, width in enumerate(widths):
            self.column_lefts.append(x)
            self.column_widths.append(width)
            x += width
            self.gap_starts[index] = x
            x += gap_width(index)
            self.gap_ends[index] = x
        self.width = x + MARGIN
        for connector in self.connectors:
            connector.x = self.gap_starts[connector.gap] + GRID * (connector.track + 1)
        self.height = max([self.bottom()] + [lane.y + PIPE_WIDTH for lane in self.lanes]) + MARGIN

    def draw(self, drawing):
        for frame in reversed(self.frames):
            columns, (top, bottom) = self.frame_columns(frame), self.frame_heights(frame)
            around = [other for other in self.frames if set(frame.keys) <= set(other.keys)]
            inset = FRAME_INSET * len(around)
            left = self.column_lefts[columns[0]] + inset
            right = self.column_lefts[columns[-1]] + self.column_widths[columns[-1]] - inset
            drawing.frame(left, top, right, bottom, frame.label)
        for index, column in enumerate(self.columns):
            left, width = self.column_lefts[index], self.column_widths[index]
            for item in column:
                if item.key[0] == "node":
                    draw_node(self.graph.nodes[item.node], left, width, item.y, self, drawing)
                else:
                    wet, medium = self.line_wet(item.key, None), self.line_medium(item.key, None)
                    drawing.line(left, item.y, left + width, item.y, wet, medium)
        for connector in self.connectors:
            start, end = self.gap_starts[connector.gap], self.gap_ends[connector.gap]
            if connector.bands:
                for left_y, right_y, *band in connector.bands:
                    drawing.band(start, left_y, end, right_y, *band)
                continue
            if connector.straight:
                y, *line = connector.left[0]
                drawing.line(start, y, end, y, *line)
                continue
            for y, *line in connector.left:
                drawing.line(start, y, connector.x, y, *line)
            for y, *line in connector.right:
                drawing.line(connector.x, y, end, y, *line)
            draw_vertical(connector, drawing)
        for lane in self.lanes:
            drawing.line(lane.start.x, lane.y, lane.end.x, lane.y, lane.wet, lane.medium)


def mean_height(columns):
    heights = [item.y for column in columns for item in column]
    return sum(heights) / len(heights)


def points_in(column):
    return [point for item in column for point in item.points]


def positions_in(column):
    """Positions of the items in their column, with the ports slightly above or below them"""
    return {
        point.key: index if point is item else index + point.offset * GRID / 1000
        for index, item in enumerate(column)
        for point in item.points
    }


def separation(above, below):
    """Minimal distance of the lines of neighboring items in a column"""
    return grid_up(above.size.down + below.size.up)


def column_offsets(column):
    """Positions of the items of a column packed as tightly as possible, in grid units"""
    offsets = [0]
    for above, below in zip(column, column[1:], strict=False):
        offsets.append(offsets[-1] + separation(above, below) // GRID)
    return offsets


def place_column(column, on_grid):
    offsets = column_offsets(column)
    desired = [
        sum((neighbor.y - (own.y - item.y)) * pull for neighbor, pull, own in item.pulls)
        / sum(pull for _, pull, _ in item.pulls)
        if item.pulls
        else item.y
        for item in column
    ]
    shifts = isotonic(
        [wish - offset for wish, offset in zip(desired, offsets, strict=True)],
        [item.weight for item in column],
    )
    for item, shift, offset in zip(column, shifts, offsets, strict=True):
        # rounding the non-decreasing shifts keeps the distances
        item.y = (math.floor(shift + 0.5) if on_grid else shift) + offset


def draw_vertical(connector, drawing):
    """Vertical line of a connector in pieces between its ends, each in the direction of the water"""
    ends = connector.ends
    ys = sorted({y for y, *_ in ends})
    for upper, lower in zip(ys, ys[1:], strict=False):
        down = any(role == SOURCE and wet and y <= upper for y, role, wet, _ in ends) and any(
            role == TARGET and wet and y >= lower for y, role, wet, _ in ends
        )
        up = any(role == SOURCE and wet and y >= lower for y, role, wet, _ in ends) and any(
            role == TARGET and wet and y <= upper for y, role, wet, _ in ends
        )
        # On one side there may only be lines with sludge, which joins the water on the other.
        sides = (
            common_medium(medium for y, _, _, medium in ends if y <= upper),
            common_medium(medium for y, _, _, medium in ends if y >= lower),
        )
        medium = next((medium for medium in sides if medium != WATER_MEDIUM), WATER_MEDIUM)
        if down and up:
            drawing.line(connector.x, upper, connector.x, lower, STILL, medium)
        elif up:
            drawing.line(connector.x, lower, connector.x, upper, True, medium)
        else:
            drawing.line(connector.x, upper, connector.x, lower, down, medium)


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------


def svg_text(x, y, text, css_class="hd-label", anchor="middle"):
    return (
        f'<text x="{x:g}" y="{y:g}" class="{css_class}" text-anchor="{anchor}">'
        f"{html.escape(text)}</text>"
    )


def path(line):
    return f"M{line[0]:g} {line[1]:g}L{line[2]:g} {line[3]:g}"


class Drawing:
    """Collects the parts of the diagram in the layers they are drawn in, and their extent"""

    def __init__(self):
        self.lines = []  # (x1, y1, x2, y2, water, medium) in the direction of the flow
        self.frames = []
        self.frame_areas = []  # (left, top, right, bottom)
        self.bands = []
        self.shapes = []
        self.labels = []
        self.bounds = [math.inf, math.inf, -math.inf, -math.inf]  # left, top, right, bottom
        self.flowing = False  # whether water flows on any line

    def include(self, left, top, right, bottom):
        self.bounds = [
            min(self.bounds[0], left),
            min(self.bounds[1], top),
            max(self.bounds[2], right),
            max(self.bounds[3], bottom),
        ]

    def line(self, x1, y1, x2, y2, water, medium=WATER_MEDIUM):
        """water: False, True for flowing water or STILL for water without direction

        The medium is what flows instead of water, if it isn't water.
        """
        if (x1, y1) != (x2, y2):
            self.lines.append((x1, y1, x2, y2, water, medium))
            self.flowing = self.flowing or bool(water)
            # the square line caps extend the line by half its width
            half = PIPE_WIDTH / 2
            self.include(
                min(x1, x2) - half, min(y1, y2) - half, max(x1, x2) + half, max(y1, y2) + half
            )

    def band(self, x1, y1, x2, y2, thickness, water, medium=WATER_MEDIUM):
        """A line with a thickness for its flow, thin without flow"""
        if x1 == x2:
            return
        middle = (x1 + x2) / 2
        x2 += 0.5  # without a gap to the next piece
        center = f"M{x1:g} {y1:.1f}C{middle:g} {y1:.1f} {middle:g} {y2:.1f} {x2:g} {y2:.1f}"
        # bands next to each other stay distinguishable
        half = max(thickness - BAND_SEPARATOR, 1) / 2
        self.include(x1, min(y1, y2) - half, x2, max(y1, y2) + half)
        if not water or not thickness:
            self.bands.append(
                f'<path d="{center}" fill="none" stroke="{IDLE_COLOR}" stroke-width="2"/>'
            )
            return
        self.flowing = True
        self.bands.append(
            f'<path d="M{x1:g} {y1 - half:.1f}C{middle:g} {y1 - half:.1f} {middle:g}'
            f" {y2 - half:.1f} {x2:g} {y2 - half:.1f}V{y2 + half:.1f}C{middle:g} {y2 + half:.1f}"
            f' {middle:g} {y1 + half:.1f} {x1:g} {y1 + half:.1f}Z" fill="{MEDIUM_COLORS[medium]}"/>'
            f'<path d="{center}" class="hd-flow"/>'
        )

    def shape(self, svg, left, top, right, bottom):
        self.shapes.append(svg)
        self.include(left, top, right, bottom)

    def frame(self, left, top, right, bottom, label):
        self.frame_areas.append((left, top, right, bottom))
        self.frames.append(
            f'<rect x="{left:g}" y="{top:g}" width="{right - left:g}" height="{bottom - top:g}"'
            f' rx="8" fill="{FRAME_COLOR}" stroke="{IDLE_COLOR}" stroke-width="1.5"/>'
        )
        self.include(left - 1, top - 1, right + 1, bottom + 1)
        self.label(left + 10, top + 20, label, "hd-label--frame", "start")

    def label(self, x, y, text, css_class="hd-label", anchor="middle"):
        if not text:
            return
        size = FONT_SIZES[css_class]
        width = text_width(text, size)
        left = x - {"start": 0, "middle": width / 2, "end": width}[anchor]
        self.include(left, y - 0.8 * size, left + width, y + 0.25 * size)
        self.labels.append(svg_text(x, y, text, css_class, anchor))

    def view_box(self):
        """Just around what is drawn"""
        left, top, right, bottom = self.bounds
        return (
            left - DIAGRAM_PADDING,
            top - DIAGRAM_PADDING,
            right - left + 2 * DIAGRAM_PADDING,
            bottom - top + 2 * DIAGRAM_PADDING,
        )

    def casing_at(self, x, y):
        """Gap of a crossing, in the background color there"""
        in_frame = any(
            left < x < right and top < y < bottom for left, top, right, bottom in self.frame_areas
        )
        half = PIPE_WIDTH / 2 + CASING_WIDTH
        return (
            f'<rect x="{x - half:g}" y="{y - half:g}" width="{2 * half:g}" height="{2 * half:g}"'
            f' fill="{FRAME_COLOR if in_frame else BACKGROUND_COLOR}"/>'
        )

    def crossings(self):
        """Horizontal lines crossing vertical ones"""
        verticals = [line for line in self.lines if line[0] == line[2]]
        return [
            (vertical[0], horizontal[1])
            for horizontal in self.lines
            if horizontal[1] == horizontal[3]
            for vertical in verticals
            if min(horizontal[0], horizontal[2]) < vertical[0] < max(horizontal[0], horizontal[2])
            and min(vertical[1], vertical[3]) < horizontal[1] < max(vertical[1], vertical[3])
        ]

    def svg(self):
        verticals = [line for line in self.lines if line[0] == line[2]]
        horizontals = [line for line in self.lines if line[0] != line[2]]
        # Horizontal lines are drawn over the vertical ones, with a casing in the background
        # color, so that crossing lines have a gap. The casing leaves out the ends, where lines
        # are connected.
        casings = "".join(
            f"M{min(x1, x2) + PIPE_WIDTH:g} {y1:g}H{max(x1, x2) - PIPE_WIDTH:g}"
            for x1, y1, x2, *_ in horizontals
            if abs(x2 - x1) > 2 * PIPE_WIDTH
        )
        casing = (
            f'<path d="{casings}" fill="none" stroke="{BACKGROUND_COLOR}"'
            f' stroke-width="{PIPE_WIDTH + 2 * CASING_WIDTH}"/>'
            if casings
            else ""
        )
        if self.frames:
            casing = "".join(self.casing_at(x, y) for x, y in self.crossings())
        return "".join(
            [
                *self.frames,
                *pipes(verticals),
                casing,
                *pipes(horizontals),
                *self.bands,
                *self.shapes,
                *self.labels,
            ]
        )


def pipes(lines):
    if not lines:
        return []
    # Square line caps close the corners where lines meet.
    caps = 'fill="none" stroke-linecap="square"'
    style = f'fill="none" stroke-width="{PIPE_WIDTH}" stroke-linecap="square"'
    parts = [f'<path d="{"".join(path(line) for line in lines)}" stroke="{IDLE_COLOR}" {style}/>']
    for medium in MEDIA:
        color = MEDIUM_COLORS[medium]
        medium_lines = [line for line in lines if line[5] == medium]
        idle = "".join(path(line) for line in medium_lines if not line[4])
        wet = "".join(path(line) for line in medium_lines if line[4])
        if idle and medium != WATER_MEDIUM:
            # a thin line shows what flows here at other times
            parts.append(f'<path d="{idle}" stroke="{color}" stroke-width="2" {caps}/>')
        if wet:
            parts.append(f'<path d="{wet}" stroke="{color}" {style}/>')
        if wet and medium == "air":
            parts.append(
                f'<path d="{wet}" stroke="{AIR_LINE_COLOR}" stroke-width="{PIPE_WIDTH - 3}" {caps}/>'
            )
    # separate paths, so that each line starts its dashes at its start on the grid
    parts.extend(
        f'<path d="{path(line)}" class="hd-flow"'
        + (f' style="stroke: {MUTED_TEXT_COLOR}"' if line[5] == "air" else "")
        + "/>"
        for line in lines
        if line[4] is True
    )
    return parts


def draw_through(node, left, width, y, layout, drawing):
    """Line through an element, whose outflow can be of another type than its inflow"""
    graph, key = layout.graph, node.key
    wet = layout.water.through(key)
    inflow = graph.target_media.get(key, graph.source_media.get(key, WATER_MEDIUM))
    outflow = graph.source_media.get(key, inflow)
    if inflow == outflow:
        drawing.line(left, y, left + width, y, wet, inflow)
        return
    middle = left + grid_down(width / 2)
    drawing.line(left, y, middle, y, wet, inflow)
    drawing.line(middle, y, left + width, y, wet, outflow)


def draw_ports(node, left, width, y, layout, drawing):
    """Lines of the further connections of an element, starting behind it"""
    water, graph = layout.water, layout.graph
    offsets = port_offsets(node)
    if node.kind == "C":
        body = body_of(node)
        body_left = left + grid_down((width - body.width) / 2)
        if node.spec.get("elevated", False):
            body_left = left + 3 * GRID + grid_down((width - 2 * GRID - TANK_WIDTH - 40) / 2)
        center = body_left + grid_up(body.width / 2)
        starts = {
            "o": (
                body_left + grid_down(body.width) - GRID,
                y + max(body.overflow, body.top + GRID),
            ),
            "g": (center, y + body.top + GRID),
            "s": (center, y + body.bottom - GRID),
            "a": (center - GRID, y + body.bottom - GRID),
        }
    elif node.kind == "S":
        card = card_of(node)
        right = left + grid_down((width - card.width) / 2) + card.width
        starts = {port: (right - GRID, y + offset) for port, offset in offsets.items()}
    else:
        middle = left + grid_down(width / 2)
        starts = dict.fromkeys(offsets, (middle, y))
    for port in node.ports:
        x, start = starts[port.port]
        line_y = y + offsets[port.port]
        if port.port in INLET_PORTS:
            wet, medium = water.target_line(port.key), graph.target_media[port.key]
            drawing.line(left, line_y, x, line_y, wet, medium)
            drawing.line(x, line_y, x, start, wet, medium)
        else:
            wet, medium = water.source_line(port.key), graph.source_media[port.key]
            drawing.line(x, start, x, line_y, wet, medium)
            drawing.line(x, line_y, left + width, line_y, wet, medium)


def draw_further_behind(node, outline, left, top, right, bottom, drawing):
    """The outlines of the further elements of a compact repetition behind its symbol"""
    shift = stack_height(node)
    if not shift:
        return
    drawing.shape(
        "".join(
            f'<g transform="translate({each} {-each})" fill="{BACKGROUND_COLOR}"'
            f' stroke="{IDLE_COLOR}" stroke-width="2.5">{outline}</g>'
            for each in range(shift, 0, -STACK_SHIFT)
        ),
        *(left, top - shift, right + shift, bottom),
    )


def draw_treating(node, center, y, lift, drawing):
    """A filter, separator or screen"""
    half_width = 28 if node.kind == "D" else 20
    extent = (center - half_width, y - 16, center + half_width, y + 16)
    box = (
        f'<rect x="{center - half_width + 2:g}" y="{y - 14:g}" height="28"'
        f' width="{2 * half_width - 4}"/>'
    )
    draw_further_behind(node, box, *extent, drawing)
    drawing.shape(TREATING_SYMBOLS[node.kind](center, y, node), *extent)
    value_text = node.state.get("value_text", "")
    # above, if there is a further outlet below
    text_y = y - 26 - lift if node.ports else y + 36
    label_y = y - 46 if node.ports and value_text else y - 26
    drawing.label(center, label_y - lift, node.label)
    drawing.label(center, text_y, value_text, text_class(node, "hd-label"))


def draw_junction(node, left, width, y, layout, drawing):
    """Like a sensor without its circle, or a block bands start from"""
    graph, key, center = layout.graph, node.key, left + width / 2
    if node.band:
        wet, medium = layout.water.through(key), graph.source_media[key]
        feeding = graph.buses[graph.inlet[key]].sources if key in graph.inlet else []
        start = left
        if not any(graph.nodes[source].band for source in feeding):
            start += grid_down(width / 2)
            drawing.line(left, y, start, y, wet, graph.target_media.get(key, medium))
        drawing.band(start, y, left + width, y, node.band, wet, medium)
    else:
        draw_through(node, left, width, y, layout, drawing)
    # hovering it shows details and state if any
    if node.state["details"] or node.state["operating_state"]:
        drawing.shape(
            f"<g><title>{tooltip_of(node)}</title>"
            f'<circle cx="{center:g}" cy="{y:g}" r="8" fill="transparent"/></g>',
            *(center - 8, y - 8, center + 8, y + 8),
        )
    top = y - max(node.band / 2 - 4, 0)
    drawing.label(center, top - 36 if node.state["text"] else top - 14, node.label)
    drawing.label(center, top - 14, node.state["text"], text_class(node, "hd-label--strong"))


def draw_node(node, left, width, y, layout, drawing):
    water, graph, key = layout.water, layout.graph, node.key
    center = left + width / 2
    # labels are above the outlines of further elements
    lift = stack_height(node)
    draw_ports(node, left, width, y, layout, drawing)
    if node.kind == "C":
        draw_tank(node, left, width, y, layout, drawing)
    elif node.kind == "S":
        draw_station(node, left, width, y, layout, drawing)
    elif node.kind == "I":
        # the line of a lake starts at its middle, i.e. behind it
        start = left + grid_down((width - (0 if node.state["has_level"] else ARROW_LENGTH)) / 2)
        wet = water.source_line(key) if key in graph.outlet else water.through(key)
        medium = graph.source_media.get(key, WATER_MEDIUM)
        if node.band:
            drawing.band(start, y, left + width, y, node.band, wet, medium)
        else:
            drawing.line(start, y, left + width, y, wet, medium)
        draw_arrow(node, start, y, wet, medium, drawing)
    elif node.kind == "O":
        end = left + grid_up((width - (0 if node.state["has_level"] else ARROW_LENGTH)) / 2)
        wet = water.target_line(key) if key in graph.inlet else water.through(key)
        medium = graph.target_media.get(key, WATER_MEDIUM)
        if node.band:
            drawing.band(left, y, end, y, node.band, wet, medium)
        else:
            drawing.line(left, y, end, y, wet, medium)
        draw_arrow(node, end, y, wet, medium, drawing)
    else:
        if node.kind == "J":
            draw_junction(node, left, width, y, layout, drawing)
            return
        draw_through(node, left, width, y, layout, drawing)
        if node.kind in TURNING_KINDS:
            extent = PUMP_RADIUS + 2
            draw_further_behind(
                node,
                f'<circle cx="{center:g}" cy="{y:g}" r="{PUMP_RADIUS}"/>',
                *(center - extent, y - extent, center + extent, y + extent),
                drawing,
            )
            drawing.shape(
                render_pump(center, y, node),
                *(center - extent, y - extent, center + extent, y + extent),
            )
            drawing.label(center, y - 30 - lift, node.label, "hd-label--strong")
            drawing.label(center, y + 42, node.state["text"], text_class(node, "hd-label"))
        elif node.kind == "V":
            drawing.shape(render_valve(center, y, node), center - 16, y - 24, center + 16, y + 12)
            drawing.label(center, y - 36, node.label)
            drawing.label(
                center, y + 32, node.state.get("value_text", ""), text_class(node, "hd-label")
            )
        elif node.kind in TREATING_KINDS:
            draw_treating(node, center, y, lift, drawing)
        elif node.kind == "W":
            draw_overflow(node, center, y, drawing)
        else:  # sensors
            drawing.shape(
                f"<g><title>{tooltip_of(node)}</title>"
                f'<circle cx="{center:g}" cy="{y:g}" r="7" fill="{BACKGROUND_COLOR}"'
                f' stroke="{symbol_color(node, TEXT_COLOR)}" stroke-width="2.5"/></g>',
                *(center - 9, y - 9, center + 9, y + 9),
            )
            drawing.label(center, y - 36, node.label)
            drawing.label(center, y - 14, node.state["text"], text_class(node, "hd-label--strong"))


def draw_overflow(node, center, y, drawing):
    drawing.shape(render_overflow(center, y, node), center - 9, y - 18, center + 9, y + 18)
    drawing.label(center, y - 36, node.label)
    drawing.label(center, y + 36, node.state["text"], text_class(node, "hd-label"))
    drawing.label(center, y + 54, node.state.get("height_text", ""))


def draw_arrow(node, x, y, wet, medium, drawing):
    """Arrow of an inflow or outflow starting at x, with its texts, or a lake around x"""
    if node.state["has_level"]:
        half = max(20, node.band / 2 + 4)
        extent = (x - LAKE_WIDTH / 2, y - half, x + LAKE_WIDTH / 2, y + half)
        drawing.shape(render_lake(x, y, half, node, medium), *extent)
        drawing.label(x, y - half - 9, node.label)
        css_class = text_class(node, "hd-label--strong")
        drawing.label(x, y + half + 19, node.state["text"], css_class)
        return
    half = max(13, node.band / 2 + 8)
    if node.kind == "O" or not node.band:
        symbol = render_arrow(x, y, half, node, wet, medium)
    else:  # the band starts without arrow, but has its tooltip
        symbol = (
            f'<g><title>{tooltip_of(node)}</title><rect x="{x:g}" y="{y - node.band / 2:g}"'
            f' width="{2 * ARROW_LENGTH}" height="{node.band:g}" fill="transparent"/></g>'
        )
    drawing.shape(symbol, x, y - half, x + ARROW_LENGTH, y + half)
    center = x + ARROW_LENGTH / 2
    drawing.label(center, y - half - 9, node.label)
    drawing.label(center, y + half + 19, node.state["text"], text_class(node, "hd-label--strong"))


def draw_station(node, x, width, y, layout, drawing):
    """A card with the name, the status, the level and further figures of a station"""
    water, graph, key, state = layout.water, layout.graph, node.key, node.state
    card = card_of(node)
    left = x + grid_down((width - card.width) / 2)
    right, half = left + card.width, card.half_height
    if key in graph.inlet:
        drawing.line(x, y, left, y, water.target_line(key), graph.target_media[key])
    if key in graph.outlet:
        drawing.line(right, y, x + width, y, water.source_line(key), graph.source_media[key])
    contents = graph.target_media.get(key) or graph.source_media.get(key) or WATER_MEDIUM
    extent = (left - 2, y - half - 2, right + 2, y + half + 2)
    box = (
        f'<rect x="{left:g}" y="{y - half:g}" width="{card.width:g}" height="{2 * half:g}" rx="8"/>'
    )
    draw_further_behind(node, box, *extent, drawing)
    rows = 1 + bool(state["status"]) + len(state["figures"])
    text_y = y - rows * STATION_ROW_HEIGHT / 2 + 15  # of the first row
    text_left, text_right = right - STATION_PADDING - card.text_width, right - STATION_PADDING
    point = ""
    drawing.label(
        text_left,
        text_y,
        shorten(node.label, card.text_width, STRONG_FONT_SIZE),
        "hd-label--strong",
        "start",
    )
    if state["status"]:
        text_y += STATION_ROW_HEIGHT
        color = STATE_COLORS.get(state["operating_state"], IDLE_COLOR)
        point = f'<circle cx="{text_left + 5:g}" cy="{text_y - 5:g}" r="5" fill="{color}"/>'
        text = shorten(state["status"], card.text_width - 16)
        drawing.label(text_left + 16, text_y, text, text_class(node, "hd-label--inside"), "start")
    for name, figure in state["figures"]:
        text_y += STATION_ROW_HEIGHT
        text = shorten(figure, 0.6 * card.text_width)
        drawing.label(text_right, text_y, text, "hd-label--inside", "end")
        text = shorten(name, card.text_width - fitting_width(f"  {text}"))
        drawing.label(text_left, text_y, text, "hd-label", "start")
    drawing.shape(render_card(node, box, left, y, half, contents, point), *extent)


def draw_tank(node, x, width, y, layout, drawing):
    water, graph, key = layout.water, layout.graph, node.key
    inlet = (key in graph.inlet and water.target_line(key), graph.target_media.get(key))
    outlet = (key in graph.outlet and water.source_line(key), graph.source_media.get(key))
    body = body_of(node)
    top, bottom = y + body.top, y + body.bottom
    if node.spec.get("elevated", False):
        # body above the line, which rises to an inlet near the top
        left = x + 3 * GRID + grid_down((width - 2 * GRID - TANK_WIDTH - 40) / 2)
        right = left + TANK_WIDTH
        riser, inlet_y = left - 2 * GRID, top + INLET_DEPTH
        if key in graph.inlet:
            drawing.line(x, y, riser, y, *inlet)
            drawing.line(riser, y, riser, inlet_y, *inlet)
            drawing.line(riser, inlet_y, left, inlet_y, *inlet)
        if key in graph.outlet:
            outlet_x = right - GRID
            drawing.line(outlet_x, bottom, outlet_x, y, *outlet)
            drawing.line(outlet_x, y, x + width, y, *outlet)
    else:
        left = x + grid_down((width - body.width) / 2)
        right = left + body.width
        # up to the walls, which can be further inside at this height
        inside = 0 if node.spec.get("shape") is None else GRID
        if key in graph.inlet:
            drawing.line(x, y, left + inside, y, *inlet)
        if key in graph.outlet:
            drawing.line(right - inside, y, x + width, y, *outlet)
    contents = graph.target_media.get(key) or graph.source_media.get(key) or WATER_MEDIUM
    draw_further_behind(
        node,
        f'<path d="{body_outline(body, (left + right) / 2, bottom)}Z"/>',
        *(left - 2, top - 2, right + 2, bottom + 2),
        drawing,
    )
    drawing.shape(
        render_tank(node, body, left, top, bottom, contents),
        left - 2,
        top - 2,
        right + 2,
        bottom + 2,
    )
    center = (left + right) / 2
    rows, text_y = tank_rows(node, body, top, bottom, contents)
    air_inlet = f"{key}.a"
    blown_in = air_inlet in graph.inlet and water.target_line(air_inlet)
    # bubbles stay below a detail, which has more than a short text
    free_height = bottom - text_y - 8 if len(rows) > 1 else math.inf
    drawing.shapes.append(render_equipment(node, body, center, bottom, blown_in, free_height))
    # above the lines from the top
    label_y = (
        min([top - stack_height(node), *(y + offset for offset in port_offsets(node).values())])
        - 14
    )
    drawing.label(center, label_y, node.label)
    for number, (text, css_class) in enumerate(reversed(rows)):
        drawing.label(center, text_y - number * LABEL_ROW_HEIGHT, text, css_class)


def tank_rows(node, body, top, bottom, contents):
    """The texts in a tank with their classes, and the height of the last one"""
    # dark, to be readable on the water
    css_class = "hd-label--inside" if contents == WATER_MEDIUM else "hd-label--contents"
    detail, room = node.state.get("shown_detail"), body.width - 4
    count_text = node.state.get("count_text", "")  # of repeated tanks, next to the detail
    if detail is None or (node.count == 1 and node.state["operating_state"] in SHOWN_STATES):
        rows = [(node.state["text"], text_class(node, css_class))]
    elif bottom - top < 3 * LABEL_ROW_HEIGHT:
        prefix = f"{count_text} · " if count_text else ""
        text = f"{prefix}{detail.name}: {detail.text}"
        if fitting_width(text) > room:
            text = f"{prefix}{detail.text}"
        rows = [(shorten(text, room), text_class(node, css_class))]
    else:
        name_class = "hd-label" if node.state["fill"] is None else css_class
        value_rows = [detail.value]
        if fitting_width(detail.value) > room:
            value_rows = [detail.number, detail.unit]
        rows = [
            (shorten(count_text, room), text_class(node, css_class)),
            (shorten(detail.name, room), name_class),
            *((shorten(text, room), css_class) for text in value_rows),
            (detail.time, name_class),
        ]
        rows = [(text, row_class) for text, row_class in rows if text]
    if len(rows) > 1 and node.spec.get("shape") in (None, "basin"):
        height = (len(rows) - 1) * LABEL_ROW_HEIGHT
        text_y = top + 22 + height
        water_top = top + 10 if body.is_open else top
        surface = bottom - (node.state["fill"] or 0) * (bottom - water_top)
        if text_y - height - 14 < surface < text_y + 4 and surface + 18 + height < bottom - 8:
            text_y = surface + 18 + height  # below the surface instead of across it
    else:
        text_y = (top + bottom) / 2 + 5 + (len(rows) - 1) * LABEL_ROW_HEIGHT / 2
    if node.state["equipment"].get("mixers") and body.bottom - body.top - body.base >= 60:
        text_y = min(text_y, bottom - body.base - 31)  # above the mixers
    return rows, text_y


def halo_path(path, color, css=""):
    """A line readable on contents of every color"""
    return (
        f'<g fill="none" stroke-linecap="round" stroke-linejoin="round"{css}>'
        f'<path d="{path}" stroke="{BACKGROUND_COLOR}" stroke-width="6"/>'
        f'<path d="{path}" stroke="{color}" stroke-width="2.5"/></g>'
    )


def render_equipment(node, body, center, bottom, blown_in, free_height):
    """Mixers, aeration, scraper and heating of a tank, moving while they run"""
    equipment = node.state["equipment"]
    base, height = body.base, body.bottom - body.top - body.base
    floor, half_width = bottom - base, body.half_width(base)
    parts = []

    def color(running):
        return IDLE_COLOR if running is False else TEXT_COLOR

    running = equipment.get("aeration")
    fill = node.state["fill"]
    if (running or (running is None and blown_in)) and fill != 0:
        surface = (0.8 if fill is None else fill) * (body.bottom - body.top)
        surface = min(surface, free_height) - base
        parts.extend(
            f'<circle class="hd-bubble" cx="{center + position * half_width:.1f}"'
            f' cy="{floor - 6:g}" r="{radius}" fill="{BACKGROUND_COLOR}"'
            f' stroke="{MUTED_TEXT_COLOR}" style="--hd-rise: {-max(surface - 12, 6):.0f}px;'
            f' animation-delay: {delay}s"/>'
            for position, radius, delay in BUBBLES
        )
    if "scraper" in equipment:
        running, reach = equipment["scraper"], 0.8 * half_width
        way = f' class="hd-scraper" style="--hd-way: {2 * reach:.0f}px"' if running else ""
        bridge = bottom - (body.bottom - body.top) - 4
        parts.append(
            f'<path d="M{center - half_width - 4:g} {bridge:g}H{center + half_width + 4:g}"'
            f' stroke="{color(running)}" stroke-width="3"/>'
            + halo_path(
                f"M{center - reach:.1f} {bridge + 5:g}V{floor - 5:g}h-7m7 0h7", color(running), way
            )
        )
    if "heating" in equipment:
        coil = "q-7 5 0 10q7 5 0 10" * max(int(min(height - 30, 60) // 20), 1)
        parts.append(
            halo_path(
                f"M{center + half_width - 14:g} {floor - height + 15:g}{coil}",
                color(equipment["heating"]),
            )
        )
    mixers = equipment.get("mixers", [])
    spacing = min(28, 2 * half_width / max(len(mixers), 1))
    # beside the text in flat tanks, else below it
    middle = center + (half_width / 2 if height < 60 else 0)
    for index, running in enumerate(mixers):
        x = middle + (index - (len(mixers) - 1) / 2) * spacing
        animation = ' class="hd-impeller"' if running else ""
        parts.append(
            f'<g transform="translate({x:g} {floor - 16:g})"><circle r="11"'
            f' fill="{BACKGROUND_COLOR}"/><g{animation} fill="{color(running)}">'
            '<path d="M0 0C-6 -3 -5 -9 0 -9C5 -9 6 -3 0 0C6 3 5 9 0 9C-5 9 -6 3 0 0Z"/></g></g>'
        )
    return "".join(parts)


def tooltip_of(node):
    return html.escape(tooltip_text(node, node.label or node.key))


def tooltip_text(node, name):
    """The name of the element with its text and details, one per line"""
    text = node.state.get("tooltip", node.state.get("text", ""))
    return "\n".join([f"{name}: {text}" if text else name, *node.state.get("details", [])])


def symbol_color(node, color):
    """Red for a fault, grey if the operating state stops the water, otherwise the color"""
    if node.state.get("operating_state") == "fault":
        return FAULT_COLOR
    if node.state.get("operating_state") in BLOCKING_STATES:
        return IDLE_COLOR
    return color


def text_class(node, css_class):
    """The class of the text of the element, which shows a fault in red"""
    return "hd-label--fault" if node.state.get("operating_state") == "fault" else css_class


def render_pump(x, y, node):
    state = node.state
    color = symbol_color(node, TEXT_COLOR if state["running"] or not state["known"] else IDLE_COLOR)
    animation = (
        f' class="hd-impeller" style="animation-duration: {state["seconds_per_turn"]:.3g}s"'
        if state["running"]
        else ""
    )
    if node.kind == "P":
        blades = "".join(
            f'<path d="M0 0Q10 -5 5 -15" transform="rotate({angle})"/>' for angle in (0, 120, 240)
        )
    else:  # the propeller of a blower
        blades = "".join(
            f'<path d="M0 0C-9 -5 -7 -15 0 -15C7 -15 9 -5 0 0Z" transform="rotate({angle})"/>'
            for angle in (0, 180)
        )
    return (
        f'<g transform="translate({x:g} {y:g})"><title>{tooltip_of(node)}</title>'
        f'<circle r="{PUMP_RADIUS}" fill="{BACKGROUND_COLOR}" stroke="{color}"'
        ' stroke-width="2.5"/>'
        # the impeller is drawn around the origin, so that it turns around the pump center
        f'<g{animation} fill="none" stroke="{color}" stroke-width="2.4" stroke-linecap="round">'
        f'{blades}<circle r="1.5" fill="{color}"/></g></g>'
    )


def render_valve(x, y, node):
    state = node.state["state"]
    color = symbol_color(node, IDLE_COLOR if state == "valve_unknown" else TEXT_COLOR)
    fill = color if state == "valve_closed" else BACKGROUND_COLOR
    left, right, top, bottom = x - 14, x + 14, y - 10, y + 10
    stem_top = top - 12
    if node.spec.get("shape") == "check":
        # an arrow in the direction of the flow against a bar
        return (
            f"<g><title>{tooltip_of(node)}</title>"
            f'<path d="M{left:g} {top:g}L{right - 3:g} {y:g}L{left:g} {bottom:g}Z" fill="{fill}"'
            f' stroke="{color}" stroke-width="2.5" stroke-linejoin="round"/>'
            f'<path d="M{right - 1:g} {top:g}V{bottom:g}" stroke="{color}" stroke-width="3"'
            ' stroke-linecap="round"/></g>'
        )
    return (
        f"<g><title>{tooltip_of(node)}</title>"
        f'<path d="M{x:g} {top:g}V{stem_top:g}M{x - 9:g} {stem_top:g}H{x + 9:g}"'
        f' stroke="{color}" stroke-width="2.5" stroke-linecap="round"/>'
        f'<path d="M{left:g} {top:g}L{right:g} {bottom:g}V{top:g}L{left:g} {bottom:g}Z"'
        f' fill="{fill}" stroke="{color}" stroke-width="2.5" stroke-linejoin="round"/></g>'
    )


def render_filter(x, y, node):
    color = symbol_color(node, TEXT_COLOR if node.state["active"] else IDLE_COLOR)
    left, top = x - 18, y - 14
    return (
        f"<g><title>{tooltip_of(node)}</title>"
        f'<rect x="{left:g}" y="{top:g}" width="36" height="28" fill="{BACKGROUND_COLOR}"'
        f' stroke="{color}" stroke-width="2.5"/>'
        f'<path d="M{left + 5:g} {y:g}H{left + 31:g}" stroke="{color}" stroke-width="2"'
        ' stroke-dasharray="4 3"/></g>'
    )


def render_separator(x, y, node):
    """A centrifuge: a drum narrowing towards the outlet of the solids, with its screw"""
    color = symbol_color(node, TEXT_COLOR if node.state["active"] else IDLE_COLOR)
    return (
        f"<g><title>{tooltip_of(node)}</title>"
        f'<path d="M{x - 26:g} {y - 14:g}H{x + 8:g}L{x + 26:g} {y - 6:g}V{y + 6:g}L{x + 8:g}'
        f' {y + 14:g}H{x - 26:g}Z" fill="{BACKGROUND_COLOR}" stroke="{color}" stroke-width="2.5"'
        ' stroke-linejoin="round"/>'
        f'<path d="M{x - 20:g} {y + 8:g}L{x - 12:g} {y - 8:g}L{x - 4:g} {y + 8:g}L{x + 4:g}'
        f' {y - 8:g}L{x + 11:g} {y + 6:g}L{x + 17:g} {y - 4:g}" fill="none" stroke="{color}"'
        ' stroke-width="2" stroke-linejoin="round"/></g>'
    )


def render_screen(x, y, node):
    """The inclined bars of a screen"""
    color = symbol_color(node, TEXT_COLOR if node.state["active"] else IDLE_COLOR)
    bars = "".join(
        f"M{x + shift - 4:g} {y + 9:g}L{x + shift + 4:g} {y - 9:g}" for shift in (-9, -3, 3, 9)
    )
    return (
        f"<g><title>{tooltip_of(node)}</title>"
        f'<rect x="{x - 18:g}" y="{y - 14:g}" width="36" height="28" fill="{BACKGROUND_COLOR}"'
        f' stroke="{color}" stroke-width="2.5"/>'
        f'<path d="{bars}" stroke="{color}" stroke-width="2" stroke-linecap="round"/></g>'
    )


TREATING_SYMBOLS = {"F": render_filter, "D": render_separator, "R": render_screen}


def render_overflow(x, y, node):
    """A weir: a plate across the line with a notch in its crest, which the water flows over

    Like a valve, it is filled while it holds the water back and white while water flows over.
    """
    overflowing = node.state["overflowing"]
    color = symbol_color(node, IDLE_COLOR if overflowing is None else TEXT_COLOR)
    fill = color if overflowing is False else BACKGROUND_COLOR
    top, bottom = y - 16, y + 16
    plate = (
        f"M{x - 6:g} {bottom:g}V{top:g}H{x - 3:g}L{x:g} {top + 6:g}L{x + 3:g} {top:g}"
        f"H{x + 6:g}V{bottom:g}Z"
    )
    return (
        f'<g><title>{tooltip_of(node)}</title><path d="{plate}" fill="{fill}" stroke="{color}"'
        ' stroke-width="2.5" stroke-linejoin="round"/></g>'
    )


def render_arrow(x, y, half, node, wet, medium):
    """Arrow of an inflow or outflow, starting at x"""
    tip = x + ARROW_LENGTH
    return (
        f"<g><title>{tooltip_of(node)}</title>"
        f'<path d="M{x:g} {y - half:g}L{tip:g} {y:g}L{x:g} {y + half:g}Z"'
        f' fill="{MEDIUM_COLORS[medium] if wet else IDLE_COLOR}"/></g>'
    )


def render_lake(x, y, half, node, medium):
    """A lake or river around x, with the symbol of its water level"""
    left, right, top = x - LAKE_WIDTH / 2, x + LAKE_WIDTH / 2, y - half + 10
    waves = f"M{left + 9:g} {top + 8:g}" + "q3.5 -5 7 0t7 0" * 3
    return (
        f"<g><title>{tooltip_of(node)}</title>"
        f'<path d="M{left:g} {top:g}H{right:g}C{right:g} {y + half:g} {left:g} {y + half:g}'
        f' {left:g} {top:g}Z" fill="{MEDIUM_COLORS[medium]}"/>'
        f'<path d="{waves}" fill="none" stroke="{BACKGROUND_COLOR}" stroke-width="2"/>'
        f'<path d="M{x - 6:g} {top - 9:g}h12l-6 8Z" fill="{TEXT_COLOR}"/></g>'
    )


def render_card(node, box, left, y, half, contents, point):
    """The card of a station with a gauge for its level, and the point of its status"""
    parts = [
        (
            f'<g><title>{tooltip_of(node)}</title><g fill="{BACKGROUND_COLOR}"'
            f' stroke="{symbol_color(node, TANK_COLOR)}" stroke-width="2.5">{box}</g>'
        )
    ]
    if node.state["level_text"]:
        x, height = left + 10, 2 * half - 20
        gauge = f'<rect x="{x:g}" y="{{:.1f}}" width="{GAUGE_WIDTH}" height="{{:.1f}}" rx="2"/>'
        parts.append(f'<g fill="{IDLE_COLOR}">{gauge.format(y - half + 10, height)}</g>')
        water_height = (node.state["fill"] or 0) * height
        if water_height:
            surface = gauge.format(y + half - 10 - water_height, water_height)
            parts.append(f'<g fill="{MEDIUM_COLORS[contents]}">{surface}</g>')
    return "".join([*parts, point, "</g>"])


def render_tank(node, body, left, top, bottom, contents):
    right = left + body.width
    fill = node.state["fill"]
    color = symbol_color(node, TANK_COLOR)
    if node.spec.get("shape") is not None:
        return render_shaped_tank(node, body, (left + right) / 2, bottom, contents)
    parts = [
        (
            f"<g><title>{tooltip_of(node)}</title>"
            f'<rect x="{left:g}" y="{top:g}" width="{right - left:g}" height="{bottom - top:g}"'
            f' fill="{BACKGROUND_COLOR}"/>'
        )
    ]
    if fill:
        water_top = top + 10 if body.is_open else top
        water_height = fill * (bottom - water_top)
        parts.append(
            f'<rect x="{left:g}" y="{bottom - water_height:.1f}" width="{right - left:g}"'
            f' height="{water_height:.1f}" fill="{MEDIUM_COLORS[contents]}"/>'
        )
    walls = f"M{left:g} {top:g}V{bottom:g}H{right:g}V{top:g}"
    if not body.is_open:
        walls += "Z"
    parts.append(f'<path d="{walls}" fill="none" stroke="{color}" stroke-width="2.5"/></g>')
    return "".join(parts)


def body_outline(body, center, bottom, profile=None):
    """Of a tank, or of its contents by their profile, from the top left down and up again"""
    profile = profile or body.profile
    points = [(center - half, bottom - height) for height, half in reversed(profile)]
    points += [(center + half, bottom - height) for height, half in profile]
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points)


def render_shaped_tank(node, body, center, bottom, contents):
    """A tank by its profile, filled up to the height of its level"""
    walls = body_outline(body, center, bottom)
    parts = [
        (f'<g><title>{tooltip_of(node)}</title><path d="{walls}Z" fill="{BACKGROUND_COLOR}"/>')
    ]
    if node.state["fill"]:
        height = body.bottom - body.top - (10 if body.is_open else 0)
        level = node.state["fill"] * height
        filled = [point for point in body.profile if point[0] < level]
        filled.append((level, body.half_width(level)))
        surface = body_outline(body, center, bottom, filled)
        parts.append(f'<path d="{surface}Z" fill="{MEDIUM_COLORS[contents]}"/>')
    parts.append(
        f'<path d="{walls}{"" if body.is_open else "Z"}" fill="none"'
        f' stroke="{symbol_color(node, TANK_COLOR)}" stroke-width="2.5"'
        ' stroke-linejoin="round"/></g>'
    )
    return "".join(parts)


# ---------------------------------------------------------------------------
# Tile
# ---------------------------------------------------------------------------


def render_kpi(graph, texts, language):
    """Total flow of the inflows with a flow value, if they have the same unit

    Inflows of water count, or else those of another medium if there is only one.
    """
    inflows = defaultdict(list)
    for node in graph.nodes.values():
        if node.kind == "I" and not is_missing(node.state["flow"]):
            inflows[graph.source_media.get(node.key, WATER_MEDIUM)].append(node)
    if len(inflows) > 1:
        inflows = {WATER_MEDIUM: inflows.get(WATER_MEDIUM, [])}
    inflows = next(iter(inflows.values()), [])
    units = {unit_of(node, "") for node in inflows}
    if not inflows or len(units) != 1:
        return ""
    return KPI_TEMPLATE.substitute(
        value=html.escape(
            format_number(sum(node.state["flow"] for node in inflows), None, language)
        ),
        unit=html.escape(units.pop()),
        caption=html.escape(texts["inflow"]),
        badge="",
    )


def headline_number(node):
    """The number of an element in the headline: of the property its value stands for"""
    for key in VALUE_KEYS.get(node.kind, ("value",)):
        if key in node.spec:
            return to_number(node.spec[key])
    return math.nan


def get_range_status(value, lower_limit, upper_limit):
    """Status of the value regarding its normal range"""
    if is_missing(value):
        return "no_data"
    if lower_limit is not None and value < lower_limit:
        return "below_range"
    if upper_limit is not None and value > upper_limit:
        return "above_range"
    return "in_range"


def render_headline(graph, texts, language):
    """The sum of the values of the elements of the headline from the data, with a badge
    showing whether it is in its range if the data gives one

    It is "no data" if one of the values is missing, as the sum of the others would mislead.
    """
    headline = graph.headline
    nodes = [graph.nodes[key] for key in headline["elements"]]
    units = {unit_of(node, DEFAULT_SENSOR_UNITS.get(node.kind)) or "" for node in nodes}
    if len(units) > 1:
        raise invalid_data(
            f"the elements of _headline.elements have different units: {', '.join(sorted(units))}"
        )
    numbers = [headline_number(node) for node in nodes]
    value = math.nan if any(is_missing(number) for number in numbers) else sum(numbers)
    limits = headline.get("range") or [None, None]
    badge = ""
    if limits != [None, None]:
        status = get_range_status(value, *limits)
        badge = BADGE_TEMPLATE.substitute(
            color=STATUS_COLORS[status], text=html.escape(texts[status])
        )
    return KPI_TEMPLATE.substitute(
        value=html.escape(format_number(value, headline.get("decimals"), language)),
        unit=html.escape(units.pop()),
        caption=html.escape(headline.get("label") or ""),
        badge=badge,
    )


def optional_styles(graph, kpi, drawing):
    """Styles of the parts of the tile which not every tile has"""
    styles, labels = [], drawing.labels
    for name, css_class in (("bubbles", "hd-bubble"), ("scraper", "hd-scraper")):
        if any(f'class="{css_class}"' in shape for shape in drawing.shapes):
            styles.append(OPTIONAL_STYLES[name].substitute())
    if graph.frames:
        styles.append(
            OPTIONAL_STYLES["frame"].substitute(
                secondary_text_color=SECONDARY_TEXT_COLOR, frame_color=FRAME_COLOR
            )
        )
    if any('class="hd-label--contents"' in label for label in labels):
        styles.append(
            OPTIONAL_STYLES["contents"].substitute(
                text_color=TEXT_COLOR, background_color=BACKGROUND_COLOR
            )
        )
    if 'class="hd-tile__badge"' in kpi:
        styles.append(OPTIONAL_STYLES["badge"].substitute(text_color=TEXT_COLOR))
    if any(node.state["operating_state"] == "fault" for node in graph.nodes.values()):
        styles.append(OPTIONAL_STYLES["fault"].substitute(fault_color=FAULT_COLOR))
    return "".join(styles)


def prepare_tile(
    scheme,
    data=None,
    title=None,
    locale=None,
    values=None,
    fallback_values=None,
    target_timezone=None,
):
    graph = parse_scheme(scheme)
    timezone = get_timezone(target_timezone)
    measured, time = measured_properties(graph, data), None
    if values is None:
        check_no_measurements_needed(measured)
    else:
        data, time = insert_measurements(graph, data, measured, values, fallback_values)
        time = None if time is None else time.tz_convert(timezone)
    apply_data(graph, data)
    resolve_values(graph)
    language = get_language(locale)
    texts = TEXTS[language]
    resolve_states(graph, texts, language, time)
    water = compute_water(graph)
    drawn_graph, drawn_water = draw_repetitions_once(graph, water, texts, language)
    prepare_bands(drawn_graph, texts, language)
    layout = Layout(drawn_graph, drawn_water)
    drawing = Drawing()
    layout.draw(drawing)

    title = title if title is not None else texts["title"]
    left, top, width, height = drawing.view_box()
    svg = (
        f'<svg class="hd-tile__diagram" viewBox="{left:g} {top:g} {width:g} {height:g}"'
        ' preserveAspectRatio="xMidYMin meet" role="img"'
        f' aria-label="{html.escape(title)}">{drawing.svg()}</svg>'
    )
    header = [f'<div class="hd-tile__title">{html.escape(title)}</div>']
    header_heights = [TITLE_HEIGHT]
    kpi = (
        render_kpi(graph, texts, language)
        if graph.headline is None
        else render_headline(graph, texts, language)
    )
    if kpi:
        header.append(kpi)
        header_heights.append(KPI_HEIGHT)
    subtitle = []
    for kind, singular, plural in (("P", "pump", "pumps"), ("G", "blower", "blowers")):
        machines = [node for node in graph.nodes.values() if node.kind == kind]
        if any(machine.state["known"] for machine in machines):
            subtitle.append(
                texts["pumps_running"].format(
                    running=sum(machine.state["running"] for machine in machines),
                    total=len(machines),
                    pumps=texts[singular if len(machines) == 1 else plural],
                )
            )
    if time is not None:
        shown_time = time.strftime(TIMESTAMP_FORMATS[language])
        subtitle.append(html.escape(texts["as_of"].format(timestamp=shown_time)))
    elif measured and values is not None:
        subtitle.append(html.escape(texts["no_measurements"]))
    if subtitle:
        header.append(SUBTITLE_TEMPLATE.substitute(subtitle=" · ".join(subtitle)))
        header_heights.append(SUBTITLE_HEIGHT)
    tile = TILE_TEMPLATE.substitute(
        background_color=BACKGROUND_COLOR,
        text_color=TEXT_COLOR,
        secondary_text_color=SECONDARY_TEXT_COLOR,
        muted_text_color=MUTED_TEXT_COLOR,
        header_height=" + ".join([*header_heights, DIAGRAM_GAP]),
        diagram_width=f"{width:g}",
        diagram_height=f"{height:g}",
        diagram_aspect_ratio=f"{width / height:.4g}",
        header="\n  ".join(header),
        diagram=svg,
        optional_styles=optional_styles(graph, kpi, drawing),
    )
    return {
        "title": title,
        "time": time,
        "graph": graph,
        "water": water,
        "layout": layout,
        "drawing": drawing,
        "flowing": drawing.flowing,
        # Pure ascii is shown correctly independent of the encoding assumed by the browser.
        "html": tile.encode("ascii", "xmlcharrefreplace").decode("ascii"),
    }


# ***** DO NOT EDIT LINES BELOW *****
# These lines may be overwritten if component details or inputs/outputs change.
COMPONENT_INFO = {
    "inputs": {
        "scheme": {"data_type": "STRING"},
        "data": {"data_type": "ANY", "default_value": None},
        "values": {"data_type": "MULTITSFRAME", "default_value": None},
        "fallback_values": {"data_type": "ANY", "default_value": None},
        "title": {"data_type": "STRING", "default_value": None},
        "locale": {"data_type": "STRING", "default_value": None},
        "target_timezone": {"data_type": "STRING", "default_value": None},
    },
    "outputs": {
        "tile": {"data_type": "ANY"},
    },
    "name": "Flow Scheme Tile",
    "category": "Visualization",
    "description": "Animated water plant tile from a one-line flow scheme and measurements",
    "version_tag": "0.1.0",
    "id": "717015eb-a2da-4992-b420-802ea6d43dd7",
    "revision_group_id": "1aec325e-7f8c-4d9e-ba44-dfb83e1b08d0",
    "state": "DRAFT",
}

from hdutils import parse_default_value  # noqa: E402, F401


def main(
    *,
    scheme,
    data=parse_default_value(COMPONENT_INFO, "data"),
    values=parse_default_value(COMPONENT_INFO, "values"),
    fallback_values=parse_default_value(COMPONENT_INFO, "fallback_values"),
    title=None,
    locale=None,
    target_timezone=None,
):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****

    tile = prepare_tile(
        scheme,
        data=data,
        title=title,
        locale=locale,
        values=values,
        fallback_values=fallback_values,
        target_timezone=target_timezone,
    )
    return {
        "tile": {
            "content_type": "text/html",
            "encoding": "plain",
            "name": tile["title"],
            "data": tile["html"],
        }
    }


# Testing
try:
    import pytest
except ImportError:
    pass
else:
    from hdhelpers.metadata import attach_metadata

    from hdutils import parse_value

    def documentation_examples():
        """The complete inputs of the examples in the documentation, parsed like in a wiring"""
        examples = re.findall(r"```json\n(.*?)\n```", __doc__, flags=re.DOTALL)
        return [
            {
                name: parse_value(
                    value if isinstance(value, str) else json.dumps(value),
                    COMPONENT_INFO["inputs"][name]["data_type"],
                    nullable=True,
                )
                for name, value in json.loads(example).items()
            }
            for example in examples
        ]

    def tile_for(scheme, data=None, **kwargs):
        return prepare_tile(scheme, data, locale=kwargs.pop("locale", "en"), **kwargs)

    def buses_of(scheme):
        return [(bus.sources, bus.targets) for bus in parse_scheme(scheme).buses]

    def item_y(tile, key):
        return tile["layout"].items["node", key].y

    def assert_on_grid(drawing):
        for x1, y1, *_ in drawing.lines:
            # lines start on the grid in the direction of the flow
            assert x1 % GRID == 0  # noqa: S101
            assert y1 % GRID == 0  # noqa: S101

    def test_documentation_examples():
        examples = documentation_examples()

        assert len(examples) == 9  # noqa: S101
        tiles = [prepare_tile(**example) for example in examples]
        for tile in tiles:
            assert tile["html"].isascii()  # noqa: S101
            assert_on_grid(tile["drawing"])
        assert [tile["flowing"] for tile in tiles] == [True] * 8 + [False]  # noqa: S101
        station, works, joining, sewage, plant, large_plant, zones, catchment, measured = tiles
        water = plant["water"]
        assert water.through("P1") and not water.through("P2")  # noqa: S101, PT018
        assert water.source_line("C3.g") and water.target_line("C1.a")  # noqa: S101, PT018
        assert "Digester: 80%\ngas outlet: 45.0 m&#179;/h" in plant["html"]  # noqa: S101
        assert ">1.9 mg/l<" in plant["html"]  # noqa: S101
        assert "Aeration: 85%\nair inlet" not in plant["html"]  # noqa: S101
        assert "3&#215; Aeration" in large_plant["html"]  # noqa: S101
        assert ">2 of 3, 1 fault<" in large_plant["html"]  # noqa: S101
        assert item_y(large_plant, "C1") == item_y(large_plant, "O1")  # noqa: S101
        assert ">438 m&#179;/h &#183; 34%<" in zones["html"]  # noqa: S101
        assert catchment["water"].through("S3")  # noqa: S101
        assert not catchment["water"].source_line("S2")  # noqa: S101
        assert not catchment["water"].through("W1")  # noqa: S101
        assert ">413.45 m a.s.l.<" in catchment["html"]  # noqa: S101
        assert 'class="hd-tile__value">413.45<' in catchment["html"]  # noqa: S101
        assert "as of 2026-12-01 10:05" in measured["html"]  # noqa: S101
        assert "P1: standby<" in measured["html"]  # noqa: S101
        assert "P2: fault (standby)" in measured["html"]  # noqa: S101
        # the overflow is dry, the faulty pump red, and the delivery in its range
        assert not sewage["water"].through("W1")  # noqa: S101
        assert sewage["water"].through("P1")  # noqa: S101
        assert 'class="hd-label--fault" text-anchor="middle">fault<' in sewage["html"]  # noqa: S101
        assert ">182<" in sewage["html"]  # noqa: S101
        assert ">in range</span>" in sewage["html"]  # noqa: S101
        assert ">44%<" in sewage["html"]  # noqa: S101
        assert "<b>2 von 3</b> Pumpen in Betrieb" in station["html"]  # noqa: S101
        assert station["html"].count('class="hd-impeller"') == 2  # noqa: S101
        # without crossings, the pumps from top to bottom and the tanks centered on them
        assert station["drawing"].crossings() == []  # noqa: S101
        assert item_y(station, "P1") < item_y(station, "P2") < item_y(station, "P3")  # noqa: S101
        assert item_y(station, "C1") == item_y(station, "P2") == item_y(station, "C2")  # noqa: S101
        # the return line of the cycle runs below the diagram, dry since its pump is off
        assert len(works["layout"].lanes) == 1  # noqa: S101
        assert not works["layout"].lanes[0].wet  # noqa: S101
        assert ">110<" in works["html"]  # noqa: S101 (total inflow)
        assert "Zufluss" in works["html"]  # noqa: S101
        # P4 is off, so the line through C2 ends dry, while V9 gets water from P1 and C1
        assert not joining["water"].through("P4")  # noqa: S101
        assert joining["water"].through("V9")  # noqa: S101
        assert joining["drawing"].crossings() == []  # noqa: S101

    def test_series_parallel_and_repetition():
        graph = parse_scheme("C > 3*(V > P) > C > 2*O")

        assert list(graph.nodes) == [  # noqa: S101
            *("C1", "V1", "P1", "V2", "P2", "V3", "P3", "C2", "O1", "O2"),
        ]
        # in the order of their first sources
        assert [(bus.sources, bus.targets) for bus in graph.buses] == [  # noqa: S101
            (["C1"], ["V1", "V2", "V3"]),
            (["V1"], ["P1"]),
            (["P1", "P2", "P3"], ["C2"]),
            (["V2"], ["P2"]),
            (["V3"], ["P3"]),
            (["C2"], ["O1", "O2"]),
        ]

    def test_automatic_numbers_are_the_lowest_unused_ones():
        assert list(parse_scheme("P2 > P > P").nodes) == ["P2", "P1", "P3"]  # noqa: S101

    def test_referring_to_an_automatic_number_as_well():
        with pytest.raises(ComponentInputValidationException, match="given to an element without"):
            parse_scheme("P > P1")

    def test_open_ends():
        graph = parse_scheme("> C1 >")

        assert list(graph.nodes) == ["I1", "C1", "O1"]  # noqa: S101
        assert graph.nodes["I1"].anonymous  # noqa: S101
        assert graph.nodes["I1"].label == ""  # noqa: S101

    @pytest.mark.parametrize(
        ("scheme", "expected"),
        [
            # lines leaving from the same element
            ("P1 > V1; P1 > V2", [(["P1"], ["V1", "V2"])]),
            # lines arriving at the same element
            ("P1 > V1; P2 > V1", [(["P1", "P2"], ["V1"])]),
            # a header between the stages
            ("(P1 | P2) > (V1 | V2)", [(["P1", "P2"], ["V1", "V2"])]),
            # joined via the outlet of P1
            ("P1 > V1; (P1 | P2) > V2", [(["P1", "P2"], ["V1", "V2"])]),
            # joining a subset of the pumps
            (
                "C1 > 3*P; (P1 | P2) > V1; P3 > C3",
                [(["C1"], ["P1", "P2", "P3"]), (["P1", "P2"], ["V1"]), (["P3"], ["C3"])],
            ),
        ],
    )
    def test_junctions(scheme, expected):
        assert buses_of(scheme) == expected  # noqa: S101

    @pytest.mark.parametrize(
        ("scheme", "message"),
        [
            ("", "the scheme is empty"),
            (" ; ", "the scheme is empty"),
            ("C1 > (P1 | P2", "missing ')' for the '(' at position 6"),
            ("C1 > P1)", "unexpected ')' at position 8, after 'C1 > P1'"),
            ("C1 > X1", "unknown kind 'X' of 'X1'"),
            ("C1 & C2", "unexpected character '&'"),
            ("3P", "a count must be followed by '*' like in 3*P"),
            ("0*P", "the count must be between 1 and 50"),
            ("C1 >> C2", "expected an element or '(' after '>'"),
            ("C1 > (P1 | )", "expected an element or '(' instead of ')'"),
            ("C1 > I1", "the inflow I1 can't be fed"),
            ("C1 > (> P1)", "the inflow I1 (of a chain starting with '>') can't be fed"),
            ("O1 > C1", "the outflow O1 can't feed"),
            ("P1 > P1", "P1 flows into itself"),
            ("11*(10*(V > P))", "more than 200 elements"),
            ("2.5*P", "the count must be a whole number, not 2.5"),
            (
                "P1:on > V1",
                "expected a number, true or false as value instead of 'on' at position 3",
            ),
            ("P1:-true", "expected a number, true or false as value instead of '-true'"),
            ("P1?value=", "expected a number, true or false as value instead of ''"),
            ("P1?label", "expected key=value instead of 'label'"),
            ("P1?name=x", "unknown parameter 'name' at position 3, after 'P1', allowed are value"),
            ("P1?label=a&label=b", "the parameter 'label' is given twice"),
            ("(P1 | P2):5", "':' must directly follow an element at position 10"),
            ("?label=x > P1", "'?' must directly follow an element at the start"),
            ("C1.x > P1", "unknown connection '.x' of 'C1.x' at the start. A container has the"),
            ("P1.o > O1", "unknown connection '.o' of 'P1.o' at the start. A pump has no further"),
            ("C.o > P1", "'C.o' needs the id of its element like in C1.o at the start"),
            ("P1 > C1.o", "C1.o is an outlet and can't be fed"),
            ("C1.a > P1", "C1.a is an inlet and can't feed"),
            ("C1.o > C1", "C1.o flows into itself"),
            ("@sand P1 > C1", "unknown type of lines '@sand' at the start. Known types are @water"),
            ("P1 > @sludge C1", "expected an element or '(' after '>' at position 6"),
            ("P1 @sludge > C1", "'@sludge' must be at the start of a chain at position 4"),
            ("C1?shape=round", "unknown shape 'round' of C1 (container), known shapes are basin"),
            ("P1?shape=check", "'check' of P1 (pump), only containers and valves have shapes"),
            ("C1.o:3 > O1; C1.o:4 > O2", "C1.o has the values 3 and 4"),
            ("P1::Hz > V1; P1::rpm", 'P1 has the units "Hz" and "rpm" at position 14'),
            ("C1:true", "the value of C1 (container) must be a number at the start"),
            ("p1:false", "the value of p1 (pressure sensor) must be a number"),
            ("P1:20 > V1; P1:30 > V2", "P1 has the values 20 and 30 at position 13"),
            ("V1:true > P1; V1:1", "V1 has the values true and 1"),
            ("P1! > V1", "'!' must follow a repeated element or group like in 3*P! at the start"),
            ("C1 > (P1 | P2)!", "'!' must follow a repeated element or group like in 3*P!"),
            ("3*P!! > V1", "unexpected '!'"),
            ("[C1 > P1]", "a frame needs a label like in [Biology: C1 > C2] at the start"),
            ("C1 > [: P1]", "a frame needs a label like in [Biology: C1 > C2] at position 6"),
            ("C1 > [A > P1: P2]", "a frame needs a label"),
            ("[A: C1 > P1", "missing ']' for the '[' at position 1"),
            ("[A: C1 > P1)", "missing ']' for the '[' at position 1"),
            ("C1 > P1]", "unexpected ']' at position 8"),
            ("[A: ]", "expected an element or '(' instead of ']'"),
            ("[A: C1 > P1] > V1; [B: P1 > V2]", "P1 is in the frames 'A' and 'B', but none of"),
            ("2*C! > P9; [A: C1 > P9]; [B: C2 > V9]", "C1 is in the frames 'A' and 'B'"),
            ("50*(50*P)!", "more than 2000 elements"),
        ],
    )
    def test_invalid_schemes_raise(scheme, message):
        with pytest.raises(ComponentInputValidationException, match=re.escape(message)):
            parse_scheme(scheme)

    @pytest.mark.parametrize(
        ("data", "message"),
        [
            ([], "must be a JSON object"),
            ({"P9": 1}, "unknown element 'P9', the scheme has the elements C1, P1, F1, p1"),
            ({"P1": {"freq": 1}}, "unknown keys ['freq'] for P1 (pump)"),
            ({"C1": {"max": 0}}, "C1.max must be a number greater than 0"),
            ({"C1": True}, "C1.value must be a number or null"),
            ({"C1": {"value": True}}, "C1.value must be a number or null"),
            ({"P1": {"value": "48 Hz"}}, "P1.value must be true, false, a number or null"),
            ({"F1": {"active": "yes"}}, "F1.active must be true, false, a number or null"),
            ({"p1": "4 bar"}, "the value of p1 must be a number"),
            ({"C1": {"decimals": -1}}, "C1.decimals must be a non-negative integer"),
            ({"C1": {"elevated": 1}}, "C1.elevated must be true or false"),
            ({"P1": {"label": 1}}, "P1.label must be a string"),
            ({"C1": {"min": 5, "max": 5}}, "C1.max must be a number greater than C1.min"),
            ({"C1": {"min": 100}}, "C1.min must be less than the default max 100"),
            ({"C1": {"shape": "round"}}, "unknown shape 'round' of C1 (container), known shapes"),
            ({"C1.o": 1}, "unknown element 'C1.o'"),
            ({"C1": {"min": "0"}}, "C1.min must be a number"),
            (
                {"P1": {"state": "broken"}},
                (
                    "P1.state must be one of running, standby, off, fault, maintenance,"
                    " out_of_service or null"
                ),
            ),
            ({"P1": {"details": ["a"]}}, "P1.details must be a JSON object of names and"),
            ({"P1": {"details": {"a": [1]}}}, "P1.details must be a JSON object of names and"),
            ({"P1": {"details": {"a": {}}}}, "P1.details.a must have a value and can have"),
            (
                {"P1": {"details": {"a": {"value": 1, "units": "kW"}}}},
                "P1.details.a must have a value and can have a unit and decimals, unknown keys",
            ),
            ({"P1": {"details": {"a": {"value": [1]}}}}, "P1.details.a.value must be a number"),
            ({"P1": {"details": {"a": {"value": 1, "unit": 2}}}}, "a.unit must be a string"),
            (
                {"P1": {"details": {"a": {"value": 1, "decimals": -1}}}},
                "P1.details.a.decimals must be a non-negative integer",
            ),
            ({"C1": {"mixers": 9}}, "C1.mixers must be the number of mixers, at most 8, or a list"),
            ({"C1": {"mixers": -1}}, "C1.mixers must be the number of mixers"),
            ({"C1": {"mixers": True}}, "C1.mixers must be the number of mixers"),
            ({"C1": {"mixers": [True] * 9}}, "C1.mixers must be the number of mixers"),
            ({"C1": {"mixers": ["on"]}}, "C1.mixers must be the number of mixers"),
            ({"C1": {"aeration": "on"}}, "C1.aeration must be true, false, a number or null"),
            ({"C1": {"show": "Oxygen"}}, "C1.show must be the name of one of its details or null,"),
            (
                {"C1": {"show": "Oxygne", "details": {"Oxygen": 2, "pH": 7}}},
                "C1.show must be the name of one of its details or null: Oxygen, pH",
            ),
            ({"C1": {"show": 1, "details": {"1": 2}}}, "C1.show must be the name of one of"),
            ({"P1": {"show": "Power"}}, "unknown keys ['show'] for P1 (pump)"),
            ({"P1": {"scraper": True}}, "unknown keys ['scraper'] for P1 (pump)"),
            ({"C1": {"bands": True}}, "unknown keys ['bands'] for C1 (container)"),
            ({"_foo": 1}, "unknown key '_foo', allowed are _headline, _states"),
            ({"_states": {"10": "broken"}}, "_states.10 must be one of running, standby"),
            ({"_states": {"P": {"1": "on"}}}, "_states.P.1 must be one of running, standby"),
            ({"_states": {"P9": {"1": "fault"}}}, "_states.P9 must be the mapping of a kind"),
            ({"_states": ["fault"]}, "_states must be a JSON object of codes"),
            ({"_headline": []}, "_headline must be a JSON object with the keys elements"),
            ({"_headline": {"elements": []}}, "_headline.elements must be a list of ids"),
            ({"_headline": {"elements": "p1"}}, "_headline.elements must be a list of ids"),
            ({"_headline": {"elements": ["X1"]}}, "unknown element 'X1' in _headline.elements"),
            ({"_headline": {"elements": ["p1"], "size": 3}}, "unknown keys ['size'] for _headline"),
            ({"_headline": {"elements": ["p1"], "label": 3}}, "_headline.label must be a string"),
            ({"_headline": {"elements": ["p1"], "range": [1]}}, "_headline.range must be [lower"),
            (
                {"_headline": {"elements": ["p1"], "range": [5, 1]}},
                "_headline.range must have the lower limit first",
            ),
            (
                {"_headline": {"elements": ["p1"], "decimals": -1}},
                "_headline.decimals must be a non-negative integer",
            ),
        ],
    )
    def test_invalid_data_raise(data, message):
        with pytest.raises(ComponentInputValidationException, match=re.escape(message)):
            apply_data(parse_scheme("C1 > P1 > F1 > p1"), data)

    @pytest.mark.parametrize(
        ("data", "message"),
        [
            ({"O1": {"flow": 3, "level": 4}}, "O1 can't have a flow and a level"),
            ({"O1": {"level": "high"}}, "O1.level must be a number or null"),
            ({"O1": {"level": 4, "max": 5}}, "unknown keys ['max'] for O1 (outflow)"),
            ({"S1": {"flow": 4}}, "unknown keys ['flow'] for S1 (station)"),
            ({"S1": {"level": True}}, "S1.level must be a number or null"),
            ({"S1": {"active": "yes"}}, "S1.active must be true, false, a number or null"),
            ({"S1": {"min": 5, "max": 4}}, "S1.max must be a number greater than S1.min"),
            ({"S1": {"state": "on"}}, "S1.state must be one of running"),
        ],
    )
    def test_invalid_data_of_stations_and_lakes_raise(data, message):
        with pytest.raises(ComponentInputValidationException, match=re.escape(message)):
            apply_data(parse_scheme("S1 > O1"), data)

    @pytest.mark.parametrize(
        ("scheme", "data", "spec"),
        [
            # the value stands for the most relevant property of each kind
            ("C1", {"C1": 3}, {"level": 3}),
            ("P1", {"P1": 48}, {"frequency": 48}),
            ("P1", {"P1": True}, {"running": True}),
            ("V1", {"V1": 0}, {"open": 0}),
            ("F1", {"F1": False}, {"active": False}),
            ("J1", {"J1": 2.5}, {"value": 2.5}),
            ("I1", {"I1": 5}, {"flow": 5}),
            ("I1", {"I1": {"level": 5, "value": 3}}, {"level": 5}),
            ("I1:3", {"I1": {"level": 5}}, {"level": 5}),
            ("S1", {"S1": 5}, {"level": 5}),
            ("W1", {"W1": 5}, {"flow": 5}),
            ("W1", {"W1": True}, {"active": True}),
            ("W1:false", None, {"active": False}),
            ("p1", {"p1": None}, {"value": None}),
            ("C1", {"C1": {"value": 3, "max": 5}}, {"level": 3, "max": 5}),
            # an explicit property takes precedence over the value
            ("P1", {"P1": {"frequency": 50, "value": 48}}, {"frequency": 50}),
            ("P1", {"P1": {"speed": 1400, "value": 48}}, {"speed": 1400}),
            # the value in the scheme is used unless the data has the value or the property
            ("P1:22", None, {"frequency": 22}),
            ("P1:22", {"P1": {"label": "Pumpe"}}, {"label": "Pumpe", "frequency": 22}),
            ("P1:22", {"P1": 48}, {"frequency": 48}),
            ("P1:22", {"P1": {"value": None}}, {"frequency": None}),
            ("P1:22", {"P1": {"running": False}}, {"running": False}),
            ("P1:true", None, {"running": True}),
            ("V1:false", {"V1": {"open": True}}, {"open": True}),
            ("p1:4.6", None, {"value": 4.6}),
            ("p1:4.6", {"p1": {"value": 5}}, {"value": 5}),
            ("I1:-2", None, {"flow": -2}),
            ("I1:-2.5", None, {"flow": -2.5}),
            ("P1", {"P1": {"label": "Pumpe"}}, {"label": "Pumpe"}),
            # unit and label in the data take precedence over those in the scheme
            ("P1:22:Hz:Pumpe", None, {"unit": "Hz", "label": "Pumpe", "frequency": 22}),
            (
                "P1:22:Hz:Pumpe",
                {"P1": {"label": "Main", "value": 30}},
                {"label": "Main", "unit": "Hz", "frequency": 30},
            ),
            ("p1:4:bar", {"p1": {"unit": "mbar"}}, {"unit": "mbar", "value": 4}),
            # unless they are null
            ("p1?unit=psi", {"p1": {"unit": None}}, {"unit": "psi"}),
        ],
    )
    def test_values(scheme, data, spec):
        graph = parse_scheme(scheme)
        apply_data(graph, data)

        resolve_values(graph)

        assert next(iter(graph.nodes.values())).spec == spec  # noqa: S101

    @pytest.mark.parametrize(
        ("scheme", "defaults"),
        [
            ("P1:48:Hz:Pumpe 1", {"value": 48, "unit": "Hz", "label": "Pumpe 1"}),
            (
                "P1?unit=m/s&label=Pumpe 42&value=12",
                {"unit": "m/s", "label": "Pumpe 42", "value": 12},
            ),
            ("P1:42:m/s?label=Meine Pumpe", {"value": 42, "unit": "m/s", "label": "Meine Pumpe"}),
            # query parameters take precedence over the fields after colons
            ("P1:42:m/s:A?label=B&value=7", {"value": 7, "unit": "m/s", "label": "B"}),
            # empty fields are left out, while an empty query parameter is empty
            ("P1::m³/h", {"unit": "m³/h"}),
            ("P1:::Pumpe", {"label": "Pumpe"}),
            ("P1:48:Hz?unit=", {"value": 48, "unit": ""}),
            ("P1:", {}),
            # spaces around fields don't count, the label can contain colons
            ("P1 : 48 : Hz : Pumpe: alt > V1", {"value": 48, "unit": "Hz", "label": "Pumpe: alt"}),
            ("I1:-2.5:l/s", {"value": -2.5, "unit": "l/s"}),
            # percent encoding for characters ending an annotation, while a plain % stays
            ("P1?label=Pumpe %28alt%29 %3E 2", {"label": "Pumpe (alt) > 2"}),
            ("V1?label=A %26 B", {"label": "A & B"}),
            ("C1:60:%", {"value": 60, "unit": "%"}),
            ("P1:true:", {"value": True}),
        ],
    )
    def test_defaults_in_the_scheme(scheme, defaults):
        graph = parse_scheme(scheme)

        assert next(iter(graph.nodes.values())).defaults == defaults  # noqa: S101

    def test_defaults_of_repeated_elements_and_references():
        graph = parse_scheme("3*P:50:Hz > V1; (P1?label=Erste | P2) > V2")

        assert graph.nodes["P1"].defaults == {"value": 50, "unit": "Hz", "label": "Erste"}  # noqa: S101
        assert graph.nodes["P3"].defaults == {"value": 50, "unit": "Hz"}  # noqa: S101

    def test_units_and_labels_shown():
        tile = tile_for(
            "P1:42:m/s?label=Meine Pumpe > V1:60:% > F1:0.3:bar > p1:4.6:mbar > O1:12?unit=l/s"
        )

        for text in (">Meine Pumpe<", ">42.0 m/s<", ">60.0 %<", ">0.30 bar<", ">4.60 mbar<"):
            assert text in tile["html"]  # noqa: S101
        assert ">12.0 l/s<" in tile["html"]  # noqa: S101

    def test_values_in_the_scheme():
        graph = parse_scheme("C1:3.4 > 3*P:50 > V:false > P1")

        resolve_values(graph)

        assert {key: node.spec for key, node in graph.nodes.items()} == {  # noqa: S101
            "C1": {"level": 3.4},
            "P1": {"frequency": 50},
            "P2": {"frequency": 50},
            "P3": {"frequency": 50},
            "V1": {"open": False},
        }

    def test_filter_out_of_operation_stops_the_water():
        tile = tile_for("C1 > (F1 | F2:false) > C2")

        assert tile["water"].through("F1")  # noqa: S101
        assert not tile["water"].through("F2")  # noqa: S101
        assert "F2: out of operation" in tile["html"]  # noqa: S101

    @pytest.mark.parametrize("key", ["F1", "D1", "R1", "V1"])
    def test_decimals_of_filters_and_valves(key):
        def tile_with(**spec):
            return tile_for(key, {key: {"value": 10, "unit": "units", **spec}})["html"]

        assert ">10.0 units<" in tile_with()  # noqa: S101
        assert ">10 units<" in tile_with(decimals=0)  # noqa: S101
        # also in the tooltip
        assert ", 10 units)<" in tile_with(decimals=0, state="fault")  # noqa: S101

    def test_decimals_of_filters_and_valves_from_the_metadata():
        values = with_metadata(
            frame(("2026-12-01T07:00Z", "count", 10.0), ("2026-12-01T07:00Z", "opening", 62.5)),
            {"count": {"unit": "filters", "decimals": 0}, "opening": {"unit": "%", "decimals": 0}},
        )
        data = {"F1": "count", "V1": {"open": "opening", "decimals": 2}}
        tile = tile_for("F1 > V1", data, values=values)

        assert ">10 filters<" in tile["html"]  # noqa: S101
        # those of the data take precedence
        assert ">62.50 %<" in tile["html"]  # noqa: S101

    def test_junction_shows_its_value():
        tile = tile_for("(P1 | P2) > J1 > C1", {"J1": {"value": 12.5, "unit": "l/s"}})

        assert ">12.5 l/s<" in tile["html"]  # noqa: S101

    def test_closed_valve_dries_its_branch_only():
        tile = tile_for("C1 > (V1 > P1 | V2 > P2) > C2", {"V1": False, "P2": 40})

        water = tile["water"]
        assert not water.through("V1")  # noqa: S101
        assert not water.through("P1")  # noqa: S101
        assert water.through("V2")  # noqa: S101
        assert water.through("P2")  # noqa: S101
        # the pump without data doesn't turn, the one with frequency does
        assert tile["html"].count('class="hd-impeller"') == 1  # noqa: S101

    @pytest.mark.parametrize(
        ("data", "flowing"),
        [
            ({}, True),
            ({"I1": 0}, False),
            ({"I1": None}, True),
            ({"P1": 0}, False),
            ({"P1": {"running": False}}, False),
            ({"O1": 0}, False),
            ({"V1": True}, True),
        ],
    )
    def test_water_needs_a_way_from_source_to_sink(data, flowing):
        tile = tile_for("I1 > P1 > V1 > O1", data)

        assert tile["flowing"] == flowing  # noqa: S101

    def test_tanks_store_and_supply_water():
        # An empty tank only passes on what flows into it, a filled one supplies water.
        tile = tile_for(
            "C1 > P1 > O1; I2 > C2 > P2 > O2; C3 > P3 > O3", {"C1": 0, "C2": 0, "I2": 5, "C3": 50}
        )

        water = tile["water"]
        assert not water.through("P1")  # noqa: S101
        assert water.through("P2")  # noqa: S101
        assert water.through("P3")  # noqa: S101

    def test_cycle_returns_below_the_diagram():
        tile = tile_for("C1 > P1 > C2 > P2 > C1", {"P1": 40, "P2": 30})

        layout = tile["layout"]
        assert [layout.ranks[key] for key in ("C1", "P1", "C2", "P2")] == [0, 1, 2, 3]  # noqa: S101
        (lane,) = layout.lanes
        assert lane.wet  # noqa: S101
        assert lane.y > max(item.y + item.size.down for item in layout.items.values())  # noqa: S101
        # from the outlet of P2 right of it back to the inlet of C1 left of it
        assert lane.start.x > layout.column_lefts[3]  # noqa: S101
        assert lane.end.x < layout.column_lefts[0]  # noqa: S101
        assert_on_grid(tile["drawing"])

    def test_further_inflow_starts_where_it_joins():
        tile = tile_for("C1 > P1 > V1 > C2; I2 > C2")

        assert tile["layout"].ranks["I2"] == tile["layout"].ranks["V1"]  # noqa: S101

    def test_bypass_line_passes_columns():
        tile = tile_for("C1 > (P1 > V1 > F1 | V9) > C2")

        layout = tile["layout"]
        passing = [key for key in layout.items if key[0] == "out"]
        assert passing == [("out", "V9", 2), ("out", "V9", 3)]  # noqa: S101
        assert tile["drawing"].crossings() == []  # noqa: S101
        assert_on_grid(tile["drawing"])

    def test_crossover_has_crossings_with_gaps():
        # each inflow feeds both outflows: not drawable without crossing
        tile = tile_for("I1 > (V1 | V2); I2 > (V3 | V4); (V1 | V3) > O1; (V2 | V4) > O2")

        casing = f'stroke="{BACKGROUND_COLOR}" stroke-width="{PIPE_WIDTH + 2 * CASING_WIDTH}"'
        assert tile["drawing"].crossings() != []  # noqa: S101
        assert casing in tile["html"]  # noqa: S101
        assert_on_grid(tile["drawing"])

    def test_tracks_avoid_touching_lines():
        # Two jogs in one gap: a staircase, as the other order would let the lines touch.
        upper = Connector(0, [(0, True)], [(40, True)], [(0, SOURCE, True), (40, TARGET, True)])
        lower = Connector(0, [(40, True)], [(80, True)], [(40, SOURCE, True), (80, TARGET, True)])

        assert assign_tracks([upper, lower]) == 2  # noqa: S101
        assert lower.track < upper.track  # noqa: S101

    def test_isotonic():
        assert isotonic([1, 3, 2, 4], [1, 1, 1, 1]) == [1, 2.5, 2.5, 4]  # noqa: S101
        assert isotonic([2, 0], [3, 1]) == [1.5, 1.5]  # noqa: S101

    @pytest.mark.parametrize(
        ("data", "kpi"),
        [
            ({"I1": {"flow": 2, "unit": "l/s"}, "I2": {"flow": 3, "unit": "l/s"}}, "5.00"),
            # inflows without flow value don't count
            ({"I1": {"flow": 2, "unit": "l/s"}, "I2": {"unit": "l/s"}}, "2.00"),
            ({"I1": {"flow": 2, "unit": "l/s"}, "I2": 3}, None),
            ({"I1": {"flow": 2, "unit": "l/s"}, "I2": {"flow": 3, "unit": "m3/h"}}, None),
            ({}, None),
            # and the level of a lake isn't an inflow
            ({"I1": {"flow": 2}, "I2": {"level": 3}}, "2.00"),
            ({"I1": {"level": 2}}, None),
        ],
    )
    def test_inflow_kpi_needs_one_unit(data, kpi):
        tile = tile_for("(I1 | I2) > C1", data)

        if kpi is None:
            assert 'class="hd-tile__kpi"' not in tile["html"]  # noqa: S101
        else:
            assert f'class="hd-tile__value">{kpi}<' in tile["html"]  # noqa: S101

    @pytest.mark.parametrize(
        ("headline", "value", "badge"),
        [
            ({"elements": ["f1", "f2"]}, "200", None),
            ({"elements": ["f1", "f2"], "range": [100, 300]}, "200", "in range"),
            ({"elements": ["f1"], "range": [150, None]}, "120", "below range"),
            ({"elements": ["f2"], "range": [None, 50]}, "80.0", "above range"),
            ({"elements": ["f2"], "range": [None, None]}, "80.0", None),
            # a missing value makes the sum unknown
            ({"elements": ["f1", "f3"], "range": [100, 300]}, "&#8211;", "no data"),
            ({"elements": ["f1"], "decimals": 1, "label": "Delivery"}, "120.0", None),
        ],
    )
    def test_headline_sums_its_elements_and_shows_their_range(headline, value, badge):
        tile = tile_for(
            "I1 > (f1 > O1 | f2 > O2 | f3 > O3)",
            {
                "I1": {"flow": 300, "unit": "l/s"},
                "f1": {"value": 120, "unit": "l/s"},
                "f2": {"value": 80, "unit": "l/s"},
                "f3": {"value": None, "unit": "l/s"},
                "_headline": headline,
            },
        )

        # instead of the total inflow
        assert tile["html"].count('class="hd-tile__kpi"') == 1  # noqa: S101
        assert f'class="hd-tile__value">{value}<' in tile["html"]  # noqa: S101
        caption = headline.get("label", "")
        assert f'class="hd-tile__caption">{caption}<' in tile["html"]  # noqa: S101
        if badge is None:
            assert "hd-tile__badge" not in tile["html"]  # noqa: S101
        else:
            assert f">{badge}</span>" in tile["html"]  # noqa: S101
            assert ".hd-tile__badge {" in tile["html"]  # noqa: S101 (its style)

    def test_headline_needs_one_unit():
        with pytest.raises(ComponentInputValidationException, match="different units: bar, l/s"):
            tile_for(
                "p1 > f1",
                {
                    "p1": 4,
                    "f1": {"value": 5, "unit": "l/s"},
                    "_headline": {"elements": ["p1", "f1"]},
                },
            )

    @pytest.mark.parametrize(
        ("data", "passes", "text"),
        [
            ({}, False, "no data"),
            ({"W1": None}, False, "no data"),
            ({"W1": True}, True, "overflowing"),
            ({"W1": False}, False, "no overflow"),
            ({"W1": {"flow": 0, "unit": "l/s"}}, False, "0 l/s"),
            ({"W1": {"value": 12.5, "unit": "l/s"}}, True, "12.5 l/s"),
            ({"W1": {"flow": None}}, False, "no data"),
            ({"W1": {"level": 1.4, "crest": 1.5}}, False, "no overflow"),
            ({"W1": {"level": 1.5, "crest": 1.5}}, True, "overflowing"),
            ({"W1": {"level": None, "crest": 1.5}}, False, "no data"),
        ],
    )
    def test_overflow_lets_water_pass_only_while_overflowing(data, passes, text):
        tile = tile_for("C1 > W1 > O1", data)

        assert tile["water"].through("W1") == passes  # noqa: S101
        assert tile["graph"].nodes["W1"].state["text"] == text  # noqa: S101

    def test_overflow_without_data_keeps_its_line_dry():
        # the tank supplies all its lines, but only the one to the pump carries water
        tile = tile_for("I1 > C1 > P1 > O1; C1 > W1 > O2", {"P1": 40})

        water = tile["water"]
        assert water.through("P1")  # noqa: S101
        assert not water.target_line("O2")  # noqa: S101
        assert "W1: no data" in tile["html"]  # noqa: S101

    def test_overflow_by_level_shows_level_and_crest():
        tile = tile_for("C1 > W1", {"W1": {"level": 1.62, "crest": 1.5, "unit": "m"}})

        assert "W1: overflowing (0.12 m above crest, level 1.62 m, crest 1.50 m)<" in tile["html"]  # noqa: S101

    @pytest.mark.parametrize(
        ("scheme", "data", "texts"),
        [
            ("W1", {"W1": {"level": 1.62, "crest": 1.5, "unit": "m"}}, "overflowing|0.12 m above"),
            ("W1", {"W1": {"level": 1.5, "crest": 1.5, "unit": "m"}}, "overflowing|0.0 m above"),
            ("W1", {"W1": {"level": 131, "crest": 143, "unit": "cm"}}, "no overflow|12 cm below"),
            ("W1", {"W1": {"level": 411.4, "crest": 411.95}}, "no overflow|0.55 below"),
            ("W1", {"W1": {"level": 2, "crest": 1, "decimals": 2}}, "overflowing|1.00 above"),
            # the flow or whether it is active decide on the overflow
            (
                "W1",
                {"W1": {"flow": 0, "unit": "l/s", "level": 2, "crest": 1.5, "level_unit": "m"}},
                "0 l/s|0.5 m above",
            ),
            ("W1", {"W1": {"flow": 4, "unit": "l/s", "level": 2, "crest": 1}}, "4.00 l/s|1 above"),
            ("W1", {"W1": {"active": True, "level": 2, "crest": 3}}, "overflowing|1 below"),
            ("W1", {"W1": {"active": None, "level": 2, "crest": 3}}, "no data|1 below"),
            # the level of the tank in front, in its unit
            (
                "C1 > W1",
                {"C1": {"level": 3, "unit": "m"}, "W1": {"crest": 2.9}},
                "overflowing|0.1 m",
            ),
            ("C1.o > W1", {"C1": 85, "W1": {"crest": 90}}, "no overflow|5 below"),
            ("S1.o > W1", {"S1": {"level": 2, "unit": "m"}, "W1": {"crest": 3}}, "no overflow|1 m"),
            (
                "C1.o > W1",
                {"C1": {"level": 2, "unit": "m"}, "W1": {"flow": 0, "unit": "l/s", "crest": 3}},
                "0 l/s|1 m below",
            ),
            (
                "C1 > W1",
                {"C1": {"level": 3, "unit": "m"}, "W1": {"level": 1, "crest": 2, "unit": "ft"}},
                "no overflow|1 ft below",
            ),
            # not if it isn't directly in front, or not the only one
            ("C1 > P1 > W1", {"C1": 85, "W1": {"crest": 80}}, "no data"),
            ("(C1 | C2) > W1", {"C1": 85, "C2": 85, "W1": {"crest": 80}}, "no data"),
            ("C1.s > W1", {"C1": 85, "W1": {"crest": 80}}, "no data"),
            ("W1", {"W1": {"level": 2, "crest": None}}, "no data"),
            ("W1", {"W1": {"level": None, "crest": 2, "flow": 0}}, "0"),
            ("W1", {"W1": {"crest": 2}}, "no data"),
            # a fault is shown instead
            ("W1", {"W1": {"level": 2, "crest": 1, "state": "fault"}}, "fault"),
        ],
    )
    def test_height_above_the_crest(scheme, data, texts):
        tile = tile_for(scheme, data)
        state, expected = tile["graph"].nodes["W1"].state, texts.split("|")

        assert state["text"] == expected[0]  # noqa: S101
        assert state.get("height_text", "").startswith("".join(expected[1:]))  # noqa: S101
        assert ("height_text" in state) == (len(expected) == 2)  # noqa: S101
        if len(expected) == 2:
            assert f">{state['height_text']}<" in tile["html"]  # noqa: S101
            size = tile["layout"].items["node", "W1"].size
            assert size.down == 60  # noqa: S101
            assert size.width >= text_width(state["height_text"])  # noqa: S101

    def test_height_above_the_crest_in_german():
        tile = tile_for("W1", {"W1": {"level": 1.62, "crest": 1.5, "unit": "m"}}, locale="de")

        assert ">0,12 m &#252;ber der Kante<" in tile["html"]  # noqa: S101

    @pytest.mark.parametrize("flow_name", ["flow", "value"])
    def test_units_of_a_measured_overflow(flow_name):
        values = with_metadata(
            frame(
                ("2026-12-01T07:00Z", "level", 1.62),
                ("2026-12-01T07:00Z", "flow", 42),
            ),
            {"level": {"unit": "m"}, "flow": {"unit": "l/s"}},
        )
        spec = {"level": "level", "crest": 1.5}
        state = tile_for("W1", {"W1": spec}, values=values)["graph"].nodes["W1"].state
        assert state["height_text"] == "0.12 m above crest"  # noqa: S101

        tile = tile_for("W1", {"W1": {**spec, flow_name: "flow"}}, values=values)
        state = tile["graph"].nodes["W1"].state
        assert state["text"] == "42.0 l/s"  # noqa: S101
        assert state["height_text"] == "0.12 m above crest"  # noqa: S101

    @pytest.mark.parametrize(
        ("data", "running", "passes", "text"),
        [
            ({"P1": {"state": "running"}}, True, True, "running"),
            ({"P1": {"state": "standby"}}, False, False, "standby"),
            ({"P1": {"state": "off"}}, False, False, "off"),
            ({"P1": {"state": "fault"}}, False, False, "fault"),
            # the frequency says whether the pump runs, a fault is shown nonetheless
            ({"P1": {"frequency": 40, "state": "fault"}}, True, True, "fault"),
            ({"P1": {"frequency": 40, "state": "standby"}}, True, True, "40 Hz"),
            ({"P1": {"frequency": 40, "state": "maintenance"}}, False, False, "maintenance"),
            ({"P1": {"frequency": 40, "state": None}}, True, True, "40 Hz"),
        ],
    )
    def test_operating_state_of_pumps(data, running, passes, text):
        tile = tile_for("I1 > P1 > O1", data)

        state = tile["graph"].nodes["P1"].state
        assert state["running"] == running  # noqa: S101
        assert tile["water"].through("P1") == passes  # noqa: S101
        assert state["text"] == text  # noqa: S101
        assert f"<b>{int(running)} of 1</b> pump running" in tile["html"]  # noqa: S101

    def test_fault_is_red_and_moves_the_text_to_the_tooltip():
        tile = tile_for(
            "C1 > V1 > P1 > p1",
            {
                "V1": {"open": 60, "unit": "%", "state": "fault"},
                "P1": {"value": 40, "state": "fault"},
                "p1": {"value": 4.2, "state": "standby"},
            },
        )

        assert f'stroke="{FAULT_COLOR}"' in tile["html"]  # noqa: S101
        assert tile["html"].count('class="hd-label--fault" text-anchor="middle">fault<') == 2  # noqa: S101
        assert ".hd-label--fault {" in tile["html"]  # noqa: S101 (its style)
        assert "V1: fault (open, 60.0 %)" in tile["html"]  # noqa: S101
        assert "P1: fault (40 Hz)" in tile["html"]  # noqa: S101
        # other states are only shown in the tooltip
        assert ">4.20 bar<" in tile["html"]  # noqa: S101
        assert "p1: 4.20 bar (standby)" in tile["html"]  # noqa: S101

    def test_styles_of_unused_parts_are_left_out():
        tile = tile_for("I1 > P1 > O1", {"I1": {"flow": 5, "unit": "l/s"}, "P1": 40})

        assert ".hd-label--fault" not in tile["html"]  # noqa: S101
        for style in (".hd-tile__badge", ".hd-label--frame", ".hd-bubble", ".hd-scraper"):
            assert style not in tile["html"]  # noqa: S101

    def test_maintenance_and_out_of_service_stop_the_water():
        tile = tile_for(
            "C1 > (V1 | V2) > C2; C3 > P3 > O3",
            {
                "V1": {"state": "out_of_service"},
                "C3": {"level": 50, "state": "maintenance"},
                "P3": 40,
            },
        )

        water = tile["water"]
        assert not water.through("V1")  # noqa: S101
        assert water.through("V2")  # noqa: S101
        # a tank in maintenance doesn't supply water
        assert not water.through("P3")  # noqa: S101
        assert "C3: maintenance (50%)" in tile["html"]  # noqa: S101
        assert f'stroke="{IDLE_COLOR}" stroke-width="2.5"/></g>' in tile["html"]  # noqa: S101

    def test_details_in_the_tooltip():
        tile = tile_for(
            "P1 > J1",
            {
                "P1": {
                    "value": 40,
                    "details": {"Power": 21.4, "Mode": "auto", "Starts": 1200, "Alarm": False},
                },
                "J1": {"details": {"Pressure": None}},
            },
        )

        assert "P1: 40 Hz\nPower: 21.4\nMode: auto\nStarts: 1,200\nAlarm: no<" in tile["html"]  # noqa: S101
        # a junction is hovered at its point
        assert "<title>J1\nPressure: &#8211;</title>" in tile["html"]  # noqa: S101

    def test_tank_fill_between_min_and_max():
        tile = tile_for(
            "C1", {"C1": {"level": 411.95, "min": 410.2, "max": 414.2, "unit": "m a.s.l."}}
        )

        state = tile["graph"].nodes["C1"].state
        assert state["fill"] == pytest.approx(0.4375)  # noqa: S101
        assert state["tooltip"] == "44% (411.95 m a.s.l.)"  # noqa: S101

    @pytest.mark.parametrize(
        ("level", "decimals", "text"),
        [
            (411.95, None, "411.95"),
            (1411.4, None, "1,411.4"),
            (411.0, None, "411"),
            (411.999, None, "412"),
            (12.345, None, "12.35"),
            # like other numbers
            (12, None, "12.0"),
            (3.4, None, "3.40"),
            (0, None, "0"),
            (411.96, 1, "412.0"),
            (math.nan, None, "–"),
        ],
    )
    def test_levels_keep_their_decimals(level, decimals, text):
        assert format_level(level, decimals, "en") == text  # noqa: S101

    def test_pump_speed_in_percent_of_the_nominal_one():
        tile = tile_for(
            "P1 > P2", {"P1": {"value": 50, "unit": "%"}, "P2": {"value": 50, "unit": "Hz"}}
        )

        nodes = tile["graph"].nodes
        assert nodes["P1"].state["seconds_per_turn"] == 2  # noqa: S101
        assert nodes["P2"].state["seconds_per_turn"] == 1  # noqa: S101
        assert ">50.0 %<" in tile["html"]  # noqa: S101

    def test_view_box_just_around_the_drawing():
        tile = prepare_tile(**documentation_examples()[0])

        left, top, width, height = tile["drawing"].view_box()
        for x1, y1, x2, y2, *_ in tile["drawing"].lines:
            assert left <= min(x1, x2) <= max(x1, x2) <= left + width  # noqa: S101
            assert top <= min(y1, y2) <= max(y1, y2) <= top + height  # noqa: S101
        # tighter than the margins of the layout
        assert width < tile["layout"].width  # noqa: S101
        assert height < tile["layout"].height  # noqa: S101
        assert f'viewBox="{left:g} {top:g} {width:g} {height:g}"' in tile["html"]  # noqa: S101

    @pytest.mark.parametrize(
        ("data", "header_height"),
        [
            ({}, f"{TITLE_HEIGHT} + {DIAGRAM_GAP}"),
            ({"P1": 40}, f"{TITLE_HEIGHT} + {SUBTITLE_HEIGHT} + {DIAGRAM_GAP}"),
            (
                {"I1": 5, "P1": 40},
                f"{TITLE_HEIGHT} + {KPI_HEIGHT} + {SUBTITLE_HEIGHT} + {DIAGRAM_GAP}",
            ),
        ],
    )
    def test_height_left_for_the_diagram_below_the_texts_shown(data, header_height):
        tile = tile_for("I1 > P1 > C1", data)

        assert f"- ({header_height})" in tile["html"]  # noqa: S101
        assert tile["html"].count('class="hd-tile__subtitle"') == ("P1" in data)  # noqa: S101
        assert tile["html"].count('class="hd-tile__kpi"') == ("I1" in data)  # noqa: S101

    def frame(*records):
        return pd.DataFrame(
            {
                "timestamp": pd.to_datetime(
                    [record[0] for record in records], utc=True, format="ISO8601"
                ),
                "metric": [record[1] for record in records],
                "value": [record[2] for record in records],
            }
        )

    def with_metadata(values, value_dimensions):
        """The values with metadata following the conventions, attached like by the runtime"""
        values.attrs = {
            "dataset_metadata": {
                "metric_key": "id",
                "queried_metrics": list(value_dimensions),
                "ref_interval_start_timestamp": "2026-12-01T00:00:00Z",
                "ref_interval_end_timestamp": "2026-12-02T00:00:00Z",
                "ref_interval_type": "closed",
            },
            "metrics": [
                {
                    "id": metric,
                    "name": metric,
                    "value_dimensions": [{"column": "value", "measurement": None} | fields],
                }
                for metric, fields in value_dimensions.items()
            ],
        }
        assert attach_metadata(values, "MULTITSFRAME") is not None  # noqa: S101
        return values

    def snapshot_of(values, timed, changing=()):
        return get_snapshot(values, "value", set(timed), set(changing))[:2]

    def test_measured_numbers_share_the_last_common_time():
        values = frame(
            ("2026-12-01T07:15Z", "a", 3.0),  # in any order
            ("2026-12-01T07:00Z", "a", 1.0),
            ("2026-12-01T07:00Z", "b", 2.0),
            ("2026-12-01T07:15Z", "b", None),
            ("2026-12-01T07:15Z", "other", 9.0),
            ("2026-12-01T07:30Z", "a", 5.0),
        )

        assert snapshot_of(values, ["a", "b", "not_in_values"]) == (  # noqa: S101
            pd.Timestamp("2026-12-01T07:00Z"),
            {"a": 1.0, "b": 2.0},
        )

    def test_latest_time_without_common_time():
        values = frame(("2026-12-01T07:00Z", "a", 1.0), ("2026-12-01T07:15Z", "b", 2.0))

        # numbers of different times aren't mixed
        assert snapshot_of(values, ["a", "b"]) == (  # noqa: S101
            pd.Timestamp("2026-12-01T07:15Z"),
            {"b": 2.0},
        )

    def test_changing_metrics_have_their_last_value_until_then():
        values = frame(
            ("2026-11-28T03:00Z", "state", 10),
            ("2026-12-01T07:00Z", "a", 1.0),
            ("2026-12-01T07:00Z", "exactly_then", 5),
            ("2026-12-01T07:01Z", "state", 20),
            ("2026-12-01T07:01Z", "later", 1),
        )

        # they neither decide the time nor show what happened after it
        assert snapshot_of(values, ["a"], ["state", "exactly_then", "later"]) == (  # noqa: S101
            pd.Timestamp("2026-12-01T07:00Z"),
            {"state": 10, "a": 1.0, "exactly_then": 5},
        )
        assert snapshot_of(values, [], ["state"]) == (  # noqa: S101
            pd.Timestamp("2026-12-01T07:01Z"),
            {"state": 20},
        )

    @pytest.mark.parametrize(
        ("data", "value", "spec"),
        [
            ({"P1": "m"}, 48, {"frequency": 48}),
            ({"P1": "m"}, True, {"running": True}),
            ({"P1": {"running": "m"}}, 1.0, {"running": 1.0}),
            ({"P1": {"speed": "m", "unit": "%"}}, 63.5, {"speed": 63.5, "unit": "%"}),
            ({"C1": {"level": "m", "max": 5}}, 3.4, {"level": 3.4, "max": 5}),
            ({"C1": "m"}, True, {"level": 1.0}),
            ({"V1": "m"}, False, {"open": False}),
            ({"W1": "m"}, 0, {"flow": 0}),
            ({"p1": "m"}, "4.2", {"value": 4.2}),
            ({"p1": "m"}, "Bad", {"value": None}),
            ({"p1": "m"}, None, {"value": None}),
        ],
    )
    def test_metrics_as_values_of_elements(data, value, spec):
        # with another metric, so that there always are values
        values = frame(("2026-12-01T07:00Z", "m", value), ("2026-12-01T07:00Z", "x", 1))

        tile = tile_for("C1 > P1 > V1 > W1 > p1", data, values=values)

        (key,) = data
        assert tile["graph"].nodes[key].spec == spec  # noqa: S101

    @pytest.mark.parametrize(
        ("value", "state", "unknown"),
        [
            (90, "fault", None),
            (90.0, "fault", None),
            ("90", "fault", None),
            (True, "running", None),
            # a code that needs no attention
            (15, None, None),
            # the name of a state itself
            ("maintenance", "maintenance", None),
            # not listed
            (30, None, "30"),
            (0.5, None, "0.5"),
            # no value until then
            (None, None, NO_DATA),
        ],
    )
    def test_codes_of_measured_states(value, state, unknown):
        states = {"90": "fault", "15": None, "true": "running"}

        assert measured_state(value, states) == (state, unknown)  # noqa: S101

    def test_codes_of_states_by_kind_and_element():
        tile = tile_for(
            "C1 > V1 > P1 > P2 > p1",
            {
                **{key: {"state": "code"} for key in ("C1", "V1", "P1", "P2")},
                "V1": {"state": "code", "details": {"Drive": "electric"}},
                "p1": {"state": "other"},
                "_states": {
                    "1": "fault",
                    "2": "standby",
                    "P": {"1": "running"},
                    "P2": {"1": "maintenance"},
                    "V": {"2": "standby"},
                    "p1": {"3": None},
                },
            },
            values=frame(("2026-12-01T07:00Z", "code", 1), ("2026-12-01T07:00Z", "other", 2)),
        )

        nodes = tile["graph"].nodes
        assert {key: node.spec["state"] for key, node in nodes.items()} == {  # noqa: S101
            "C1": "fault",
            "V1": None,
            "P1": "running",
            "P2": "maintenance",
            "p1": None,
        }
        # codes not in the most specific mapping have no meaning, not that of other equipment
        assert nodes["V1"].unknown_state == "1"  # noqa: S101
        assert nodes["p1"].unknown_state == "2"  # noqa: S101

    def test_details_with_unit_and_decimals():
        tile = tile_for(
            "P1",
            {
                "P1": {
                    "value": 40,
                    "details": {
                        "Power": {"value": 21.44, "unit": "kW"},
                        "Current": {"value": 38.26, "unit": "A", "decimals": 2},
                        "Starts": {"value": 12},
                        "Flow": {"value": None, "unit": "l/s"},
                    },
                }
            },
        )

        assert (  # noqa: S101
            "P1: 40 Hz\nPower: 21.4 kW\nCurrent: 38.26 A\nStarts: 12\nFlow: &#8211;<"
            in tile["html"]
        )

    def test_measured_details():
        data = {
            "P1": {
                "value": "speed",
                "details": {
                    "Power": {"value": "power"},
                    "Mode": {"value": "mode"},
                    "Seal": {"value": "seal"},
                    "Starts": {"value": "starts", "decimals": 0},
                    "Alarm": {"value": "alarm"},
                    "Type": "power",
                    "Lost": {"value": "lost", "unit": "A"},
                    "Rated": {"value": "rated", "unit": "kW"},
                },
            }
        }
        values = with_metadata(
            frame(
                ("2026-11-30T22:30Z", "starts", 12.0),
                ("2026-12-01T06:20Z", "mode", "auto"),
                ("2026-12-01T06:59:58Z", "seal", True),
                ("2026-12-01T07:00:40Z", "speed", 40),
                ("2026-12-01T07:00:10Z", "alarm", False),
                ("2026-12-01T07:00:40Z", "power", 21.4),
                # after the time shown, which the details don't decide
                ("2026-12-01T07:05Z", "power", 99.0),
            ),
            {"power": {"unit": "kW", "decimals": 2}},
        )

        tile = tile_for(
            "P1", data, values=values, fallback_values={"rated": 30}, target_timezone="UTC"
        )

        assert tile["time"] == pd.Timestamp("2026-12-01T07:00:40Z")  # noqa: S101
        # older values have their time, with the date if it is of another day
        assert tile["graph"].nodes["P1"].state["details"] == [  # noqa: S101
            "Power: 21.40 kW",
            "Mode: auto (06:20)",
            "Seal: yes (06:59)",
            "Starts: 12 (2026-11-30 22:30)",
            "Alarm: no",
            "Type: power",
            "Lost: –",
            "Rated: 30 kW",
        ]
        # the data is not changed
        assert data["P1"]["details"]["Power"] == {"value": "power"}  # noqa: S101

    def test_day_of_older_details_in_the_timezone_shown():
        # 23:30 UTC is on the next day in Berlin, which is the day of the time shown
        tile = tile_for(
            "P1",
            {"P1": {"value": "speed", "details": {"Starts": {"value": "starts", "decimals": 0}}}},
            values=frame(("2026-11-30T23:30Z", "starts", 12), ("2026-12-01T07:00Z", "speed", 40)),
            target_timezone="Europe/Berlin",
        )

        assert "Starts: 12 (00:30)<" in tile["html"]  # noqa: S101

    def test_missing_and_unknown_states_are_in_the_tooltip():
        tile = tile_for(
            "(P1 | P2 | P3) > O1",
            {
                "P1": {"value": 0, "state": "p1.state", "details": {"Power": "0 kW"}},
                "P2": {"value": 0, "state": "p2.state"},
                "P3": {"value": 0, "state": "standby"},
                "_states": {"10": "standby"},
            },
            values=frame(("2026-12-01T07:00Z", "p2.state", 30)),
        )

        assert "P1: standby\nstate: &#8211;\nPower: 0 kW<" in tile["html"]  # noqa: S101
        assert "P2: standby\nstate: 30<" in tile["html"]  # noqa: S101
        assert "P3: standby<" in tile["html"]  # noqa: S101

    def test_fallback_values_of_metrics_without_value():
        tile = tile_for(
            "C1 > V1 > P1 > f1",
            {
                "C1": "level",
                "V1": "valve.open",
                "P1": {"value": 40, "state": "pump.state"},
                "f1": "flow",
                "_states": {"90": "fault"},
            },
            values=frame(("2026-12-01T07:00Z", "level", 30)),
            fallback_values={"level": 99, "valve.open": False, "pump.state": 90, "flow": None},
        )

        nodes = tile["graph"].nodes
        assert nodes["C1"].spec["level"] == 30  # noqa: S101 (measured)
        assert nodes["V1"].spec["open"] is False  # noqa: S101
        assert nodes["P1"].spec["state"] == "fault"  # noqa: S101
        assert nodes["f1"].spec["value"] is None  # noqa: S101

    @pytest.mark.parametrize("fallback_values", [[1], {"a": [1]}])
    def test_invalid_fallback_values_raise(fallback_values):
        with pytest.raises(ComponentInputValidationException, match="must be a JSON object"):
            tile_for("P1", {"P1": "a"}, values=frame(), fallback_values=fallback_values)

    def test_units_and_decimals_from_the_metadata():
        values = with_metadata(
            frame(
                ("2026-12-01T07:00Z", "p", 4.56),
                ("2026-12-01T07:00Z", "q", 7.0),
                ("2026-12-01T07:00Z", "n", 50),
            ),
            {"p": {"unit": "mbar"}, "q": {"unit": "l/s", "decimals": 0}, "n": {"unit": "%"}},
        )
        scheme = "P1 > p1 > p2::hPa > p3 > f1"
        data = {
            "P1": "n",
            "p1": "p",
            "p2": "p",
            "p3": {"value": "p", "unit": "kPa", "decimals": 1},
            "f1": "q",
            "_headline": {"elements": ["f1"]},
        }

        tile = tile_for(scheme, data, values=values)

        # the unit of the data and of the scheme take precedence
        for text in (">4.56 mbar<", ">4.56 hPa<", ">4.6 kPa<", ">7 l/s<"):
            assert text in tile["html"]  # noqa: S101
        assert 'class="hd-tile__unit">l/s<' in tile["html"]  # noqa: S101
        # also for what the unit means
        assert tile["graph"].nodes["P1"].state["seconds_per_turn"] == 2  # noqa: S101

    @pytest.mark.parametrize(
        ("locale", "timezone", "text"),
        [
            ("en", "Europe/Berlin", "as of 2026-12-01 08:00"),
            ("de", "Europe/Berlin", "Stand 01.12.2026 08:00"),
            ("en", "UTC", "as of 2026-12-01 07:00"),
        ],
    )
    def test_time_below_the_headline(locale, timezone, text):
        tile = tile_for(
            "P1 > f1",
            {"P1": 40, "f1": "flow"},
            values=frame(("2026-12-01T07:00Z", "flow", 5)),
            locale=locale,
            target_timezone=timezone,
        )

        assert f"</b> {TEXTS[locale]['pump']}" in tile["html"]  # noqa: S101
        assert f" &#183; {text}</div>" in tile["html"]  # noqa: S101

    def test_no_measurements():
        tile = tile_for("P1 > f1", {"P1": "speed", "f1": "flow"}, values=frame())

        assert tile["time"] is None  # noqa: S101
        assert '"hd-tile__subtitle">no measurements<' in tile["html"]  # noqa: S101

    def test_time_is_only_shown_for_measured_values():
        tile = tile_for("P1 > O1", {"O1": 5}, values=frame(("2026-12-01T07:00Z", "flow", 5)))

        assert 'class="hd-tile__subtitle"' not in tile["html"]  # noqa: S101

    @pytest.mark.parametrize(
        ("data", "message"),
        [
            ({"P1": "speed"}, 'P1.value is the text "speed". Names of metrics need their meas'),
            ({"P1": {"frequency": "48 Hz"}}, 'P1.frequency is the text "48 Hz"'),
            ({"P1": {"details": {"a": {"value": "m"}}}}, 'P1.details.a is the text "m"'),
            # rather a misspelled state
            ({"P1": {"state": "falt"}}, "P1.state must be one of running, standby"),
        ],
    )
    def test_metrics_need_values(data, message):
        with pytest.raises(ComponentInputValidationException, match=re.escape(message)):
            tile_for("P1", data)

    @pytest.mark.parametrize(
        ("data", "message"),
        [
            ({"P1": ""}, "the name of the metric of P1.value must not be empty"),
            ({"P1": {"freq": "a"}}, "unknown keys ['freq'] for P1"),
            ({"P9": "a"}, "unknown element 'P9'"),
            ({"C1": {"max": "a"}}, "C1.max must be a number"),
            ({"P1": {"state": "a"}, "_states": {"1": "on"}}, "_states.1 must be one of"),
            ({"P1": {"details": {"a": {"value": ""}}}}, "the metric of P1.details.a must not"),
            ([], "must be a JSON object with the ids"),
        ],
    )
    def test_invalid_data_with_values_raise(data, message):
        with pytest.raises(ComponentInputValidationException, match=re.escape(message)):
            tile_for("C1 > P1", data, values=frame())

    def test_ambiguous_value_columns_raise():
        values = frame(("2026-12-01T07:00Z", "a", 1)).rename(columns={"value": "min"})

        assert get_value_column(values) == "min"  # noqa: S101
        with pytest.raises(ComponentInputValidationException, match="exactly one value column"):
            tile_for("P1", {"P1": "a"}, values=values.assign(max=2))

    def test_invalid_timezone_raises():
        with pytest.raises(ComponentInputValidationException, match="Atlantis"):
            tile_for("P1", target_timezone="Atlantis")

    def test_junction_keeps_lines_apart():
        assert buses_of("P1 > V1; P1 > V2; P2 > V2") == [  # noqa: S101
            (["P1", "P2"], ["V1", "V2"])
        ]
        assert buses_of("P1 > V1; P1 > J1 > V2; P2 > V2") == [  # noqa: S101
            (["P1"], ["V1", "J1"]),
            (["J1", "P2"], ["V2"]),
        ]

    def test_further_outlets_have_lines_of_their_own():
        graph = parse_scheme("C1.o > O2; C1 > P1; C1.s > P2; G1 > C1.a")

        assert list(graph.nodes) == [  # noqa: S101
            *("C1", "C1.o", "O2", "P1", "C1.s", "P2", "G1", "C1.a"),
        ]
        assert sorted((bus.sources, bus.targets) for bus in graph.buses) == [  # noqa: S101
            (["C1"], ["P1"]),
            (["C1.o"], ["O2"]),
            (["C1.s"], ["P2"]),
            (["G1"], ["C1.a"]),
        ]
        assert [port.key for port in graph.nodes["C1"].ports] == [  # noqa: S101
            *("C1.o", "C1.s", "C1.a"),
        ]

    @pytest.mark.parametrize(
        ("data", "wet"),
        [
            # dry without data, like the element W
            ({}, False),
            ({"C1.o": True}, True),
            ({"C1.o": {"flow": 0}}, False),
            ({"C1.o": {"flow": 5}}, True),
            # the level of the tank reaches the crest
            ({"C1": 3.9, "C1.o": {"crest": 3.8}}, True),
            ({"C1": 3.7, "C1.o": {"crest": 3.8}}, False),
            ({"C1": 3.7, "C1.o": {"crest": 3.8, "level": 3.9}}, True),
            ({"C1.o": {"crest": 3.8}}, False),
            # nothing overflows from an empty tank without inflow
            ({"C1": 0, "C1.o": True}, False),
            ({"C1": {"state": "out_of_service"}, "C1.o": True}, False),
        ],
    )
    def test_overflow_of_a_tank(data, wet):
        tile = tile_for("C1 > P1; C1.o > O2", data)

        assert tile["water"].source_line("C1.o") == wet  # noqa: S101

    def test_weir_decides_for_the_overflow_of_a_tank():
        scheme = "I1 > C1 > P1; C1.o > W1 > O2"

        overflowing = tile_for(scheme, {"W1": True})
        assert overflowing["water"].source_line("C1.o")  # noqa: S101
        assert "no data" not in overflowing["html"]  # noqa: S101
        assert not tile_for(scheme, {"W1": False})["water"].source_line("C1.o")  # noqa: S101
        # also if the data of the overflow says otherwise
        assert not tile_for(scheme, {"W1": True, "C1.o": False})["water"].through(  # noqa: S101
            "W1"
        )

    @pytest.mark.parametrize(
        ("scheme", "data", "wet_ports"),
        [
            # the outlets of a filter work independently of each other
            ("I1 > F1 > V1; F1.s > P1", {"V1": False, "P1": 40}, {"F1.s"}),
            ("I1 > F1 > V1; F1.s > P1", {"P1": 0}, set()),
            ("I1 > F1 > V1; F1.s > P1", {"F1": False, "P1": 40}, set()),
            ("I1 > D1 > O1; D1.l > O2", {}, {"D1.l"}),
            ("I1 > D1 > O1; D1.l > O2", {"D1.l": 0}, set()),
            ("I1 > C1; C1.s > O1; C1.g > O2", {"C1.g": {"active": False}}, {"C1.s"}),
        ],
    )
    def test_water_through_further_outlets(scheme, data, wet_ports):
        tile = tile_for(scheme, data)

        ports = [node.key for node in tile["graph"].nodes.values() if node.kind == PORT]
        assert {key for key in ports if tile["water"].source_line(key)} == wet_ports  # noqa: S101

    def test_water_flows_into_a_filter_with_only_its_further_outlet_open():
        scheme, closed = "I1 > F1 > V1; F1.s > P1", {"V1": False}

        assert tile_for(scheme, {**closed, "P1": 40})["water"].target_line("F1")  # noqa: S101
        assert not tile_for(scheme, {**closed, "P1": 0})["water"].target_line("F1")  # noqa: S101

    def test_air_is_not_the_inflow_of_a_tank():
        tile = tile_for("G1 > C1.a; C1 > P1 > O1", {"C1": 0, "G1": 40, "P1": 40})

        assert tile["water"].target_line("C1.a")  # noqa: S101
        assert not tile["water"].through("P1")  # noqa: S101
        # nor does it flow into a tank out of service
        tile = tile_for("G1 > C1.a", {"C1": {"state": "out_of_service"}, "G1": 40})
        assert not tile["water"].target_line("C1.a")  # noqa: S101

    def test_what_flows_in_the_lines():
        graph = parse_scheme(
            "C1 > C2; @sludge C1.s > (P1 > C2 | @gas P2 > J1) > O2; @water P3 > O3; @air I1 >"
        )

        assert graph.source_media == {  # noqa: S101
            "C1": "water",
            "C1.s": "sludge",
            "P1": "sludge",
            "P2": "gas",
            # the ends of the branches have their type
            "C2": "sludge",
            "J1": "gas",
            "P3": "water",
            "I1": "air",
        }
        assert graph.target_media == {  # noqa: S101
            "P1": "sludge",
            "P2": "sludge",
            # different things flow together
            "C2": "water",
            "O2": "water",
            "J1": "gas",
            "O3": "water",
            "O1": "air",
        }

    def test_type_of_a_branch_applies_to_its_outflow():
        graph = parse_scheme("(I1 | @chemical I2 | 2*(@sludge I)) > C1")

        assert graph.source_media == {  # noqa: S101
            "I1": "water",
            "I2": "chemical",
            "I3": "sludge",
            "I4": "sludge",
        }
        assert graph.target_media == {"C1": "water"}  # noqa: S101

    def test_colors_of_what_flows():
        tile = tile_for("@gas I1 > P1 > O1; @sludge I2 > P2 > O2", {"P1": 40, "P2": 0})

        lines = tile["drawing"].lines
        assert {(line[4], line[5]) for line in lines} == {  # noqa: S101
            (True, "gas"),
            (False, "sludge"),
        }
        assert f'stroke="{MEDIUM_COLORS["gas"]}" fill="none" stroke-width="10"' in tile["html"]  # noqa: S101
        # a thin line while nothing flows
        assert f'stroke="{MEDIUM_COLORS["sludge"]}" stroke-width="2"' in tile["html"]  # noqa: S101
        assert f'stroke="{WATER_COLOR}"' not in tile["html"]  # noqa: S101

    def test_joining_lines_change_to_water_at_the_junction():
        tile = tile_for("I1 > C1 > O1; @sludge I2 > C1")

        drawing, layout = tile["drawing"], tile["layout"]
        sludge_y, water_y = (layout.items["node", key].y for key in ("I2", "C1"))
        (vertical,) = [
            line for line in drawing.lines if line[0] == line[2] and sludge_y in (line[1], line[3])
        ]
        assert vertical[5] == "sludge"  # noqa: S101
        assert {line[5] for line in drawing.lines if line[1] == line[3] == water_y} == {  # noqa: S101
            "water"
        }

    @pytest.mark.parametrize("shape", [None, "elevated", *SHAPES["C"]])
    def test_lines_of_further_connections_are_apart(shape):
        spec = (
            {} if shape is None else {"elevated": True} if shape == "elevated" else {"shape": shape}
        )
        tile = tile_for(
            "I1 > C1 > O1; C1.o > O2; C1.g > O3; C1.s > O4; G1 > C1.a",
            {"C1": {"level": 50, **spec}, "C1.o": True},
        )

        node = tile["graph"].nodes["C1"]
        heights = sorted([0, *port_offsets(node).values()])
        assert all(high - low >= GRID for low, high in zip(heights, heights[1:], strict=False))  # noqa: S101
        size = element_size(node)
        assert -size.up < heights[0] and heights[-1] < size.down  # noqa: S101, PT018
        assert_on_grid(tile["drawing"])
        body = body_of(node)
        assert body.profile[-1][0] == body.bottom - body.top  # noqa: S101
        assert max(half for _, half in body.profile) == body.width / 2  # noqa: S101

    def test_shape_from_scheme_and_data():
        scheme = "C1?shape=clarifier > V1?shape=check"

        nodes = tile_for(scheme, {"C1": {"shape": "silo"}, "V1": {"shape": None}})["graph"].nodes
        assert nodes["C1"].spec["shape"] == "silo"  # noqa: S101
        assert nodes["V1"].spec["shape"] == "check"  # noqa: S101
        with pytest.raises(ComponentInputValidationException, match="can't have the shape"):
            tile_for(scheme, {"C1": {"elevated": True}})

    def test_contents_of_shaped_tanks():
        body = BODIES["clarifier"]

        # half of the width in between the points of the cone, and above it
        assert body.half_width(20) == 46  # noqa: S101
        assert body.half_width(100) == 80  # noqa: S101
        tile = tile_for("@sludge I1 > C1?shape=clarifier", {"C1": 50})
        assert f'Z" fill="{MEDIUM_COLORS["sludge"]}"' in tile["html"]  # noqa: S101
        assert 'class="hd-label--contents" text-anchor="middle">50%<' in tile["html"]  # noqa: S101
        assert ".hd-label--contents {" in tile["html"]  # noqa: S101 (its style)

    def test_cycle_through_further_connections():
        tile = tile_for("I1 > C1 > O1; C1.s > P1 > C1; @gas C1.g > G1 > C1.a", {"P1": 40, "G1": 40})

        layout = tile["layout"]
        assert layout.ranks["C1"] == layout.ranks["C1.s"] == layout.ranks["C1.a"]  # noqa: S101
        assert [lane.medium for lane in layout.lanes] == ["water", "gas"]  # noqa: S101
        assert all(lane.wet for lane in layout.lanes)  # noqa: S101

    def test_side_lines_give_way_to_the_line_through_the_elements():
        tile = tile_for("I1 > C1?shape=clarifier > P1 > C2 > O1; @sludge C1.s > (P2 | P3) > O2")

        ys = {item_y(tile, key) for key in ("I1", "C1", "P1", "C2", "O1")}
        assert len(ys) == 1  # noqa: S101
        assert item_y(tile, "P2") > ys.pop()  # noqa: S101

    def test_blowers_separators_and_screens():
        tile = tile_for(
            "@air G1 > O1; I1 > R1 > D1 > O2; D1.l > O3",
            {"G1": {"value": 50, "unit": "%"}, "D1": {"value": 60, "unit": "%"}, "R1": False},
        )

        assert "<b>1 of 1</b> blower running" in tile["html"]  # noqa: S101
        assert "pump" not in tile["html"].partition("</style>")[2]  # noqa: S101
        assert tile["graph"].nodes["G1"].state["seconds_per_turn"] == 2  # noqa: S101
        assert ">60.0 %<" in tile["html"]  # noqa: S101
        assert "R1: out of operation" in tile["html"]  # noqa: S101
        assert not tile["water"].source_line("D1.l")  # noqa: S101

    @pytest.mark.parametrize(
        ("scheme", "value"),
        [
            ("(I1 | @sludge I2) > C1", "120"),
            ("@sludge (I1 | I2) > C1", "125"),
            ("@gas I1 > C1; @sludge I2 > C2", None),
        ],
    )
    def test_inflow_headline_counts_water(scheme, value):
        tile = tile_for(scheme, {"I1": 120, "I2": 5})

        if value is None:
            assert 'class="hd-tile__kpi"' not in tile["html"]  # noqa: S101
        else:
            assert f'class="hd-tile__value">{value}<' in tile["html"]  # noqa: S101

    def test_measured_flow_of_an_overflow():
        tile = tile_for(
            "C1 > P1; C1.o > O1; F1 > P2",
            {"C1.o": {"flow": "over"}, "F1": "on", "_headline": {"elements": ["C1.o"]}},
            values=frame(
                ("2026-12-01T06:00Z", "on", 1),
                ("2026-12-01T07:00Z", "over", 12.5),
            ),
        )

        # the filter being in operation doesn't decide the time
        assert tile["time"] == pd.Timestamp("2026-12-01T07:00Z")  # noqa: S101
        assert tile["graph"].nodes["F1"].spec["active"] == 1  # noqa: S101
        assert "overflow: 12.5" in tile["html"]  # noqa: S101
        assert 'class="hd-tile__value">12.5<' in tile["html"]  # noqa: S101

    def test_lines_of_a_junction_share_their_way():
        # both pumps are fed by both tanks, passing the column with the valve
        tile = tile_for("(C1 | C2) > (P1 | P2 | V1); V1 > (V2 | P1 | P2) > O1")
        ways = [item.key for item in tile["layout"].items.values() if item.key[0] != "node"]
        assert len(ways) == len({key[2] for key in ways})  # noqa: S101 (one per column)

        # three returns into the same two tanks need one line below the diagram, but one for
        # sludge as well
        returning = "I1 > (C1 | C2) > C3 > (P1 | P2 | P3) > (C1 | C2)"
        lanes = tile_for(returning)["layout"].lanes
        assert len(lanes) == 1  # noqa: S101
        lanes = tile_for(f"{returning}; @sludge C3.s > P4 > C1")["layout"].lanes
        assert sorted(lane.medium for lane in lanes) == ["sludge", "water"]  # noqa: S101

    def drawn_keys(tile):
        return [item.node for column in tile["layout"].columns for item in column if item.element]

    def test_repetitions_drawn_once():
        scheme = "I1 > 3*(V > P)! > 2*C!:50::Tank > O1"
        data = {"V2": False, "P1": 0, "P2": 40, "P3": 30, "C2": 80}
        tile = tile_for(scheme, data)

        assert drawn_keys(tile) == ["I1", "V1", "P1", "C1", "O1"]  # noqa: S101
        # the elements themselves are all there
        assert list(tile["graph"].nodes) == [  # noqa: S101
            *("I1", "V1", "P1", "V2", "P2", "V3", "P3", "C1", "C2", "O1"),
        ]
        assert tile["graph"].nodes["C2"].spec["level"] == 80  # noqa: S101
        assert "<b>2 of 3</b> pumps running" in tile["html"]  # noqa: S101
        assert ">3&#215; P1 &#8211; P3<" in tile["html"]  # noqa: S101
        assert ">2 of 3<" in tile["html"]  # noqa: S101
        # the fill is the mean one, the text the range of 50 and 80 %
        drawn = tile["layout"].graph.nodes
        assert drawn["C1"].state["fill"] == pytest.approx(0.65)  # noqa: S101
        assert ">2&#215; Tank<" in tile["html"]  # noqa: S101
        assert ">50&#8211;80%<" in tile["html"]  # noqa: S101
        # impellers turn with the mean speed of the running ones, i.e. 50/40 and 50/30 seconds
        assert drawn["P1"].state["seconds_per_turn"] == pytest.approx((1.25 + 5 / 3) / 2)  # noqa: S101
        # single elements are in the tooltip
        assert "P1: standby\nP2: 40 Hz\nP3: 30 Hz" in tile["html"]  # noqa: S101

    def test_fill_of_repeated_tanks_leaves_out_those_out_of_service():
        data = {"C1": 80, "C2": 60, "C3": {"level": 0, "state": "out_of_service"}}
        tile = tile_for("3*C!", data)

        assert tile["layout"].graph.nodes["C1"].state["fill"] == pytest.approx(0.7)  # noqa: S101

    @pytest.mark.parametrize(
        ("data", "flowing"),
        [
            ({"V1": True, "V2": False, "P1": 40, "P2": 0}, True),
            # the open valve and the running pump are in different lines
            ({"V1": True, "V2": False, "P1": 0, "P2": 40}, False),
        ],
    )
    def test_water_flows_through_the_single_repeated_elements(data, flowing):
        tile = tile_for("I1 > 2*(V > P)! > O1", data)

        assert tile["flowing"] == flowing  # noqa: S101
        assert tile["layout"].water.source_line("P1") == flowing  # noqa: S101

    @pytest.mark.parametrize(
        ("scheme", "data", "text"),
        [
            ("3*P!", {"P1": 40, "P2": {"value": 0, "state": "fault"}}, "1 of 3, 1 fault"),
            (
                "3*P!",
                {"P1": {"state": "fault"}, "P2": {"state": "fault"}, "P3": 50},
                "1 of 3, 2 faults",
            ),
            ("3*P!", {"P1": {"state": "running"}}, "1 of 3"),
            ("3*P!", {}, None),
            ("3*F!", {"F1": True, "F2": 0}, "1 of 3"),
            ("3*V!", {"V1": True, "V2": {"value": True, "state": "maintenance"}}, "1 of 3"),
            ("2*W!", {"W1": 3, "W2": 0}, "1 of 2"),
            ("2*W!", {}, "no data"),
            # tanks are in operation unless their data says otherwise
            ("3*C!", {"C1": {"state": "out_of_service"}}, "2 of 3"),
            ("3*C!", {"C1": 20, "C2": 20.2}, "20%"),
            ("3*C!", {}, NO_DATA),
            ("2*O!", {"O1": 3, "O2": 4.5}, "7.50"),
            ("2*O!::l/s", {"O1": 3, "O2": {"value": 4.5}}, "7.50 l/s"),
            # neither a missing flow nor different units have a total
            ("2*O!::l/s", {"O1": 3}, f"{NO_DATA} l/s"),
            ("2*O!", {"O1": 3, "O2": {"value": 4.5, "unit": "l/s"}}, NO_DATA),
            ("2*p!", {"p1": 3.1, "p2": 4.5}, "3.10–4.50 bar"),
            ("2*I!", {}, None),
        ],
    )
    def test_text_of_repeated_elements(scheme, data, text):
        tile = tile_for(scheme, data)
        (key,) = drawn_keys(tile)
        state = tile["layout"].graph.nodes[key].state

        assert (state["text"] or state.get("value_text") or None) == text  # noqa: S101

    @pytest.mark.parametrize(
        ("labels", "names"),
        [
            (("BB1", "BB2", "BB3"), ("BB1", "BB2", "BB3")),
            (("BB1", None, "BB3"), ("BB1", "C2", "BB3")),
            ((None, None, None), ("C1", "C2", "C3")),
            # the same label doesn't tell them apart
            (("Tank", "Tank", "Tank"), ("C1", "C2", "C3")),
            (("Tank", "Tank", "BB3"), ("C1", "C2", "C3")),
        ],
    )
    def test_names_of_repeated_elements_in_the_tooltip(labels, names):
        data = {
            f"C{number}": {"label": label, "level": 50 + number}
            for number, label in enumerate(labels, 1)
        }
        tile = tile_for("3*C!", data)

        lines = "\n".join(f"{name}: {50 + number}%" for number, name in enumerate(names, 1))
        assert f": 51&#8211;53%\n{lines}<" in tile["html"]  # noqa: S101

    def test_repeated_elements_without_data_are_not_in_the_tooltip():
        tile = tile_for("2*C!", {"C1": {"label": "A"}, "C2": {"label": "B", "level": 50}})

        assert ": 50%\nB: 50%</title>" in tile["html"]  # noqa: S101

    def test_operating_state_of_repeated_elements():
        def state_of(data):
            tile = tile_for("2*P!", data)
            return tile["layout"].graph.nodes["P1"].state["operating_state"]

        assert state_of({"P1": 40, "P2": {"state": "fault"}}) == "fault"  # noqa: S101
        assert state_of({"P1": 40, "P2": {"state": "maintenance"}}) is None  # noqa: S101
        both = {"P1": {"state": "maintenance"}, "P2": {"state": "maintenance"}}
        assert state_of(both) == "maintenance"  # noqa: S101

    def test_connections_of_repeated_elements():
        # single elements are referred to by their names, their lines leave the drawn one
        tile = tile_for("C1 > 3*P! > C2; P2 > V1 > O1; 2*C!; C4.s > O2")
        drawn = tile["layout"].graph

        assert set(drawn_keys(tile)) == {"C1", "C3", "P1", "O2", "C2", "V1", "O1"}  # noqa: S101
        assert [(bus.sources, bus.targets) for bus in drawn.buses] == [  # noqa: S101
            (["C1"], ["P1"]),
            (["P1"], ["C2", "V1"]),
            (["V1"], ["O1"]),
            (["C3.s"], ["O2"]),
        ]
        # a line between the repeated elements isn't visible, also not at a further outlet
        tile = tile_for("I1 > 2*C! > O1; C1.o > C2")
        assert tile["layout"].graph.nodes["C1"].ports == []  # noqa: S101
        assert len(tile["layout"].graph.buses) == 2  # noqa: S101
        # but the one of another element flowing together with it
        drawn = tile_for("2*C!; (C1 | P1) > C2")["layout"].graph
        assert [(bus.sources, bus.targets) for bus in drawn.buses] == [(["P1"], ["C1"])]  # noqa: S101

    def test_repeated_elements_drawn_once_count_as_one():
        graph = parse_scheme(" > ".join(["50*(V > P > C)!"] * 4))
        assert len(graph.nodes) == 600  # noqa: S101
        with pytest.raises(ComponentInputValidationException, match="more than 200 elements"):
            parse_scheme(" > ".join(["50*(V > P > C)!"] * 4 + ["50*V"] * 4))

    def test_outlines_behind_repeated_elements():
        def outlines(scheme):
            html_of_tile = tile_for(scheme)["html"]
            return [html_of_tile.count(f'"translate({shift} -{shift})"') for shift in (5, 10)]

        assert outlines("P") == [0, 0]  # noqa: S101
        assert outlines("2*P!") == [1, 0]  # noqa: S101
        for kind in "PGFDRC":
            assert outlines(f"8*{kind}!") == [1, 1]  # noqa: S101

    def frames_of(tile):
        """Labels of the frames, their areas and the elements drawn in these"""
        layout = tile["layout"]
        for frame, area in zip(reversed(layout.frames), tile["drawing"].frame_areas, strict=True):
            left, top, right, bottom = area
            inside = {
                item.node
                for index, column in enumerate(layout.columns)
                for item in column
                if item.element
                and left - 5 * FRAME_INSET <= layout.column_lefts[index]
                and layout.column_lefts[index] + layout.column_widths[index]
                <= right + 5 * FRAME_INSET
                and item.y + item.size.down > top
                and item.y - item.size.up < bottom
            }
            yield frame.label, area, inside

    @pytest.mark.parametrize(
        ("scheme", "expected"),
        [
            ("I1 > [A b: C1 > P1] > O1", {"A b": {"C1", "P1"}}),
            # further chains of the frame aren't connected to what is around it
            ("I1 > [A: C1; C1.s > P1; C2 > P2 > C1] > O1", {"A": {"C1", "P1", "C2", "P2"}}),
            ("I1 > [A: P1 | P2 > V2] > O1", {"A": {"P1", "P2", "V2"}}),
            ("I1 > [A: C1 > [B: P1 | P2] > V1] > O1", {"A": {"C1", "P1", "P2", "V1"}, "B": {"P1", "P2"}}),
            ("[A: [B: C1]] > P1", {"A": {"C1"}, "B": {"C1"}}),
            # P3 and V3 are parallel to the elements of the frames
            ("C1 > (P1 | [A: P2] | P3) > V1 > (V2 | V3 | [B: V4 | V5]) > O1", {"A": {"P2"}, "B": {"V4", "V5"}}),
            ("C1 > (P1 | P2 | P3) > O1; [A: P1 | P3]", {"A": {"P1", "P3"}}),
            # one above the other in the first column and the other way round in the second one
            ("[A: V1 > P1 > C1]; [B: V2 > P2 > C2]; V1 > P2; V2 > P1; C2 > C3 > V1", {"A": {"V1", "P1", "C1"}, "B": {"V2", "P2", "C2"}}),
            # P3 is in a column of the frame without any of its elements
            ("[A: V1 > O1]; V1 > C1 > C2 > O1; V1 > P3 > O3", {"A": {"V1", "O1"}}),
            ("I1 > [A: 3*(V > P)! > C1] > O1", {"A": {"V1", "P1", "C1"}}),
            # the heights of the elements in the columns would order the frames differently
            ("C3 > P5; C3 > C4; [A: P6 | P5]; [B: C4 | C3]", {"A": {"P5", "P6"}, "B": {"C3", "C4"}}),
            # separating the lines of unrelated elements mustn't move these into frames
            ("V2 > C3; P2 > C1; [A: V2 | C4]; [B: C1]", {"A": {"V2", "C4"}, "B": {"C1"}}),
        ],
    )  # fmt: skip
    def test_frames_contain_only_their_elements(scheme, expected):
        tile = tile_for(scheme)

        frames = {label: inside for label, _, inside in frames_of(tile)}
        assert frames == expected  # noqa: S101
        assert_on_grid(tile["drawing"])
        for label in expected:
            assert f'class="hd-label--frame" text-anchor="start">{label}<' in tile["html"]  # noqa: S101
        assert ".hd-label--frame {" in tile["html"]  # noqa: S101 (its style)

    def test_line_through_frames_is_straight():
        tile = tile_for(
            "I1 > [A: P1 > C1?shape=clarifier] > [B: C2 > (P2 | P3)] > O1; C1.s > P4 > O2;"
            " C2 > P5 > C1; I2 > V1 > O3"
        )

        assert len({item_y(tile, key) for key in ("I1", "P1", "C1", "C2")}) == 1  # noqa: S101

    def test_elements_stay_where_they_are_unless_lines_get_straighter():
        # any height of J1 between the pumps would be as good for the lines
        tile = tile_for("[A: J1 > (P1 | P2 | P3 | P4) > O1]")
        heights = [item_y(tile, key) for key in ("P1", "P2", "P3", "P4")]

        assert item_y(tile, "J1") == item_y(tile, "O1")  # noqa: S101
        assert abs(item_y(tile, "J1") - sum(heights) / 4) <= GRID / 2  # noqa: S101

    def test_frames_are_in_the_order_of_the_scheme():
        tile = tile_for("[A: P1 > P2 > P3]; [B: P4]")

        assert item_y(tile, "P1") < item_y(tile, "P4")  # noqa: S101

    def test_frames_within_each_other():
        tile = tile_for("[A: [B: C1 > P1] > V1]; [C%3A %5B1%5D: P5]")
        areas = {label: area for label, area, _ in frames_of(tile)}
        outer, inner = areas["A"], areas["B"]

        assert outer[0] < inner[0] and inner[2] < outer[2]  # noqa: S101, PT018
        assert inner[1] - outer[1] >= FRAME_LABEL_HEIGHT and inner[3] < outer[3]  # noqa: S101, PT018
        assert ">C: [1]<" in tile["html"]  # noqa: S101

    def test_frame_is_as_wide_as_its_label():
        label = "A label which is much longer than the pump"
        tile = tile_for(f"[{label}: P1] > O1")
        ((_, (left, _, right, _), _),) = frames_of(tile)

        assert right - left > text_width(label, FONT_SIZES["hd-label--frame"])  # noqa: S101

    def test_gaps_of_crossings_in_frames_have_their_color():
        tile = tile_for("[A: V1 > J1 > P1; V1 > J2 > P2; V2 > J3 > P1; V2 > J4 > P2]")
        ((x, y),) = tile["drawing"].crossings()

        assert f'fill="{FRAME_COLOR}"/>' in tile["drawing"].casing_at(x, y)  # noqa: S101
        assert f'fill="{BACKGROUND_COLOR}"/>' in tile["drawing"].casing_at(-100, -100)  # noqa: S101

    def test_equipment_of_tanks():
        tile = tile_for(
            "C1 > C2?shape=clarifier > C3",
            {
                "C1": {"level": 80, "mixers": [True, 0, 35.5, None], "aeration": 1},
                "C2": {"level": 80, "scraper": True, "heating": False},
                "C3": {"level": 0, "mixers": 2, "aeration": True, "scraper": None},
            },
        )
        equipment = [tile["graph"].nodes[key].state["equipment"] for key in ("C1", "C2", "C3")]

        assert equipment == [  # noqa: S101
            {"aeration": True, "mixers": [True, False, True, None]},
            {"scraper": True, "heating": False},
            {"aeration": True, "scraper": None, "mixers": [None, None]},
        ]
        # two mixers turn, one scraper moves, and only the tank with water has bubbles
        assert tile["html"].count('class="hd-impeller"') == 2  # noqa: S101
        assert tile["html"].count('class="hd-scraper"') == 1  # noqa: S101
        assert tile["html"].count('class="hd-bubble"') == len(BUBBLES)  # noqa: S101
        assert "aeration: running\nmixers: 2 of 4" in tile["html"]  # noqa: S101
        assert "scraper: running\nheating: off" in tile["html"]  # noqa: S101
        assert "scraper: no data\nmixers: 2" in tile["html"]  # noqa: S101
        assert ".hd-scraper {" in tile["html"] and ".hd-bubble {" in tile["html"]  # noqa: S101, PT018

    @pytest.mark.parametrize(
        ("frequency", "spec", "bubbles"),
        [
            (40, {}, True),
            (0, {}, False),
            (40, {"aeration": False}, False),
            (0, {"aeration": True}, True),
        ],
    )
    def test_air_flowing_into_a_tank_aerates_it(frequency, spec, bubbles):
        tile = tile_for("@air G1 > C1.a; C1 > P1", {"G1": frequency, "C1": {"level": 50, **spec}})

        assert ('class="hd-bubble"' in tile["html"]) == bubbles  # noqa: S101
        assert (".hd-bubble {" in tile["html"]) == bubbles  # noqa: S101

    def test_mixers_leave_the_text_readable():
        for shape in ("tank", *SHAPES["C"]):
            spec = {} if shape == "tank" else {"shape": shape}
            tile = tile_for("C1", {"C1": {"level": 50, "mixers": 2, **spec}})
            text_x, text_y = map(
                float, re.search(r'<text x="(\S+)" y="(\S+)" [^>]*>50%<', tile["html"]).groups()
            )
            for x, y in re.findall(r'translate\((\S+) (\S+)\)"><circle r="11"', tile["html"]):
                above = float(y) - 11 > text_y
                assert above or float(x) - 11 > text_x + text_width("50%") / 2  # noqa: S101

    def test_tank_without_level_shows_its_first_detail():
        oxygen = {"value": 1.94, "unit": "mg/l", "decimals": 1}
        details = {"Oxygen": oxygen, "Ammonium": "0.8 mg/l"}

        def texts_of(**spec):
            tile = tile_for("C1", {"C1": spec | {"label": "Zone 1"}})
            return tile, re.findall(r"<text [^>]*>([^<]*)<", tile["html"])

        tile, texts = texts_of(details=details)
        assert sorted(texts) == ["1.9 mg/l", "Oxygen", "Zone 1"]  # noqa: S101
        # each of them once in the tooltip
        assert "<title>Zone 1\nOxygen: 1.9 mg/l\nAmmonium: 0.8 mg/l<" in tile["html"]  # noqa: S101
        # in one line in a flat tank
        assert "Oxygen: 1.9 mg/l" in texts_of(details=details, shape="tunnel")[1]  # noqa: S101
        # a level has precedence, even without a value, and so have a fault and maintenance
        assert "Oxygen" not in texts_of(details=details, level=50)[1]  # noqa: S101
        assert "&#8211;" in texts_of(details=details, level=None)[1]  # noqa: S101
        tile, texts = texts_of(details=details, state="fault")
        assert sorted(texts) == ["Zone 1", "fault"]  # noqa: S101
        assert "<title>Zone 1: fault\nOxygen: 1.9 mg/l\n" in tile["html"]  # noqa: S101
        # without both there is no data
        assert sorted(texts_of()[1]) == ["&#8211;", "Zone 1"]  # noqa: S101
        assert sorted(texts_of(details={})[1]) == ["&#8211;", "Zone 1"]  # noqa: S101

    def test_detail_chosen_for_a_tank():
        details = {"pH": 7.1, "Oxygen": "1.9 mg/l"}

        def texts_of(**spec):
            tile = tile_for("C1", {"C1": {"details": details, **spec}})
            texts = re.findall(r"<text [^>]*>([^<]*)<", tile["html"])
            return tile, sorted(text for text in texts if text != "C1")

        tile, texts = texts_of(level=60, show="Oxygen", unit="m")
        assert texts == ["1.9 mg/l", "Oxygen"]  # noqa: S101
        # it is still filled up to its level, which is in the tooltip
        assert tile["graph"].nodes["C1"].state["fill"] == pytest.approx(0.6)  # noqa: S101
        assert f'height="{0.6 * TANK_HEIGHT:.1f}" fill="{WATER_COLOR}"' in tile["html"]  # noqa: S101
        assert "<title>C1: 60% (60.0 m)\npH: 7.10\nOxygen: 1.9 mg/l<" in tile["html"]  # noqa: S101
        # the name is dark on the water
        assert 'class="hd-label--inside" text-anchor="middle">Oxygen<' in tile["html"]  # noqa: S101
        # without level it replaces the first detail
        tile, texts = texts_of(show="Oxygen")
        assert texts == ["1.9 mg/l", "Oxygen"]  # noqa: S101
        assert 'class="hd-label" text-anchor="middle">Oxygen<' in tile["html"]  # noqa: S101
        assert texts_of(show=None)[1] == ["7.10", "pH"]  # noqa: S101
        assert texts_of(level=60, show=None)[1] == ["60%"]  # noqa: S101
        # a fault has precedence
        tile, texts = texts_of(level=60, show="Oxygen", state="fault")
        assert texts == ["fault"]  # noqa: S101
        assert "<title>C1: fault (60%)\npH" in tile["html"]  # noqa: S101

    def test_detail_chosen_for_repeated_tanks():
        def tile_with(third, scheme="3*C!"):
            spec = {"level": 80, "show": "Oxygen"}
            data = {
                f"C{number}": {**spec, "details": {"Oxygen": {"value": value, "unit": "mg/l"}}}
                for number, value in enumerate((1.6, 2.1, 0.1), 1)
            }
            data["C3"].update(third)
            tile = tile_for(scheme, data)
            return tile, re.findall(r"<text [^>]*>([^<]*)<", tile["html"])

        # the unit is below the range, as both don't fit next to each other
        tile, texts = tile_with({})
        assert texts == ["3&#215; C1 &#8211; C3", "mg/l", "0.10&#8211;2.10", "Oxygen"]  # noqa: S101
        assert tile["layout"].graph.nodes["C1"].state["fill"] == pytest.approx(0.8)  # noqa: S101
        # below the number of tanks in operation, and only the values of these count
        texts = tile_with({"state": "out_of_service"})[1]
        assert texts[1:] == ["mg/l", "1.60&#8211;2.10", "Oxygen", "2 of 3"]  # noqa: S101
        # a fault is red, but not the value
        tile, texts = tile_with({"state": "fault"})
        assert texts[1:4] == ["mg/l", "0.10&#8211;2.10", "Oxygen"]  # noqa: S101
        assert texts[4].startswith("3 of 3, 1 f")  # noqa: S101
        assert tile["html"].count('class="hd-label--fault"') == 1  # noqa: S101
        # in one line in flat tanks
        texts = tile_with({"state": "out_of_service"}, "3*C!?shape=tunnel")[1]
        assert texts[1:] == ["2 of 3 &#183; 1.60&#8211;2.10 mg/l"]  # noqa: S101
        # not if one of them shows something else
        assert tile_with({"show": None})[1][1:] == ["80%"]  # noqa: S101

    @pytest.mark.parametrize("level", range(0, 101, 5))
    def test_detail_is_not_across_the_surface(level):
        details = {"Oxygen": "1.9 mg/l"}
        tile = tile_for("C1", {"C1": {"level": level, "details": details, "show": "Oxygen"}})
        first, last = (
            float(re.search(rf'y="(\S+)" [^>]*>{text}<', tile["html"])[1])
            for text in ("Oxygen", "1.9 mg/l")
        )
        surfaces = re.findall(rf'y="(\S+)" [^>]*fill="{WATER_COLOR}"', tile["html"])

        assert last - first == LABEL_ROW_HEIGHT  # noqa: S101
        assert len(surfaces) == (level > 0)  # noqa: S101
        for surface in map(float, surfaces):
            assert surface <= first - 14 or surface >= last + 4  # noqa: S101

    @pytest.mark.parametrize("shape", [None, *SHAPES["C"]])
    @pytest.mark.parametrize("level", [{}, {"level": 90, "show": "Oxygen"}])
    def test_equipment_leaves_a_detail_readable(shape, level):
        spec = {"details": {"Oxygen": "1.9 mg/l"}, "aeration": True, "mixers": 2, "shape": shape}
        tile = tile_for("C1", {"C1": spec | level})
        ((text_x, text_y),) = re.findall(
            r'<text x="(\S+)" y="(\S+)" [^>]*>(?:Oxygen: )?1\.9 mg/l<', tile["html"]
        )
        # bubbles rise to below the last text, apart from flat tanks
        bubbles = re.findall(r'cy="(\S+)" r="(\d)"[^>]*--hd-rise: (\S+)px', tile["html"])
        assert len(bubbles) == len(BUBBLES)  # noqa: S101
        if shape != "tunnel":
            for y, radius, rise in bubbles:
                assert float(y) + float(rise) - float(radius) > float(text_y)  # noqa: S101
        for x, y in re.findall(r'translate\((\S+) (\S+)\)"><circle r="11"', tile["html"]):
            beside = float(x) - 11 > float(text_x) + fitting_width("1.9 mg/l") / 2
            assert float(y) - 11 > float(text_y) or beside  # noqa: S101

    def test_time_of_an_older_detail_in_a_tank():
        tile = tile_for(
            "C1 > f1",
            {"C1": {"details": {"Oxygen": {"value": "oxygen", "unit": "mg/l"}}}, "f1": "flow"},
            values=frame(("2026-12-01T06:00Z", "oxygen", 1.9), ("2026-12-01T07:00Z", "flow", 5)),
        )

        assert ">1.90 mg/l<" in tile["html"] and ">(06:00)<" in tile["html"]  # noqa: S101, PT018
        assert "Oxygen: 1.90 mg/l (06:00)<" in tile["html"]  # noqa: S101

    @pytest.mark.parametrize(
        ("values", "text"),
        [
            ([1.6, 2.1, None], "1.60–2.10 mg/l"),
            ([2, 5, 3], "2–5 mg/l"),
            ([2.0, 2.0, 2.0], "2.00 mg/l"),
            ([None, None, None], "–"),
            # different texts have no range
            (["low", "low", "low"], "low"),
            (["low", "high", 3], "–"),
        ],
    )
    def test_first_detail_of_repeated_tanks(values, text):
        data = {
            f"C{number}": {
                "details": {
                    "Oxygen": value if isinstance(value, str) else {"value": value, "unit": "mg/l"}
                }
            }
            for number, value in enumerate(values, 1)
        }

        assert tile_for("3*C!", data)["layout"].graph.nodes["C1"].state["text"] == text  # noqa: S101
        # only for the same details of all of them in the same unit
        data["C2"] = {"details": {"Oxygen": {"value": 90, "unit": "%"}}}
        assert tile_for("3*C!", data)["layout"].graph.nodes["C1"].state["text"] == "–"  # noqa: S101
        data["C2"] = {"details": {"Ammonium": {"value": 1, "unit": "mg/l"}}}
        assert tile_for("3*C!", data)["layout"].graph.nodes["C1"].state["text"] == "–"  # noqa: S101
        data["C2"] = {"level": 40}
        assert tile_for("3*C!", data)["layout"].graph.nodes["C1"].state["text"] == "40%"  # noqa: S101

    def test_measured_equipment():
        tile = tile_for(
            "C1",
            {"C1": {"level": "level", "mixers": ["m1", False, "m3"], "scraper": "scraper"}},
            values=frame(
                ("2026-12-01T06:00Z", "m1", 1),
                ("2026-12-01T06:30Z", "scraper", 0),
                ("2026-12-01T07:00Z", "level", 60),
            ),
        )

        assert tile["time"] == pd.Timestamp("2026-12-01T07:00Z")  # noqa: S101
        assert tile["graph"].nodes["C1"].state["equipment"] == {  # noqa: S101
            "scraper": False,
            "mixers": [True, False, None],
        }

    def test_bands_are_as_thick_as_their_flows():
        tile = tile_for(
            "I1 > J1 > (O1 | V1 > f1 > O2 | J2 > (O3 | 2*O!))",
            {
                "J1": {"bands": True},
                "J2": {"bands": True},
                "O1": {"flow": 500, "unit": "l/s"},
                "f1": {"value": 300, "unit": "l/s"},
                "O2": {"flow": 299, "unit": "l/s"},
                "O3": {"flow": 100, "unit": "l/s"},
                "O4": {"flow": 60, "unit": "l/s"},
                "O5": {"flow": 40, "unit": "l/s"},
            },
        )
        bands = {key: node.band for key, node in tile["layout"].graph.nodes.items()}

        assert bands == pytest.approx(  # noqa: S101
            {"I1": 120, "J1": 120, "O1": 60, "V1": 36, "J2": 24, "O3": 12, "O4": 12}
            | {"f1": 0, "O2": 0}
        )
        # the shares are shown next to the flows they are from
        for text in ("500 l/s · 50%", "300 l/s · 30%", ">20%", "100 l/s · 50%"):
            assert text.replace("·", "&#183;") in tile["html"]  # noqa: S101
        assert ">299 l/s<" in tile["html"]  # noqa: S101
        # they are stacked at the junction, from top to bottom like the elements behind it
        y = item_y(tile, "J1")
        ((_, *bands_of_junction),) = [
            (connector, *connector.bands)
            for connector in tile["layout"].connectors
            if len(connector.bands) == 3
        ]
        assert [band[0] for band in bands_of_junction] == pytest.approx([y - 30, y + 18, y + 48])  # noqa: S101
        assert [band[1] for band in bands_of_junction] == [  # noqa: S101
            item_y(tile, key) for key in ("O1", "V1", "J2")
        ]

    def test_bands_without_all_flows():
        data = {"J1": {"bands": True}, "O1": 30, "O2": 10}

        def tile_with(**flows):
            tile = tile_for("P1 > J1 > (O1 | O2 | O3)", {**data, **flows})
            return tile, [tile["layout"].graph.nodes[key].band for key in ("O1", "O2", "O3")]

        # shares would mislead without the missing flow
        tile, bands = tile_with()
        assert bands == [90, 30, 0]  # noqa: S101
        assert "%" not in tile["drawing"].svg()  # noqa: S101
        # negative flows don't count
        tile, bands = tile_with(O3=-5)
        assert bands == [90, 30, 0]  # noqa: S101
        assert ">30.0 &#183; 75%<" in tile["html"]  # noqa: S101
        # without any flow there are lines
        tile, bands = tile_with(O1=0, O2=0, O3=0)
        assert bands == [0, 0, 0]  # noqa: S101
        assert tile["drawing"].bands == []  # noqa: S101

    @pytest.mark.parametrize(
        ("scheme", "data", "message"),
        [
            ("P1 > J1", {}, "J1 can only have bands if lines lead from it"),
            ("(J1 | P1) > (O1 | O2)", {}, "J1 can only have bands if lines lead from it"),
            (
                "J1 > (O1 | O2 | O3)",
                {"O1": 3, "O2": {"flow": 4, "unit": "l/s"}},
                "the flows behind J1 must have the same unit for its bands, not l/s, no unit",
            ),
        ],
    )
    def test_invalid_bands_raise(scheme, data, message):
        with pytest.raises(ComponentInputValidationException, match=re.escape(message)):
            tile_for(scheme, {"J1": {"bands": True}, **data})

    def test_dry_bands_start_from_the_line_of_the_junction():
        data = {"J1": {"bands": True}, "O1": 30, "O2": 10, "P1": 0}
        tile = tile_for("I1 > P1 > J1 > (O1 | O2)", data)
        (bands,) = [
            connector.bands for connector in tile["layout"].connectors if len(connector.bands) == 2
        ]

        assert [band[0] for band in bands] == [item_y(tile, "J1")] * 2  # noqa: S101

    @pytest.mark.parametrize(
        ("spec", "inflow", "wet"),
        [
            # the state decides without the property active
            ({"state": "running"}, 0, True),
            ({"state": "running", "level": 0}, 0, True),
            ({"state": "fault"}, 0, True),
            ({"state": "standby", "level": 80}, 5, False),
            ({"state": "off"}, 5, False),
            ({"state": "maintenance", "level": 80}, 5, False),
            ({"state": "out_of_service"}, 5, False),
            # otherwise this property does
            ({"state": "standby", "active": 12.5}, 0, True),
            ({"state": "running", "active": 0}, 5, False),
            ({"state": "off", "active": True}, 0, True),
            ({"state": "maintenance", "active": True}, 5, False),
            ({"state": "standby", "active": None}, 5, False),
            # without both a station with a level is like a tank
            ({"level": 80}, 0, True),
            ({"level": None}, 0, True),
            ({"level": 0}, 0, False),
            ({"level": 0}, 5, True),
            # and one without data passes on its inflow
            ({}, 0, False),
            ({}, 5, True),
        ],
    )
    def test_water_leaving_a_station(spec, inflow, wet):
        water = tile_for("I1 > S1 > O1; S1.o > W1 > O2", {"I1": inflow, "S1": spec, "W1": True})[
            "water"
        ]

        assert water.source_line("S1") == wet  # noqa: S101
        # its overflow has data of its own
        assert water.source_line("S1.o")  # noqa: S101
        # water flows into a station even if it doesn't leave it
        assert water.target_line("S1") == (  # noqa: S101
            inflow > 0 and spec.get("state") not in BLOCKING_STATES
        )

    def test_station_stores_water_it_cannot_deliver():
        water = tile_for("I1 > S1 > V1 > O1", {"V1": False})["water"]

        assert water.target_line("S1") and not water.source_line("S1")  # noqa: S101, PT018

    def test_overflow_of_a_station():
        def tile_with(**spec):
            data = {"S1": {"level": 411.95, "min": 410, "max": 413, "unit": "m"}, "S1.o": spec}
            return tile_for("S1 > O1; S1.o > O2", data)

        assert not tile_with()["water"].source_line("S1.o")  # noqa: S101
        assert tile_with(active=True)["water"].source_line("S1.o")  # noqa: S101
        # the level of the station counts for the crest
        assert not tile_with(crest=412.4)["water"].source_line("S1.o")  # noqa: S101
        tile = tile_with(crest=411.9)
        assert tile["water"].source_line("S1.o")  # noqa: S101
        assert "overflowing (0.05 m above crest, level 411.95 m, crest 411.9 m)" in tile["html"]  # noqa: S101
        # its line is within the card above the line of the station
        layout, card = tile["layout"], card_of(tile["graph"].nodes["S1"])
        (offset,) = port_offsets(tile["graph"].nodes["S1"]).values()
        assert -card.half_height < offset < 0  # noqa: S101
        assert_on_grid(tile["drawing"])
        assert layout.items["node", "S1"].size.up >= card.half_height  # noqa: S101

    def test_card_of_a_station():
        tile = tile_for(
            "S1",
            {
                "S1": {
                    "label": "Mill Lane",
                    "state": "running",
                    "level": 1.5,
                    "max": 3,
                    "unit": "m",
                    "details": {
                        "Pumps": "1 of 2",
                        "Delivery": {"value": 64.2, "unit": "l/s"},
                        "Power": {"value": None, "unit": "kW"},
                        "Alarm": False,
                        "Fifth": "not shown",
                    },
                }
            },
        )
        texts = re.findall(r'<text x="(\S+)" [^>]*text-anchor="(\w+)">([^<]*)<', tile["html"])

        assert [text for *_, text in texts] == [  # noqa: S101
            *("Mill Lane", "running", "50% (1.50 m)", "Level", "1 of 2", "Pumps"),
            *("64.2 l/s", "Delivery", "&#8211;", "Power", "no", "Alarm"),
        ]
        # names at the left and figures at the right of the card
        assert len({x for x, anchor, _ in texts if anchor == "end"}) == 1  # noqa: S101
        assert [anchor for _, anchor, _ in texts] == ["start"] * 2 + ["end", "start"] * 5  # noqa: S101
        assert "Fifth: not shown" in tile["html"]  # noqa: S101
        assert f'r="5" fill="{STATE_COLORS["running"]}"' in tile["html"]  # noqa: S101
        # the gauge is half full
        heights = re.findall(rf'width="{GAUGE_WIDTH}" height="(\S+)"', tile["html"])
        assert float(heights[1]) == float(heights[0]) / 2  # noqa: S101

    @pytest.mark.parametrize(
        ("state", "color", "outline"),
        [
            ("running", STATE_COLORS["running"], TANK_COLOR),
            ("standby", STATE_COLORS["standby"], TANK_COLOR),
            ("off", IDLE_COLOR, TANK_COLOR),
            ("fault", FAULT_COLOR, FAULT_COLOR),
            ("maintenance", IDLE_COLOR, IDLE_COLOR),
        ],
    )
    def test_colors_of_a_station(state, color, outline):
        tile = tile_for("S1", {"S1": {"state": state}})

        assert f'r="5" fill="{color}"' in tile["html"]  # noqa: S101
        assert f'stroke="{outline}" stroke-width="2.5"><rect' in tile["html"]  # noqa: S101
        # without level there is no gauge
        assert f'width="{GAUGE_WIDTH}"' not in tile["html"]  # noqa: S101

    def test_station_without_data_is_a_card_with_its_name():
        tile = tile_for("S1", {})

        assert re.findall(r"<text [^>]*>([^<]*)<", tile["html"]) == ["S1"]  # noqa: S101
        assert "<circle" not in tile["html"]  # noqa: S101

    def test_station_with_unknown_level_or_state():
        tile = tile_for(
            "S1",
            {"S1": {"level": "level", "state": "state", "details": {"Power": {"value": "power"}}}},
            values=frame(
                ("2026-12-01T07:00Z", "state", 17),
                ("2026-12-01T06:00Z", "power", 21.4),
                ("2026-12-01T07:00Z", "other", 1),
            ),
        )

        # it doesn't look like running
        assert f'r="5" fill="{IDLE_COLOR}"' in tile["html"]  # noqa: S101
        assert tile["graph"].nodes["S1"].state["status"].startswith("state: ")  # noqa: S101
        assert tile["graph"].nodes["S1"].state["figures"] == [  # noqa: S101
            ("Level", "–"),
            ("Power", "21.4 (06:00)"),
        ]

    def test_long_texts_on_a_card_are_shortened():
        name, detail = "Pumping station of the Northern district", "a text of some more length"
        tile = tile_for("S1", {"S1": {"label": name, "details": {"A long name of it": detail}}})
        card = card_of(tile["graph"].nodes["S1"])
        shown = re.findall(r"<text [^>]*>([^<]*)<", tile["html"])

        assert card.width == MAX_STATION_WIDTH  # noqa: S101
        assert all(text.endswith("&#8230;") for text in shown)  # noqa: S101
        texts = [html.unescape(text) for text in shown]
        assert fitting_width(texts[0], STRONG_FONT_SIZE) <= card.text_width  # noqa: S101
        assert fitting_width(texts[1] + texts[2]) <= card.text_width  # noqa: S101
        assert f"<title>{name}\nA long name of it: {detail}</title>" in tile["html"]  # noqa: S101

    @pytest.mark.parametrize(
        ("text", "width", "expected"),
        [("Mill", 100, "Mill"), ("Mill Lane", 50, "Mill…"), ("Mill", 1, "M…"), ("", 5, "")],
    )
    def test_shorten(text, width, expected):
        assert shorten(text, width) == expected  # noqa: S101

    def test_repeated_stations():
        tile = tile_for(
            "3*S!?label=Village > O1",
            {
                "S1": {"level": 40, "state": "running", "details": {"Power": "3 kW"}},
                "S2": {"level": 60, "state": "fault"},
                "S3": {"level": 80, "state": "standby"},
            },
        )
        state = tile["layout"].graph.nodes["S1"].state

        assert state["status"] == "2 of 3, 1 fault"  # noqa: S101
        assert state["figures"] == [("Level", "40–80%")]  # noqa: S101
        assert state["fill"] == pytest.approx(0.6)  # noqa: S101
        assert f'r="5" fill="{FAULT_COLOR}"' in tile["html"]  # noqa: S101
        assert ">3&#215; Village<" in tile["html"]  # noqa: S101
        assert "S2: fault (60%)\n" in tile["html"]  # noqa: S101
        assert tile_for("2*S!")["layout"].graph.nodes["S1"].state["figures"] == []  # noqa: S101

    def test_unit_of_a_station_is_the_one_of_its_level():
        values = with_metadata(
            frame(("2026-12-01T07:00Z", "flow", 5), ("2026-12-01T07:00Z", "level", 2)),
            {"flow": {"unit": "l/s"}, "level": {"unit": "m"}},
        )
        tile = tile_for("S1", {"S1": {"active": "flow", "level": "level", "max": 4}}, values=values)

        assert tile["graph"].nodes["S1"].state["level_text"] == "50% (2.00 m)"  # noqa: S101

    def test_lakes_and_rivers():
        tile = tile_for(
            "I1 > P1 > O1; @sludge P2 > O2; O3",
            {
                "I1": {"label": "Lake", "level": 413.45, "unit": "m a.s.l.", "state": "running"},
                "O1": {"level": 0},
                "O2": {"level": None},
                "O3": {"flow": 3},
            },
        )

        assert ">413.45 m a.s.l.<" in tile["html"]  # noqa: S101
        assert "<title>Lake: 413.45 m a.s.l. (running)<" in tile["html"]  # noqa: S101
        assert tile["html"].count("q3.5 -5 7 0t7 0" * 3) == 3  # noqa: S101
        # a level doesn't say whether water flows
        assert tile["water"].through("P1")  # noqa: S101
        # with what flows into it
        lakes = re.findall(r'Z" fill="(#\w+)"/><path d="M\S+ \S+q3.5', tile["html"])
        assert sorted(lakes) == sorted([WATER_COLOR] * 2 + [MEDIUM_COLORS["sludge"]])  # noqa: S101

    def test_repeated_lakes():
        def text_of(*specs):
            data = {f"O{number}": spec for number, spec in enumerate(specs, 1)}
            return tile_for("P1 > 2*O!", data)["layout"].graph.nodes["O1"].state["text"]

        assert text_of({"level": 411.95}, {"level": 413.4}) == "411.95–413.4"  # noqa: S101
        assert text_of({"level": 3}, {"level": None}) == "3.00"  # noqa: S101
        assert text_of({"level": 3}, {"flow": 5}) == "–"  # noqa: S101

    def test_bands_ignore_levels():
        tile = tile_for(
            "J1 > (O1 | O2 | O3)", {"J1": {"bands": True}, "O1": 3, "O2": 1, "O3": {"level": 4}}
        )

        nodes = tile["layout"].graph.nodes
        assert [nodes[key].band for key in ("O1", "O2", "O3")] == [90, 30, 0]  # noqa: S101
        assert "%" not in tile["drawing"].svg()  # noqa: S101

    def test_html_is_escaped():
        tile = tile_for("P1", {"P1": {"label": "<P1>"}}, title="A & B")

        assert "A &amp; B" in tile["html"]  # noqa: S101
        assert "&lt;P1&gt;" in tile["html"]  # noqa: S101
        assert "<P1>" not in tile["html"]  # noqa: S101

    def test_run_with_test_wiring():
        tile = main(
            **{
                inp_wiring["workflow_input_name"]: parse_value(
                    inp_wiring["filters"]["value"],
                    COMPONENT_INFO["inputs"][inp_wiring["workflow_input_name"]]["data_type"],
                    nullable=True,
                )
                for inp_wiring in TEST_WIRING_FROM_PY_FILE_IMPORT["input_wirings"]
                if not inp_wiring.get("use_default_value", False)
            }
        )["tile"]

        assert tile["name"] == "Pumpwerk West"  # noqa: S101
        assert "Zone Nord" in tile["data"]  # noqa: S101


TEST_WIRING_FROM_PY_FILE_IMPORT = {
    "input_wirings": [
        {"workflow_input_name": "scheme", "filters": {"value": "C1 > 3*P > C2 > 2*O"}},
        {
            "workflow_input_name": "data",
            "filters": {
                "value": '{\n  "C1": {"label": "Saugbehälter", "level": 3.4, "max": 5, "open_top": true},\n  "P1": 48.1,\n  "P2": 44.3,\n  "P3": 0,\n  "C2": {"label": "Hochbehälter", "level": 3.1, "max": 4.5, "elevated": true},\n  "O1": {"label": "Zone Nord", "flow": 212, "unit": "l/s"},\n  "O2": {"label": "Zone Süd", "flow": 168, "unit": "l/s"}\n}'
            },
        },
        {
            "workflow_input_name": "values",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "fallback_values",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {"workflow_input_name": "title", "filters": {"value": "Pumpwerk West"}},
        {"workflow_input_name": "locale", "filters": {"value": "de"}},
        {
            "workflow_input_name": "target_timezone",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
    ]
}
RELEASE_WIRING = None
