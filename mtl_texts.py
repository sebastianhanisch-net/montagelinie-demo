"""Feste Erklärtexte der App (Einleitung, Verfahren, Annahmen, Formeln). Zahlen aus Rechnungen stehen nicht hier."""

EINLEITUNG = """
Eine **Montagelinie** verteilt Arbeitsschritte auf Stationen. Zuerst wird **abgestimmt**: Welche Schritte kommen an welche Station, damit keine länger braucht als der **Takt**?
Dann wird **simuliert**: Was schafft die Linie, wenn die Zeiten **streuen** und **Pufferplätze** knapp sind, und lohnt es, die **Mitte zu entlasten** (**Bowl**-Verteilung)?
Alle Daten sind erfunden: ein Anwendungsbeispiel, keine Beratung. Unten stehen die Methoden (**🔧 Wie wir das erreichen**), die Grenzen (**🚧 Wo die Annahmen enden**) und die Formeln (**📐 Mathematische Formulierung**).
"""

KERNFRAGE_1 = "Wie viele Stationen braucht der Takt, und wie nah kommt eine Regel?"
KERNFRAGE_2 = "Welchen Anteil des Takts schafft die Linie, wenn die Zeiten streuen?"
KERNFRAGE_3 = "Was bringt mehr: besser abstimmen, ein Puffer oder weniger Streuung?"
KERNFRAGE_4 = "Lohnt es, die Mitte zu entlasten?"

VERFAHREN_ABSTIMMUNG = """
Jede **Prioritätsregel** füllt Station für Station: Aus allen Schritten, deren Vorgänger schon verteilt sind und die noch in die Station passen, nimmt sie den mit dem höchsten Rang. Passt keiner mehr, beginnt die nächste Station.

| Verfahren | Rang eines Arbeitsschritts | Eigenschaft |
|---|---|---|
| Positionsgewicht | eigene Zeit plus Zeiten aller direkten und indirekten Nachfolger | zieht lange Ketten nach vorn |
| längste Aufgabe zuerst | eigene Zeit | füllt die Station zuerst mit den langen Schritten |
| meiste Nachfolger | Zahl aller direkten und indirekten Nachfolger | macht früh viele Schritte frei |
| beste der drei | die Regel mit den wenigsten Stationen (Taktrechnung: kleinste Taktzeit) | kostet drei Durchläufe statt einem |
| beste von 100 Zufallsrängen | zufälliger Rang, 100 Durchläufe, der beste zählt (nur in der Messreihe) | Vergleichsmaßstab: so weit kommt bloßes Probieren |
| exaktes Verfahren | kein Rang: dynamische Programmierung über alle Mengen, die mit jedem Schritt auch seine Vorgänger enthalten | beweist das Optimum, solange die Zahl dieser Mengen klein genug ist |
| LB1 | Untergrenze: Summe aller Zeiten geteilt durch den Takt, aufgerundet | gilt immer, wird nicht immer erreicht |
| LB2 | Untergrenze: Zahl der Schritte, die länger als der halbe Takt sind | je zwei davon passen nie in eine Station |

Bei gleichem Rang entscheidet die zweite Größe (Positionsgewicht: längere Zeit; längste Aufgabe: größeres Positionsgewicht; meiste Nachfolger: längere Zeit), danach die kleinere Nummer. Andere Gleichstandsregeln können andere Ergebnisse geben.

Für „Takt minimieren“ prüft jede Regel die Taktzeiten von der Untergrenze an aufwärts und nimmt die erste, bei der sie mit höchstens so vielen Stationen auskommt.
"""

VERFAHREN_LINIE = """
| Verfahren | Was es rechnet | Eigenschaft |
|---|---|---|
| Rekursion der Abgangszeiten | für jedes Teil und jede Station: Beginn, Ende und Abgang aus den Nachbarwerten | Simulation mit zufälligen Zeiten, also mit Streuung des Ergebnisses |
| Markov-Kette | alle Zustände der Linie bei exponentiellen Zeiten, stationäre Verteilung aus einem linearen Gleichungssystem | exakt, aber nur für kurze Linien (die Zustandszahl wächst schnell) |
| gemeinsame Zufallszahlen | alle verglichenen Varianten sehen dieselben Zufallswerte | Unterschiede werden schärfer als bei getrennten Zufallsläufen |

Eine Station behält ein fertiges Teil, bis die nächste Station oder ein Pufferplatz es nimmt (**Blockieren nach der Bedienung**). Vor der ersten Station liegt immer ein Teil, hinter der letzten ist immer Platz. Die ersten Teile (Vorlauf) zählen nicht.
"""

VERFAHREN_BOWL = """
| Verteilung | mittlere Zeit je Station | Eigenschaft |
|---|---|---|
| ausgeglichen | 1 an jeder Station | Bezug der Bowl-Zahlen (in der Brücke ist der Bezug die glatte Zuordnung) |
| glatt gekrümmt | wächst von der Mitte zu den Enden hin stetig (Parabel), Summe unverändert | verteilt die Änderung über die Linie; einzelne Stationen können beim Mittel 1 bleiben |
| nur die Enden | erste und letzte Station um a schwerer, alle anderen gleich viel leichter | bei längeren Linien ändern sich vor allem die zwei Endstationen |

**Bowl-Verteilung** heißt: Bei gleicher Summe der Arbeit bekommt die Mitte weniger und die Enden mehr. Hier ist die **Arbeit** gemeint, nicht die Verteilung der Pufferplätze (englisch „storage bowl“). Ein anderes Modell mit verwandter Frage ist die Verteilung von Zeitreserven in der Nachbar-Demo fahrzeitreserve-demo.
Die beste Unwucht a wird auf einem festen Gitter gesucht; kein Verfahren hier beweist eine beste Verteilung.
"""

ANNAHMEN = """
* **Erfundene Daten.** Instanzen und Zeiten entstehen aus einem Zufallsgenerator oder dem Handbeispiel. Anwendungsbeispiel, keine Beratung.
* **Ein Produkt, ganze Minuten, ganze Schritte.** Keine Varianten, keine U-Linie, keine parallelen Stationen, keine Qualifikation der Beschäftigten, keine Ergonomie.
* **Feste Zeiten beim Abstimmen.** Das Abstimmen (Reiter 1) rechnet mit den Mittelwerten; Streuung kommt erst in der Simulation dazu.
* **Unabhängige Gamma-Zeiten.** Im Reiter 2 gilt cv oben je **Station**, bei den Hebeln je **Arbeitsschritt**; eine Station mit mehreren Schritten streut dann relativ weniger (kleineres cv) als ihre einzelnen Schritte. Zeiten hängen weder voneinander noch von der Schicht ab.
* **Gesättigte Linie.** Vor Station 1 fehlt nie ein Teil, hinter der letzten Station ist immer Platz. Keine Ausfälle, keine Rüstzeiten, keine Steuerung nach dem Zugprinzip, keine Kosten.
* **Nur Blockieren nach der Bedienung.** Andere Blockierarten behandelt die Nachbar-Demo verklemmung-demo.
* **Simulation ist eine Schätzung.** Kleine Unterschiede (unter etwa zwei Standardfehlern) heißen nichts.
* **Rechengrenzen.** Das exakte Verfahren rechnet höchstens 400.000 abgeschlossene Mengen, live rechnet die App die Markov-Kette bis 3.000 Zustände. Im Bowl-Reiter stehen auch vorgerechnete exakte Werte größerer Ketten (bis 20.000 Zustände).
* **Bowl.** Nur zwei Formen auf einem Gitter, spiegelsymmetrisch, mit gleichem cv je Station. Keine Suche nach der besten Verteilung der Pufferplätze.
"""

LESEHILFE = """
**Gegeben** sind Arbeitsschritte mit ganzen Zeiten und Vorrangbeziehungen sowie ein Takt (oder eine Stationszahl). **Gesucht** ist eine Zuordnung der Schritte zu Stationen. Danach wird für diese Zuordnung der Durchsatz einer Linie mit zufälligen Zeiten berechnet.

| Symbol | Bedeutung |
|---|---|
| $n$, $t_j$ | Zahl der Arbeitsschritte, Zeit des Schritts $j$ |
| $A$ | Menge der direkten Vorrangpaare $(i,j)$ |
| $c$ | Taktzeit: höchste erlaubte Stationslast |
| $m$ | Zahl der Stationen beim Abstimmen |
| $x_{jk}$, $y_k$ | Schritt $j$ liegt in Station $k$; Station $k$ wird benutzt |
| $N$, $B_i$ | Stationen der Linie, Pufferplätze zwischen Station $i$ und $i+1$ |
| $s_{i,p}$ | Bearbeitungszeit von Teil $p$ an Station $i$ |
| $b_{i,p}$, $e_{i,p}$, $d_{i,p}$ | Beginn, Ende und Abgang von Teil $p$ an Station $i$ |
| $\\mu_i$, $a$, $cv$ | mittlere Zeit der Station $i$, Unwucht, Variationskoeffizient |
"""

FORMELN = [
    ("**Stationszahl minimieren (SALBP-1)**", r"\min \sum_k y_k"),
    (None, r"\sum_k x_{jk} = 1 \quad \forall j, \qquad \sum_j t_j x_{jk} \le c\, y_k \quad \forall k"),
    (None, r"\sum_k k\, x_{ik} \le \sum_k k\, x_{jk} \quad \forall (i,j) \in A, \qquad x_{jk}, y_k \in \{0,1\}, \qquad y_k \ge y_{k+1}"),
    ("**Takt minimieren (SALBP-2)**, Stationszahl $m$ gegeben", r"\min c \quad \text{mit} \quad \sum_{k=1}^{m} x_{jk} = 1, \;\; \sum_j t_j x_{jk} \le c, \;\; \text{Vorrang wie oben}"),
    ("**Untergrenzen und Bandwirkungsgrad**", r"LB_1 = \left\lceil \tfrac{\sum_j t_j}{c} \right\rceil, \qquad LB_2 = \#\{ j : t_j > c/2 \}, \qquad E = \tfrac{\sum_j t_j}{m\, c}"),
    ("**Exaktes Verfahren**: $S$ ist eine vorgängerabgeschlossene Menge, $j$ ein Schritt aus $S$ ohne Nachfolger in $S$, $(q, l)$ = (Stationszahl, Last der offenen Station) von $S \\setminus \\{j\\}$; behalten wird je $S$ das lexikografisch kleinste Paar, Start ist $f(\\emptyset) = (1, 0)$",
     r"f(S) = \min_{j} \begin{cases} (q,\; l + t_j) & l + t_j \le c \\ (q+1,\; t_j) & \text{sonst} \end{cases}"),
    ("**Linie mit Blockieren nach der Bedienung**", r"b_{i,p} = \max(d_{i-1,p},\, d_{i,p-1}), \qquad e_{i,p} = b_{i,p} + s_{i,p}, \qquad d_{i,p} = \max(e_{i,p},\, d_{i+1,\,p-B_i-1})"),
    ("**Durchsatz** aus $J$ Teilen mit Vorlauf $W$", r"X = \frac{J - W}{d_{N,J} - d_{N,W}}"),
    ("**Gamma-Zeiten**", r"s_{i,p} \sim \text{Gamma}\left(\text{Form } 1/cv^2,\; \text{Skala } \mu_i\, cv^2\right), \qquad \mathbb{E}\, s_{i,p} = \mu_i"),
    ("**Bowl, glatt gekrümmt** mit $x_i$ gleichmäßig in $[-1, 1]$", r"\mu_i = 1 + a \left(x_i^2 - \overline{x^2}\right), \qquad \sum_i \mu_i = N"),
    ("**Bowl, nur die Enden**", r"\mu_1 = \mu_N = 1 + a, \qquad \mu_i = 1 - \tfrac{2a}{N-2} \quad (1 < i < N)"),
]

NACH_DEN_FORMELN = """
Das exakte Verfahren löst SALBP-1 ohne Löser; SALBP-2 sucht per Intervallhalbierung den kleinsten Takt, bei dem SALBP-1 mit höchstens $m$ Stationen auskommt.
Die Markov-Kette gilt nur für exponentielle Zeiten ($cv = 1$); ihre Zustände (je Station arbeitet oder blockiert, je Übergang belegte Pufferplätze) sind nicht als Formel ausgeschrieben.
"""
