# Montagelinie: ausgleichen und dann simulieren – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-montagelinie-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`). Eine Montagelinie verteilt Arbeitsschritte auf Stationen. Zuerst wird abgestimmt (**Fließbandabstimmung**, englisch simple assembly line balancing, SALBP): Welche Schritte kommen an welche Station, damit keine länger braucht als der Takt? Danach wird dieselbe Linie simuliert: Was schafft sie, wenn die Zeiten streuen und Pufferplätze knapp sind, und lohnt es, die Mitte zu entlasten (**Bowl-Verteilung**)?

Alle Daten sind erfunden. **Anwendungsbeispiel, keine Beratung.**

## Warum dieses Problem

Eine perfekt ausgeglichene Linie ist nicht ausgelastet, sobald die Zeiten streuen. Haben alle Stationen im Mittel genau die Taktzeit, sind die Zeiten exponentiell verteilt und gibt es keine Puffer, schafft die Linie bei drei Stationen 56,4 % und bei acht Stationen 44,3 % von einem Teil je Takt (exakte Markov-Kette). Die Demo stellt vier Fragen:

1. Wie viele Stationen braucht der Takt, und wie nah kommt eine Prioritätsregel?
2. Welchen Anteil des Takts schafft die Linie, wenn Zeiten streuen?
3. Was bringt mehr: besser abstimmen, ein Puffer oder weniger Streuung?
4. Lohnt es, die Mitte zu entlasten?

## Befunde (gemessen, keine Behauptungen)

Jede Zahl der Tabellen wird in `tests/test_claims.py` gegen die vorgerechneten Dateien `data/*.json` oder durch Neurechnen geprüft; die Dateien selbst rechnen die Werkzeuge in `tools/` mit `--check` nach.

### Abstimmung (Messreihe `data/salbp.json`)

432 Zufalls-Instanzen mit 20, 40 und 70 Arbeitsschritten, Ordnungsstärke 0,2 / 0,5 / 0,8, Zeiten gleichverteilt (1 bis 20) oder zweigipflig, 3 oder 6 Schritte je Station. In 425 ist das Optimum bewiesen (240 durch das eigene exakte Verfahren, 185 durch OR-Tools CP-SAT mit Status OPTIMAL); die übrigen 7 sind nicht mitgezählt. Wo beide Verfahren liefen (240 Instanzen), stimmen sie überein.

| Verfahren | optimal | Anteil | mittlere Zusatzstationen | höchstens |
|---|---|---|---|---|
| Positionsgewicht | 171 | 40,2 % | 0,68 | 4 |
| längste Aufgabe zuerst | 204 | 48,0 % | 0,55 | 3 |
| meiste Nachfolger | 175 | 41,2 % | 0,66 | 4 |
| beste der drei | 239 | 56,2 % | 0,45 | 3 |
| beste von 100 Zufallsrängen | 237 | 55,8 % | 0,50 | 4 |

* Mit der Größe sinkt der Anteil: die beste der drei Regeln ist bei 20 Schritten in 115 von 144 Instanzen optimal, bei 40 in 75 von 144, bei 70 in 49 von 137.
* Gegen 100 Zufallsränge hängt der Vergleich an der Größe: bei 20 Schritten ist der Zufall in 18 Instanzen besser und in 2 schlechter, bei 70 Schritten in 4 besser und in 41 schlechter.
* Längste Aufgabe zuerst schlägt das Positionsgewicht in 84 Instanzen, verliert in 34, gleich in 307 (zweiseitiger Vorzeichentest, p < 0,001). Das gilt für diese Instanzverteilung und diese Gleichstandsregeln.
* Die einfache Untergrenze LB1 wird in 263 Instanzen erreicht, max(LB1, LB2) in 293. Das Positionsgewicht verfehlt LB1 in 361 Instanzen und ist in 107 davon trotzdem optimal: Eine verfehlte Schranke beweist nichts.
* Kleinste Taktzeit bei der optimalen Stationszahl (288 Instanzen mit höchstens 40 Schritten): in 182 gleich der Untergrenze, im Mittel 3,7 % darüber. Die beste der drei Regeln liegt im Mittel 1,6 % über der kleinsten Taktzeit (höchstens 10,0 %) und trifft sie in 153 Instanzen.

### Hebel auf einer abgestimmten Linie (Messreihe `data/hebel.json`)

20 Instanzen mit 30 Arbeitsschritten (3,5 je Station, 9 oder 10 Stationen); Stationszahl und Taktzeit exakt, unter den optimalen Zuordnungen die mit möglichst gleichen Lasten. Jeder Arbeitsschritt streut gammaverteilt, die Stationszeit ist die Summe. Änderung des Durchsatzes gegen diese Linie **ohne Puffer beim selben cv**, Mittel über die 20 Instanzen, 50 Wiederholungen mit 2.500 Teilen:

| Änderung | cv = 0 | cv = 0,3 | cv = 1 |
|---|---|---|---|
| Regel statt Optimum | −3,1 % | −1,1 % | −0,4 % |
| ein Pufferplatz in der ganzen Linie, beste Stelle | 0 | +2,2 % | +4,0 % |
| ein Pufferplatz, schlechteste Stelle | 0 | +0,2 % | +0,9 % |
| ein Platz an jedem Übergang | 0 | +15,4 % | +27,8 % |
| Streuung je Arbeitsschritt halbiert | 0 | +10,2 % | +30,2 % |

* **Ein Pufferplatz ist nicht ein Platz je Übergang.** Ein einziger Platz an der besten Stelle bringt auf diesen abgestimmten Linien (9 oder 10 Stationen) im Mittel rund 2 bis 4 % (cv = 0,3 bis 1), ein Platz an jedem der meist acht Übergänge 15 bis 28 %. Die Höhe hängt an der Linie: Auf der gleich belasteten Linie mit exponentiellen Zeiten und ohne Puffer bringt ein Platz bei fünf Stationen +6,9 % (exakt), bei 31 Stationen +1,30 % (simuliert).
* Welcher Hebel vorn liegt, hängt an der Streuung **und** an der Zahl der Schritte je Station. Bei 3,5 Schritten je Station bringt ein Platz je Übergang bei cv = 0,3 in 20 von 20 Instanzen mehr als die halbierte Streuung, bei cv = 1 in 0 von 20. Mit 5, 7,5 und 10 Schritten je Station ist es bei cv = 1 umgekehrt (Tabelle unter diesen Punkten).
* Die optimal abgestimmte Linie ohne Puffer erreicht bei cv = 0,3 im Mittel 83,0 % und bei cv = 1 56,5 % von einem Teil je kleinster Taktzeit.
* Die Zuordnung der Regel liegt im Mittel 3,1 % ohne Streuung und 0,4 % bei cv = 1 unter der exakten Zuordnung; bei cv = 1 ist die Zuordnung der Regel in 4 von 20 Instanzen sogar besser (Mittel der Wiederholungen, davon in 4 um mehr als zwei Standardfehler). Ohne Streuung ist die Regel in 3 von 20 Instanzen gleich gut. „Exakt“ und „Optimum“ meinen die kleinste höchste Stationslast, nicht den größten Durchsatz.
* Die „beste“ und die „schlechteste Stelle“ werden auf einem eigenen Satz Zufallszeiten gewählt und auf den Prüfläufen bewertet. Auf den Prüfläufen kann deshalb eine andere Stelle geringfügig besser abschneiden als die gewählte.

Platz je Übergang gegen halbierte Streuung nach Schritten je Station (dieselben 20 Instanzen, anderer Takt; Änderung im Mittel gegen die exakt abgestimmte Linie ohne Puffer; „vorn“ = Instanzen, in denen der Platz je Übergang mehr bringt):

| Ziel: Schritte je Station | Stationen | cv = 0,3: Platz je Übergang / halbe Streuung | vorn | cv = 1: Platz je Übergang / halbe Streuung | vorn |
|---|---|---|---|---|---|
| 2 | 15 bis 17 | +17,8 % / +13,1 % | 20 von 20 | +31,4 % / +40,0 % | 0 von 20 |
| 3,5 | 9 bis 10 | +15,4 % / +10,2 % | 20 von 20 | +27,8 % / +30,2 % | 0 von 20 |
| 5 | 6 bis 7 | +12,2 % / +7,7 % | 20 von 20 | +24,0 % / +23,1 % | 20 von 20 |
| 7,5 | 4 | +9,1 % / +5,5 % | 20 von 20 | +19,3 % / +16,7 % | 20 von 20 |
| 10 | 3 | +7,0 % / +4,1 % | 20 von 20 | +15,6 % / +12,6 % | 20 von 20 |

Gemessen sind diese fünf Stufen bei 30 Schritten; andere Takte, Schrittzahlen und Werte von cv sind nicht gemessen.

### Gleich belastete Linie, exakt (Markov-Kette, exponentielle Zeiten)

| Fall: fünf Stationen ohne Puffer als Bezug | Änderung des Durchsatzes |
|---|---|
| ein Pufferplatz in der ganzen Linie (beste Stelle) | +6,9 % |
| ein Platz an jedem der vier Übergänge | +25,1 % |
| beste gefundene spiegelsymmetrische Bowl-Verteilung der Arbeit | +1,2 % |

Werden bei fünf Stationen k Plätze insgesamt bestmöglich verteilt, bringen 1, 2, 3, 4 und 8 Plätze +6,9 / +13,9 / +18,5 / +25,1 / +40,1 %. Zum Vergleich bei einem einzigen Platz: drei Stationen +8,7 %, vier +8,6 %, sechs +6,3 %.

### Bowl-Verteilung (Messreihe `data/bowl.json`)

* Exakt, ohne Puffer, beste gefundene spiegelsymmetrische Verteilung (numerische Suche, kein Beweis): +0,55 / +0,94 / +1,20 / +1,37 / +1,48 / +1,55 % bei 3 bis 8 Stationen; mit einem Platz je Übergang +0,49 / +0,79 / +0,97 / +1,07 / +1,13 % bei 3 bis 7 Stationen.
* Simuliert in 60 Fällen (N = 5, 9, 15, 31; cv = 0,1 bis 1,5; 0, 1 oder 3 Plätze je Übergang), Unwucht je Form und die Form selbst auf einem Zufallssatz gewählt, auf einem zweiten bewertet: höchstens +1,81 %; in 48 Fällen ist der Gewinn größer als zwei Standardfehler, in 12 Fällen (kleine Streuung mit Puffern) bleibt die Wahl bei „keine Unwucht“.
* Ein einziger Pufferplatz bringt bei N = 5, 9, 15 und 31 ohne Puffer (cv = 0,1 bis 1,5) in **allen 20 Fällen mehr** als die vorab gewählte Bowl-Form (z. B. N = 31, cv = 1: +1,30 % gegen +1,11 %; am knappsten bei N = 31, cv = 1,5 mit +1,47 % gegen +1,37 %, gut zwei Standardfehler Abstand). Das ist ein Befund für diese Stationszahlen, nicht für längere Linien.
* **Gegenfall lange Linie:** Bei N = 61 liegt bei cv = 1 die Bowl-Verteilung vorn (+0,80 % gegen +0,62 % für einen Platz an der auf dem Auswahlsatz gewählten Stelle) und bei cv = 1,5 ebenso (+1,03 % gegen +0,74 %); bei cv = 0,5 liegen beide bei +0,47 %. Mit doppelter Simulationslänge bei cv = 1: +0,83 % gegen +0,63 %. Bei cv = 1 und 1,5 beträgt der Abstand mehr als sieben Standardfehler. Es gibt also keine feste Rangfolge der Hebel. Bei welcher Stationszahl zwischen 31 und 61 sie wechselt, wurde hier nicht gemessen.
* Zu viel Unwucht kostet Durchsatz. Ob der Bowl-Gewinn mit der Länge der Linie weiter wächst, zeigt diese Messung nicht: Simuliert bei cv = 1 ohne Puffer liegt N = 31 (+1,11 %) unter N = 9 (+1,52 %), und mehr als die zwei Formen auf einem Gitter wurden nicht gesucht.

### Brücke: Bowl mit ganzen Arbeitsschritten (Messreihe `data/bruecke.json`)

Arbeit lässt sich nur in ganzen Schritten verschieben. 48 Instanzen: 24 mit 30 Arbeitsschritten (3,5 je Station) und 24 mit 60 (6 je Station), Ordnungsstärke 0,5, Zeiten 1 bis 20, jeweils auf der kleinsten Stationszahl. Verglichen werden **glatt** (Höchstlast höchstens die kleinste Taktzeit, Lasten möglichst gleich) und **Bowl** (Lasten möglichst nah an einem auf ganze Minuten gerundeten Zielprofil mit Unwucht a, Höchstlast höchstens das 1,3-Fache der kleinsten Taktzeit). Die Linien haben 9 oder 10 Stationen. Mittlere Änderung des Durchsatzes von Bowl gegen glatt; cv je Arbeitsschritt, B = Pufferplätze je Übergang, 50 Wiederholungen mit 2.500 Teilen:

| Klasse, Zielprofil | cv = 1, B = 0 | cv = 1, B = 1 | cv = 0,3, B = 0 | cv = 0,3, B = 1 | Höchstlast über der kleinsten Taktzeit |
|---|---|---|---|---|---|
| 30 Schritte, a = 0,1 | +0,6 % | +0,5 % | +0,2 % | −2,0 % | 4,9 % |
| 30 Schritte, a = 0,2 | +1,0 % | +0,3 % | −0,9 % | −6,1 % | 10,6 % |
| 60 Schritte, a = 0,1 | +0,8 % | +0,4 % | +0,0 % | −3,0 % | 5,4 % |
| 60 Schritte, a = 0,2 | +0,9 % | −0,5 % | −2,0 % | −7,7 % | 11,1 % |

* In 9 von 16 Zellen ist das Mittel positiv; das größte ist +1,0 %, das kleinste −7,7 %. Eine dieser 9 Zellen (60 Schritte, a = 0,1, cv = 0,3, B = 0: +0,0 %, 12 von 24 Instanzen positiv) ist nicht von null zu unterscheiden (unter zwei Standardfehlern über die 24 Instanzen); bei den übrigen 15 Zellen ist der Betrag des Mittels größer.
* Bei cv = 1 ohne Puffer sind alle vier Mittel positiv (+0,6 bis +1,0 %), bei cv = 0,3 mit Puffer alle vier negativ (−2,0 bis −7,7 %).
* Ohne Streuung bestimmt allein die höchste Last den Durchsatz. Die Verluste bei wenig Streuung mit Puffern passen dazu: Dort kommt die Linie diesem Fall nahe, und die höhere Höchstlast der Bowl-Zuordnung kann mehr kosten, als die Entlastung der Mitte bringt. Diese Ursache wurde nicht getrennt gemessen.
* Bei 30 Schritten sind alle Zuordnungen als beste zu ihrem Ziel bewiesen (OR-Tools CP-SAT, Status OPTIMAL). Bei 60 Schritten gelingt das in der Zeitgrenze von 10 s nur teilweise (glatt in 13, a = 0,1 in 5, a = 0,2 in 6 von 24 Instanzen); sonst ist es die beste gefundene Zuordnung. Die Grenze für die Höchstlast hält jede ein; Stationszahl und kleinste Taktzeit sind in allen 48 Instanzen bewiesen.

### Handbeispiel

Acht Arbeitsschritte mit 38 Minuten Arbeit, Takt 10: Alle drei Regeln brauchen 5 Stationen, das Optimum 4 (Bandwirkungsgrad 95 % statt 76 %). Bei 4 Stationen ist 10, bei 5 Stationen 8 Minuten die kleinste Taktzeit. Das Beispiel hat 32 vorgängerabgeschlossene Mengen.

## Modell

* **Abstimmung:** ganzzahlige Zeiten, Vorrang als gerichteter Graph ohne Kreise, Stationen hintereinander. Jeder Schritt liegt in genau einer Station, nie vor einem Vorgänger, die Stationslast ist höchstens die Taktzeit. SALBP-1: Takt gegeben, Stationszahl minimal. SALBP-2: Stationszahl gegeben, Takt minimal. Untergrenzen LB1 (Arbeit durch Takt, aufgerundet) und LB2 (Zahl der Schritte länger als der halbe Takt). Bandwirkungsgrad = Arbeit / (Stationen × Takt). Ordnungsstärke = Anteil der durch Vorrang festgelegten Schrittpaare.
* **Linie:** N Stationen, B Pufferplätze je Übergang (nur die Plätze zwischen den Stationen), Blockieren nach der Bedienung, vor Station 1 immer ein Teil, hinter der letzten immer Platz. Gamma-Zeiten mit Variationskoeffizient cv (1 = exponentiell, 0 = fest).
* **„Ein Pufferplatz“** heißt genau ein Platz in der ganzen Linie; **„ein Platz je Übergang“** heißt N − 1 Plätze. Im Bowl-Reiter mit B > 0 sind beides zusätzliche Plätze.
* **Bowl:** gleiche Summe der mittleren Zeiten, Mitte leichter, Enden schwerer. Gemeint ist die Verteilung der **Arbeit**, nicht die der Pufferplätze („storage bowl“).

Die vollständigen Formeln stehen im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

* **Prioritätsregeln** (stationsorientiert): Positionsgewicht, längste Aufgabe zuerst, meiste Nachfolger; Gleichstände nach der zweiten Größe, dann nach der kleineren Nummer. „Beste der drei“ nimmt je Instanz die beste. Für die kleinste Taktzeit prüft jede Regel die Takte von der Untergrenze an aufwärts (die Regeln sind im Takt nicht monoton).
* **Exaktes Verfahren** (`mtl_salbp.py`): dynamische Programmierung über alle vorgängerabgeschlossenen Mengen, Schicht für Schicht mit numpy, ohne Löser; höchstens 400.000 Mengen. Ab 21 Schritten bietet die App die Ordnungsstärke 0,2 nicht an, weil einzelne große Instanzen die Grenze überschreiten. „Glätten“ nimmt unter den optimalen Zuordnungen die mit der kleinsten Quadratsumme der Lasten.
* **Linie:** Rekursion der Abgangszeiten, vektorisiert über Varianten und Wiederholungen; gemeinsame Zufallszahlen für alle verglichenen Varianten. Für exponentielle Zeiten und kleine Linien eine exakte Markov-Kette (live in der App höchstens 3.000 Zustände; für den Bowl-Reiter vorgerechnet bis 20.000).
* **Zufall:** SplitMix64 mit ganzzahligen Teilströmen (`mtl_zufall.py`), Gamma-Zeiten über die Umkehrfunktion der Verteilung (aus einer interpolierten Tabelle, relative Abweichung unter 1e-8, damit die App schneller rechnet), so dass bei gleichem Seed jedes cv dieselben Gleichverteilten bekommt (die Bowl-Messreihe nutzt je cv einen eigenen Seed).
* **Rauschgrenze der Verdikte:** Bei simulierten Werten nennen die Verdikte der Reiter 2 und 3 eine Reihenfolge erst, wenn der Abstand größer als zwei Standardfehler ist; sonst steht dort „gleichauf“ oder „nicht messbar“.
* **Vorgerechnet** sind die Messreihen (`tools/mtl_make_*.py`, je mit `--check`); CP-SAT wird nur dort und in den Tests benutzt, nicht in der App.

## Einordnung in die Literatur

* Kirkavak und Dinçer, „The general behavior of pull production systems: The allocation problems“, European Journal of Operational Research 119 (1999) 479–494 (Einleitung gelesen), geben wieder: Hillier und Boling (Management Science 25(8), 1979) berichten durch ungleiche Arbeitsverteilung einen Gewinn von bis zu 1,37 % bei sechs Stationen; nach einer Näherung von Magazine und Silver beträgt er bei exponentiellen Zeiten höchstens 1,65 %. Die Pufferzahl zum Wert 1,37 % nennt der wiedergegebene Satz nicht; die Originalarbeiten wurden nicht gelesen. Die eigene exakte Rechnung ergibt für sechs Stationen ohne Puffer 1,37 % (`tests/test_literatur_bowl.py`).
* Nach Castellucci und Costa (nächster Punkt) folgerten Hillier und Boling (1979), dass die Wirkung der Bowl-Form mit der Zahl der Stationen wächst. Die eigene exakte Kette mit numerischer Suche zeigt das für 3 bis 8 Stationen ohne Puffer; für lange Linien ist es hier nicht geprüft.
* Castellucci und Costa, „A new look at the bowl phenomenon“, [arXiv:1211.6406](https://arxiv.org/abs/1211.6406) (ganz gelesen), simulieren ebenfalls ganze Arbeitsschritte: normalverteilte Zeiten mit cv = 0,1 je Arbeitsschritt, SALBP-Instanzen mit höchstens sieben Stationen, je Instanz die beste Bowl-Tiefe aus einer Liste. Je nach Stationszahl war diese Lösung in 54 bis 84 % der Instanzen statistisch besser als die ausgeglichene (t-Test, p < 0,05). Die Brücke hier rechnet etwas anderes (9 oder 10 Stationen, cv = 0,3 und 1, zwei feste Zielprofile, mit und ohne Puffer); die Zahlen sind nicht vergleichbar.
* Die Fließbandabstimmung wurde **nicht gegen Literaturwerte verglichen** (der Testdatensatz von Scholl wurde nicht verwendet). Die Optimalität des eigenen Verfahrens ist stattdessen gegen Aufzählung und gegen OR-Tools CP-SAT geprüft.

## Ehrliche Grenzen

* Alle Daten sind erfunden; die Zufalls-Instanzen (gleichverteilte oder zweigipflige Zeiten, Zufalls-Vorrang) sind keine Betriebsdaten. Andere Verteilungen können andere Anteile geben.
* Die Regeln gelten mit ihren Gleichstandsregeln; „beste der drei“ ist eine nachträgliche Auswahl je Instanz.
* Das exakte Verfahren rechnet nur, solange die Zahl der abgeschlossenen Mengen klein bleibt; die Markov-Kette nur für exponentielle Zeiten und kurze Linien.
* Die Simulation schätzt; Unterschiede unter etwa zwei Standardfehlern heißen nichts.
* Brücke: eine Instanzfamilie, zwei Klassen und zwei Zielprofile; bei 60 Schritten sind viele Zuordnungen nicht als beste bewiesen.
* Bowl: nur zwei Formen, auf einem Gitter. In 2 der 60 Fälle (cv = 1,5, ohne Puffer) und bei N = 61 in einzelnen Formen liegt der beste Wert am Rand des Gitters: Dort muss er nicht das Beste der Form sein. Keine Verteilung der simulierten Formen heißt „optimal“.
* Welcher Hebel vorn liegt, ist nur für die genannten Linien gemessen.
* Puffer werden nur an einer Stelle zusätzlich gesetzt oder gleichmäßig; die beste Verteilung vieler Plätze wird nicht gesucht (Ausnahme: die kleine exakte Tabelle für fünf Stationen).
* Im Reiter 2 gilt cv oben je Station, bei den Hebeln je Arbeitsschritt.
* Keine Ausfälle, Rüstzeiten, Varianten, parallelen Stationen, Qualifikationen oder Kosten.

## Befunde und Korrekturen gegenüber der ersten Rechnung

* **Zufall:** SplitMix64 mit Gamma-Umkehrfunktion statt des numpy-Generators; die Instanzen sind darum andere als in der früheren Messung. In der neuen Reihe ist die beste der drei Regeln in 56,2 % der bewiesenen Instanzen optimal (früher 61,5 %), höchstens 3 Stationen über dem Optimum (früher 2). Die Richtung der Befunde ist gleich.
* **Hebel:** neu gemessen, nah an der früheren Messung (abgestimmte Linien mit 9 oder 10 Stationen, cv = 1: ein Platz +4,0 %, ein Platz je Übergang +27,8 %, halbe Streuung +30,2 %).
* **Rangfolge der Hebel:** Zuerst war nur der Takt mit 3,5 Schritten je Station gemessen. Mit 5, 7,5 und 10 Schritten je Station liegt bei cv = 1 der Platz je Übergang vor der halbierten Streuung, nicht dahinter.
* **Verdikte:** Das Bowl-Verdikt nannte zunächst auch Abstände innerhalb der Streuung eine Reihenfolge; Bowl-, Hebel- und Brücken-Verdikt haben jetzt eine Rauschgrenze.
* **Ein Pufferplatz in der Bowl-Simulation:** jetzt aus allen Stellen gewählt (früher nur wenige Kandidaten) und auf einem zweiten Zufallssatz bewertet.
* **Lange Linie:** zusätzlich mit doppelter Länge gerechnet (cv = 1).
* **Wahl der Bowl-Form:** Zuerst zählte je Fall der größere der zwei Bewertungswerte, die Form war also auf denselben Läufen gewählt und bewertet (zugunsten von Bowl). Jetzt fällt auch diese Wahl auf dem Auswahlsatz. Von den 60 Fällen ändern sich vier, alle bei N = 5 (früher → jetzt): cv = 1 ohne Puffer 1,212 → 1,207 %, cv = 1 mit 3 Plätzen +0,62 → +0,60 %, cv = 1,5 ohne Puffer +1,30 → +1,29 %, cv = 1,5 mit 1 Platz +1,27 → +1,25 %. Unverändert: höchstens +1,81 %, 48 und 12 Fälle, der Pufferplatz vorn in 20 von 20 Fällen und die Werte bei N = 61 (früher wie jetzt +0,47 / +0,80 / +1,03 %, doppelte Länge +0,83 %).
* **Wahl der Pufferstelle bei den Hebeln:** Zuerst waren beste und schlechteste Stelle auf denselben Läufen gewählt und bewertet. Jetzt fällt die Wahl auf einem eigenen Satz. Der Unterschied ist klein: In der Messreihe ändert sich der Wert der besten Stelle in 4 und der der schlechtesten in 1 von 60 Fällen (Instanz und cv), um höchstens 0,12 Prozentpunkte; die Mittelwerte der Tabelle sind auf die angezeigte Stelle gleich.
* **Ein Platz gegen ein Platz je Übergang:** Der Wert +25,1 % bei fünf Stationen gilt für einen Platz an jedem der vier Übergänge, nicht für einen einzigen Platz (+6,9 %). Eine erste Zusammenfassung ließ sich anders lesen.
* **Wachstum des Bowl-Gewinns mit der Länge:** Für lange Linien wird hier keines behauptet; die Simulation zeigt es nicht (N = 31 unter N = 9).
* **Brücke:** 48 statt 16 Instanzen, und „glatt“ hält jetzt die kleinste Taktzeit ein (früher durfte die Höchstlast wie bei Bowl bis zum 1,3-Fachen gehen). Die Richtung bleibt: früher +1,13 bis −7,64 %, jetzt +1,00 bis −7,67 %, in beiden Rechnungen 9 von 16 Zellen positiv.
* **Beweise bei 60 Schritten:** Die Zuordnungen zum Zielprofil sind dort oft nur die besten in 10 s gefundenen (siehe oben).

## Tests

`tests/` enthält 307 Tests (rund 90 s):

* **Orakel Abstimmung** (`test_oracle_salbp.py`): das exakte Verfahren gegen die Aufzählung aller vorrangtreuen Reihenfolgen und aller Zuordnungen auf kleinen Instanzen, ein zweites Programm für die drei Regeln und OR-Tools CP-SAT auf 200 Instanzen.
* **Orakel Linie** (`test_oracle_kette.py`): ein zweiter Zustandsraum und Handrechnungen mit Brüchen für die Markov-Kette, Eigenschaften (Monotonie in den Plätzen, Spiegelung, Skalierung) und die Simulation gegen die Kette.
* **Literatur** (`test_literatur_bowl.py`): der wiedergegebene Wert für sechs Stationen.
* **Einheiten** mit Mini-Instanzen von Hand, **Claims** (`test_claims.py`, die Zahlen dieser README) und Tests der Oberfläche (alle Presets, Ansichten, Reglergrenzen, Permalink, PDF).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App mit den drei Ansichten |
| `mtl_salbp.py` | Instanzen, Prioritätsregeln, Prüfer, Schranken, exaktes Verfahren |
| `mtl_line.py` | Gamma-Zeiten und Linie mit Blockieren (Rekursion) |
| `mtl_chain.py` | exakte Markov-Kette für exponentielle Zeiten |
| `mtl_bowl.py` | die zwei Bowl-Formen |
| `mtl_experimente.py` | die Rechnungen der sechs Experimente |
| `mtl_data.py` | vorgerechnete Messreihen und daraus gezählte Kennzahlen |
| `mtl_evaluation.py` | Verdikt-Sätze |
| `mtl_zufall.py`, `mtl_rng.py` | Zufall: Teilströme und SplitMix64 (Vorlage aus dem Website-Repo) |
| `mtl_constants.py`, `mtl_presets.py` | Grenzen, Presets, Permalink |
| `mtl_texts.py`, `mtl_visualization.py`, `mtl_pdf_export.py`, `mtl_layout.py` | Erklärtexte, Diagramme, PDF-Bericht, fester Kopf |
| `modul_frisch.py` | lädt Hilfsmodule nach einem Update neu (Kopie aus taktik-muster-demo) |
| `data/` | `salbp.json`, `hebel.json`, `bowl.json`, `bruecke.json` |
| `tools/` | Werkzeuge, die `data/` erzeugen und mit `--check` prüfen; CP-SAT-Modelle |
| `tests/` | Einheiten, Orakel, Claims, Oberfläche |

## Bewusst nicht umgesetzt

Mehrprodukt-Linien (mixed model), U-Linien, parallele Stationen, Qualifikation der Beschäftigten, Ergonomie, stochastische Fließbandabstimmung, andere Blockierarten, in der App die Suche nach der besten Verteilung der Pufferplätze, Ausfälle, Rüstzeiten, Steuerung nach dem Zugprinzip, Kosten.

## Verwandte Demos

* [puffer-entkopplung-demo](https://github.com/sebastianhanisch-net/puffer-entkopplung-demo): zwei Stationen mit gleicher mittlerer Dauer, Formel und Faustregeln für die Pufferzahl; hier mehr als zwei Stationen, ungleiche mittlere Zeiten und Arbeitsschritte.
* [verklemmung-demo](https://github.com/sebastian-hanisch/verklemmung-demo), Reiter „Blockierarten“: Reihen aus drei oder vier Stationen, exakt, mit Puffern, Engpass-Station und bester Pufferverteilung je Blockierart. Hier nur Blockieren nach der Bedienung, in der App keine Suche nach der Pufferverteilung, dafür Takt, Streuung und Verteilung der Arbeit.
* [ffd-versagt-demo](https://sebastianhanisch-ffd-versagt-demo.streamlit.app/) und [schranken-beweis-demo](https://github.com/sebastian-hanisch/schranken-beweis-demo): Packen ohne Vorrang; ohne Vorrang ist die Abstimmung Bin Packing.
* [kritischer-pfad-demo](https://github.com/sebastian-hanisch/kritischer-pfad-demo) und [zulaessige-reihenfolgen-demo](https://github.com/sebastian-hanisch/zulaessige-reihenfolgen-demo): längster Weg in einem Vorranggraphen mit Unsicherheit; Zahl und Ziehen zulässiger Reihenfolgen.
* [pull-push-demo](https://github.com/sebastianhanisch-net/pull-push-demo): Zug- gegen Schubsteuerung; hier ist die Linie gesättigt, ohne Steuerung.
* [jackson-network-demo](https://github.com/sebastian-hanisch/jackson-network-demo) und [mg1-kingman-demo](https://github.com/sebastian-hanisch/mg1-kingman-demo): Warteschlangenformeln für Netze und streuende Zeiten; [volles-netz-demo](https://github.com/sebastian-hanisch/volles-netz-demo): unbegrenzte Puffer und Rangregeln.
* [fahrzeitreserve-demo](https://github.com/sebastian-hanisch/fahrzeitreserve-demo): Verteilung von Reserven entlang einer Strecke.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
python tools/mtl_make_salbp.py --check      # Messreihen neu rechnen und vergleichen (ebenso hebel, bowl, bruecke)
```

Gebaut mit Streamlit, Plotly, NumPy, SciPy, pandas und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
