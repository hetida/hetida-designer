"""Documentation for Kumulierte Monatssumme

# Kumulierte Monatssumme

## Beschreibung
Berechnet die laufende Summe einer Zeitreihe, die jeden Monat am 1. um Mitternacht wieder neu
beginnt, z. B. den bisherigen Monatsverbrauch aus den 15-Minuten-Werten einer Leistung.

Zwei Faktoren rechnen die Werte dabei um: Der Faktor für die Zeiteinheit macht aus jedem Wert die
Menge in seinem Intervall, z. B. 0.25 für 15-Minuten-Werte in kW, da 15 Minuten eine Viertelstunde
sind. Der Faktor für die Mengeneinheit rechnet die Summe in die gewünschte Einheit um, z. B. 0.001
für kWh in MWh.

Standardmäßig markieren die Zeitpunkte das Ende des Intervalls ihres Wertes (rechtsbündig), sodass
der Wert am 1. um Mitternacht zum Monat gehört, der dann endet. Für Zeitpunkte am Anfang der
Intervalle (linksbündig) schalten Sie rechtsbuendig aus.

Die Summen stehen bei den Zeitpunkten der Zeitreihe. Mit einer frequenz stehen sie stattdessen in
einem festen Raster, z. B. täglich die Summe des Monats bis zum Ende des Tages. Mit
nur_maximum_bei steht nur die größte Summe jedes Monats, z. B. die Monatsmenge am 16. des Monats.

Beginnt der abgefragte Zeitraum mitten im Monat, z. B. bei den letzten 30 Tagen, fehlen die Werte
vom Anfang dieses Monats. Die Komponente verwirft ihn daher und beginnt mit dem nächsten Monat.

## Eingänge
* **zeitreihe** (SERIES): Die Werte, die aufsummiert werden.
* **zeitzone** (STRING, optional): Die Zeitzone, in der die Monate am 1. um Mitternacht beginnen,
  z. B. `Europe/Berlin` für deutsche Zeit. Ohne Angabe die Zeitzone aus den Metadaten der Zeitreihe
  (`default_timezone`) oder, wenn diese keine angeben, die Zeitzone, in der das aufrufende System
  Zeitpunkte anzeigt (`plot_target_timezone`), z. B. in der hetida Plattform die Zeitzone des
  Mandanten oder des Benutzers, der sich das Ergebnis ansieht. Ohne sie, z. B. im hetida designer,
  UTC.
* **faktor_zeiteinheit** (FLOAT, optional, Standard 1.0): Faktor, mit dem jeder Wert vor dem
  Aufsummieren multipliziert wird, z. B. 0.25 für 15-Minuten-Werte einer Größe pro Stunde wie kW
  oder 300 für 5-Minuten-Werte einer Größe pro Sekunde wie mg/s.
* **faktor_mengeneinheit** (FLOAT, optional, Standard 1.0): Faktor, mit dem die Summen
  multipliziert werden, z. B. 0.001 für kWh in MWh oder für Liter in Kubikmeter.
* **rechtsbuendig** (BOOLEAN, optional, Standard True): True, wenn die Zeitpunkte das Ende des
  Intervalls markieren, für das ein Wert gilt, z. B. 00:15 Uhr für den Wert von 00:00 bis
  00:15 Uhr. Der Wert am 1. um Mitternacht gehört dann zum Monat, der endet. False, wenn sie den
  Anfang markieren, z. B. 00:00 Uhr für den Wert von 00:00 bis 00:15 Uhr. Der Wert am 1. um
  Mitternacht gehört dann zum neuen Monat.
* **frequenz** (STRING, optional): Die Frequenz des Rasters, in dem die Summen stehen, z. B. `1D`
  oder `1h`. Zu jedem Zeitpunkt des Rasters steht die Summe des Monats bis dahin, z. B. mit `1D`
  am 10. um Mitternacht die Summe vom 1. bis zum Ende des 9. Mit rechtsbuendig False markieren die
  Zeitpunkte des Rasters wie die der Zeitreihe den Anfang ihrer Intervalle: Am 10. um Mitternacht
  steht dann mit `1D` die Summe bis zum Ende des 10. Ohne Angabe stehen die Summen bei den
  Zeitpunkten der Zeitreihe, an denen sie Werte hat.
* **nur_maximum_bei** (STRING, optional): `links`, `rechts` oder `mitte`, um von den Summen jedes
  Monats nur die größte auszugeben, am Monatsanfang (links), am Monatsende (rechts) oder am 16. des
  Monats um Mitternacht (mitte). Monatsanfang und Monatsende sind der 1. des Monats und der 1. des
  nächsten Monats um Mitternacht. Groß- und Kleinschreibung spielt keine Rolle. Ist kein Wert
  negativ, ist die größte Summe die Summe des ganzen Monats. Ohne Angabe stehen alle Summen im
  Ergebnis.

## Ausgänge
* **kumulierte_summe** (SERIES): Die bisherige Summe des Monats zu jedem Zeitpunkt der Zeitreihe ab
  dem ersten vollständigen Monat, mit den Zeitpunkten in UTC. Die Summe des ganzen Monats ist der
  Wert am 1. des nächsten Monats um Mitternacht, mit rechtsbuendig False der letzte Wert davor,
  z. B. um 23:45 Uhr am letzten Tag des Monats. Mit frequenz stehen die Summen zu den Zeitpunkten
  des Rasters, mit nur_maximum_bei steht nur die größte Summe jedes Monats.

## Beispiel
Für die 15-Minuten-Werte einer Leistung in kW ab 23:30 Uhr am 31. Januar in deutscher Zeit mit der
zeitzone `Europe/Berlin`, dem faktor_zeiteinheit 0.25 und dem faktor_mengeneinheit 0.001:
* 23:30 Uhr: 400 kW, also 100 kWh in den 15 Minuten bis 23:30 Uhr, ergibt die Summe 0,1 MWh
* 23:45 Uhr: 400 kW, also 100 kWh, ergibt die Summe 0,2 MWh
* 00:00 Uhr am 1. Februar: 800 kW, also 200 kWh, ergibt die Summe 0,4 MWh des Januar, der um
  Mitternacht endet
* 00:15 Uhr: 400 kW, also 100 kWh, ergibt die Summe 0,1 MWh des Februar
* 00:30 Uhr: 800 kW, also 200 kWh, ergibt die Summe 0,3 MWh

Mit rechtsbuendig False gilt der Wert um 00:00 Uhr für die 15 Minuten ab 00:00 Uhr und beginnt den
neuen Monat. Die Summen sind dann 0,1 MWh, 0,2 MWh (die Summe des Januar), 0,2 MWh, 0,3 MWh und
0,5 MWh.

Mit der frequenz `30min` steht die Summe nur alle 30 Minuten, jeweils die Summe des Monats bis
dahin: 0,1 MWh um 23:30 Uhr, 0,4 MWh um 00:00 Uhr und 0,3 MWh um 00:30 Uhr. Mit nur_maximum_bei
`mitte` steht nur die größte Summe jedes Monats am 16. um Mitternacht: 0,4 MWh am 16. Januar und
0,3 MWh am 16. Februar.

Im Ergebnis stehen die Zeitpunkte in UTC, im Winter eine Stunde früher, z. B. 22:30 Uhr UTC statt
23:30 Uhr.

## Gut zu wissen
* **Monate** beginnen am 1. um Mitternacht in der Zeitzone, auch wenn die Sommerzeit in ihnen
  beginnt oder endet und sie eine Stunde weniger oder mehr haben.
* **Unvollständige Monate am Anfang** werden verworfen: Beginnt der abgefragte Zeitraum aus den
  Metadaten der Zeitreihe nicht am 1. um Mitternacht in der Zeitzone, z. B. bei den letzten 30
  Tagen, wären die Summen dieses ersten Monats zu klein. Die Summen beginnen dann erst mit dem
  nächsten Monat, also mit dem Wert um 00:15 Uhr am 1., mit rechtsbuendig False mit dem Wert um
  00:00 Uhr. Für die Summen des laufenden Monats fragen Sie daher den Zeitraum ab dem 1. um
  Mitternacht ab. Damit ist sein erster Monat vollständig. Ein Wert genau um diese Mitternacht
  gehört standardmäßig (rechtsbuendig) aber zum Vormonat und wird mit ihm verworfen. Reicht der
  Zeitraum nicht bis zum nächsten Monat, ist das Ergebnis leer. Ohne abgefragten Zeitraum in den
  Metadaten, z. B. bei manuellen Eingaben, werden alle Werte aufsummiert.
* **Zeitpunkte ohne Zeitzone**, z. B. von manuellen Eingaben ohne `Z` am Ende, werden als
  Zeitpunkte in der Zeitzone genommen.
* **Fehlende Werte** werden übersprungen: Zu ihrem Zeitpunkt fehlt auch die Summe, danach wird mit
  den übrigen Werten des Monats weitergezählt.
* **Frequenzen** werden wie in pandas geschrieben, z. B. `1h`, `1D` oder `MS` für Monate, wobei
  Groß- und Kleinschreibung eine Rolle spielt, und teilen den Monat am besten gleichmäßig auf. Das
  Raster beginnt um Mitternacht in der Zeitzone und reicht vom Intervall mit dem ersten bis zu dem
  mit dem letzten Wert. Endet die Zeitreihe z. B. am 10. um 06:00 Uhr, steht mit `1D` am 11. um
  Mitternacht die Summe bis zum 10. um 06:00 Uhr. Mit `MS` steht nur die Summe jedes ganzen
  Monats, am 1. des nächsten Monats um Mitternacht, mit rechtsbuendig False am 1. des Monats.
* **Lücken** gibt es im Raster nicht: Intervalle ohne Werte oder nur mit fehlenden Werten erhalten
  die Summe des Monats bis dahin, also die letzte Summe davor oder 0, wenn der Monat bis dahin noch
  keine Werte hat.
* **Die größte Summe** (nur_maximum_bei) steht für jeden Monat, in dem es Summen gibt. Mit
  frequenz ist es die größte Summe des Rasters, sonst die größte bei den Zeitpunkten der Zeitreihe.
* Das Ergebnis hat weder einen Namen noch Metadaten, da es eine neue Größe in einer anderen Einheit
  ist.
* Die Komponente rechnet mit dem Code der "Kumulierten Tagessumme", nur mit Monaten statt Tagen.
* **Als Formel** berechnet der Formelrechner (englisch Formula Calculator) dieselben Summen mit
  `monthly_cumsum(a, interval_type="right_closed", whole_only="start")`, mit rechtsbuendig False
  mit `monthly_cumsum(a, whole_only="start")`, und kann sie in derselben Formel weiterverrechnen.
  `whole_only="start"` lässt dabei wie diese Komponente den unvollständigen ersten Monat weg. Seine
  Beispiele zu kumulierten Tages- und Monatssummen zeigen die Formeln für faktor_zeiteinheit,
  faktor_mengeneinheit, frequenz und nur_maximum_bei. Die Monate beginnen dort in der Zeitzone, in
  der die Formel berechnet wird und die wie hier aus den Metadaten kommt. Dem Eingang zeitzone,
  z. B. `Europe/Berlin`, entspricht dort `modify_timezone(a, "Europe/Berlin")` an Stelle von `a`.

## Details
Die Summen werden wie mit der pandas-Formel
`(a.tz_convert(zeitzone) * faktor_zeiteinheit).groupby(pd.Grouper(freq="MS", closed="right")).cumsum().tz_convert("UTC") * faktor_mengeneinheit`
für die nach ihren Zeitpunkten sortierte Zeitreihe a berechnet. `closed="right"` zählt den Wert am
1. um Mitternacht zum Monat, der dann endet. Mit rechtsbuendig False ist es `closed="left"`, das
den Wert am 1. um Mitternacht zum neuen Monat zählt.

Vorher werden die Werte vor dem ersten vollständigen Monat verworfen, mit rechtsbuendig wie mit
`a[a.index > erster_monat]`, sonst wie mit `a[a.index >= erster_monat]`. erster_monat ist der
erste Monatsanfang, d. h. der 1. um Mitternacht in der Zeitzone, ab dem Beginn des abgefragten
Zeitraums (`ref_interval_start_timestamp` in den Metadaten des Datensatzes), also der Beginn
selbst, wenn er auf einen Monatsanfang fällt. Mit rechtsbuendig False gilt das nur, wenn der
Zeitraum laut `ref_interval_type` an seinem Anfang geschlossen ist (`closed`, `left_closed` oder
`right_open`) und so den Wert um diese Mitternacht enthält, sonst ist erster_monat der nächste
Monatsanfang. Für diskrete Datensätze (`ref_dataset_discrete`), d. h. einzelne Zeitpunkte statt
eines Zeitraums, und Metadaten, die den Konventionen nicht folgen, wird nichts verworfen.

Mit frequenz kommen die Summen s in der Zeitzone danach wie mit
`s.resample(frequenz, closed="right", label="right").last()` ins Raster, mit rechtsbuendig False
mit `closed="left", label="left"`. Jedes Intervall des Rasters erhält dabei die Summe des Monats,
in dem es endet, bis zu seinem Ende, also die letzte Summe dieses Monats davor oder 0, auch wenn
das Intervall keine Werte hat oder über einen Monatsanfang reicht. Mit nur_maximum_bei wird von
diesen oder den Summen bei den Zeitpunkten der Zeitreihe die größte jedes Monats genommen, wie mit
`s.groupby(monate).max()`, und am 1. des Monats (links), am 1. des nächsten Monats (rechts) oder am
16. des Monats (mitte) um Mitternacht in der Zeitzone gestempelt.

Zeitzonen werden wie in der IANA-Zeitzonendatenbank geschrieben, z. B. `Europe/Berlin` oder `UTC`,
auch als feste Abstände zu UTC wie `+01:00`. Die Zeitzone aus den Metadaten ist die
`default_timezone` der Metrik, sonst die des Datensatzes, wie es die
[Metadaten-Konventionen](https://hetida.github.io/hetida-designer/user_guide/attached_metadata/)
(auf Englisch) festlegen. Geben weder der Eingang zeitzone noch die Metadaten eine Zeitzone an,
beginnen die Monate wie im Formelrechner in der `plot_target_timezone` der Plot-Einstellungen des
Ausführungskontexts, auf die auch `modify_timezone` zurückfällt, z. B. für Versionen der hetida
Plattform, die dort die Zeitzone des Mandanten liefern, aber noch nicht in den Metadaten, und ohne
sie in UTC.
"""

import numpy as np
import pandas as pd
import pytest

from hdutils import ComponentInputValidationException, parse_value
from hetdesrun.component.load import import_comp

# "Kumulierte Tagessumme", which calculates the sums for the periods given to it, here months
kumulierte_tagessumme = import_comp("8f7982f7-fb6d-4886-a0da-3487bfebfb4a")

MONTHS = kumulierte_tagessumme.Periods(
    freq="M",
    in_words="Monaten",
    # the 16th at midnight
    middle=pd.Timedelta(days=15),
    positions=(
        "links für den Monatsanfang, rechts für das Monatsende oder mitte für den 16. des Monats"
    ),
)

# ***** DO NOT EDIT LINES BELOW *****
# These lines may be overwritten if component details or inputs/outputs change.
COMPONENT_INFO = {
    "inputs": {
        "zeitreihe": {"data_type": "SERIES"},
        "zeitzone": {"data_type": "STRING", "default_value": None},
        "faktor_zeiteinheit": {"data_type": "FLOAT", "default_value": 1.0},
        "faktor_mengeneinheit": {"data_type": "FLOAT", "default_value": 1.0},
        "rechtsbuendig": {"data_type": "BOOLEAN", "default_value": True},
        "frequenz": {"data_type": "STRING", "default_value": None},
        "nur_maximum_bei": {"data_type": "STRING", "default_value": None},
    },
    "outputs": {
        "kumulierte_summe": {"data_type": "SERIES"},
    },
    "name": "Kumulierte Monatssumme",
    "category": "Arithmetic",
    "description": "Laufende Summe einer Zeitreihe, die jeden Monat am 1. um Mitternacht neu beginnt",  # noqa: E501
    "version_tag": "0.1.0",
    "tags": ["base"],
    "id": "e448cf4d-f12b-4c2a-bd2a-16b2dfa87b05",
    "revision_group_id": "a5cd60cb-3049-4e63-8f37-b7b1acd7d69a",
    "state": "RELEASED",
    "released_timestamp": "2026-11-30T19:44:49+00:00",
}

from hdutils import parse_default_value  # noqa: E402, F401


def main(
    *,
    zeitreihe,
    zeitzone=None,
    faktor_zeiteinheit=1.0,
    faktor_mengeneinheit=1.0,
    rechtsbuendig=True,
    frequenz=None,
    nur_maximum_bei=None,
):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    # write your function code here.
    return {
        "kumulierte_summe": kumulierte_tagessumme.cumulative_sums(
            zeitreihe,
            zeitzone=zeitzone,
            faktor_zeiteinheit=faktor_zeiteinheit,
            faktor_mengeneinheit=faktor_mengeneinheit,
            rechtsbuendig=rechtsbuendig,
            frequenz=frequenz,
            nur_maximum_bei=nur_maximum_bei,
            periods=MONTHS,
        )
    }


TEST_WIRING_FROM_PY_FILE_IMPORT = {
    "input_wirings": [
        {
            "workflow_input_name": "zeitreihe",
            "filters": {
                "value": '{"2026-01-31T22:00:00Z": 1.0, "2026-01-31T23:00:00Z": 2.0, "2026-02-01T00:00:00Z": 3.0, "2026-02-01T01:00:00Z": 4.0, "2026-02-01T02:00:00Z": 5.0}'
            },
        },
        {
            "workflow_input_name": "zeitzone",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "faktor_zeiteinheit",
            "use_default_value": True,
            "filters": {"value": "1.0"},
        },
        {
            "workflow_input_name": "faktor_mengeneinheit",
            "use_default_value": True,
            "filters": {"value": "1.0"},
        },
        {
            "workflow_input_name": "rechtsbuendig",
            "use_default_value": True,
            "filters": {"value": "True"},
        },
        {
            "workflow_input_name": "frequenz",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "nur_maximum_bei",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
    ]
}
RELEASE_WIRING = {
    "input_wirings": [
        {
            "workflow_input_name": "zeitreihe",
            "filters": {
                "value": '{"2026-01-31T22:00:00Z": 1.0, "2026-01-31T23:00:00Z": 2.0, "2026-02-01T00:00:00Z": 3.0, "2026-02-01T01:00:00Z": 4.0, "2026-02-01T02:00:00Z": 5.0}'
            },
        },
        {
            "workflow_input_name": "zeitzone",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "faktor_zeiteinheit",
            "use_default_value": True,
            "filters": {"value": "1.0"},
        },
        {
            "workflow_input_name": "faktor_mengeneinheit",
            "use_default_value": True,
            "filters": {"value": "1.0"},
        },
        {
            "workflow_input_name": "rechtsbuendig",
            "use_default_value": True,
            "filters": {"value": "True"},
        },
        {
            "workflow_input_name": "frequenz",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
        {
            "workflow_input_name": "nur_maximum_bei",
            "use_default_value": True,
            "filters": {"value": "null"},
        },
    ]
}


# Unit tests, see https://hetida.github.io/hetida-designer/user_guide/component_writing/unit_testing/
# ruff: noqa: S101

timeseries = kumulierte_tagessumme.timeseries
with_metadata = kumulierte_tagessumme.with_metadata
at_points_in_time = kumulierte_tagessumme.at_points_in_time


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
    )["kumulierte_summe"]

    # months in UTC, the value at midnight on the 1st belongs to the month ending then
    pd.testing.assert_series_equal(
        result,
        timeseries([1.0, 3.0, 6.0, 4.0, 9.0], "2026-01-31T22:00:00Z", freq="h"),
        check_freq=False,
    )


def example_of_the_documentation(**inputs):
    """The sums of the example of the documentation

    15-minute values in kW from 23:30 on 31 January in German time.
    """
    return main(
        zeitreihe=timeseries([400.0, 400.0, 800.0, 400.0, 800.0], "2026-01-31T22:30:00Z", "15min"),
        zeitzone="Europe/Berlin",
        faktor_zeiteinheit=0.25,
        faktor_mengeneinheit=0.001,
        **inputs,
    )["kumulierte_summe"]


@pytest.mark.parametrize(
    ("rechtsbuendig", "expected"),
    [(True, [0.1, 0.2, 0.4, 0.1, 0.3]), (False, [0.1, 0.2, 0.2, 0.3, 0.5])],
)
def test_example_of_the_documentation(rechtsbuendig, expected):
    result = example_of_the_documentation(rechtsbuendig=rechtsbuendig)

    pd.testing.assert_series_equal(
        result, timeseries(expected, "2026-01-31T22:30:00Z", "15min"), check_freq=False
    )


def test_example_of_the_documentation_with_frequency():
    result = example_of_the_documentation(frequenz="30min")

    # at 23:30, 00:00 and 00:30 in German time
    expected = at_points_in_time(
        [0.1, 0.4, 0.3], "2026-01-31T22:30:00Z", "2026-01-31T23:00:00Z", "2026-01-31T23:30:00Z"
    )
    pd.testing.assert_series_equal(result, expected, check_freq=False, atol=1e-12)


def test_example_of_the_documentation_with_largest_sums():
    result = example_of_the_documentation(nur_maximum_bei="mitte")

    # at midnight on 16 January and 16 February in German time
    expected = at_points_in_time([0.4, 0.3], "2026-01-15T23:00:00Z", "2026-02-15T23:00:00Z")
    pd.testing.assert_series_equal(result, expected, check_freq=False, atol=1e-12)


def hourly_values(first_month, months, rechtsbuendig, **metadata):
    """1.0 every hour for the months in German time

    From 01:00 on the 1st to midnight on the 1st of the next month if the points in time mark the
    end of the intervals of the values, otherwise from 00:00 to 23:00 on the last day.
    """
    first_midnight = pd.Timestamp(first_month, tz="Europe/Berlin")
    first_value = first_midnight + pd.Timedelta("1h" if rechtsbuendig else "0h")
    index = pd.date_range(
        first_value, first_value + pd.offsets.MonthBegin(months) - pd.Timedelta("1h"), freq="h"
    )
    return with_metadata(pd.Series(1.0, index=index.tz_convert("UTC")), **metadata)


# daylight saving time starts on 2026-03-29 and ends on 2026-10-25
MONTHS_WITH_HOURS = [
    ("2026-02", [672, 743, 720]),
    ("2026-09", [720, 745, 720]),
]


@pytest.mark.parametrize("rechtsbuendig", [True, False])
@pytest.mark.parametrize(("first_month", "hours_per_month"), MONTHS_WITH_HOURS)
def test_months_start_at_midnight_on_the_1st_also_with_daylight_saving_time(
    first_month, hours_per_month, rechtsbuendig
):
    zeitreihe = hourly_values(first_month, 3, rechtsbuendig)

    result = main(zeitreihe=zeitreihe, zeitzone="Europe/Berlin", rechtsbuendig=rechtsbuendig)[
        "kumulierte_summe"
    ]

    assert result.index.equals(zeitreihe.index)
    starts_of_months = result[result == 1.0].index.tz_convert("Europe/Berlin")
    first_value = zeitreihe.index[0].tz_convert("Europe/Berlin")
    assert starts_of_months.tolist() == [
        first_value + pd.offsets.MonthBegin(month) for month in range(3)
    ]
    # the sums of the whole months, before the next month starts
    ends_of_months = result[result.shift(-1, fill_value=1.0) == 1.0]
    assert ends_of_months.tolist() == hours_per_month


@pytest.mark.parametrize("rechtsbuendig", [True, False])
@pytest.mark.parametrize("first_month", ["2026-03", "2026-10"])
def test_sums_are_those_of_the_documented_pandas_formula(first_month, rechtsbuendig):
    # values every 4 hours for three months in German time, some of them missing
    index = pd.date_range(
        pd.Timestamp(first_month, tz="Europe/Berlin"), periods=3 * 31 * 6, freq="4h"
    )
    a = pd.Series(np.random.default_rng(0).normal(size=len(index)), index=index.tz_convert("UTC"))
    a.iloc[::7] = np.nan

    result = main(
        zeitreihe=a,
        zeitzone="Europe/Berlin",
        faktor_zeiteinheit=3.0,
        faktor_mengeneinheit=0.5,
        rechtsbuendig=rechtsbuendig,
    )["kumulierte_summe"]

    months = pd.Grouper(freq="MS", closed="right" if rechtsbuendig else "left")
    expected = (a.tz_convert("Europe/Berlin") * 3.0).groupby(months).cumsum().tz_convert(
        "UTC"
    ) * 0.5
    pd.testing.assert_series_equal(result, expected)


GERMAN_START_OF_MONTH = "2026-01-31T23:00:00Z"


@pytest.mark.parametrize(
    ("start", "interval_type", "rechtsbuendig", "first_result"),
    [
        # in the middle of January: from February on
        ("2026-01-15T00:00:00Z", "right_open", True, "2026-02-01T00:00:00Z"),
        ("2026-01-15T00:00:00Z", "right_open", False, GERMAN_START_OF_MONTH),
        # the 1st at midnight in UTC is 01:00 in German time
        ("2026-02-01T00:00:00Z", "right_open", True, "2026-03-01T00:00:00Z"),
        ("2026-02-01T00:00:00Z", "right_open", False, "2026-02-28T23:00:00Z"),
        # the 1st at midnight in German time: the month is whole, but the value at midnight
        # belongs to the month before with rechtsbuendig
        (GERMAN_START_OF_MONTH, "right_open", True, "2026-02-01T00:00:00Z"),
        (GERMAN_START_OF_MONTH, "right_open", False, GERMAN_START_OF_MONTH),
        # without the value at midnight, which only starts the month without rechtsbuendig
        (GERMAN_START_OF_MONTH, "left_open", False, "2026-02-28T23:00:00Z"),
    ],
)
def test_months_the_queried_interval_does_not_contain_whole_at_its_start_are_dropped(
    start, interval_type, rechtsbuendig, first_result
):
    def monthly_sums(**metadata):
        zeitreihe = hourly_values(
            "2026-01", 3, rechtsbuendig, time_zone="Europe/Berlin", **metadata
        )
        return main(zeitreihe=zeitreihe, rechtsbuendig=rechtsbuendig)["kumulierte_summe"]

    result = monthly_sums(start=start, interval_type=interval_type)

    # the sums of the following months are unchanged and start with a new month
    all_months = monthly_sums()
    pd.testing.assert_series_equal(
        result, all_months[all_months.index >= pd.Timestamp(first_result)], check_freq=False
    )
    assert result.iloc[0] == 1.0


@pytest.mark.parametrize("rechtsbuendig", [True, False])
@pytest.mark.parametrize(("first_month", "hours_per_month"), MONTHS_WITH_HOURS)
def test_with_a_daily_frequency_the_sums_are_those_of_the_month_up_to_the_end_of_each_day(
    first_month, hours_per_month, rechtsbuendig
):
    zeitreihe = hourly_values(first_month, 3, rechtsbuendig)

    result = main(
        zeitreihe=zeitreihe, zeitzone="Europe/Berlin", rechtsbuendig=rechtsbuendig, frequenz="1D"
    )["kumulierte_summe"]

    # at midnight at the end of the days, otherwise at their start
    first_midnight = pd.Timestamp(first_month, tz="Europe/Berlin")
    days = pd.date_range(first_midnight, first_midnight + pd.offsets.MonthBegin(3), freq="D")
    stamps = days[1:] if rechtsbuendig else days[:-1]
    assert result.index.equals(stamps.tz_convert("UTC").as_unit("us"))
    # the sums of the whole months at their last day
    german_result = result.tz_convert("Europe/Berlin")
    last_days = [first_midnight + pd.offsets.MonthBegin(month) for month in range(1, 4)]
    if not rechtsbuendig:
        last_days = [day - pd.offsets.Day(1) for day in last_days]
    assert german_result[last_days].tolist() == hours_per_month


@pytest.mark.parametrize("rechtsbuendig", [True, False])
@pytest.mark.parametrize(("first_month", "hours_per_month"), MONTHS_WITH_HOURS)
def test_with_a_monthly_frequency_the_sums_are_those_of_the_whole_months(
    first_month, hours_per_month, rechtsbuendig
):
    zeitreihe = hourly_values(first_month, 3, rechtsbuendig)

    result = main(
        zeitreihe=zeitreihe, zeitzone="Europe/Berlin", rechtsbuendig=rechtsbuendig, frequenz="MS"
    )["kumulierte_summe"]

    # on the 1st of the next month at midnight, otherwise on the 1st of the month
    first_midnight = pd.Timestamp(first_month, tz="Europe/Berlin")
    starts = [first_midnight + pd.offsets.MonthBegin(month) for month in range(4)]
    stamps = starts[1:] if rechtsbuendig else starts[:3]
    pd.testing.assert_series_equal(
        result,
        at_points_in_time([float(hours) for hours in hours_per_month], *stamps).tz_convert("UTC"),
        check_freq=False,
    )


@pytest.mark.parametrize("rechtsbuendig", [True, False])
@pytest.mark.parametrize(
    ("nur_maximum_bei", "stamps"),
    [
        ("links", ["2026-02-01", "2026-03-01", "2026-04-01"]),
        ("rechts", ["2026-03-01", "2026-04-01", "2026-05-01"]),
        ("mitte", ["2026-02-16", "2026-03-16", "2026-04-16"]),
        # regardless of upper and lower case and spaces
        (" Links ", ["2026-02-01", "2026-03-01", "2026-04-01"]),
        ("MITTE", ["2026-02-16", "2026-03-16", "2026-04-16"]),
    ],
)
def test_largest_sums_are_at_the_start_the_end_or_the_16th_of_the_months(
    nur_maximum_bei, stamps, rechtsbuendig
):
    zeitreihe = hourly_values("2026-02", 3, rechtsbuendig)

    result = main(
        zeitreihe=zeitreihe,
        zeitzone="Europe/Berlin",
        rechtsbuendig=rechtsbuendig,
        nur_maximum_bei=nur_maximum_bei,
    )["kumulierte_summe"]

    # at midnight in German time, also in summer time
    expected = at_points_in_time(
        [672.0, 743.0, 720.0], *[pd.Timestamp(stamp, tz="Europe/Berlin") for stamp in stamps]
    ).tz_convert("UTC")
    pd.testing.assert_series_equal(result, expected, check_freq=False)


@pytest.mark.parametrize(
    ("metadata_time_zone", "zeitzone", "expected"),
    [
        # months in German time start at 23:00 UTC in winter
        ("Europe/Berlin", None, [1.0, 2.0, 1.0, 2.0]),
        (None, "Europe/Berlin", [1.0, 2.0, 1.0, 2.0]),
        ("Europe/Berlin", "UTC", [1.0, 2.0, 3.0, 1.0]),
        (None, None, [1.0, 2.0, 3.0, 1.0]),
    ],
)
def test_time_zone_is_given_or_from_metadata_or_utc(metadata_time_zone, zeitzone, expected):
    zeitreihe = timeseries([1.0] * 4, "2026-01-31T22:00:00Z", freq="h")
    if metadata_time_zone is not None:
        zeitreihe = with_metadata(zeitreihe, metadata_time_zone)

    result = main(zeitreihe=zeitreihe, zeitzone=zeitzone)["kumulierte_summe"]

    pd.testing.assert_series_equal(
        result, timeseries(expected, "2026-01-31T22:00:00Z", freq="h"), check_freq=False
    )


def test_without_time_zone_given_or_in_the_metadata_months_are_in_the_plot_target_time_zone():
    zeitreihe = timeseries([1.0] * 4, "2026-01-31T22:00:00Z", freq="h")

    result = kumulierte_tagessumme.with_plot_target_time_zone(
        "Europe/Berlin", lambda: main(zeitreihe=zeitreihe)
    )["kumulierte_summe"]

    pd.testing.assert_series_equal(
        result, timeseries([1.0, 2.0, 1.0, 2.0], "2026-01-31T22:00:00Z", freq="h"), check_freq=False
    )


def test_result_has_neither_name_nor_metadata_and_input_is_unchanged():
    zeitreihe = with_metadata(
        timeseries([400.0, 800.0], "2026-01-01T00:15:00Z", "15min").rename("Leistung"),
        "Europe/Berlin",
    )
    expected_input = zeitreihe.copy()
    expected_attrs = zeitreihe.attrs.copy()

    result = main(zeitreihe=zeitreihe, faktor_zeiteinheit=0.25)["kumulierte_summe"]

    assert result.name is None
    assert result.attrs == {}
    pd.testing.assert_series_equal(zeitreihe, expected_input)
    assert zeitreihe.attrs == expected_attrs


def test_empty_timeseries():
    result = main(zeitreihe=pd.Series([], dtype="float64"), zeitzone="Europe/Berlin")[
        "kumulierte_summe"
    ]

    pd.testing.assert_series_equal(
        result, pd.Series([], index=pd.DatetimeIndex([], tz="UTC"), dtype="float64")
    )


@pytest.mark.parametrize(
    ("inputs", "invalid_input_name", "message_part"),
    [
        ({"zeitzone": "europe/berlin"}, "zeitzone", "Die Zeitzone europe/berlin ist unbekannt"),
        ({"frequenz": "1M"}, "frequenz", "Die Frequenz 1M ist unbekannt"),
        ({"frequenz": "0D"}, "frequenz", "Die Frequenz 0D muss größer als 0 sein"),
        (
            {"nur_maximum_bei": "unten"},
            "nur_maximum_bei",
            "links für den Monatsanfang, rechts für das Monatsende oder mitte für den 16.",
        ),
        (
            {"zeitreihe": pd.Series([1.0, 2.0])},
            "zeitreihe",
            "braucht Zeitpunkte wie 2026-01-01T00:05:00Z, um ihre Werte Monaten zuzuordnen",
        ),
    ],
)
def test_errors_explain_what_to_change(inputs, invalid_input_name, message_part):
    with pytest.raises(ComponentInputValidationException) as exc_info:
        main(**({"zeitreihe": timeseries([1.0], "2026-01-01T00:15:00Z")} | inputs))

    assert exc_info.value.extra_information["invalid_component_inputs"] == [invalid_input_name]
    assert message_part in str(exc_info.value)
