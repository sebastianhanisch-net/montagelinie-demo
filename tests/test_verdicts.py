"""Verdikte (mtl_evaluation): jeder Zweig mit kleinen, von Hand gesetzten Zahlen; die Art (success/info/warning/error) folgt dem Befund."""

import pytest

import mtl_data as D
import mtl_evaluation as V
import mtl_experimente as E
import mtl_salbp as S

KZ = {"bewiesen": 100, "regeln": {"beste": {"optimal": 60, "max": 3}}, "rpw_verfehlt_lb": 40, "rpw_verfehlt_trotzdem_optimal": 12,
      "takt": {"instanzen": 50, "beste": {"mittel": 0.015}}}


def abstimmung(opt, regeln, lb1=4, lb2=0, c=10):
    return {"loesbar": True, "c": c, "lb1": lb1, "lb2": lb2, "tmax": 7,
            "opt": None if opt is None else {"m": opt}, "regeln": {r: {"m": m} for r, m in zip(S.REGELN, regeln)}}


def test_zahlen_in_deutscher_schreibweise():
    assert V.zahl(1234.5, 2) == "1234,50"
    assert V.prozent(0.256) == "25,6 %"
    assert V.prozent(0.256, 1, True) == "+25,6 %"
    assert V.prozent(-0.0001, 1, True) == "0,0 %"
    assert V.prozent(-0.02, 1, True) == "-2,0 %"
    assert V.mit_komma(1.0) == "1" and V.mit_komma(0.25) == "0,25"
    assert V.stationen(1) == "1 Station" and V.stationen(3) == "3 Stationen"
    assert V.plaetze(1) == "1 Platz" and V.plaetze(2) == "2 Plätze"
    assert V.mit_plaetzen(1) == "mit 1 Platz" and V.mit_plaetzen(3) == "mit 3 Plätzen"


def test_regel_verdikt_je_zweig():
    art, text = V.verdict_regel({"loesbar": False, "c": 6, "tmax": 7}, KZ)
    assert art == "error" and "kürzer als der längste" in text
    art, text = V.verdict_regel(abstimmung(None, (5, 5, 5)), KZ)
    assert art == "warning" and "Optimum wird nicht genannt" in text
    art, text = V.verdict_regel(abstimmung(4, (4, 4, 4)), KZ)
    assert art == "success" and "Alle drei Regeln brauchen 4 Stationen" in text and "in 60 Instanzen optimal und nie mehr als 3 Stationen" in text
    art, text = V.verdict_regel(abstimmung(4, (5, 4, 5)), None)
    assert art == "info" and "längste Aufgabe zuerst trifft es" in text and "Messreihe" not in text
    art, text = V.verdict_regel(abstimmung(4, (4, 4, 5)), None)
    assert art == "info" and "treffen es" in text and "meiste Nachfolger 5" in text
    art, text = V.verdict_regel(abstimmung(4, (5, 6, 5)), KZ)
    assert art == "warning" and "selbst die beste liegt 1 Station darüber" in text


def test_schranken_verdikt_je_zweig():
    assert V.verdict_schranke({"loesbar": False}, KZ)[0] == "info"
    assert V.verdict_schranke(abstimmung(None, (5, 5, 5)), KZ)[0] == "info"
    art, text = V.verdict_schranke(abstimmung(5, (5, 5, 5)), KZ)
    assert art == "info" and "nicht erreichbar" in text and "trifft hier das Optimum" in text and "beweist nichts" in text
    art, text = V.verdict_schranke(abstimmung(5, (6, 6, 6)), None)
    assert art == "info" and "trifft hier das Optimum" not in text
    art, text = V.verdict_schranke(abstimmung(4, (5, 5, 5)), None)
    assert art == "success" and "beste Regel braucht 5" in text
    art, text = V.verdict_schranke(abstimmung(4, (4, 5, 5)), None)
    assert art == "success" and "beste Regel braucht" not in text
    # LB2 zählt mit
    assert "max(LB1, LB2) = 3" in V.verdict_schranke(abstimmung(3, (3, 3, 3), lb1=2, lb2=3), None)[1]


def test_takt_verdikt_je_zweig():
    t = {"m": 4, "lb": 10, "opt": {"c": 10}, "regeln": {"a": {"c": 10}, "b": {"c": 12}}}
    assert V.verdict_takt(t, KZ)[0] == "success" and "im Mittel 1,5 %" in V.verdict_takt(t, KZ)[1]
    t["regeln"] = {"a": {"c": 11}}
    art, text = V.verdict_takt(t, None)
    assert art == "warning" and "braucht 11 Minuten, 10,0 % mehr" in text
    t["opt"] = None
    assert V.verdict_takt(t, None)[0] == "warning"


def test_verdikt_der_ausgeglichenen_linie_je_zweig():
    art, text = V.verdict_falle({"N": 5, "cv": 0, "B": 0, "exakt": None, "anteil": 1.0})
    assert art == "info" and "Puffer ändern hier nichts" in text
    art, text = V.verdict_falle({"N": 5, "cv": 1.0, "B": 0, "exakt": 0.4858, "anteil": 0.48})
    assert art == "warning" and "48,6 %" in text and "exakt gerechnet" in text and "ohne Puffer" in text
    art, text = V.verdict_falle({"N": 5, "cv": 0.25, "B": 2, "exakt": None, "anteil": 0.95})
    assert art == "info" and "simuliert, cv = 0,25" in text and "mit 2 Plätzen je Übergang" in text


def hebel(cv, regel, best=0.04, je=0.28, halb=0.3, lo=(10, 9, 9), lr=(11, 9, 8)):
    return {"cv": cv, "regel_aenderung": regel, "lasten_opt": list(lo), "lasten_regel": list(lr), "platz_best": (best, 1),
            "je_uebergang": (je, 0.001), "halbe_streuung": (halb, 0.001)}


def test_hebel_verdikt_ohne_streuung():
    assert "dieselbe Höchstlast von 10" in V.verdict_hebel(hebel(0, (0, 0), lr=(10, 9, 9)))[1]
    assert "verliert 9,1 %" in V.verdict_hebel(hebel(0, (-1 / 11, 0)))[1]


def test_hebel_verdikt_rangfolge_folgt_den_zahlen():
    text = V.verdict_hebel(hebel(1.0, (-0.005, 0.001)))[1]
    assert text.index("die halbierte Streuung") < text.index("ein Platz je Übergang (2 Plätze)") < text.index("ein Pufferplatz an der besten Stelle")
    assert "Die Zuordnung der Regel schafft bei dieser Streuung 0,5 % weniger Durchsatz als die exakt abgestimmte Linie" in text
    assert "gleichauf" not in text
    text = V.verdict_hebel(hebel(0.3, (0.0005, 0.001), je=0.15, halb=0.1))[1]
    assert text.index("ein Platz je Übergang") < text.index("die halbierte Streuung")
    assert "nicht messbar" in text
    assert "sogar 1,4 % mehr" in V.verdict_hebel(hebel(1.0, (0.014, 0.001)))[1]


def test_hebel_verdikt_nennt_gleichauf_innerhalb_zweier_standardfehler():
    h = hebel(1.0, (-0.005, 0.001), je=0.299, halb=0.3)
    h["differenz_se"] = {"halbe_streuung|je_uebergang": 0.001}
    h["opt"] = [0] * 12
    text = V.verdict_hebel(h)[1]
    assert "die halbierte Streuung (+30,0 %) und ein Platz je Übergang (2 Plätze) (+29,9 %), gleichauf" in text
    assert "(12 Schritte auf 3 Stationen)" in text and "mit einer anderen Zahl von Schritten je Station" in text
    h["differenz_se"] = {"halbe_streuung|je_uebergang": 0.0004}                       # Abstand 0,001 liegt über zwei Standardfehlern
    assert "gleichauf" not in V.verdict_hebel(h)[1]
    # Kette: der dritte liegt nur zum zweiten innerhalb der Rauschgrenze und gehört dann dazu
    werte = {"a": 0.10, "b": 0.099, "c": 0.098}
    se = {"a|b": 0.001, "a|c": 0.0005, "b|c": 0.001}
    assert V._gruppen(werte, se) == [["a", "b", "c"]]
    assert V._gruppen(werte, {}) == [["a"], ["b"], ["c"]]


def test_hebel_verdikt_bei_einer_und_zwei_stationen():
    eine = hebel(1.0, (0.0, 0.0), best=0.0, je=0.0, halb=0.001, lo=(40,), lr=(40,))
    text = V.verdict_hebel(eine)[1]
    assert "nur eine Station" in text and "keine Rangfolge" in text and "am meisten" not in text and "0 Plätze" not in text
    assert "nur eine Station" in V.verdict_hebel(hebel(0, (0, 0), lo=(40,), lr=(40,)))[1]
    zwei = hebel(1.0, (-0.005, 0.001), best=0.09, je=0.09, halb=0.1, lo=(20, 18), lr=(21, 17))
    text = V.verdict_hebel(zwei)[1]
    assert "ein Pufferplatz am einzigen Übergang (zugleich ein Platz je Übergang) (+9,0 %)" in text
    assert "an der besten Stelle" not in text and text.count("+9,0 %") == 1


def bowl(**kw):
    b = {"N": 5, "cv": 1.0, "B": 0, "beste_gewinn": 0.012, "beste_se": 0.0, "ein_platz": 0.069, "je_uebergang": 0.251, "art": "exakt, vorgerechnet"}
    b.update(kw)
    return b


def test_bowl_verdikt_je_zweig():
    art, text = V.verdict_bowl(bowl())
    assert art == "info" and "+1,20 %" in text and "ein einziger zusätzlicher Pufferplatz in der Linie +6,9 %" in text
    assert "an jedem der 4 Übergänge +25,1 %" in text and "keine Rangfolge" not in text
    art, text = V.verdict_bowl(bowl(beste_gewinn=0.08, B=1, cv=0.5, je_uebergang=None))
    assert art == "warning" and "keine feste Rangfolge" not in text and "Eine feste Rangfolge der Hebel gibt es nicht" in text
    assert "an jedem" not in text and "mit 1 Platz je Übergang" in text and "cv = 0,5" in text
    art, text = V.verdict_bowl(bowl(beste_gewinn=0.001, beste_se=0.001))
    assert "keinen messbaren Gewinn" in text


def test_bowl_verdikt_hat_eine_rauschgrenze_fuer_den_vergleich_mit_dem_platz():
    nah = dict(art="simuliert", beste_gewinn=0.00231, beste_se=0.00079, ein_platz=0.00230)
    art, text = V.verdict_bowl(bowl(diff_se=0.0008, **nah))
    assert art == "info" and "gleichauf" in text and "Rangfolge" not in text and "in der Linie +0,23 %" in text
    art, text = V.verdict_bowl(bowl(art="simuliert", beste_gewinn=0.015, beste_se=0.0005, ein_platz=0.012, diff_se=0.001))
    assert art == "warning" and "(N = 5)" in text and "gleichauf" not in text
    art, text = V.verdict_bowl(bowl(art="simuliert", beste_gewinn=0.015, beste_se=0.0005, ein_platz=0.014, diff_se=0.001))
    assert art == "info" and "gleichauf" in text
    art, text = V.verdict_bowl(bowl(art="simuliert", beste_gewinn=0.015, beste_se=0.0005, ein_platz=0.03, diff_se=0.001))
    assert art == "info" and "gleichauf" not in text and "Rangfolge" not in text


def lang(g, p, se=0.0001):
    # gewählt ist "gekruemmt"; die andere Form hat den höheren Prüfwert und darf trotzdem nicht erscheinen
    return {"cv": 1.0, "form": "gekruemmt", "gekruemmt": {"gewinn": g, "se": se}, "enden": {"gewinn": g + 0.02, "se": se}, "ein_platz": p,
            "ein_platz_se": se, "stelle": 30, "je_uebergang": 0.6}


def test_verdikt_der_langen_linie_je_zweig():
    assert V.verdict_lang(lang(0.009, 0.006))[0] == "warning"
    art, text = V.verdict_lang(lang(0.004, 0.006))
    assert art == "info" and "einzelne Platz vorn" in text
    art, text = V.verdict_lang(lang(0.0047, 0.0047))
    assert art == "info" and "gleichauf" in text


def bruecke(gewinn, hoch, se=0.001):
    rec = {"cstern": 30, "klasse": "30 Schritte", "zuordnungen": {"glatt": {"lasten": [30, 29]}, "bowl0.1": {"lasten": [hoch, 20]}},
           "ergebnisse": [{"cv": 1.0, "B": 0, "form": "bowl0.1", "gewinn": gewinn, "se": se}]}
    return V.verdict_bruecke(rec, 1.0, 0, "bowl0.1", {"n": 24, "mittel": 0.005, "positiv": 20})


def test_bruecken_verdikt_je_zweig():
    art, text = bruecke(0.01, 33)
    assert art == "success" and "gewinnt sie in dieser Instanz 1,00 %" in text and "10,0 % über der kleinsten Taktzeit" in text
    art, text = bruecke(-0.05, 33)
    assert art == "warning" and "verliert sie" in text
    art, text = bruecke(0.01, 30)
    assert art == "success" and "keine höhere Höchstlast" in text
    for hoch in (33, 30):                                                          # innerhalb zweier Standardfehler: keine Richtung
        art, text = bruecke(-0.0015, hoch)
        assert art == "info" and "keinen messbaren Unterschied (-0,15 % ± 0,10 %)" in text
        assert "verliert" not in text and "gewinnt" not in text


@pytest.mark.parametrize("glatt, bowl, erwartet", [
    ("OPTIMAL", "OPTIMAL", "Beide Zuordnungen sind als beste"),
    ("FEASIBLE", "OPTIMAL", "Nicht als beste zu ihrem Ziel bewiesen: die glatte Zuordnung."),
    ("OPTIMAL", "FEASIBLE", "Nicht als beste zu ihrem Ziel bewiesen: die Bowl-Zuordnung."),
    ("FEASIBLE", "FEASIBLE", "die glatte Zuordnung und die Bowl-Zuordnung"),
])
def test_bruecke_nennt_den_beweisstand_je_zuordnung(glatt, bowl, erwartet):
    rec = {"zuordnungen": {"glatt": {"status": glatt}, "bowl0.2": {"status": bowl}}}
    assert erwartet in V.bruecke_beweis(rec, "bowl0.2")


@pytest.mark.parametrize("cv", [0.0, 0.3, 1.0])
def test_verdikte_auf_echten_ergebnissen_nennen_ihre_voraussetzung(hand, cv):
    text = V.verdict_hebel(E.hebel(hand, 10, cv, 1))[1]
    assert ("cv = " in text) or ("Ohne Streuung" in text)
    assert "N = 5" in V.verdict_bowl(E.bowl_fall(5, 1.0, 0, 1))[1]
    assert "N = 61" in V.verdict_lang(D.lang_zelle(1.0))[1]
