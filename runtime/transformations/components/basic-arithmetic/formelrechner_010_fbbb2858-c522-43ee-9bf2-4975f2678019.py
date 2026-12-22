"""Documentation for Formelrechner

# Formelrechner

## Beschreibung
Berechnet eine Formel mit bis zu fünf Zeitreihen, ähnlich wie eine Formel in Excel.

Verbinden Sie die Zeitreihen, die Sie brauchen, mit den Eingängen **a**, **b**, **c**, **d** und
**e** und schreiben Sie eine Formel mit diesen Buchstaben, z. B. `(a + b) / 2` für den Mittelwert
von a und b. Die Formel wird für jeden Zeitpunkt einzeln berechnet: Das Ergebnis um 10:00 Uhr wird
aus den Werten von a und b um 10:00 Uhr berechnet, das Ergebnis um 10:15 Uhr aus den Werten um
10:15 Uhr und so weiter.

Auch Methoden der Zeitreihen können verwendet werden, z. B. `a - a.mean()` für die Abweichung von
a von seinem Mittelwert, `a.rolling("1h").mean()` für den gleitenden Mittelwert der letzten Stunde
oder `abcde.std(axis=1)` für die Standardabweichung aller verbundenen Zeitreihen zu jedem
Zeitpunkt.

Auch die Metadaten der Zeitreihen, wie die Properties ihrer Signale, können verwendet werden, z. B.
`a > meta.a.max` für die Zeitpunkte, zu denen a größer als seine Property max ist.

Auch Python kann verwendet werden: seine eingebauten Funktionen wie `len`, Ausdrücke wie
`0 if b.empty else b` oder `lambda x: x * 2` und Zeilen mit Python-Code vor der Formel, die z. B.
Hilfsfunktionen definieren, siehe die Beispiele zu Python.

Diese Komponente gibt es auch auf Englisch: "Formula Calculator".

## Eingänge
* **a**, **b**, **c**, **d**, **e** (SERIES, optional): Die Zeitreihen, die in der Formel verwendet
  werden. Verbinden Sie nur die, die Sie brauchen.
* **formel** (STRING): Die Formel, z. B. `(a + b) / 2`.
* **zeitzone_aus_metadaten** (BOOLEAN, optional, Standard True): Berechnet die Formel in der
  Zeitzone aus den Metadaten der Zeitreihen, z. B. für Tage von Mitternacht bis Mitternacht
  deutscher Zeit, oder, wenn ihre Metadaten keine angeben, in der Zeitzone, in der das aufrufende
  System Zeitpunkte anzeigt, siehe die Beispiele zu Zeitzonen. Schalten Sie es mit False aus, um
  die Formel in den Zeitzonen zu berechnen, die die Zeitreihen haben, meist UTC.

## Ausgänge
* **ergebnis** (SERIES): Das Ergebnis der Formel für jeden Zeitpunkt.

## So schreiben Sie eine Formel
Schreiben Sie Formeln wie in Excel oder auf einem Taschenrechner:
* `+` plus, `-` minus, `*` mal, `/` geteilt durch
* `**` hoch, z. B. `a**2` für a zum Quadrat (in Excel: `^`)
* `( )` Klammern, die zuerst berechnet werden, z. B. `(a + b) * 2`. Ohne Klammern wird zuerst
  hoch gerechnet, dann mal und geteilt, dann plus und minus. `a + b * 2` ist also a plus zweimal
  b.
* Dezimalzahlen mit einem Punkt statt einem Komma, z. B. `1.5` für 1,5. Sehr große und sehr
  kleine Zahlen können wie `2.5e6` für 2,5 Millionen (2,5 mal 10 hoch 6) und `3e-3` für 0,003
  geschrieben werden.
* `pi` für die Zahl π = 3,14159...
* Funktionen in Kleinbuchstaben mit Klammern dahinter, z. B. `sqrt(a)` für die Wurzel aus a. Die
  Funktionen haben englische Namen, z. B. sqrt für square root (Quadratwurzel).
* Methoden einer Zeitreihe nach einem Punkt, z. B. `a.mean()` für den Mittelwert aller Werte von a
  oder `a.round(2)` für a gerundet auf 2 Nachkommastellen. Alle Methoden stehen in der
  [pandas-Dokumentation von Series](https://pandas.pydata.org/docs/reference/series.html)
  (auf Englisch).
* `abcde` für eine Tabelle mit allen verbundenen Zeitreihen als Spalten, z. B. `abcde.max(axis=1)`
  für den größten Wert aller verbundenen Zeitreihen zu jedem Zeitpunkt.
* `meta` für die Metadaten der verbundenen Zeitreihen, z. B. `meta.a.max` für das Feld max der
  Metadaten von a, siehe die Beispiele zu Metadaten unten.
* `modify_timezone(a, "Europe/Berlin")` für a mit seinen Zeitpunkten in deutscher Zeit, z. B. für
  Tage von Mitternacht bis Mitternacht deutscher Zeit, wenn a keine Metadaten hat, siehe die
  Beispiele zu Zeitzonen unten.
* `max_at_noon(a)` für den größten Wert von a an jedem Tag um 12:00 Uhr des Tages,
  `max_at_noon(a, exclude_today=True)` für dasselbe ohne den aktuellen Tag und
  `max_at_noon(a, interval_type="right_closed")` für Werte, die am Ende ihrer Intervalle stehen, wie
  laufende Summen, siehe die Beispiele zu Zeitzonen unten.
* `resample(a, "1D", "sum")` für die Tagessummen von a und andere Aggregationen von a in
  Intervallen wie 30 Minuten oder Monaten, auch Integrale über die Zeit wie die Tagesenergie
  einer Leistung, mit den Ergebnissen am Anfang, am Ende oder in der Mitte der Intervalle, siehe
  die Beispiele zum Resampling unten.
* `daily_sum(a)` für die Tagessummen von a, also `resample(a, "1D", "sum")`, und die anderen
  Kurzformen von resample, benannt nach dem Zeitraum und der Methode, z. B. `hourly_mean(a)` für
  Stundenmittelwerte oder `monthly_max(a)` für Monatsmaxima, `daily_cumsum(a)` für die laufende
  Summe von a, die jeden Tag um Mitternacht wieder neu beginnt, und
  `daily_cumintegral(a, time_unit="1h")` für ihr laufendes Integral, z. B. die bisherige Energie des
  Tages aus einer Leistung, siehe die Beispiele zu Tages-, Monats- und anderen Werten und zu
  kumulierten Tages- und Monatssummen unten.
* `pd`, `np` und `hdhelpers` für die Python-Bibliotheken pandas, numpy und hdhelpers, z. B.
  `pd.Grouper(freq="D")`, `np.sign(a)` oder `hdhelpers.metadata.get_series_info(a, "max")`.
* Text in Anführungszeichen, z. B. Zeitdauern wie `"1h"` für eine Stunde in
  `a.rolling("1h").mean()`.
* Die eingebauten Funktionen von Python, z. B. `len(a)` für die Anzahl der Zeitpunkte von a.
* Python-Ausdrücke wie `0 if b.empty else b` (0, wenn b keine Werte hat, sonst b) oder
  `lambda x: x * 2` (eine Funktion, die ihren Wert verdoppelt), siehe die Beispiele zu Python
  unten.
* Zeilen mit Python-Code vor der Formel, die z. B. Hilfsfunktionen definieren, die die Formel in der
  letzten Zeile verwendet, auch in einer Zeile mit ihr, jede gefolgt von `;`, siehe die Beispiele zu
  Python unten.

Leerzeichen spielen keine Rolle: `a+b` ist dasselbe wie `a + b`, außer bei der Einrückung von
Zeilen mit Python-Code. Groß- und Kleinschreibung aber schon: Schreiben Sie `a` und `sqrt`, nicht
`A` und `SQRT`.

## Unterschiede zu Excel
* Die Eingänge a, b, c, d, e treten an die Stelle von Zellen wie A1 oder B2.
* Dezimalzahlen: `1.5` statt `1,5`.
* Die Formel muss nicht mit `=` beginnen (darf es aber).
* Potenzen: `a**2` statt `a^2`.
* Prozent: `a * 19 / 100` oder `a * 0.19` statt `a * 19%`. Das Zeichen `%` ist hier der Rest
  einer Division, z. B. `a % 60` (Excel: REST(a; 60)).
* Vergleiche: `==` für gleich und `!=` für ungleich statt `=` und `<>`.
* Bedingungen verknüpfen: `(a > 10) & (b > 10)` statt UND(a > 10; b > 10),
  `(a > 10) | (b > 10)` statt ODER(a > 10; b > 10) und `~(a > 10)` statt NICHT(a > 10), wie bei
  pandas Series. Schreiben Sie jede Bedingung in Klammern, wie bei pandas Series üblich, da
  Python `&`, `|` und `~` vor Vergleichen berechnet, z. B. in Hilfsfunktionen. `and`, `or` und
  `not` von Python sind für einzelne Werte gedacht, nicht für Zeitreihen, und ebenso Vergleiche in
  einer Reihe wie `10 < a < 20`: Schreiben Sie stattdessen `(a > 10) & (a < 20)`.
* Leere Zellen zählen in Excel als 0. Hier bleibt ein fehlender Wert fehlend: `a + b` hat keinen
  Wert, wo ein Wert von a oder b fehlt. Damit fehlende Werte als 0 zählen, schreiben Sie
  `a.add(b, fill_value=0)` statt `a + b`, siehe die Beispiele zu fehlenden Werten unten.
* Funktionen und Methoden haben englische Namen, z. B. `sqrt(a)` statt WURZEL(a), und mehrere Werte
  in Klammern werden mit Komma statt Semikolon getrennt, z. B. `a.clip(0, 100)`.
* Logarithmen: `log` ist der natürliche Logarithmus (Excel: LN). Der Logarithmus zur Basis 10 ist
  `log10` (Excel: LOG).
* Winkel eines Punktes: `arctan2(b, a)` ist ARCTAN2(a; b) in Excel, mit vertauschtem a und b.
* Funktionen wie SUMME, MITTELWERT, MAX, MIN, RUNDEN und WENN werden anders geschrieben, z. B.
  `abcde.sum(axis=1)`, `abcde.mean(axis=1)`, `a.round(2)` oder `a.where(c > 0, b)`, siehe die
  Beispiele unten.

## Beispiele
Für die Zeitreihen
* a: 10 um 00:00 Uhr, 20 um 01:00 Uhr und 30 um 02:00 Uhr
* b: 30 um 00:00 Uhr, 50 um 01:00 Uhr und 40 um 02:00 Uhr

ergibt die Formel `(a + b) / 2` 20 um 00:00 Uhr, 35 um 01:00 Uhr und 35 um 02:00 Uhr.

Die folgenden Beispiele sind vollständige Formeln, die Sie kopieren können.

### Grundrechenarten
* `a + b` : a plus b
* `a + b + c + d + e` : Summe aller fünf Zeitreihen
* `a - b` : a minus b, z. B. die Differenz zwischen Zufluss und Abfluss
* `a * b` : a mal b
* `a / b` : a geteilt durch b
* `a * 2.5` : a mal 2,5
* `-a` : a mit umgekehrtem Vorzeichen (Taste +/-)
* `(a + b) / 2` : Mittelwert (Durchschnitt) von a und b
* `(a + b + c) / 3` : Mittelwert von a, b und c
* `1 / a` : Kehrwert von a (Taste 1/x)
* `a % 60` : Rest beim Teilen von a durch 60, z. B. die Minuten nach den vollen Stunden einer
  Dauer in Minuten

### Prozent
* `a * 19 / 100` : 19 Prozent von a
* `a * 1.19` : a plus 19 Prozent
* `a * (1 - 0.25)` : a minus 25 Prozent
* `a / b * 100` : a in Prozent von b
* `(b - a) / a * 100` : Änderung von a nach b in Prozent

### Potenzen und Wurzeln
* `a**2` : a zum Quadrat (Taste x²)
* `a**3` : a hoch 3
* `a**b` : a hoch b (Taste xʸ)
* `10**a` : 10 hoch a (Taste 10ˣ)
* `sqrt(a)` : Quadratwurzel aus a (Taste √, Excel: WURZEL)
* `a**(1/3)` : dritte Wurzel aus a
* `a**(1/b)` : b-te Wurzel aus a
* `sqrt(a**2 + b**2)` : Hypotenuse eines rechtwinkligen Dreiecks mit den Seiten a und b
  (Pythagoras)

### Logarithmen und Exponentialfunktion
* `log(a)` : natürlicher Logarithmus von a (Taste ln, Excel: LN)
* `log10(a)` : Logarithmus von a zur Basis 10 (Taste log, Excel: LOG)
* `log(a) / log(2)` : Logarithmus von a zur Basis 2
* `log(a) / log(b)` : Logarithmus von a zur Basis b
* `exp(a)` : e hoch a (Taste eˣ, Excel: EXP)
* `exp(1) * a` : a mal die Eulersche Zahl e = 2,71828...

### Betrag und Runden
* `abs(a)` : Betrag von a, also a ohne Vorzeichen (Excel: ABS)
* `abs(a - b)` : Abstand zwischen a und b, immer positiv
* `a.round(2)` : a gerundet auf 2 Nachkommastellen
* `a.round()` : a gerundet auf eine ganze Zahl. Werte genau in der Mitte werden auf die gerade
  Zahl gerundet, z. B. wird 2,5 zu 2 und 3,5 zu 4.
* `floor(a + 0.5)` : a gerundet auf eine ganze Zahl wie mit RUNDEN(a; 0) in Excel für positive
  Zahlen, z. B. wird 2,5 zu 3
* `floor(a * 100 + 0.5) / 100` : a gerundet auf 2 Nachkommastellen wie mit RUNDEN(a; 2) in Excel
  für positive Zahlen
* `floor(a)` : a abgerundet auf eine ganze Zahl, z. B. wird 2,7 zu 2 und -2,3 zu -3 (Excel:
  GANZZAHL)
* `ceil(a)` : a aufgerundet auf eine ganze Zahl, z. B. wird 2,3 zu 3 und -2,7 zu -2
* `floor(a / 15) * 15` : a abgerundet auf ein Vielfaches von 15

### Winkel (Trigonometrie)
Wie in Excel werden Winkel im Bogenmaß angegeben. Ein voller Kreis hat im Bogenmaß 2 mal π, das
sind 360 Grad.
* `sin(a)` : Sinus des Winkels a im Bogenmaß (ebenso `cos(a)` und `tan(a)`)
* `sin(a * pi / 180)` : Sinus des Winkels a in Grad (ebenso mit cos und tan)
* `arcsin(a)` : Winkel im Bogenmaß, dessen Sinus a ist (Taste sin⁻¹, ebenso `arccos(a)` und
  `arctan(a)`)
* `arcsin(a) * 180 / pi` : Winkel in Grad, dessen Sinus a ist
* `arctan2(b, a)` : Winkel im Bogenmaß des Punktes mit der x-Koordinate a und der y-Koordinate b
  (Excel: ARCTAN2(a; b))
* `a * 180 / pi` : Winkel a vom Bogenmaß in Grad umgerechnet
* `a * pi / 180` : Winkel a von Grad ins Bogenmaß umgerechnet
* `sinh(a)` : Sinus hyperbolicus von a (ebenso `cosh`, `tanh`, `arcsinh`, `arccosh` und
  `arctanh`)

### Vergleiche
Ein Vergleich ergibt für jeden Zeitpunkt True (wahr) oder False (falsch).
* `a > 100` : True, wo a größer als 100 ist (ebenso `>=`, `<` und `<=`)
* `a == b` : True, wo a gleich b ist
* `a != 0` : True, wo a nicht 0 ist
* `(a > 10) & (a < 20)` : True, wo a zwischen 10 und 20 liegt
* `a.between(10, 20)` : True, wo a zwischen 10 und 20 liegt, einschließlich 10 und 20
* `(a > 10) & (b > 10)` : True, wo beide größer als 10 sind (Excel: UND)
* `(a > 10) | (b > 10)` : True, wo mindestens einer von beiden größer als 10 ist (Excel: ODER)
* `~(a > 10)` : True, wo a nicht größer als 10 ist (Excel: NICHT)

### Bedingungen, Grenzen, größerer und kleinerer Wert
* `a.where(c > 0, b)` : a, wo c größer als 0 ist, sonst b (Excel: WENN(c > 0; a; b))
* `a.where(a > 0, 0)` : a, wo a größer als 0 ist, sonst 0 (Excel: WENN(a > 0; a; 0))
* `a.where(a > 0)` : a, wo a größer als 0 ist, sonst kein Wert, z. B. um ungültige Werte
  wegzulassen
* `a.clip(0, 100)` : a begrenzt auf den Bereich von 0 bis 100, also werden Werte unter 0 zu 0 und
  Werte über 100 zu 100
* `a.clip(lower=b)` : der größere Wert von a und b (Excel: MAX(a; b))
* `a.clip(upper=b)` : der kleinere Wert von a und b (Excel: MIN(a; b))
* `(a > 0) * a` : ebenfalls a, wo a größer als 0 ist, sonst 0, da beim Rechnen True als 1 und
  False als 0 zählt

### Statistik einer Zeitreihe
Methoden wie `a.mean()` berechnen einen einzelnen Wert aus allen Werten der Zeitreihe a. Verwenden
Sie sie in einer Formel, damit das Ergebnis wieder eine Zeitreihe ist. Solche Methoden sind `mean`
(Mittelwert), `median`, `std` (Standardabweichung), `var` (Varianz), `min`, `max`, `sum`, `count`
(Anzahl der Werte) und `quantile`.
* `a - a.mean()` : Abweichung von a von seinem Mittelwert
* `(a - a.mean()) / a.std()` : standardisierte Werte (z-Werte), also die Abweichung vom Mittelwert
  in Vielfachen der Standardabweichung
* `abs(a - a.mean()) > 3 * a.std()` : True, wo a um mehr als 3 Standardabweichungen von seinem
  Mittelwert abweicht, z. B. um Ausreißer zu finden
* `a / a.max() * 100` : a in Prozent seines größten Wertes
* `(a - a.min()) / (a.max() - a.min())` : a skaliert auf den Bereich von 0 bis 1
* `a / a.sum() * 100` : Anteil jedes Wertes an der Summe aller Werte in Prozent
* `a > a.quantile(0.9)` : True für die höchsten 10 Prozent der Werte
* `a * 0 + a.mean()` : der Mittelwert von a zu jedem Zeitpunkt, z. B. um ihn als Linie in einem
  Diagramm zu zeigen

### Werte im Zeitverlauf
Diese Methoden berechnen zu jedem Zeitpunkt einen Wert aus den Werten davor:
* `a.diff()` : Änderung gegenüber dem vorherigen Wert
* `a.shift(1)` : der vorherige Wert von a
* `a.pct_change() * 100` : Änderung gegenüber dem vorherigen Wert in Prozent
* `a.cumsum()` : laufende Summe von a
* `a.cummax()` : der bisher größte Wert (ebenso `a.cummin()`)
* `a.rolling(5).mean()` : gleitender Mittelwert der letzten 5 Werte (die ersten 4 Zeitpunkte haben
  keinen Wert)
* `a.rolling("1h").mean()` : gleitender Mittelwert der Werte der letzten Stunde (Zeitdauern wie
  `"15min"`, `"1h"` oder `"1D"` werden in Anführungszeichen geschrieben)
* `a.rolling(5).std()` : gleitende Standardabweichung der letzten 5 Werte (ebenso `max`, `min`,
  `sum` und `median` statt `std`)
* `a.ewm(span=10).mean()` : exponentiell gewichteter gleitender Mittelwert, bei dem neuere Werte
  mehr zählen
* `a.resample("1h").mean()` : Stundenmittelwerte mit einem Wert pro Stunde (ebenso `"15min"` oder
  `"1D"` und `sum`, `max` oder `min` statt `mean`)
* `a.resample("1D").sum()` : Tagessummen (Tage von Mitternacht bis Mitternacht in der Zeitzone
  von a, siehe die Beispiele zu Zeitzonen)

### Zeitzonen
Tage beginnen um Mitternacht in der Zeitzone, in der die Zeitreihen laut ihren Metadaten
ausgewertet werden sollen (`default_timezone`), z. B. in deutscher Zeit für Zeitreihen aus einer
Anlage in Deutschland, auch an den Tagen mit 23 oder 25 Stunden, an denen die Sommerzeit beginnt
oder endet. Dasselbe gilt für Uhrzeiten, Wochentage, Wochen und Monate. Dazu werden die Zeitreihen,
die die Formel verwendet, vor der Berechnung in diese Zeitzone umgerechnet. Geben ihre Metadaten
unterschiedliche Zeitzonen an, wird die Formel in UTC berechnet. Zeitreihen ohne Zeitzone in ihren
Metadaten, z. B. manuelle Eingaben, werden in der Zeitzone der anderen Zeitreihen berechnet. Gibt
keine der Zeitreihen eine Zeitzone an, wird die Formel in der Zeitzone berechnet, in der das
aufrufende System Zeitpunkte anzeigt (`plot_target_timezone`), z. B. in der hetida Plattform die
Zeitzone des Mandanten oder des Benutzers, der sich das Ergebnis ansieht. In diese Zeitzone rechnet
auch `modify_timezone(a)` ohne Zeitzone um. Ohne sie, z. B. im hetida designer, wird die Formel in
UTC berechnet. Ist der Eingang zeitzone_aus_metadaten ausgeschaltet (False), werden die Zeitreihen
nicht umgerechnet, sodass die Formel in den Zeitzonen berechnet wird, die sie haben, meist UTC. Das
Ergebnis hat seine Zeitpunkte wieder in UTC, wie die Zeitreihen von Datenquellen, z. B. die
Tagessumme des 28. März deutscher Zeit um 23:00 Uhr UTC am 27. März.

`modify_timezone(a, "Europe/Berlin")` rechnet die Zeitpunkte von a in deutsche Zeit um, z. B. für
Zeitreihen ohne Metadaten. Zeitpunkte ohne Zeitzone werden dann als deutsche Zeit genommen. Andere
Zeitzonen werden wie `"Europe/London"` oder `"UTC"` geschrieben.
* `daily_cumsum(a)` : laufende Summe von a, die jeden Tag um Mitternacht wieder neu beginnt, siehe
  die kumulierten Tagessummen unten
* `a.groupby(pd.Grouper(freq="D")).cummax()` : der bisher größte Wert von a, der jeden Tag um
  Mitternacht wieder neu beginnt
* `a.where(a.index.hour < 6)` : a nur von Mitternacht bis 6:00 Uhr
* `a.where(a.index.day_of_week < 5)` : a nur von Montag bis Freitag
* `max_at_noon(a)` : der größte Wert von a an jedem Tag um 12:00 Uhr des Tages, auch an den Tagen,
  an denen die Sommerzeit beginnt oder endet. `(max_at_noon(a) * b).dropna()` ist dieser Wert mal
  dem Wert von b um 12:00 Uhr des Tages, ohne die Tage, an denen a oder b keinen Wert hat.
* `max_at_noon(a, exclude_today=True)` : dasselbe ohne den aktuellen Tag, dessen größter Wert erst
  feststeht, wenn der Tag vorbei ist. Die Werte von a ab Mitternacht zu Beginn des aktuellen Tages
  werden weggelassen.
* `max_at_noon(a, interval_type="right_closed")` : der größte Wert von a an jedem Tag um 12:00 Uhr
  des Tages, wobei der Wert um Mitternacht zum Tag gehört, der dann endet, für Werte, die am Ende
  ihrer Intervalle stehen, z. B. laufende Summen, die jeden Tag um Mitternacht wieder neu beginnen,
  siehe die kumulierten Tagessummen unten. Mit `exclude_today=True` werden nur die Werte nach
  Mitternacht zu Beginn des aktuellen Tages weggelassen.
* `modify_timezone(a, "Europe/Berlin").resample("1D").sum()` : Tagessummen für die Tage in
  deutscher Zeit, auch wenn die Metadaten von a keine oder eine andere Zeitzone angeben
* `modify_timezone(a, "UTC").resample("1D").sum()` : Tagessummen für die Tage in UTC

### Tages-, Monats- und andere Werte
Kurzformen von resample, siehe unten, berechnen einen Wert je Stunde, Tag, Woche, Monat oder Jahr,
z. B. `daily_sum(a)` für die Tagessummen von a, also `resample(a, "1D", "sum")`. Ihre Namen sind der
Zeitraum, `hourly` (stündlich), `daily` (täglich), `weekly` (wöchentlich), `monthly` (monatlich)
oder `yearly` (jährlich), gefolgt von der Methode, `_sum` (Summe), `_mean` (Mittelwert), `_min`,
`_max` oder `_integral`. Tage, Wochen (ab Montag), Monate und Jahre beginnen um Mitternacht in der
Zeitzone, in der die Formel berechnet wird, auch an den Tagen mit 23 oder 25 Stunden, siehe die
Beispiele zu Zeitzonen. Wie bei resample enthält ein Tag standardmäßig die Werte von Mitternacht
bis vor der nächsten Mitternacht, und sein Ergebnis steht um Mitternacht an seinem Anfang.
* `daily_sum(a)` : Tagessummen von a, um Mitternacht zu Beginn des Tages
* `daily_mean(a)` : Tagesmittelwerte von a
* `daily_max(a)` : der größte Wert jedes Tages (ebenso `daily_min(a)` für den kleinsten)
* `daily_max(a) - daily_min(a)` : die Differenz zwischen dem größten und dem kleinsten Wert jedes
  Tages
* `daily_max(a, at="center")` : der größte Wert jedes Tages um 12:00 Uhr des Tages, wie
  `max_at_noon(a)`
* `daily_sum(a, interval_type="right_closed")` : Tagessummen von Werten, die am Ende ihrer
  Intervalle stehen, z. B. der 5-Minuten-Werte von 00:05 Uhr bis Mitternacht am Ende des Tages, um
  diese Mitternacht
* `hourly_mean(a)` : Stundenmittelwerte von a, am Anfang der Stunde
* `weekly_sum(a)` : Wochensummen von Montag bis Sonntag, um Mitternacht zu Beginn des Montags
* `monthly_sum(a)` : Monatssummen, um Mitternacht am 1. des Monats
* `monthly_mean(a, at="center")` : Monatsmittelwerte am 16. des Monats um Mitternacht
* `yearly_sum(a)` : Jahressummen, um Mitternacht am 1. Januar
* `daily_integral(a, time_unit="1h")` : die Tagesenergie in kWh einer Leistung in kW, siehe die
  Methode "integral" von resample unten
* `daily_integral(a, time_unit="1s")` : die Tagesmasse in mg eines Massenstroms in mg/s, also jeder
  Wert mal die Sekunden, die er gilt, z. B. für 5-Minuten-Mittelwerte ihre Tagessumme mal 300,
  siehe unten
* `daily_sum(a, data_frequency="5min", max_gap="15min")` : Tagessummen von 5-Minuten-Werten, in
  denen bis zu zwei fehlende Werte hintereinander gefüllt werden, nur für die Tage ohne längere
  Lücken, siehe die Lücken bei resample unten
* `daily_sum(a) - daily_sum(b)` : die Differenz zwischen den Tagessummen von a und b

Die Kurzformen nehmen die anderen Parameter von resample, mit Namen angegeben: at, interval_type,
whole_only, data_frequency, max_gap, min_coverage und fill, und time_unit und interpolation für die
Methode "integral", siehe die Beispiele zum Resampling unten. Wie resample nehmen sie auch eine
Liste von Zeitreihen, z. B. `a, b = daily_sum([a, b]); a - b`, und Intervalle ohne Werte haben
keinen Wert.

Die Menge einer Rate über die Zeit, z. B. die Masse eines Massenstroms in mg/s oder das Volumen
eines Durchflusses in m³/h, ist ihr Integral, nicht die Summe ihrer Werte. Ist die Einheit in den
Metadaten von a eine Rate, endet also auf /s, /min, /h oder /d wie mg/s, l/min oder m³/h, ist das
Integral auch ohne time_unit in ihrer Zeiteinheit, z. B. `daily_integral(a)` für die Tagesmasse in
mg eines Massenstroms in mg/s und `daily_cumintegral(a)` für die bisherige Masse des Tages, siehe
die laufenden Integrale unten. Die Integrale haben die Metadaten von a in ihrer Einheit, z. B. mg.
Für Werte, die jeweils für einen Takt ihrer Datenfrequenz gelten, z. B. 5-Minuten-Mittelwerte, ist das Integral ihre Summe mal die
Länge des Takts in der Zeiteinheit, z. B. ist `daily_integral(a)` für 5-Minuten-Mittelwerte in mg/s
`daily_sum(a) * 300`, auch mit Lücken, die in beiden als 0 zählen. Die Metadaten von a geben solche
Werte an (`recording_aggregation_method`), sonst schreiben Sie
`daily_integral(a, time_unit="1s", interpolation="step", data_frequency="5min")`, siehe die
Methode "integral" von resample unten. Anders als eine Summe mal einem Faktor stimmt das Integral
auch für Werte, die bei Änderung oder zu unregelmäßigen Zeitpunkten aufgezeichnet werden.

### Resampling
`resample(a, frequenz, methode)` aggregiert die Werte von a in Intervallen der Frequenz, z. B.
5-Minuten-Werte in Intervallen von 30 Minuten oder einem Tag, mit einem Ergebnis je Intervall.
Tage, Wochen und Monate beginnen um Mitternacht in der Zeitzone, in der die Formel berechnet wird,
auch an den Tagen mit 23 oder 25 Stunden, siehe die Beispiele zu Zeitzonen. Standardmäßig enthält
ein Intervall wie die Werte von Zeitreihen in den Metadaten-Konventionen die Werte von seinem
Anfang bis vor sein Ende, und sein Ergebnis steht an seinem Anfang. Für Stunden, Tage, Wochen,
Monate und Jahre sind die Kurzformen wie `daily_sum(a)` oben leichter zu lesen.
* `resample(a, "30min", "mean")` : der Mittelwert von jeweils 30 Minuten an ihrem Anfang, z. B.
  um 10:00 Uhr der Mittelwert der Werte von 10:00 Uhr bis vor 10:30 Uhr
* `resample(a, "30min", "mean", at="center")` : dasselbe in der Mitte der 30 Minuten, z. B. um
  10:15 Uhr
* `resample(a, "1D", "sum")` : Tagessummen um Mitternacht zu Beginn des Tages
* `resample(a, "1D", "sum", at="end")` : Tagessummen um Mitternacht am Ende des Tages
* `resample(a, "1D", "max", at="center")` : der größte Wert jedes Tages um 12:00 Uhr des Tages,
  wie `max_at_noon(a)`
* `resample(a, "1M", "sum", at="center")` : Monatssummen am 16. des Monats um Mitternacht
* `resample(a, "1h", "mean", interval_type="right_closed")` : Stundenmittel von Werten, die am
  Ende ihrer Intervalle stehen, z. B. der 5-Minuten-Werte von 10:05 Uhr bis 11:00 Uhr für die
  Stunde von 10:00 Uhr bis 11:00 Uhr, an ihrem Ende um 11:00 Uhr
* `resample(a, "1D")` : Tageswerte, aggregiert wie die Metadaten von a angeben
  (`default_aggregation_method`, z. B. SUM), sonst Tagesmittelwerte
* `resample(a, "1h", "sum", whole_only=True)` : Stundensummen nur der Stunden, die der abgefragte
  Zeitraum vollständig enthält, z. B. ohne die aktuelle Stunde
* `resample(a, "1h", "sum", whole_only="start")` : Stundensummen ohne die unvollständige erste
  Stunde des abgefragten Zeitraums, aber mit der aktuellen Stunde bis jetzt
* `resample(a, "1D", "sum", data_frequency="5min", max_gap="15min")` : Tagessummen von
  5-Minuten-Werten, in denen bis zu zwei fehlende Werte hintereinander gefüllt werden, nur für
  die Tage ohne längere Lücken
* `resample(a, "1D", "sum", at="center", interval_type="right_closed", data_frequency="5min", max_gap="15min")` :
  dasselbe um 12:00 Uhr für 5-Minuten-Werte, die am Ende ihrer Intervalle stehen
* `resample(a, "1D", "sum", data_frequency="5min", max_gap="15min", min_coverage=0.95)` :
  dasselbe auch für die Tage mit längeren Lücken, wenn es für mindestens 95 Prozent des Tages
  Werte gibt. Ihren Summen fehlen die Werte der längeren Lücken.
* `resample(a, "1D", "sum", data_frequency="15min", max_gap="1h", fill=0)` : Tagessummen von
  15-Minuten-Mengen wie Energie in kWh, wobei bis zu drei fehlende Werte hintereinander als 0
  zählen und die Tage mit längeren Lücken weggelassen werden
* `resample(a, "1D", "mean", data_frequency="5min", max_gap="30min", fill="ffill")` :
  Tagesmittelwerte von 5-Minuten-Werten, wobei Lücken bis zu einer halben Stunde mit dem Wert
  davor gefüllt werden
* `resample(a, "1D", "mean", min_coverage=0.9)` : Tagesmittelwerte nur der Tage mit Werten für
  mindestens 90 Prozent des Tages, nach der Datenfrequenz aus den Metadaten von a
* `resample(a, "1D", "max", max_gap="1h")` : der größte Wert jedes Tages nur für die Tage, an
  denen keine zwei benachbarten Werte mehr als eine Stunde auseinanderliegen, z. B. für
  Zeitreihen ohne festen Takt
* `resample(a, "1D", "integral", time_unit="1h")` : die Tagesenergie in kWh einer Leistung in
  kW, also jeder Wert mal die Stunden, die er gilt, auch für Werte, die zu unregelmäßigen
  Zeitpunkten aufgezeichnet wurden
* `resample(a, "1h", "integral", time_unit="1s", interpolation="step")` : die Masse in mg jeder
  Stunde aus einem Massenstrom in mg/s, dessen Werte jeweils bis zum nächsten gelten
* `resample(a, "1D", "integral", time_unit="1h", max_gap="1h")` : die Tagesenergie nur für die
  Tage, an denen keine zwei benachbarten Werte mehr als eine Stunde auseinanderliegen

Die Werte in den Klammern nach a:
* **Frequenz**: die Länge der Intervalle, wie in pandas geschrieben, z. B. "15min", "1h", "1D"
  für Tage, "1W" für Wochen ab Montag, "1M" für Monate, "1Q" für Quartale oder "1Y" für Jahre.
  Groß- und Kleinschreibung spielt eine Rolle.
* **Methode**: wie die Werte eines Intervalls aggregiert werden: "mean" (Mittelwert), "sum"
  (Summe), "min", "max", "median", "first" (erster Wert), "last" (letzter Wert), "count"
  (Anzahl), "std" (Standardabweichung) oder eine andere Aggregation von pandas, "integral" für
  das Integral über die Zeit, siehe unten, auch deutsch wie "mittelwert", "summe", "erster",
  "letzter", "anzahl" oder "integrieren", ohne Rücksicht auf Groß- und Kleinschreibung, oder eine
  Funktion wie `lambda werte: werte.max() - werte.min()`. Ohne
  Angabe wie die Metadaten von a angeben (`default_aggregation_method`), sonst der Mittelwert.
* **at**: wo die Ergebnisse stehen: am Anfang ("anfang" oder "links"), am Ende ("ende" oder
  "rechts") oder in der Mitte ("mitte") der Intervalle, auch englisch "start", "end", "center",
  "left", "right" oder "middle", ohne Rücksicht auf Groß- und Kleinschreibung. Die Mitte liegt
  bei Intervallen fester Länge wie "30min" oder "1h" in der Hälfte des Intervalls, bei Tagen um
  12:00 Uhr und bei Monaten am 16. um Mitternacht. Bei anderen Intervallen wie Wochen ist sie
  nicht eindeutig und daher nicht möglich. Standardmäßig am Anfang, mit dem interval_type
  "rechts_geschlossen" am Ende.
* **interval_type**: zu welchem Intervall ein Wert an der Grenze zweier Intervalle gehört, z. B.
  um genau 10:30 Uhr, wie bei den Intervalltypen der Metadaten-Konventionen: mit
  "links_geschlossen" (dasselbe wie "rechts_offen", Standard) zum Intervall, das dort beginnt,
  mit "rechts_geschlossen" (dasselbe wie "links_offen") zum Intervall, das dort endet, z. B. für
  Werte, die am Ende ihrer Intervalle stehen (rechtsbündig) wie in der Komponente "Kumulierte
  Tagessumme", mit "geschlossen" zu beiden und mit "offen" zu keinem. Auch englisch, z. B.
  "left_closed", "right_open" oder "right_closed", ohne Rücksicht auf Groß- und Kleinschreibung
  und mit Leerzeichen oder Bindestrichen statt Unterstrichen, und "rechtsbündig" für
  "rechts_geschlossen".
* **whole_only**: True lässt die Intervalle weg, die der abgefragte Zeitraum von a nicht vollständig
  enthält, z. B. den ersten und den aktuellen Tag, wenn die letzten 7 Tage bis jetzt abgefragt
  wurden. "start" lässt nur die an seinem Anfang weg, z. B. nur den ersten Tag, und "end" nur die an
  seinem Ende, auch "left" und "right" oder deutsch "anfang", "links", "ende" und "rechts", ohne
  Rücksicht auf Groß- und Kleinschreibung. Ohne abgefragten Zeitraum in den Metadaten von a, z. B.
  bei manuellen Eingaben, bleiben alle Intervalle erhalten.
* **data_frequency**, **max_gap**, **min_coverage** und **fill**: wie Lücken behandelt werden, siehe
  unten.
* **time_unit** und **interpolation**: für die Methode "integral", siehe unten.

Intervalle ohne Werte haben keinen Wert, auch bei Summen. Nur "count" ergibt für sie 0. Das
Ergebnis hat alle Intervalle vom Intervall mit dem ersten Wert von a bis zu dem mit seinem letzten
Wert.

Lücken, z. B. fehlende 5-Minuten-Werte, machen die Summen ihrer Intervalle unbemerkt zu klein und
verändern auch andere Aggregationen. Standardmäßig aggregiert resample die Werte, die es gibt. Um
kurze Lücken zu füllen und Intervalle mit längeren wegzulassen, schreiben Sie:
* **max_gap**: die längste Zeit zwischen zwei benachbarten Werten, die keine Lücke ist, z. B.
  "15min" für 5-Minuten-Werte, von denen bis zu zwei hintereinander fehlen dürfen. Kürzere Lücken
  werden gefüllt, wenn die Datenfrequenz bekannt ist, siehe unten, standardmäßig mit Werten auf
  einer Geraden in der Zeit zwischen den Werten davor und danach, siehe fill. Intervalle mit
  längeren Lücken haben keinen Wert. Ohne max_gap ist die Datenfrequenz die längste Zeit zwischen
  zwei Werten, sodass jeder fehlende Wert eine Lücke ist, die nicht gefüllt wird.
* **min_coverage**: der Anteil der Zeit eines Intervalls, für den es Werte geben muss, sonst hat es
  keinen Wert, z. B. 0.9 für 90 Prozent, standardmäßig 1, also die ganze Zeit. Die gefüllten Werte
  zählen mit. Es zählt nur die Zeit innerhalb des abgefragten Zeitraums von a, siehe unten.
* **data_frequency**: die Frequenz der Werte von a, z. B. "5min", geschrieben wie die Frequenz der
  Intervalle. Ohne Angabe die Frequenz, die die Metadaten von a für periodische Werte angeben
  (`data_frequency`, siehe die Metadaten-Konventionen). Mit einer Datenfrequenz steht jeder Wert
  für einen Takt davon, vor seinem Zeitpunkt beim interval_type "rechts_geschlossen", sonst danach.
  So ist min_coverage der Anteil der Werte, die ein Intervall haben sollte, z. B. 288
  5-Minuten-Werte an einem Tag, 276 oder 300 an den Tagen mit 23 oder 25 Stunden.
* **fill**: wie die Lücken bis max_gap gefüllt werden: "linear" (Standard) mit Werten auf einer
  Geraden in der Zeit zwischen den Werten davor und danach, "ffill" mit dem Wert davor, "bfill"
  mit dem Wert danach oder mit einer festen Zahl, z. B. fill=0 für Mengen, die nicht aufgezeichnet
  werden, wenn sie 0 sind. Auch "interpolate", "forward" und "backward" oder deutsch
  "interpolieren", "vorwärts" und "rückwärts", ohne Rücksicht auf Groß- und Kleinschreibung. fill
  braucht max_gap und eine Datenfrequenz.

Zeitreihen ohne festen Takt haben keine fehlenden Werte, die man füllen könnte, nur Zeit ohne Werte.
Für sie wird max_gap gebraucht: Die Zeit zwischen zwei benachbarten Werten zählt als abgedeckt, wenn
sie höchstens max_gap lang ist, ebenso die Zeit vom Anfang des Intervalls mit dem ersten Wert oder
vom Beginn der Abfrage, wenn sie später beginnt, bis zu ihm und vom letzten Wert bis zum Ende seines
Intervalls oder bis zum Ende der Abfrage, wenn sie vorher endet, z. B. bis jetzt für den laufenden
Tag. So hat `resample(a, "1D", "max", max_gap="1h", min_coverage=0.9)` den größten Wert jedes Tages,
an dem höchstens 10 Prozent der Zeit zwischen Werten liegen, die mehr als eine Stunde
auseinanderliegen. Summen und Mittelwerte solcher Zeitreihen hängen allerdings davon ab, wie oft
Werte aufgezeichnet wurden, ihre Integrale nicht. Mit max_gap oder min_coverage sind auch fehlende
Werte (NaN) von a Lücken.

Vor dem Beginn und nach dem Ende des abgefragten Zeitraums von a gibt es keine Werte, weil keine
abgefragt wurden, und das ist keine Lücke. Daher zählt für min_coverage nur die Zeit darin, z. B.
für den laufenden Tag die Zeit bis jetzt und für den ersten Tag der letzten 7 Tage bis jetzt die
Zeit ab dem Beginn der Abfrage. whole_only lässt solche Tage weg. Mit einer Datenfrequenz zählt auch
die Zeit vom Beginn der Abfrage bis zum ersten Wert und vom letzten Wert bis zum Ende der Abfrage
als abgedeckt, wenn sie höchstens max_gap lang ist, z. B. wenn der vor jetzt fällige Wert noch nicht
da ist. So hat
`resample(a, "1D", "sum", at="center", interval_type="right_closed", whole_only="start", data_frequency="5min", max_gap="15min")`
die Summe jedes Tages ohne längere Lücken um 12:00 Uhr, ohne den unvollständigen ersten Tag, aber
mit dem laufenden Tag bis jetzt.

Die Methode "integral" integriert a über die Zeit, berechnet also die Fläche unter seiner Kurve,
z. B. die Energie in kWh jedes Tages aus einer Leistung in kW. Jeder Wert zählt mit der Zeit, die
er gilt, sodass das Ergebnis nicht davon abhängt, wie oft Werte aufgezeichnet wurden. Dafür
schreiben Sie:
* **time_unit**: die Zeiteinheit der Werte, die das Integral braucht, z. B. "1h" für kWh aus kW,
  "1s" für mg aus mg/s oder "1min" für Liter aus l/min, wie in pandas geschrieben. "1D" sind 24
  Stunden. Ohne sie die Zeiteinheit einer Rate in der Einheit der Metadaten von a, also einer
  Einheit, die auf /s, /min, /h oder /d endet, z. B. "1s" für mg/s oder "1h" für m³/h.
* **interpolation**: wie die Werte zwischen ihren Zeitpunkten gelten: "linear" auf einer Geraden
  von einem Wert zum nächsten, z. B. für Messwerte zu Zeitpunkten, oder "step" mit jedem Wert bis
  zum nächsten, z. B. für Werte, die bei Änderung aufgezeichnet werden. Beim interval_type
  "rechts_geschlossen" gilt jeder Wert stattdessen seit dem Wert davor. Auch deutsch "stufe" oder
  "treppe", ohne Rücksicht auf Groß- und Kleinschreibung. Standardmäßig "step", wenn die Metadaten
  von a Werte angeben, die bei Änderung aufgezeichnet werden (`recording_mode` "on_change"), oder
  periodische Werte, die ihre Intervalle aggregieren wie Mittelwerte
  (`recording_aggregation_method`), sonst "linear".

Die Zeit zwischen zwei Werten wird an den Grenzen der Intervalle geteilt, z. B. zählt ein Wert um
23:50 Uhr, der bis zum nächsten um 00:10 Uhr gilt, für 10 Minuten an jedem der beiden Tage. Das
Integral umfasst die Zeit vom ersten bis zum letzten Wert von a. Mit einer Datenfrequenz, angegeben
oder aus den Metadaten periodischer Werte, auch ohne max_gap und min_coverage, steht jeder Wert wie
oben für einen Takt davon, und zwei Werte gelten nur zwischen sich, wenn sie höchstens einen Takt
auseinanderliegen. So ist das Tagesintegral von 15-Minuten-Werten in kW mit `time_unit="1h"` und
`interpolation="step"` ein Viertel ihrer Tagessumme. Mit max_gap, angegeben oder wie oben aus den
Metadaten, auch ohne min_coverage, z. B. dem Heartbeat von Werten, die bei Änderung aufgezeichnet
werden, wird die Zeit zwischen Werten weggelassen, die mehr als max_gap auseinanderliegen, während
der erste Wert zurück bis zum Anfang seines Intervalls oder der Abfrage und der letzte Wert bis zum
Ende seines Intervalls oder der Abfrage gilt, wie bei der abgedeckten Zeit oben, wenn diese
höchstens max_gap entfernt sind. So enthält das Integral des laufenden Tages einer Leistung, die bei
Änderung mit einem Heartbeat von einer Stunde aufgezeichnet wird, die Zeit vom letzten Wert bis
jetzt, außer der letzte Wert ist mehr als eine Stunde alt, es fehlen also Werte. min_coverage lässt
Intervalle weg wie bei den anderen Methoden. Intervalle ohne jede Zeit mit Werten haben keinen Wert.

Die Integrale haben die Metadaten von a wie die anderen Ergebnisse von resample, aber in der Einheit
des Integrals, z. B. mg für mg/s in Sekunden, kWh für kW in Stunden oder h für Werte 0 und 1 in
Stunden, z. B. die Betriebsstunden eines Zustands, und ohne das, was die Werte von a und ihre
Aufzeichnung beschreibt, z. B. ihre Messgröße (measurement) und Datenfrequenz. So nimmt z. B.
`monthly_sum(daily_integral(a, time_unit="1h"), max_gap="2D")` die Tagesenergien für tägliche
Werte, nicht für Werte der Datenfrequenz von a.

Mehrere Zeitreihen werden mit einer Liste davon auf dieselbe Weise aggregiert, z. B. mit
`resample([a, b, c, d], "1D", "sum")` zur Liste der Tagessummen von a, b, c und d, jede gemäß ihren
eigenen Metadaten, z. B. ihrem abgefragten Zeitraum und ihrer Datenfrequenz. Weisen Sie sie in einer
Zeile vor der Formel den Eingängen zu, rechnet die Formel mit ihnen statt mit den Werten der
Eingänge. So berechnet das Folgende (a + b) * c / d mit den Tagessummen um 12:00 Uhr der Tage ohne
Lücken über 15 Minuten, ohne den unvollständigen ersten Tag:

```python
a, b, c, d = resample([a, b, c, d], "1D", "sum", at="center", whole_only="start", max_gap="15min")
(a + b) * c / d
```

Ohne die Methode wird jede Zeitreihe so aggregiert, wie ihre Metadaten angeben
(`default_aggregation_method`), z. B. zu Summen von Energien und Mittelwerten von Temperaturen.
`meta.a` bleiben die Metadaten des Eingangs a und `abcde` die Tabelle der Werte der Eingänge.

### Kumulierte Tages- und Monatssummen
`daily_cumsum(a)`, `monthly_cumsum(a)` und `yearly_cumsum(a)` berechnen laufende Summen von a, die
jeden Tag um Mitternacht, jeden Monat am 1. um Mitternacht oder jedes Jahr am 1. Januar um
Mitternacht wieder neu beginnen, in der Zeitzone, in der die Formel berechnet wird, auch an den
Tagen mit 23 oder 25 Stunden, siehe die Beispiele zu Zeitzonen. Fehlende Werte werden übersprungen.
Sie berechnen also, was die Komponenten "Kumulierte Tagessumme" und "Kumulierte Monatssumme"
berechnen. Mit `interval_type="right_closed"` gehört der Wert um Mitternacht zum Tag, der dann
endet, für Werte, die am Ende ihrer Intervalle stehen, z. B. 5-Minuten-Werte um 00:05 Uhr für die 5
Minuten von 00:00 bis 00:05 Uhr (rechtsbuendig, der Standard der Komponenten). Ohne beginnt der
Wert um Mitternacht den neuen Tag, für Werte, die am Anfang ihrer Intervalle stehen (rechtsbuendig
False).
* `daily_cumsum(a, interval_type="right_closed")` : laufende Summe von a, die jeden Tag um
  Mitternacht wieder neu beginnt, für Werte, die am Ende ihrer Intervalle stehen
* `daily_cumsum(a)` : dasselbe für Werte, die am Anfang ihrer Intervalle stehen
* `monthly_cumsum(a, interval_type="right_closed")` : laufende Summe von a, die jeden Monat am 1.
  um Mitternacht wieder neu beginnt (`monthly_cumsum(a)` für Werte, die am Anfang ihrer Intervalle
  stehen)
* `yearly_cumsum(a)` : laufende Summe von a seit Jahresbeginn
* `daily_cumsum(a * 300, interval_type="right_closed") * 0.000001` : laufende Tagessumme in kg aus
  den 5-Minuten-Werten eines Massenstroms in mg/s: Jeder Wert mal die 300 Sekunden seiner 5 Minuten
  ist seine Masse in mg (faktor_zeiteinheit der Komponenten), und die Summen mal 0.000001 sind in kg
  (faktor_mengeneinheit).
* `daily_cumsum(hourly_sum(a, interval_type="right_closed").fillna(0), interval_type="right_closed")` :
  die Summe des Tages bis zu jeder vollen Stunde, z. B. um 10:00 Uhr die Summe von Mitternacht bis
  10:00 Uhr, auch für Stunden ohne Werte (frequenz "1h" der Komponenten)
* `daily_cumsum(hourly_sum(a).fillna(0))` : dasselbe für Werte, die am Anfang ihrer Intervalle
  stehen, z. B. um 10:00 Uhr die Summe des Tages bis 11:00 Uhr
* `daily_sum(a, interval_type="right_closed").fillna(0)` : die Summe jedes ganzen Tages um
  Mitternacht an seinem Ende (frequenz "1D")
* `daily_max(daily_cumsum(a, interval_type="right_closed"), at="center", interval_type="right_closed")` :
  die größte laufende Summe jedes Tages um 12:00 Uhr des Tages (nur_maximum_bei "mitte"), mit
  `at="start"` oder `at="end"` um Mitternacht am Anfang oder am Ende des Tages ("links" oder
  "rechts")
* `max_at_noon(daily_cumsum(a, interval_type="right_closed"), interval_type="right_closed")` :
  dasselbe um 12:00 Uhr (nur_maximum_bei "mitte"). Für das Ergebnis der Komponente "Kumulierte
  Tagessumme" (rechtsbuendig) ist `max_at_noon(a, interval_type="right_closed")` ebenso die größte
  laufende Summe jedes Tages, mit den Tagen in der Zeitzone, in der die Formel berechnet wird, da
  das Ergebnis keine Metadaten hat. `max_at_noon(a)` würde seinen Wert um Mitternacht, der die Summe
  des Tages ist, der dann endet, dem neuen Tag zurechnen.
* `daily_sum(a, at="center", interval_type="right_closed")` : die Summe jedes Tages um 12:00 Uhr des
  Tages, die seine größte laufende Summe ist, wenn a keine negativen Werte hat
* `monthly_sum(a, at="center", interval_type="right_closed")` : die Summe jedes Monats am 16. um
  Mitternacht, die seine größte laufende Summe ist, wenn a keine negativen Werte hat

`daily_cumintegral(a)`, `monthly_cumintegral(a)` und `yearly_cumintegral(a)` berechnen die
laufenden Integrale von a, die wie die laufenden Summen jeden Tag, Monat oder jedes Jahr wieder neu
beginnen, z. B. die bisherige Energie des Tages aus einer Leistung oder die Masse aus einem
Massenstrom. Sie integrieren wie `daily_integral(a)` mit dessen Parametern time_unit,
interpolation, data_frequency, max_gap und fill, siehe die Methode "integral" von resample unten,
vom Anfang des Tages bis zu jedem Wert: mit `interval_type="right_closed"` bis zu seinem Zeitpunkt,
sonst bis zum nächsten Wert, höchstens bis Mitternacht, sodass das laufende Integral die Zeit
enthält, in der der Wert gilt. So ist das laufende Integral des letzten Wertes eines Tages das
Integral des Tages, wenn die Werte bis zu seinem Ende reichen.
* `daily_cumintegral(a, time_unit="1h")` : die Energie in kWh einer Leistung in kW seit
  Mitternacht, z. B. einer Leistung, die bei Änderung aufgezeichnet wird, bis zu ihrer nächsten
  Änderung
* `daily_cumintegral(a, time_unit="1s", interval_type="right_closed") * 0.000001` : laufende
  Tagessumme in kg eines Massenstroms in mg/s. Für 5-Minuten-Mittelwerte, die am Ende ihrer
  Intervalle stehen und die die Metadaten angeben (`recording_aggregation_method`), oder mit
  `interpolation="step", data_frequency="5min"` ist das die laufende Summe
  `daily_cumsum(a * 300, interval_type="right_closed") * 0.000001` oben. time_unit kann
  weggelassen werden, wenn die Einheit in den Metadaten von a mg/s ist.
* `monthly_cumintegral(a, time_unit="1h")` : die bisherige Energie des Monats in kWh, auch mit
  `whole_only="start"` wie bei den laufenden Summen unten

Beginnt der abgefragte Zeitraum mitten am Tag, z. B. bei den letzten 24 Stunden, sind die
laufenden Summen seines ersten Tages zu klein, da die Werte dieses Tages vor dem Beginn fehlen. Wie
die Komponenten lässt `whole_only="start"` diesen Tag weg, sodass
`daily_cumsum(a, interval_type="right_closed", whole_only="start")` die laufenden Summen der
Komponente "Kumulierte Tagessumme" mit ihren Standardwerten berechnet und
`daily_cumsum(a, whole_only="start")` die mit rechtsbuendig False, ebenso
`monthly_cumsum(a, interval_type="right_closed", whole_only="start")` die der "Kumulierten
Monatssumme". Mit `interval_type="right_closed"` gehört der Wert genau um die erste Mitternacht ab
dem Beginn des abgefragten Zeitraums zum Vortag und wird mit ihm weggelassen. Ohne abgefragten
Zeitraum in den Metadaten von a, z. B. bei manuellen Eingaben, werden alle Werte aufsummiert. Wie
bei resample lässt `whole_only=True` auch den letzten Tag weg, wenn der abgefragte Zeitraum ihn
nicht vollständig enthält, z. B. den aktuellen Tag bis jetzt, und `whole_only="end"` nur diesen
Tag.

Die Summen von resample und seinen Kurzformen lassen mit `whole_only="start"` den unvollständigen
ersten Tag oder Monat ebenso weg, z. B.
`daily_sum(a, at="center", interval_type="right_closed", whole_only="start")` für die Summe jedes
Tages um 12:00 Uhr ab dem ersten vollständigen Tag, einschließlich des aktuellen Tages.

### Fehlende Werte
* `a.fillna(0)` : a mit 0 statt fehlender Werte
* `a.fillna(b)` : a mit den Werten von b statt fehlender Werte
* `a.ffill()` : a mit dem vorherigen Wert statt fehlender Werte
* `a.interpolate(method="time")` : a mit fehlenden Werten auf einer geraden Linie zwischen den
  Werten davor und danach aufgefüllt
* `a.dropna()` : a ohne die Zeitpunkte mit fehlenden Werten
* `a.isna()` : True, wo ein Wert von a fehlt

`a + b` hat keinen Wert, wo ein Wert von a oder b fehlt, und gar keinen Wert, wenn b keine Werte
hat. Mit den folgenden Formeln zählen fehlende Werte stattdessen als 0, wie leere Zellen in Excel:
* `a.add(b, fill_value=0)` : a plus b, wobei ein fehlender Wert von a oder b als 0 zählt. Nur wo
  beide Werte fehlen, fehlt auch das Ergebnis.
* `a.sub(b, fill_value=0)` : a minus b, wobei ein fehlender Wert von a oder b als 0 zählt
* `abcde.sum(axis=1, min_count=1)` : Summe aller verbundenen Zeitreihen zu jedem Zeitpunkt, wobei
  fehlende Werte als 0 zählen. Nur wo alle Werte fehlen, fehlt auch das Ergebnis (bei
  `abcde.sum(axis=1)` ist es dort 0).
* `a.resample("1h").mean().add(b.resample("1h").mean(), fill_value=0)` : Summe der
  Stundenmittelwerte von a und b, z. B. für Zeitreihen mit unterschiedlichen Zeitpunkten. Hat a
  oder b in einer Stunde keine Werte, zählt sein Stundenmittelwert als 0.
* `abcde.resample("1h").mean().sum(axis=1, min_count=1)` : Summe der Stundenmittelwerte aller
  verbundenen Zeitreihen, wobei fehlende Stundenmittelwerte als 0 zählen

### Mehrere Zeitreihen zu jedem Zeitpunkt
`abcde` ist eine Tabelle mit allen verbundenen Zeitreihen als Spalten a, b, c, d und e. Mit
`axis=1` berechnen ihre Methoden einen Wert aus den Werten aller verbundenen Zeitreihen zu jedem
Zeitpunkt. Fehlende Werte werden dabei weggelassen.
* `abcde.mean(axis=1)` : Mittelwert der Zeitreihen zu jedem Zeitpunkt (Excel: MITTELWERT)
* `abcde.std(axis=1)` : Standardabweichung der Zeitreihen zu jedem Zeitpunkt (Excel: STABW.S)
* `abcde.max(axis=1)` : größter Wert zu jedem Zeitpunkt (Excel: MAX)
* `abcde.min(axis=1)` : kleinster Wert zu jedem Zeitpunkt (Excel: MIN)
* `abcde.max(axis=1) - abcde.min(axis=1)` : Differenz zwischen dem größten und dem kleinsten Wert
* `abcde.sum(axis=1)` : Summe der Zeitreihen zu jedem Zeitpunkt, wobei fehlende Werte als 0 zählen
  (Excel: SUMME)
* `abcde.median(axis=1)` : Median der Zeitreihen zu jedem Zeitpunkt (Excel: MEDIAN)
* `abcde.count(axis=1)` : Anzahl der Zeitreihen mit einem Wert zu jedem Zeitpunkt

### Metadaten
Zeitreihen aus Datenquellen wie der hetida Plattform haben Metadaten, z. B. ihre Einheit, die
Anzahl der Nachkommastellen, mit der sie angezeigt werden sollen, und die Properties ihrer
Signale. `meta.a.max` ist das Feld max der Metadaten von a, z. B. die Property max des Signals,
das mit a verbunden ist. Felder, deren Namen Leerzeichen oder andere Sonderzeichen enthalten,
schreiben Sie in eckigen Klammern und Anführungszeichen, z. B. `meta.a["oberer Grenzwert"]`. Auch
hier spielt Groß- und Kleinschreibung eine Rolle. Enthalten die Metadaten ein Feld nicht, nennt
die Fehlermeldung die Felder, die sie enthalten.
* `a > meta.a.max` : True, wo a größer als seine Property max ist
* `a.where(a <= meta.a.max)` : a ohne die Werte, die größer als seine Property max sind, z. B. um
  unplausible Werte wegzulassen
* `a.clip(lower=meta.a.min, upper=meta.a.max)` : a begrenzt auf den Bereich von seiner Property
  min bis zu seiner Property max
* `a / meta.a.max * 100` : a in Prozent seiner Property max
* `(a - meta.a.min) / (meta.a.max - meta.a.min) * 100` : Lage von a im Bereich von seiner
  Property min bis zu seiner Property max in Prozent
* `a.round(meta.a.decimals)` : a gerundet auf die Anzahl der Nachkommastellen seiner Metadaten
* `a.resample("1D").agg(meta.a.default_aggregation_method.lower())` : Tageswerte von a,
  aggregiert mit der Aggregationsmethode aus seinen Metadaten, z. B. der Mittelwert oder die Summe

Auch die Funktionen von hdhelpers für Metadaten können verwendet werden, z. B. für den Zeitraum,
für den die Zeitreihen abgefragt wurden, siehe die
[hdhelpers-Dokumentation](https://hetida.github.io/hdhelpers/index.html#module-hdhelpers.metadata)
(auf Englisch):
* `a > hdhelpers.metadata.get_series_info(a, "max")` : dasselbe wie `a > meta.a.max`
* `a.reindex(pd.date_range(hdhelpers.metadata.get_queried_interval(a)[0], hdhelpers.metadata.get_queried_interval(a)[1], freq=meta.a.data_frequency, inclusive="left"))` :
  a zu allen Zeitpunkten des abgefragten Zeitraums gemäß seiner Datenfrequenz, mit fehlenden
  Werten, wo a keinen Wert hat, z. B. um Lücken zu finden

### Python
Auch die eingebauten Funktionen von Python und Python-Ausdrücke, die pandas eval selbst nicht
berechnet, wie `x if bedingung else y`, `lambda` und List Comprehensions, können verwendet werden.
Sie werden nach den Regeln von Python berechnet: `and`, `or`, `not` und `if` funktionieren mit
einzelnen Werten wie `b.empty` oder `x > 0`, aber nicht mit Zeitreihen, und `sum`, `min` und `max`
rechnen mit einzelnen Werten, z. B. `max(a.max(), b.max())`, nicht zu jedem Zeitpunkt wie
`abcde.max(axis=1)`.
* `a + (0 if b.empty else b)` : a plus b, oder a, wenn b gar keine Werte hat (dann hat `a + b`
  keine Werte)
* `a.apply(lambda x: x * 2 if x > 0 else 0)` : zweimal a, wo a größer als 0 ist, sonst 0, mit einer
  Python-Funktion (lambda) für jeden Wert berechnet
* `a.resample("1D").apply(lambda day: day.max() - day.min())` : Differenz zwischen dem größten und
  dem kleinsten Wert von a an jedem Tag
* `a / max(a.max(), b.max())` : a geteilt durch den größten Wert von a und b
* `round(a, 2)` : a gerundet auf 2 Nachkommastellen, wie `a.round(2)`
* `(s := a + b) / s.max()` : a + b geteilt durch seinen größten Wert, mit dem Namen s für a + b, den
  `:=` (der Walross-Operator) zuweist
* `a, b = resample([a, b], "1h", "mean"); a - b` : die Stundenmittelwerte von a minus die von b, mit
  einer Zeile Python-Code vor der Formel in derselben Zeile, gefolgt von `;`

Vor der Formel können Zeilen mit Python-Code Hilfsfunktionen und Variablen definieren, die die
Formel in der letzten Zeile verwendet. Zum Beispiel berechnet Folgendes den größten Wert von a an
jedem Tag um 12:00 Uhr, mal b geteilt durch 1000, wobei b als 0 zählt, wenn es gar keine Werte hat:

```python
def if_empty(series, default=0):
    return default if series.empty else series

max_at_noon(a) * if_empty(b) / 1000
```

Auch die Werte von b müssen um 12:00 Uhr sein, da Werte zu gleichen Zeitpunkten miteinander
verrechnet werden.

Die Zeilen mit Python-Code können auch mit der Formel in einer Zeile stehen, jede gefolgt von `;`,
z. B. `factor = 2; a * factor`. Nach dem `:` von `def`, `if`, `for`, `while` oder `with` gehört aber
der Rest der Zeile dazu, auch die Formel. Schreiben Sie in einer Zeile daher `lambda` statt `def`,
z. B. `double = lambda x: x * 2; double(a) + double(b)`.

### Beispiele aus dem Alltag
* `a * 1000` : Kubikmeter in Liter
* `a / 3.6` : km/h in m/s
* `a * 9 / 5 + 32` : Grad Celsius in Grad Fahrenheit
* `a + 273.15` : Grad Celsius in Kelvin
* `a * b / 1000` : elektrische Leistung in kW aus der Spannung a in V und dem Strom b in A
* `b / a * 100` : Wirkungsgrad in Prozent aus der zugeführten Leistung a und der abgegebenen
  Leistung b
* `pi * a**2 / 4` : Fläche eines Kreises mit dem Durchmesser a
* `a * b * c` : Volumen eines Quaders mit der Länge a, der Breite b und der Höhe c

## Gut zu wissen
* **Zeitpunkte**: Werte verschiedener Zeitreihen werden nur zu genau gleichen Zeitpunkten
  miteinander verrechnet. Gibt es einen Zeitpunkt in a, aber nicht in b, hat das Ergebnis von
  `a + b` dort keinen Wert. Haben Ihre Zeitreihen unterschiedliche Zeitpunkte, bringen Sie sie
  zuerst auf gemeinsame Zeitpunkte, z. B. mit `a, b = resample([a, b], "15min", "mean"); a + b`, mit
  `a.resample("15min").mean() + b.resample("15min").mean()` oder mit der Komponente "Resample
  Datetime Index using Mean".
* **Tage** beginnen um Mitternacht in der Zeitzone aus den Metadaten der Zeitreihen, sonst in der
  Zeitzone, in der das aufrufende System Zeitpunkte anzeigt, sonst in UTC, siehe die Beispiele zu
  Zeitzonen. Der Eingang zeitzone_aus_metadaten schaltet das aus. Das Ergebnis ist in UTC.
* **Fehlende Werte**: Wo ein Wert fehlt, fehlt auch das Ergebnis, außer bei Methoden, die fehlende
  Werte weglassen, wie `a.mean()` oder `abcde.mean(axis=1)`. Damit fehlende Werte als 0 zählen,
  schreiben Sie z. B. `a.add(b, fill_value=0)` statt `a + b`, siehe die Beispiele zu fehlenden
  Werten.
* **Unmögliche Berechnungen** wie eine Division durch 0, die Wurzel aus einer negativen Zahl oder
  der Logarithmus von 0 brechen die Berechnung nicht ab. Das Ergebnis fehlt dann zu diesem
  Zeitpunkt oder ist unendlich (NaN oder inf, in der Ergebnisanzeige beide als null).
* **e** ist der fünfte Eingang, nicht die Eulersche Zahl 2,71828... Schreiben Sie `exp(1)` für die
  Eulersche Zahl und `exp(a)` für e hoch a.
* **True und False** als Werte eines Eingangs zählen als 1 und 0.
* **Fehlermeldungen** sagen Ihnen, was Sie ändern müssen, z. B. wenn die Formel b verwendet, aber
  mit dem Eingang b nichts verbunden ist, für `tagessumme(a)` statt `daily_sum(a)` oder für
  `daily_sum(a, time_unit="1s")` statt `daily_integral(a, time_unit="1s")` für die Summe einer
  Rate.

## Details
Die Formel wird mit der pandas-Funktion eval berechnet, siehe die
[pandas-Dokumentation von eval](https://pandas.pydata.org/docs/reference/api/pandas.eval.html)
und ihre [unterstützte Syntax](https://pandas.pydata.org/docs/user_guide/enhancingperf.html#supported-syntax)
(alle auf Englisch). Alles, was dort unterstützt wird, kann verwendet werden, insbesondere die
Methoden der Zeitreihen, die pandas Series sind, und von `abcde`, einem pandas DataFrame, siehe
die [pandas-Dokumentation von Series](https://pandas.pydata.org/docs/reference/series.html) und
[von DataFrame](https://pandas.pydata.org/docs/reference/frame.html). Die Funktionen sind `sqrt`,
`exp`, `expm1`, `log`, `log1p`, `log10`, `abs`, `floor`, `ceil`, `sin`, `cos`, `tan`, `arcsin`,
`arccos`, `arctan`, `arctan2`, `sinh`, `cosh`, `tanh`, `arcsinh`, `arccosh` und `arctanh`.
Zusätzlich zu pandas eval können `pi`, `abcde`, `meta`, die Python-Bibliotheken pandas als `pd`,
numpy als `np` und hdhelpers als `hdhelpers`, die Funktion `modify_timezone` von hdhelpers, siehe
die [hdhelpers-Dokumentation](https://hetida.github.io/hdhelpers/) (auf Englisch), die Funktionen
`max_at_noon` und `resample`, die Kurzformen von resample wie `daily_sum`, die laufenden Summen
`daily_cumsum`, `monthly_cumsum` und `yearly_cumsum`, die laufenden Integrale `daily_cumintegral`,
`monthly_cumintegral` und `yearly_cumintegral` und die eingebauten Funktionen von Python verwendet
werden, und die Formel darf mit `=` beginnen.

Die Teile der Formel, die pandas eval nicht berechnet, wie `x if bedingung else y`, `lambda`,
Comprehensions, Dictionaries, Sets, f-Strings, `is`, `:=` und `*` oder `**` in Aufrufen, werden mit
Python berechnet, bevor pandas eval die Formel berechnet. Daher kann ein Name, den `:=` zuweist,
z. B. s in `(s := a + b) / s.max()`, nach der Zuweisung verwendet werden, aber nicht davor wie in
`s.max() + (s := a + b)`. Zeilen mit Python-Code vor der Formel werden zuerst ausgeführt. Sie können
dieselben Namen wie die Formel verwenden, wobei die Funktionen wie `sqrt` die von numpy sind, und
die Formel kann die Namen verwenden, die sie definieren, auch mit `:=`, z. B. `(s := a + b)` wie
`s = a + b`. Fehler darin nennen die Zeile, gezählt ab der ersten Zeile des Eingangs formel. Eine
Formel über mehrere Zeilen, z. B. aus einem Text mit Zeilenumbrüchen kopiert, wird als eine Zeile
gelesen, wenn das möglich ist, und sonst als Zeilen mit Code vor der Formel in der letzten Zeile.

`meta.a.max` liest das Feld max der Metadaten von a, wie es die
[Metadaten-Konventionen](https://hetida.github.io/hetida-designer/user_guide/attached_metadata/)
(auf Englisch) festlegen: Ein Feld wird in der Wertdimension "value", in der Metrik, in
`value_dimensions_shared` und zuletzt in den Properties gesucht, die die Metrik erbt (`inherited`),
in denen die hetida Plattform die Properties von Signalen liefert. Felder, die die Konventionen
für die Zeitreihe selbst festlegen, wie `unit`, werden nicht aus den geerbten Properties genommen.
Die Felder dazu, wie die Werte aufgezeichnet werden, wie `data_frequency`, und `default_timezone`
fallen auf die Metadaten des Datensatzes zurück.

Die Werte der Eingänge werden vor der Berechnung in Gleitkommazahlen umgewandelt. Sie behalten
ihre Namen und Metadaten, sodass z. B. die Funktionen von hdhelpers ihre Metadaten lesen können.
Das Ergebnis hat weder einen Namen noch Metadaten, da die Formel eine neue Größe berechnet.

Die Formel wird in der `default_timezone` der Zeitreihen berechnet, die sie verwendet (mit dem
Rückfall auf die Metadaten des Datensatzes), wenn alle davon, die eine haben, dieselbe angeben,
und in UTC, wenn sie unterschiedliche angeben. Hat keine davon eine, wird sie in der
`plot_target_timezone` der Plot-Einstellungen des Ausführungskontexts berechnet, auf die auch
`modify_timezone` zurückfällt, z. B. für Versionen der hetida Plattform, die dort die Zeitzone des
Mandanten liefern, aber noch nicht in den Metadaten, und ohne sie in UTC. Dazu werden die
Zeitpunkte dieser Zeitreihen in diese Zeitzone umgerechnet, außer sie haben keine Zeitzone oder
zeitzone_aus_metadaten ist False. Die Zeitpunkte des Ergebnisses werden in UTC umgerechnet, wenn
sie eine Zeitzone haben, da z. B. generische REST-Adapter nur Zeitreihen in UTC annehmen.

`max_at_noon(a, ...)` ist `resample(a, "1D", "max", at="center", ...)` mit den Parametern
interval_type, whole_only, data_frequency, max_gap, min_coverage und fill von resample, mit Namen
angegeben, z. B. `max_at_noon(a, interval_type="right_closed", whole_only="start")`, siehe unten.
Standardmäßig ist es `a.resample("1D").max()` um 12:00 Uhr statt um Mitternacht in der Zeitzone der
Zeitpunkte von a, d. h. der, in der die Formel berechnet wird, oder ohne Zeitzone, wenn a keine hat.
Tage ohne Werte von a dazwischen haben keinen Wert. Hat a gar keine Werte, z. B. eine leere manuelle
Eingabe ohne Zeitpunkte, ist `max_at_noon(a)` a, und für eine Liste von Zeitreihen ist es die Liste
ihrer Ergebnisse. `max_at_noon(a, exclude_today=True)` ist `max_at_noon(a)` ohne die Ergebnisse des
aktuellen Tages, der um Mitternacht in derselben Zeitzone beginnt, oder in UTC, wenn a keine hat,
und späterer Tage. Standardmäßig (`exclude_today=False`) wird der aktuelle Tag einbezogen.

`daily_sum(a, ...)` und die anderen Kurzformen von resample sind
`resample(a, frequenz, methode, ...)` mit den anderen Parametern von resample, mit Namen angegeben,
wobei der Anfang ihres Namens die Frequenz ist, "1h" für hourly, "1D" für daily, "1W" für weekly,
"1M" für monthly und "1Y" für yearly, und das Ende ihres Namens die Methode, "sum", "mean", "min",
"max" oder "integral", z. B. ist `monthly_mean(a, at="center")`
`resample(a, "1M", "mean", at="center")`. time_unit und interpolation gelten nur für die, deren
Name auf `_integral` endet. Fehlermeldungen zu ihren Parametern nennen den Aufruf von resample, der
sie sind.

`daily_cumsum(a)` ist `a.groupby(pd.Grouper(freq="D")).cumsum()` für das nach seinen Zeitpunkten
sortierte a, `monthly_cumsum(a)` dasselbe mit `freq="MS"` und `yearly_cumsum(a)` mit `freq="YS"`,
also die laufenden Summen der Tage, Monate oder Jahre des Kalenders der Zeitzone der Zeitpunkte von
a, in denen fehlende Werte fehlend bleiben und übersprungen werden. Mit
`interval_type="right_closed"` (dasselbe wie "left_open") ist es `closed="right"`, sodass ein Wert
am Anfang eines Zeitraums zu dem gehört, der dort endet. Die anderen Intervalltypen sind nicht
möglich. Die Zeiträume sind die Intervalle von resample mit den Frequenzen "1D", "1M" und "1Y",
auch für whole_only, das die laufenden Summen der Zeiträume weglässt, die resample weglässt. Die
laufenden Summen behalten die Metadaten von a, wie die Ergebnisse von resample, z. B. für
whole_only bei einem resample von ihnen. Hat a gar keine Werte, ist `daily_cumsum(a)` a, und für
eine Liste von Zeitreihen ist es die Liste ihrer Ergebnisse.

`daily_cumintegral(a, ...)`, `monthly_cumintegral(a, ...)` und `yearly_cumintegral(a, ...)`
integrieren die Funktion der Zeit von `resample(a, frequenz, "integral", ...)` mit dessen Parametern
time_unit, interpolation, data_frequency, max_gap und fill, siehe unten, vom Anfang des Zeitraums
jedes Wertes: mit `interval_type="right_closed"` bis zu seinem Zeitpunkt, sonst bis zum nächsten
Wert, auch einem gefüllten, höchstens bis zum Ende des Zeitraums. Die Zeiträume sind die der
laufenden Summen, auch für whole_only. Fehlende Werte bleiben fehlend, und Werte, deren laufendes
Integral keine Zeit abdeckt, z. B. der letzte Wert nach einer Lücke ohne Datenfrequenz, haben keinen
Wert. Anders als bei resample lässt max_gap keine Zeiträume weg, und min_coverage ist nicht möglich.
Die laufenden Integrale haben die Metadaten von a in der Einheit des Integrals, wie die Integrale
von resample. Hat a gar keine Werte, ist `daily_cumintegral(a, ...)` a, und für eine Liste von
Zeitreihen ist es die Liste ihrer Ergebnisse.

`resample(a, frequenz, methode, at, interval_type, whole_only, data_frequency=..., max_gap=...,
min_coverage=..., fill=..., time_unit=..., interpolation=...)` aggregiert mit der pandas-Methode
`a.resample(frequenz, closed="left")`, also in Intervallen, die ihren Anfang enthalten. Für die
anderen Intervalltypen werden die Werte genau an den Grenzen der Intervalle in das Intervall
verschoben, das dort endet ("rechts_geschlossen"), zusätzlich hineingelegt ("geschlossen") oder
weggelassen ("offen"). Die Intervalle von einem Tag oder länger folgen dem Kalender der Zeitzone der
Zeitpunkte von a, also der, in der die Formel berechnet wird, und kürzere beginnen um Mitternacht
des ersten Tages. "1M", "1ME" und "1MS" sind Kalendermonate, da pandas "1M" nicht mehr annimmt, "1Q"
und "1Y" ebenso Quartale und Jahre, und "1W" Wochen ab Montag ("1W-SUN" ab Sonntag). Die Mitte eines
Intervalls fester Länge ist sein Anfang plus seine halbe Länge, die eines Tages 12:00 Uhr und die
eines Monats der 16. um Mitternacht in Ortszeit, wie in den Komponenten "Kumulierte Tagessumme" und
"Kumulierte Monatssumme". Mit whole_only bleibt ein Intervall erhalten, wenn der abgefragte Zeitraum
der Datensatz-Metadaten von a (`ref_interval_start_timestamp`, `ref_interval_end_timestamp` und
`ref_interval_type`) alle Zeitpunkte enthält, die zu ihm gehören, unter Beachtung, welche Grenzen
beide enthalten. Mit "start" wird es nur weggelassen, wenn Zeitpunkte, die zu ihm gehören, vor dem
abgefragten Zeitraum liegen, mit "end" nur, wenn sie danach liegen. Diskrete Datensätze
(`ref_dataset_discrete`) haben keinen abgefragten Zeitraum. Hat a gar keine Werte, ist
`resample(a, ...)` a.

max_gap oder min_coverage schalten die Behandlung von Lücken ein, data_frequency nur zusammen mit
einem davon oder für die Methode "integral". Die Datenfrequenz aus den Metadaten von a ist die
`data_frequency` seiner Aufzeichnung, mit dem Rückfall auf die Metadaten des Datensatzes, wenn sein
`recording_mode` "periodic" ist. Ist der Aufzeichnungsmodus "on_change", ist die Datenfrequenz die
längste Zeit, nach der ein Wert auch ohne Änderung wieder aufgezeichnet wird (Heartbeat), und daher
nur der Standard von max_gap, wie ohne Aufzeichnungsmodus. Bei "irregular" wird sie nicht verwendet.
Die Methode "integral" verwendet die Datenfrequenz und max_gap aus den Metadaten auch ohne max_gap
und min_coverage. Lücken werden ab dem Wert davor in Schritten der Datenfrequenz gefüllt, bei Tagen
nach dem Kalender, solange der Wert danach mindestens einen halben Schritt entfernt ist, und nur,
wenn sie mindestens anderthalb Schritte lang sind. Ein max_gap in Tagen folgt ebenfalls dem
Kalender, z. B. sind "2D" über den Tag, an dem die Sommerzeit endet, 49 Stunden. Die gefüllten Werte
liegen auf einer Geraden in der Zeit zwischen diesen beiden Werten oder sind mit fill der Wert davor
(bei mehreren zum selben Zeitpunkt der letzte), der Wert danach (bei mehreren der erste) oder der
feste Wert. Sie ersetzen fehlende Werte zu denselben Zeitpunkten. Der Anteil der Zeit eines
Intervalls, für den es Werte gibt, wird in absoluter Zeit berechnet, z. B. von 23 Stunden für den
Tag, an dem die Sommerzeit beginnt, aus den Zeitpunkten mit Werten nach dem Füllen. Es zählt nur die
Zeit innerhalb des abgefragten Zeitraums der Datensatz-Metadaten von a
(`ref_interval_start_timestamp` und `ref_interval_end_timestamp`), wenn er zwischen dem Anfang des
ersten Intervalls und dem ersten Wert beginnt oder zwischen dem letzten Wert und dem Ende des
letzten Intervalls endet, sonst ist er nicht der der Werte, z. B. nachdem sie verschoben wurden.
Intervalle, von denen er keine Zeit enthält, z. B. nur ihr Ende, haben keinen Wert.

Die Methode "integral" integriert eine Funktion der Zeit durch die Werte nach dem Füllen, die auf
einer Geraden von einem Wert zum nächsten verläuft ("linear") oder den Wert davor beibehält, bei
"rechts_geschlossen" den Wert danach ("step"), in absoluter Zeit geteilt durch die time_unit, eine
pandas Timedelta. Die Funktion hat keinen Wert zwischen zwei benachbarten Werten, die mehr als einen
Takt der Datenfrequenz auseinanderliegen, außer für den Takt des Wertes davor, bei
"rechts_geschlossen" danach. Ohne Datenfrequenz hat sie keinen Wert zwischen Werten, die mehr als
max_gap auseinanderliegen, aber bis zu max_gap vor dem ersten und nach dem letzten Wert bis zum
Anfang des ersten und zum Ende des letzten Intervalls oder des abgefragten Zeitraums wie beim Anteil
der Zeit oben. In diesen Zeiten gilt auch bei "linear" der Wert daneben. Ohne Datenfrequenz und
max_gap verläuft die Funktion vom ersten bis zum letzten Wert. Werte zum selben Zeitpunkt sind ein
Sprung der Funktion, und fehlende Werte (NaN) werden weggelassen. Ohne time_unit ist die Zeiteinheit
die einer Rate in der Einheit (`unit`) der Metadaten von a, also einer Menge gefolgt von / und s,
min, h oder d (24 Stunden), z. B. "1s" für mg/s, sonst ist das Integral nicht möglich.

Das Integral hat die Metadaten von a, in denen die Einheit (`unit`) der Wertdimension "value" die
Einheit des Integrals ist: bei einer Rate in ihrer Zeiteinheit die Menge, z. B. mg für mg/s in
Sekunden oder "" für 1/min in Minuten, sonst die Einheit mal dem Symbol der Zeiteinheit, s, min, h
oder d, direkt hinter Einheiten der Leistung und des Stroms wie kW, mA, kVA oder kvar geschrieben
(kWh), sonst hinter · (°C·h), mit einem / der Einheit dahinter (Wh/m² für W/m²) und "h" für
dimensionslose Werte in Stunden. Sie ist unbekannt (null) für andere Zeiteinheiten, z. B. 15
Minuten, und für eine Rate in einer anderen Zeiteinheit, z. B. l/min in Stunden. Ihre Messgröße
(`measurement`), ihr `deadband`, ihre `default_aggregation_method` und ihre Aufzeichnung, also
`recording_mode`, `data_frequency`, `data_frequency_offset`, `data_frequency_timezone` und
`recording_aggregation_method` sowie `ref_data_frequency`, `ref_data_frequency_offset` und
`ref_data_frequency_timezone` der Datensatz-Metadaten, sind unbekannt (null), auch in der Metrik und
in `value_dimensions_shared`, da sie die integrierten Werte beschreiben.
"""

import re

import pandas as pd
import pytest

from hdutils import ComponentInputValidationException, parse_value
from hetdesrun.component.load import import_comp

# "Formula Calculator", the English version of this component, which calculates the formulas. Its
# messages explaining mistakes in formulas are translated here.
formula_calculator = import_comp("1e0e71d0-cd86-4068-bf11-19df7d002737")

MESSAGES = {
    "empty": "Bitte geben Sie eine Formel ein, z. B. (a + b) / 2.",
    "syntax": (
        "Die Formel kann nicht gelesen werden. Bitte prüfen Sie: Sind alle Klammern geschlossen?"
        " Steht ein * zwischen Zahlen und Buchstaben, z. B. 2 * a statt 2a? Dezimalzahlen werden"
        " mit Punkt geschrieben, z. B. 1.5, Vergleiche mit == und != statt = und <>, und Prozent"
        " als / 100, z. B. a * 19 / 100."
    ),
    "syntax_line": " Python meldet in Zeile {line}: {error}.",
    "last_line": (
        "Die letzte Zeile muss die Formel sein, z. B. a * 2, nach den Zeilen mit Python-Code, z. B."
        " Definitionen von Hilfsfunktionen."
    ),
    "rest_of_line": (
        "Nach dem : von def, if, for, while oder with gehört der Rest der Zeile dazu, auch die"
        " Formel nach ;. Schreiben Sie die Formel in eine eigene Zeile oder lambda statt def, z. B."
        " double = lambda x: x * 2; double(a) + double(b)."
    ),
    "one_formula": (
        "Mehrere Zeilen berechnen etwas, aber nur die letzte Zeile ist die Formel. Die Zeilen davor"
        " können Hilfsfunktionen und Variablen definieren, z. B. faktor = 2."
    ),
    "walrus_order": (
        "{name} wird in der Formel verwendet, bevor ({name} := ...) es zuweist. Schreiben Sie die"
        " Zuweisung mit := vor die Verwendungen von {name}, z. B. (s := a + b) / s.max()."
    ),
    "power": "Potenzen werden mit ** statt ^ geschrieben, z. B. a**2 für a zum Quadrat.",
    "decimal_comma": "Dezimalzahlen werden mit Punkt statt Komma geschrieben: 1.5 statt 1,5.",
    "not_connected": (
        "Die Formel verwendet {name}, aber mit dem Eingang {name} ist keine Zeitreihe verbunden."
    ),
    "not_connected_e": " Für die Eulersche Zahl 2,71828... schreiben Sie exp(1).",
    "uppercase_input": "Die Eingänge werden kleingeschrieben: {lower} statt {name}.",
    "unknown_name": (
        "{name} ist unbekannt. Die Formel kann die Eingänge a, b, c, d, e (kleingeschrieben), die"
        " Tabelle abcde aus allen, ihre Metadaten wie meta.a.max, Zahlen, die Zahl pi, die"
        " Funktionen modify_timezone, max_at_noon und resample, die Kurzformen von resample wie"
        " daily_sum, die laufenden Summen wie daily_cumsum und die laufenden Integrale wie"
        " daily_cumintegral, die eingebauten Funktionen von Python wie len, die Python-Bibliotheken"
        " pandas als pd, numpy als np und hdhelpers und Namen verwenden, die Zeilen mit Python-Code"
        " vor der Formel definieren."
    ),
    "metadata_input": (
        "Nach meta folgt der Eingang, dessen Metadaten die Formel verwendet, z. B. meta.a.max für"
        " das Feld max der Metadaten von a."
    ),
    "metadata_field": (
        "Nach meta.{name} folgt das Feld der Metadaten, das die Formel verwendet, z. B."
        " meta.{name}.max."
    ),
    "no_metadata": (
        "Die mit dem Eingang {name} verbundene Zeitreihe hat keine Metadaten, oder ihre Metadaten"
        " folgen nicht den Metadaten-Konventionen von hetida designer."
    ),
    "unknown_metadata": (
        "Die Metadaten von {name} enthalten kein Feld {field}. Vorhandene Felder: {fields}. Felder"
        " mit Leerzeichen oder anderen Sonderzeichen schreiben Sie wie"
        ' meta.{name}["oberer Grenzwert"].'
    ),
    "nothing_connected": (
        "Die Formel verwendet abcde, aber mit keinem der Eingänge a, b, c, d, e ist eine Zeitreihe"
        " verbunden."
    ),
    "function_without_brackets": "{name} ist eine Funktion und braucht Klammern, z. B. {example}.",
    "unknown_function": "Die Funktion {name} gibt es hier nicht.",
    "replacement": " Schreiben Sie stattdessen z. B. {replacement}.",
    "functions": (
        " Verfügbare Funktionen: {functions}, die Kurzformen von resample wie daily_sum(a), deren"
        " Namen hourly (stündlich), daily (täglich), weekly (wöchentlich), monthly (monatlich)"
        " oder yearly (jährlich) gefolgt von _sum (Summe), _mean (Mittelwert), _min, _max oder"
        " _integral sind, die laufenden Summen daily_cumsum(a), monthly_cumsum(a) und"
        " yearly_cumsum(a), die laufenden Integrale daily_cumintegral(a), monthly_cumintegral(a)"
        " und yearly_cumintegral(a), die eingebauten Funktionen von Python wie len und Funktionen,"
        " die Zeilen mit Python-Code vor der Formel definieren."
    ),
    "series_and_names": (
        "{name} braucht die Zeitreihe oder eine Liste davon in den Klammern, danach nur Parameter"
        " mit ihrem Namen, z. B. {example}."
    ),
    "sum": (
        "sum(a, b) von Python addiert b zur Summe aller Werte von a. Für die Summe zu jedem"
        " Zeitpunkt schreiben Sie a + b oder abcde.sum(axis=1)."
    ),
    "multiplication": "Zum Multiplizieren braucht es ein *, z. B. a * (b + c) statt a(b + c).",
    "one_value": "{name} braucht genau einen Wert in den Klammern, z. B. {example}.",
    "two_values": (
        "{name} braucht genau zwei Werte in den Klammern, getrennt durch ein Komma, z. B."
        " {example}."
    ),
    "log_base": (
        " Den Logarithmus zu einer anderen Basis berechnen Sie wie log(a) / log(2) für die Basis 2."
    ),
    "not_numbers": (
        "Die mit dem Eingang {name} verbundene Zeitreihe hat Werte, die keine Zahlen sind."
    ),
    "no_timeseries": (
        "Die Formel berechnet keine Zeitreihe. Verwenden Sie mindestens einen der Eingänge a, b,"
        " c, d, e, z. B. a * 2. Einzelne Werte wie a.mean() können in einer Formel verwendet"
        " werden, z. B. a - a.mean()."
    ),
    "resample_series": (
        "resample aggregiert eine Zeitreihe mit Zeitpunkten oder eine Liste davon, z. B."
        ' resample(a, "1h", "mean") oder resample([a, b], "1h", "mean").'
    ),
    "resample_frequency": (
        'resample kennt die Frequenz "{frequency}" nicht. Frequenzen sind größer als 0 und werden'
        ' wie in pandas geschrieben, z. B. "15min" für 15 Minuten, "1h" für eine Stunde, "1D" für'
        ' einen Tag, "1W" für eine Woche ab Montag oder "1M" für einen Monat. Groß- und'
        " Kleinschreibung spielt eine Rolle."
    ),
    "resample_method": (
        '"{method}" ist keine Methode von resample. Schreiben Sie z. B. "mean" oder "mittelwert",'
        ' "sum" oder "summe", "min", "max", "median", "first" oder "erster", "last" oder'
        ' "letzter", "count" oder "anzahl" oder "integral".'
    ),
    "resample_at": (
        'resample kennt at="{at}" nicht. Schreiben Sie at="anfang", at="ende" oder at="mitte"'
        " für die Zeitpunkte der Ergebnisse am Anfang, am Ende oder in der Mitte der Intervalle."
    ),
    "resample_center": (
        'resample setzt die Ergebnisse in die Mitte der Intervalle (at="mitte") bei Intervallen'
        ' fester Länge wie "30min" oder "1h", bei Tagen ("1D") um 12:00 Uhr und bei Monaten ("1M")'
        ' am 16. um Mitternacht, aber nicht bei der Frequenz "{frequency}", deren Mitte nicht'
        " eindeutig ist."
    ),
    "resample_interval_type": (
        'resample kennt interval_type="{interval_type}" nicht. Schreiben Sie "links_geschlossen"'
        ' (dasselbe wie "rechts_offen") für Intervalle mit ihrem Anfang, "rechts_geschlossen"'
        ' (dasselbe wie "links_offen") für Intervalle mit ihrem Ende, "geschlossen" für beides'
        ' oder "offen" für keines.'
    ),
    "resample_data_frequency": (
        'resample kennt data_frequency="{data_frequency}" nicht. Die Datenfrequenz ist die Zeit'
        ' zwischen den Werten der Zeitreihe, geschrieben wie in pandas, z. B. "5min" für 5'
        ' Minuten, "1h" für eine Stunde oder "1D" für einen Tag. Groß- und Kleinschreibung spielt'
        " eine Rolle."
    ),
    "resample_max_gap": (
        'resample kennt max_gap="{max_gap}" nicht. Die längste Lücke ist eine Dauer größer als 0,'
        ' geschrieben wie in pandas, z. B. "15min" für 15 Minuten, "1h" für eine Stunde oder "1D"'
        " für einen Tag, aber nicht in Monaten oder Jahren, deren Länge sich ändert. Groß- und"
        " Kleinschreibung spielt eine Rolle."
    ),
    "resample_min_coverage": (
        "min_coverage={min_coverage} ist kein Anteil. Schreiben Sie eine Zahl von 0 bis 1, z. B."
        " min_coverage=0.9 für Werte für 90 Prozent der Zeit jedes Intervalls."
    ),
    "resample_needs_max_gap": (
        'resample braucht max_gap, z. B. max_gap="15min", um zu wissen, welche Zeit zwischen zwei'
        " Werten eine Lücke ist, da die Metadaten der Zeitreihe ihre Datenfrequenz nicht angeben."
        " Für Zeitreihen mit festem Takt kann stattdessen data_frequency angegeben werden, z. B."
        ' data_frequency="5min".'
    ),
    "resample_data_frequency_alone": (
        "resample verwendet data_frequency für Lücken, zusammen mit max_gap oder min_coverage,"
        ' z. B. resample(a, "1D", "sum", data_frequency="5min", max_gap="15min"), um bis zu zwei'
        " fehlende 5-Minuten-Werte hintereinander zu füllen und die Tage mit längeren Lücken"
        ' wegzulassen, und für die Methode "integral".'
    ),
    "resample_fill": (
        'resample kennt fill="{fill}" nicht. Schreiben Sie fill="linear" für Werte auf einer'
        ' Geraden zwischen den Werten vor und nach einer Lücke (Standard), fill="ffill" für den'
        ' Wert davor, fill="bfill" für den Wert danach oder eine Zahl wie fill=0.'
    ),
    "resample_whole_only": (
        "resample kennt whole_only={whole_only} nicht. Schreiben Sie whole_only=True, um die"
        " Intervalle wegzulassen, die der abgefragte Zeitraum nicht vollständig enthält, oder"
        ' "start" oder "end", um nur die an seinem Anfang oder seinem Ende wegzulassen, z. B.'
        ' whole_only="start" für Tagessummen ohne den unvollständigen ersten Tag, aber mit dem'
        " laufenden Tag bis jetzt."
    ),
    "resample_fill_needs_max_gap": (
        "resample füllt Lücken bis max_gap, z. B."
        ' resample(a, "1D", "sum", data_frequency="5min", max_gap="15min", fill=0), um bis zu zwei'
        " fehlende 5-Minuten-Werte hintereinander als 0 zu zählen. Ohne max_gap ist jeder fehlende"
        " Wert eine Lücke, die nicht gefüllt wird."
    ),
    "resample_fill_needs_data_frequency": (
        "resample füllt fehlende Werte in Schritten der Datenfrequenz, die die Metadaten der"
        " Zeitreihe für periodische Werte nicht angeben. Geben Sie sie für Zeitreihen mit festem"
        ' Takt an, z. B. data_frequency="5min". Zeitreihen ohne festen Takt haben keine fehlenden'
        " Werte, die man füllen könnte."
    ),
    "resample_needs_time_unit": (
        'Die Methode "integral" von resample braucht die Zeiteinheit der Werte, z. B.'
        ' time_unit="1h" für die Energie in kWh aus einer Leistung in kW oder time_unit="1s" für'
        " die Masse in mg aus einem Massenstrom in mg/s. Ohne sie ist die Zeiteinheit die einer"
        ' Einheit pro Zeit aus den Metadaten der Zeitreihe, z. B. "1s" für mg/s, aber die Zeitreihe'
        " hat keine Einheit in ihren Metadaten."
    ),
    "resample_time_unit_of_unit": (
        'Die Methode "integral" von resample braucht die Zeiteinheit der Werte, z. B.'
        ' time_unit="1h" für die Energie in kWh aus einer Leistung in kW. Ohne sie ist die'
        ' Zeiteinheit die einer Einheit pro Zeit aus den Metadaten der Zeitreihe, z. B. "1s" für'
        ' mg/s, aber ihre Einheit ist "{unit}".'
    ),
    "resample_time_unit": (
        'resample kennt time_unit="{time_unit}" nicht. Die Zeiteinheit ist eine Dauer größer als'
        ' 0, wie in pandas geschrieben, z. B. "1h" für eine Stunde, "1min" für eine Minute oder'
        ' "1s" für eine Sekunde, aber nicht in Monaten oder Jahren, deren Länge schwankt.'
    ),
    "resample_interpolation": (
        'resample kennt interpolation="{interpolation}" nicht. Schreiben Sie "linear" für Werte'
        ' auf einer Geraden zwischen ihren Zeitpunkten oder "step" (Stufe) dafür, dass jeder Wert'
        " bis zum nächsten gilt."
    ),
    "resample_only_integral": (
        '{name} gilt nur für die Methode "integral" von resample, z. B.'
        ' resample(a, "1D", "integral", time_unit="1h") für die Tagesenergie in kWh aus einer'
        " Leistung in kW."
    ),
    "resample_total_of_rate": (
        "time_unit gilt nur für Integrale: Die Summe einer Rate über die Zeit, z. B. die Masse in"
        " mg aus einem Massenstrom in mg/s, ist ihr Integral, z. B. {integral}. Für periodische"
        " Werte, die jeweils für ihre Periode gelten, z. B. Mittelwerte von 5 Minuten, ist sie"
        " {total} mal die Länge der Periode in der Zeiteinheit, z. B. mal 300 für 5 Minuten in"
        " Sekunden."
    ),
    "shortcut": "{shortcut} ist {equivalent}. ",
    "running_integral": "{shortcut} integriert wie {equivalent}. ",
    "cumsum_series": (
        "{name} summiert eine Zeitreihe mit Zeitpunkten oder eine Liste davon auf, z. B. {name}(a)"
        " oder {name}([a, b])."
    ),
    "cumintegral_series": (
        "{name} integriert eine Zeitreihe mit Zeitpunkten oder eine Liste davon, z. B."
        ' {name}(a, time_unit="1h") oder {name}([a, b], time_unit="1h").'
    ),
    "cumsum_interval_type": (
        '{name} kennt interval_type="{interval_type}" nicht. Schreiben Sie "links_geschlossen"'
        ' (dasselbe wie "rechts_offen", Standard) für Werte, die am Anfang ihrer Intervalle'
        " stehen, deren Wert am Anfang eines Zeitraums, z. B. um Mitternacht, den neuen Zeitraum"
        ' beginnt, oder "rechts_geschlossen" (dasselbe wie "links_offen" oder "rechtsbündig") für'
        " Werte, die am Ende ihrer Intervalle stehen, deren Wert dort zum Zeitraum gehört, der"
        " dann endet."
    ),
    "cumsum_whole_only": (
        "{name} kennt whole_only={whole_only} nicht. Schreiben Sie whole_only=True, um die"
        " laufenden Summen der Tage, Monate oder Jahre wegzulassen, die der abgefragte Zeitraum"
        ' nicht vollständig enthält, oder "start" oder "end", um nur die an seinem Anfang oder'
        ' seinem Ende wegzulassen, z. B. whole_only="start" ohne den unvollständigen ersten Tag,'
        " dessen laufenden Summen die Werte vor dem Beginn der Abfrage fehlen, aber mit dem"
        " aktuellen Tag bis jetzt."
    ),
    "failed": "Die Formel konnte nicht berechnet werden: {error}",
    "failed_in_line": "Die Formel konnte wegen Zeile {line} nicht berechnet werden: {error}",
}

GERMAN = formula_calculator.Language(formula_input_name="formel", messages=MESSAGES)


# ***** DO NOT EDIT LINES BELOW *****
# These lines may be overwritten if component details or inputs/outputs change.
COMPONENT_INFO = {
    "inputs": {
        "a": {"data_type": "SERIES", "default_value": None},
        "b": {"data_type": "SERIES", "default_value": None},
        "c": {"data_type": "SERIES", "default_value": None},
        "d": {"data_type": "SERIES", "default_value": None},
        "e": {"data_type": "SERIES", "default_value": None},
        "formel": {"data_type": "STRING"},
        "zeitzone_aus_metadaten": {"data_type": "BOOLEAN", "default_value": True},
    },
    "outputs": {
        "ergebnis": {"data_type": "SERIES"},
    },
    "name": "Formelrechner",
    "category": "Basic Arithmetic",
    "description": "Berechnet eine Formel wie in Excel mit bis zu fünf Zeitreihen a, b, c, d, e",
    "version_tag": "0.1.0",
    "tags": ["base"],
    "id": "fbbb2858-c522-43ee-9bf2-4975f2678019",
    "revision_group_id": "92beb254-a16a-428b-b202-ae2645815282",
    "state": "RELEASED",
    "released_timestamp": "2026-11-12T12:10:05+00:00",
}

from hdutils import parse_default_value  # noqa: E402, F401


def main(
    *,
    formel,
    a=parse_default_value(COMPONENT_INFO, "a"),
    b=parse_default_value(COMPONENT_INFO, "b"),
    c=parse_default_value(COMPONENT_INFO, "c"),
    d=parse_default_value(COMPONENT_INFO, "d"),
    e=parse_default_value(COMPONENT_INFO, "e"),
    zeitzone_aus_metadaten=True,
):
    # entrypoint function for this component
    # ***** DO NOT EDIT LINES ABOVE *****
    # write your function code here.
    return {
        "ergebnis": formula_calculator.calculate(
            formel,
            {"a": a, "b": b, "c": c, "d": d, "e": e},
            GERMAN,
            time_zone_from_metadata=zeitzone_aus_metadaten,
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
        {"workflow_input_name": "formel", "filters": {"value": "(a + b) / 2"}},
        {
            "workflow_input_name": "zeitzone_aus_metadaten",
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
        {"workflow_input_name": "formel", "filters": {"value": "(a + b) / 2"}},
        {
            "workflow_input_name": "zeitzone_aus_metadaten",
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
    )["ergebnis"]

    pd.testing.assert_series_equal(result, timeseries(20.0, 35.0, 35.0), check_freq=False)


def documented_example_formulas(documentation):
    examples = documentation.split("\n## Beispiele\n")[1].split("\n## Gut zu wissen\n")[0]
    return [line.split("`")[1] for line in examples.splitlines() if line.startswith("* `")]


def test_documented_examples_are_those_of_the_formula_calculator():
    formulas = formula_calculator.documented_example_formulas()
    assert len(formulas) > 60

    assert documented_example_formulas(__doc__) == formulas


def test_documented_code_is_that_of_the_formula_calculator():
    assert formula_calculator.documented_code(__doc__) == formula_calculator.documented_code(
        formula_calculator.__doc__
    )


def test_messages_are_translated():
    def placeholders(messages):
        return {key: sorted(re.findall(r"{(\w+)}", message)) for key, message in messages.items()}

    assert placeholders(MESSAGES) == placeholders(formula_calculator.MESSAGES)


@pytest.mark.parametrize(
    ("zeitzone_aus_metadaten", "days"),
    [(True, ["2026-03-27T23:00:00Z", "2026-03-28T23:00:00Z"]), (False, ["2026-03-28T00:00:00Z"])],
)
def test_time_zone_from_metadata_can_be_switched_off(zeitzone_aus_metadaten, days):
    # from 21:00 to 00:00 in German time
    a = formula_calculator.with_time_zone(
        pd.Series(1.0, index=pd.date_range("2026-03-28T20:00:00Z", periods=4, freq="h")),
        "Europe/Berlin",
    )

    result = main(
        formel='a.resample("1D").sum()', a=a, zeitzone_aus_metadaten=zeitzone_aus_metadaten
    )["ergebnis"]

    assert result.index.tolist() == pd.to_datetime(days).tolist()


@pytest.mark.parametrize(
    ("zeitzone_aus_metadaten", "days"),
    [(True, ["2026-03-27T23:00:00Z", "2026-03-28T23:00:00Z"]), (False, ["2026-03-28T00:00:00Z"])],
)
def test_without_time_zone_in_the_metadata_days_are_days_in_the_plot_target_time_zone(
    zeitzone_aus_metadaten, days
):
    # from 21:00 to 00:00 in German time, without metadata
    a = pd.Series(1.0, index=pd.date_range("2026-03-28T20:00:00Z", periods=4, freq="h"))

    result = formula_calculator.with_plot_target_time_zone(
        "Europe/Berlin",
        lambda: main(
            formel='a.resample("1D").sum()', a=a, zeitzone_aus_metadaten=zeitzone_aus_metadaten
        ),
    )["ergebnis"]

    assert result.index.tolist() == pd.to_datetime(days).tolist()


def test_all_inputs_are_used():
    result = main(
        formel="a + 10 * b + 100 * c + 1000 * d + 10000 * e",
        **{
            name: timeseries(value)
            for name, value in zip("abcde", (1.0, 2.0, 3.0, 4.0, 5.0), strict=True)
        },
    )["ergebnis"]

    pd.testing.assert_series_equal(result, timeseries(54321.0))


@pytest.mark.parametrize(
    ("formula", "invalid_input", "message_part"),
    [
        ("", "formel", "eine Formel ein"),
        (" = ", "formel", "eine Formel ein"),
        ("(a + b", "formel", "Klammern"),
        ("2a", "formel", "2 * a"),
        ("a * 19%", "formel", "/ 100"),
        ("a <> b", "formel", "!="),
        ("a = b", "formel", "=="),
        ("a^2", "formel", "a**2"),
        ("a * 1,5", "formel", "1.5"),
        ("c * 2", "c", "mit dem Eingang c ist keine Zeitreihe verbunden"),
        ("e * a", "e", "exp(1)"),
        ("A + B", "formel", "a statt A"),
        ("a + x", "formel", "x ist unbekannt"),
        ("a * sqrt", "formel", "sqrt(a)"),
        ("SQRT(a)", "formel", "sqrt(a)"),
        ("WURZEL(a)", "formel", "sqrt(a)"),
        ("LN(a)", "formel", "log(a)"),
        ("LOG(a)", "formel", "log10(a)"),
        ("ROUND(a, 2)", "formel", "a.round(2)"),
        ("MAX(a, b)", "formel", "abcde.max(axis=1)"),
        ("PI()", "formel", "Schreiben Sie stattdessen z. B. pi"),
        ("ATAN2(a, b)", "formel", "arctan2(b, a)"),
        ("quadrat(a)", "formel", "Verfügbare Funktionen: sqrt,"),
        ("MEDIAN(a, b)", "formel", "abcde.median(axis=1)"),
        ("IF(c > 0, a, b)", "formel", "a.where(c > 0, b)"),
        ("UND(a > 0, b > 0)", "formel", "(a > 0) & (b > 0)"),
        ("ODER(a > 0, b > 0)", "formel", "(a > 0) | (b > 0)"),
        ("NICHT(a > 0)", "formel", "~(a > 0)"),
        ("log(a, 2)", "formel", "log(a) / log(2)"),
        ("sqrt(1,5)", "formel", "1.5"),
        ("arctan2(a)", "formel", "zwei Werte"),
        ("a(b + 1)", "formel", "a * (b + c)"),
        ("2(a + 1)", "formel", "a * (b + c)"),
        ("a.mean()", "formel", "berechnet keine Zeitreihe"),
        ("abcde * 2", "formel", "berechnet keine Zeitreihe"),
        ("2 + 3", "formel", "berechnet keine Zeitreihe"),
        ("a.Mean()", "formel", "konnte nicht berechnet werden: 'Series' object has no attribute"),
        ('a.rolling("one hour").mean()', "formel", "konnte nicht berechnet werden"),
        ("a.where(x > 0)", "formel", "x ist unbekannt"),
        (
            "a + x",
            "formel",
            "die eingebauten Funktionen von Python wie len, die Python-Bibliotheken",
        ),
        (
            "quadrat(a)",
            "formel",
            (
                ", arctan2, modify_timezone, max_at_noon, resample, die Kurzformen von resample wie"
                " daily_sum(a), deren Namen hourly (stündlich), daily (täglich), weekly (wöchentlich),"
                " monthly (monatlich) oder yearly (jährlich) gefolgt von _sum (Summe), _mean"
                " (Mittelwert), _min, _max oder _integral sind, die laufenden Summen daily_cumsum(a),"
                " monthly_cumsum(a) und yearly_cumsum(a), die laufenden Integrale"
                " daily_cumintegral(a), monthly_cumintegral(a) und yearly_cumintegral(a), die"
                " eingebauten"
            ),
        ),
        ("Tagessumme(a)", "formel", "Schreiben Sie stattdessen z. B. daily_sum(a)."),
        ("Monatsmittelwert(a)", "formel", "Schreiben Sie stattdessen z. B. monthly_mean(a)."),
        ("kumulierte_Tagessumme(a)", "formel", "z. B. daily_cumsum(a)."),
        (
            'daily_sum(a, at="mittags")',
            "formel",
            'daily_sum(a, ...) ist resample(a, "1D", "sum", ...). resample kennt at="mittags" nicht.',
        ),
        (
            'max_at_noon(a, interval_type="rechts")',
            "formel",
            'max_at_noon(a, ...) ist resample(a, "1D", "max", at="center", ...). resample kennt',
        ),
        (
            'daily_sum(a, "mitte")',
            "formel",
            (
                "daily_sum braucht die Zeitreihe oder eine Liste davon in den Klammern, danach nur"
                ' Parameter mit ihrem Namen, z. B. daily_sum(a, at="center").'
            ),
        ),
        (
            'daily_cumsum(a, interval_type="geschlossen")',
            "formel",
            'daily_cumsum kennt interval_type="geschlossen" nicht. Schreiben Sie "links_geschlossen"',
        ),
        (
            'monthly_cumsum(a, whole_only="beide")',
            "formel",
            "monthly_cumsum kennt whole_only=beide nicht. Schreiben Sie whole_only=True",
        ),
        (
            "yearly_cumsum(abcde)",
            "formel",
            "yearly_cumsum summiert eine Zeitreihe mit Zeitpunkten oder eine Liste davon auf",
        ),
        (
            'daily_sum(a, time_unit="1s")',
            "formel",
            (
                "time_unit gilt nur für Integrale: Die Summe einer Rate über die Zeit, z. B. die"
                " Masse in mg aus einem Massenstrom in mg/s, ist ihr Integral, z. B."
                ' daily_integral(a, time_unit="1s"). Für periodische Werte, die jeweils für ihre'
                " Periode gelten, z. B. Mittelwerte von 5 Minuten, ist sie daily_sum(a) mal die"
                " Länge der Periode in der Zeiteinheit, z. B. mal 300 für 5 Minuten in Sekunden."
            ),
        ),
        (
            "daily_cumintegral(a)",
            "formel",
            (
                'daily_cumintegral(a, ...) integriert wie resample(a, "1D", "integral", ...). Die'
                ' Methode "integral" von resample braucht die Zeiteinheit der Werte, z. B.'
                ' time_unit="1h" für die Energie in kWh aus einer Leistung in kW oder'
                ' time_unit="1s" für die Masse in mg aus einem Massenstrom in mg/s. Ohne sie ist die'
                ' Zeiteinheit die einer Einheit pro Zeit aus den Metadaten der Zeitreihe, z. B. "1s"'
                " für mg/s, aber die Zeitreihe hat keine Einheit in ihren Metadaten."
            ),
        ),
        (
            'monthly_cumintegral(abcde, time_unit="1h")',
            "formel",
            "monthly_cumintegral integriert eine Zeitreihe mit Zeitpunkten oder eine Liste davon",
        ),
        ('resample(a, "1x", "sum")', "formel", 'resample kennt die Frequenz "1x" nicht.'),
        ('resample(a, "1h", "summen")', "formel", '"summen" ist keine Methode von resample.'),
        ('resample(a, "1h", "sum", at="mittags")', "formel", 'resample kennt at="mittags" nicht.'),
        ('resample(a, "1W", "sum", at="Mitte")', "formel", "deren Mitte nicht eindeutig ist"),
        (
            'resample(a, "1h", "sum", interval_type="halboffen")',
            "formel",
            'resample kennt interval_type="halboffen" nicht.',
        ),
        ('resample(abcde, "1h")', "formel", "resample aggregiert eine Zeitreihe mit Zeitpunkten"),
        ('resample([a, 2], "1h")', "formel", "oder eine Liste davon, z. B. resample(a, "),
        (
            'resample(a, "1D", "sum", data_frequency="5min")',
            "formel",
            "resample verwendet data_frequency für Lücken, zusammen mit max_gap oder min_coverage",
        ),
        (
            'resample(a, "1D", "sum", min_coverage=0.9)',
            "formel",
            'resample braucht max_gap, z. B. max_gap="15min", um zu wissen',
        ),
        (
            'resample(a, "1D", "sum", max_gap="1h", min_coverage=90)',
            "formel",
            "min_coverage=90 ist kein Anteil.",
        ),
        ('resample(a, "1D", "sum", max_gap="1M")', "formel", 'resample kennt max_gap="1M" nicht.'),
        (
            'resample(a, "1D", "sum", data_frequency="5 Minuten", max_gap="1h")',
            "formel",
            'resample kennt data_frequency="5 Minuten" nicht.',
        ),
        (
            'resample(a, "1D", "integrieren")',
            "formel",
            'Die Methode "integral" von resample braucht die Zeiteinheit der Werte',
        ),
        (
            'resample(a, "1D", "integral", time_unit="1M")',
            "formel",
            'resample kennt time_unit="1M" nicht.',
        ),
        (
            'resample(a, "1D", "integral", time_unit="1h", interpolation="Spline")',
            "formel",
            'resample kennt interpolation="Spline" nicht.',
        ),
        (
            'resample(a, "1D", "summe", interpolation="Stufe")',
            "formel",
            'interpolation gilt nur für die Methode "integral" von resample',
        ),
        (
            'resample(a, "1D", "summe", data_frequency="15min", max_gap="1h", fill="null")',
            "formel",
            'resample kennt fill="null" nicht.',
        ),
        ('resample(a, "1D", "summe", fill=0)', "formel", "resample füllt Lücken bis max_gap"),
        (
            'resample(a, "1D", "summe", whole_only="beide")',
            "formel",
            "resample kennt whole_only=beide nicht.",
        ),
        (
            'resample(a, "1D", "summe", max_gap="1h", fill=0)',
            "formel",
            "resample füllt fehlende Werte in Schritten der Datenfrequenz",
        ),
        (
            "def verdoppelt(x):\n    return 2 * x\n",
            "formel",
            "Die letzte Zeile muss die Formel sein",
        ),
        ("def f(x)\n    return x\n\nf(a)", "formel", "Python meldet in Zeile 1: expected ':'."),
        (
            "def f(x):\n    return x.Mean()\n\nf(a)",
            "formel",
            "Die Formel konnte wegen Zeile 2 nicht berechnet werden: 'Series' object has no",
        ),
        ("def f(x):\n    return x * c\n\nf(a)", "c", "mit dem Eingang c ist keine Zeitreihe"),
        ("sum(a, b)", "formel", "addiert b zur Summe aller Werte von a"),
        ("a * 2\nb * 3", "formel", "nur die letzte Zeile ist die Formel"),
        (
            "def double(x): return x * 2; double(a)",
            "formel",
            "Nach dem : von def, if, for, while oder with gehört der Rest der Zeile dazu",
        ),
        (
            "s.max() + (s := a)",
            "formel",
            "s wird in der Formel verwendet, bevor (s := ...) es zuweist.",
        ),
        ("max(a, b)", "formel", "Schreiben Sie stattdessen z. B. abcde.max(axis=1)."),
        ("pd(a)", "formel", "Die Funktion pd gibt es hier nicht."),
    ],
)
def test_errors_explain_what_to_change(formula, invalid_input, message_part):
    with pytest.raises(ComponentInputValidationException) as exc_info:
        main(formel=formula, a=timeseries(1.0), b=timeseries(2.0), d=timeseries(3.0))

    assert exc_info.value.extra_information["invalid_component_inputs"] == [invalid_input]
    assert message_part in str(exc_info.value)


def test_values_which_are_not_numbers():
    with pytest.raises(ComponentInputValidationException) as exc_info:
        main(formel="a + b", a=timeseries(1.0), b=pd.Series(["keine Zahl"]))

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
                "name": "Wasserstand",
                "value_dimensions": [
                    {"column": "value", "unit": "m", "measurement": "level", "decimals": 1}
                ],
                "inherited": inherited,
            }
        ],
    }
    return series


@pytest.mark.parametrize(
    ("formula", "invalid_input", "message_part"),
    [
        ("a > meta", "formel", "Nach meta folgt der Eingang"),
        ("a > meta.x.max", "formel", "Nach meta folgt der Eingang"),
        ('a > meta["a"].max', "formel", "Nach meta folgt der Eingang"),
        ("a > meta.a", "formel", "Nach meta.a folgt das Feld"),
        ("a > meta.c.max", "c", "mit dem Eingang c ist keine Zeitreihe verbunden"),
        (
            "a > meta.a.Max",
            "formel",
            (
                "Die Metadaten von a enthalten kein Feld Max. Vorhandene Felder: column,"
                " data_frequency, decimals, default_aggregation_method, default_timezone, id, max,"
                " measurement, name, unit."
            ),
        ),
        ('a > meta.a["oberer Grenzwert"]', "formel", "enthalten kein Feld oberer Grenzwert"),
        ("a > meta.b.max", "b", "Die mit dem Eingang b verbundene Zeitreihe hat keine Metadaten"),
        # in m, which is no rate
        (
            "daily_integral(a)",
            "formel",
            (
                'daily_integral(a, ...) ist resample(a, "1D", "integral", ...). Die Methode'
                ' "integral" von resample braucht die Zeiteinheit der Werte, z. B. time_unit="1h"'
                " für die Energie in kWh aus einer Leistung in kW. Ohne sie ist die Zeiteinheit die"
                ' einer Einheit pro Zeit aus den Metadaten der Zeitreihe, z. B. "1s" für mg/s, aber'
                ' ihre Einheit ist "m".'
            ),
        ),
    ],
)
def test_metadata_errors_explain_what_to_change(formula, invalid_input, message_part):
    a = with_metadata(timeseries(1.0), {"max": 2.0})

    with pytest.raises(ComponentInputValidationException) as exc_info:
        main(formel=formula, a=a, b=timeseries(1.0))

    assert exc_info.value.extra_information["invalid_component_inputs"] == [invalid_input]
    assert message_part in str(exc_info.value)
