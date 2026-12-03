"""Jede Zahl der README: aus den vorgerechneten Dateien gezählt oder neu gerechnet. Die Überschriften entsprechen den Abschnitten der README."""

import math
from pathlib import Path

import numpy as np
import pytest

import mtl_chain as K
import mtl_constants as C
import mtl_data as D
import mtl_experimente as E
import mtl_salbp as S

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


def pct(x, stellen=1):
    return round(100 * x, stellen)


def alle_in_readme(*teile):
    for teil in teile:
        assert teil in README, teil


# --- Warum dieses Problem -------------------------------------------------------------------------------------------------------------------

def test_ausgeglichene_linie_ohne_puffer_mit_exponentiellen_zeiten():
    assert pct(K.durchsatz([1.0] * 3, 0)) == 56.4
    assert pct(D.bowl_exakt(8, 0)["durchsatz"]) == 44.3
    alle_in_readme("bei drei Stationen 56,4 % und bei acht Stationen 44,3 %")


# --- Abstimmung ----------------------------------------------------------------------------------------------------------------------------

def test_abstimmung_zaehlungen():
    kz = D.salbp_kennzahlen()
    zeilen = D.lade("salbp")["instanzen"]
    assert (kz["alle"], kz["bewiesen"], kz["unbewiesen"]) == (432, 425, 7)
    assert sum(z["bewiesen"] and z["quelle"] == "eigenes Verfahren" for z in zeilen) == 240
    assert sum(z["bewiesen"] and z["quelle"] == "CP-SAT" for z in zeilen) == 185
    assert kz["beide_gleich"] == 240
    alle_in_readme("432 Zufalls-Instanzen", "In 425 ist das Optimum bewiesen (240 durch das eigene exakte Verfahren, 185 durch", "die übrigen 7")


@pytest.mark.parametrize("name, optimal, anteil, mittel, hoechstens, zeile", [
    ("positionsgewicht", 171, 40.2, 0.68, 4, "| Positionsgewicht | 171 | 40,2 % | 0,68 | 4 |"),
    ("laengste", 204, 48.0, 0.55, 3, "| längste Aufgabe zuerst | 204 | 48,0 % | 0,55 | 3 |"),
    ("nachfolger", 175, 41.2, 0.66, 4, "| meiste Nachfolger | 175 | 41,2 % | 0,66 | 4 |"),
    ("beste", 239, 56.2, 0.45, 3, "| beste der drei | 239 | 56,2 % | 0,45 | 3 |"),
    ("zufall100", 237, 55.8, 0.50, 4, "| beste von 100 Zufallsrängen | 237 | 55,8 % | 0,50 | 4 |"),
])
def test_abstimmung_tabelle_je_verfahren(name, optimal, anteil, mittel, hoechstens, zeile):
    r = D.salbp_kennzahlen()["regeln"][name]
    assert (r["optimal"], pct(r["anteil"]), round(r["mittel"], 2), r["max"]) == (optimal, anteil, mittel, hoechstens)
    alle_in_readme(zeile)


def test_abstimmung_je_groesse_und_gegen_zufall():
    je = D.salbp_kennzahlen()["je_n"]
    assert [(je[n]["beste_optimal"], je[n]["instanzen"]) for n in (20, 40, 70)] == [(115, 144), (75, 144), (49, 137)]
    assert (je[20]["zufall_besser"], je[20]["zufall_schlechter"]) == (18, 2)
    assert (je[70]["zufall_besser"], je[70]["zufall_schlechter"]) == (4, 41)
    alle_in_readme("in 115 von 144", "in 75 von 144", "in 49 von 137", "in 18 Instanzen besser und in 2 schlechter", "in 4 besser und in 41 schlechter")


def test_abstimmung_paarvergleich_und_schranken():
    kz = D.salbp_kennzahlen()
    assert (kz["laengste_besser_pw"], kz["laengste_schlechter_pw"], kz["laengste_gleich_pw"]) == (84, 34, 307)
    assert D.vorzeichentest(84, 34) < 0.001
    assert (kz["lb1_trifft"], kz["lb_trifft"]) == (263, 293)
    assert (kz["rpw_verfehlt_lb"], kz["rpw_verfehlt_trotzdem_optimal"]) == (361, 107)
    alle_in_readme("in 84 Instanzen, verliert in 34, gleich in 307", "in 263 Instanzen erreicht, max(LB1, LB2) in 293", "in 361 Instanzen und ist in 107")


def test_taktzeiten_der_messreihe():
    t = D.salbp_kennzahlen()["takt"]
    assert (t["instanzen"], t["gleich_lb"], pct(t["ueber_lb_mittel"])) == (288, 182, 3.7)
    assert (pct(t["beste"]["mittel"]), pct(t["beste"]["max"]), t["beste"]["optimal"]) == (1.6, 10.0, 153)
    alle_in_readme("288 Instanzen mit höchstens 40 Schritten", "in 182 gleich der Untergrenze, im Mittel 3,7 % darüber", "im Mittel 1,6 %", "höchstens 10,0 %", "in 153 Instanzen")


# --- Hebel ----------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name, werte, zeile", [
    ("regel", (-3.1, -1.1, -0.4), "| Regel statt Optimum | −3,1 % | −1,1 % | −0,4 % |"),
    ("platz_best", (0.0, 2.2, 4.0), "| ein Pufferplatz in der ganzen Linie, beste Stelle | 0 | +2,2 % | +4,0 % |"),
    ("platz_schlecht", (0.0, 0.2, 0.9), "| ein Pufferplatz, schlechteste Stelle | 0 | +0,2 % | +0,9 % |"),
    ("je_uebergang", (0.0, 15.4, 27.8), "| ein Platz an jedem Übergang | 0 | +15,4 % | +27,8 % |"),
    ("halbe_streuung", (0.0, 10.2, 30.2), "| Streuung je Arbeitsschritt halbiert | 0 | +10,2 % | +30,2 % |"),
])
def test_hebel_tabelle(name, werte, zeile):
    kz = D.hebel_kennzahlen()["je_cv"]
    assert tuple(pct(kz[cv][name]["mittel"]) for cv in (0.0, 0.3, 1.0)) == werte
    alle_in_readme(zeile)


def test_hebel_zaehlungen():
    kz = D.hebel_kennzahlen()
    assert kz["instanzen"] == 20
    assert kz["je_cv"][0.3]["je_uebergang_ueber_halb"] == 20 and kz["je_cv"][1.0]["je_uebergang_ueber_halb"] == 0
    assert (pct(kz["je_cv"][0.3]["anteil_ideal"]), pct(kz["je_cv"][1.0]["anteil_ideal"])) == (83.0, 56.5)
    assert kz["je_cv"][1.0]["regel"]["positiv"] == 4
    assert kz["je_cv"][0.0]["regel"]["null"] == 3
    m = [i["m"] for i in D.lade("hebel")["instanzen"]]
    assert sum(x == 9 for x in m) >= 15 and set(m) <= {9, 10}                      # meist acht Übergänge
    einstellungen = D.lade("hebel")["einstellungen"]
    assert (einstellungen["teile"], einstellungen["wdh"], einstellungen["n"], einstellungen["je_station"]) == (2500, 50, 30, 3.5)
    assert kz["stationen"] == (9, 10)
    alle_in_readme("in 20 von 20 Instanzen", "in 0 von 20", "83,0 %", "56,5 %", "in 4 von 20 Instanzen sogar besser", "in 3 von 20 Instanzen gleich gut",
                   f"davon in {kz['je_cv'][1.0]['regel_besser_sicher']} um mehr als zwei Standardfehler")


def test_hebel_rangfolge_haengt_an_den_schritten_je_station():
    zeilen = D.je_station_kennzahlen()
    assert [z["je_station"] for z in zeilen] == [2.0, 3.5, 5.0, 7.5, 10.0]
    assert all(z["instanzen"] == 20 for z in zeilen)

    def komma(x):
        return f"{x:.1f}".replace(".", ",")

    for z in zeilen:
        a, b = z["je_cv"][0.3], z["je_cv"][1.0]
        zeile = (f"| {komma(z['je_station']).removesuffix(',0')} | {z['stationen'][0]} bis {z['stationen'][1]} | "
                 f"+{komma(100 * a['je_uebergang'])} % / +{komma(100 * a['halbe_streuung'])} % | {a['uebergang_vorn']} von 20 | "
                 f"+{komma(100 * b['je_uebergang'])} % / +{komma(100 * b['halbe_streuung'])} % | {b['uebergang_vorn']} von 20 |")
        for k in (3, 4):                                                     # eine einzige Stationszahl: ohne "bis"
            zeile = zeile.replace(f"| {k} bis {k} |", f"| {k} |")
        alle_in_readme(zeile)
    # die Reihe mit 3,5 Schritten je Station ist die Hauptmessung
    haupt = D.hebel_kennzahlen()["je_cv"]
    for cv in (0.3, 1.0):
        assert zeilen[1]["je_cv"][cv]["je_uebergang"] == pytest.approx(haupt[cv]["je_uebergang"]["mittel"])
        assert zeilen[1]["je_cv"][cv]["uebergang_vorn"] == haupt[cv]["je_uebergang_ueber_halb"]


# --- Gleich belastete Linie, exakt ----------------------------------------------------------------------------------------------------------

def test_puffer_und_bowl_bei_fuenf_stationen():
    f = D.bowl_exakt(5, 0)
    assert pct(max(f["ein_platz"])) == 6.9 and pct(f["je_uebergang"]) == 25.1 and pct(f["optimum"]["gewinn"]) == 1.2
    alle_in_readme("| ein Pufferplatz in der ganzen Linie (beste Stelle) | +6,9 % |", "| ein Platz an jedem der vier Übergänge | +25,1 % |",
                   "| beste gefundene spiegelsymmetrische Bowl-Verteilung der Arbeit | +1,2 % |")
    p = D.lade("bowl")["plaetze_insgesamt"]
    assert [x["plaetze"] for x in p] == [1, 2, 3, 4, 8]
    assert [pct(x["gewinn"]) for x in p] == [6.9, 13.9, 18.5, 25.1, 40.1]
    assert [pct(max(D.bowl_exakt(N, 0)["ein_platz"])) for N in (3, 4, 6)] == [8.7, 8.6, 6.3]
    alle_in_readme("+6,9 / +13,9 / +18,5 / +25,1 / +40,1 %", "drei Stationen +8,7 %, vier +8,6 %, sechs +6,3 %")


# --- Bowl -------------------------------------------------------------------------------------------------------------------------------------

def test_bowl_exakt():
    ohne = [pct(D.bowl_exakt(N, 0)["optimum"]["gewinn"], 2) for N in range(3, 9)]
    mit = [pct(D.bowl_exakt(N, 1)["optimum"]["gewinn"], 2) for N in range(3, 8)]
    assert ohne == [0.55, 0.94, 1.2, 1.37, 1.48, 1.55]
    assert mit == [0.49, 0.79, 0.97, 1.07, 1.13]
    alle_in_readme("+0,55 / +0,94 / +1,20 / +1,37 / +1,48 / +1,55 %", "+0,49 / +0,79 / +0,97 / +1,07 / +1,13 %")


def test_bowl_sechzig_faelle():
    kz = D.zellen_kennzahlen()
    zellen = D.lade("bowl")["zellen"]
    assert (kz["zellen"], pct(kz["max"], 2), kz["sicher"], len(kz["ohne_unwucht"])) == (60, 1.81, 48, 12)
    assert all(cv <= 0.25 and B > 0 for cv, B, _ in kz["ohne_unwucht"])              # kleine Streuung mit Puffern
    assert (pct(kz["je"][(31, 1.0, 0)], 2), pct(kz["je"][(9, 1.0, 0)], 2)) == (1.11, 1.52)
    gitter = D.lade("bowl")["einstellungen"]["gitter"]
    am_rand = [(c["N"], c["cv"], c["B"]) for c in zellen if any(c[f]["a"] == max(gitter[f]) for f in gitter)]
    assert am_rand == [(5, 1.5, 0), (9, 1.5, 0)]
    alle_in_readme("höchstens +1,81 %", "in 48 Fällen", "in 12 Fällen", "N = 31 (+1,11 %) unter N = 9 (+1,52 %)", "In 2 der 60 Fälle (cv = 1,5, ohne Puffer)")


def test_ein_pufferplatz_gegen_die_bowl_formen():
    v = D.platz_gegen_bowl()
    assert (v["zellen"], v["platz_vorn"], v["bowl_vorn"]) == (20, 20, [])
    z = D.platz_zelle(31, 1.0)
    assert (pct(z["ein_platz"], 2), pct(D.zellen_kennzahlen()["je"][(31, 1.0, 0)], 2)) == (1.3, 1.11)
    zellen = {(c["N"], c["cv"]): D.gewaehlte_form(c) for c in D.lade("bowl")["zellen"] if c["B"] == 0}
    abstand = {(p["N"], p["cv"]): (p["ein_platz"] - zellen[(p["N"], p["cv"])]["gewinn"]) / math.hypot(p["ein_platz_se"], zellen[(p["N"], p["cv"])]["se"])
               for p in D.lade("bowl")["platz"]}
    knapp = min(abstand, key=abstand.get)
    assert knapp == (31, 1.5) and 2 < abstand[knapp] < 3
    assert (pct(D.platz_zelle(*knapp)["ein_platz"], 2), pct(zellen[knapp]["gewinn"], 2)) == (1.47, 1.37)
    alle_in_readme("in **allen 20 Fällen mehr**", "N = 31, cv = 1: +1,30 % gegen +1,11 %", "+1,47 % gegen +1,37 %, gut zwei Standardfehler")


def test_wahl_der_bowl_form_neue_werte():
    je = D.zellen_kennzahlen()["je"]
    assert [pct(je[k], 3) for k in ((5, 1.0, 0),)] == [1.207]
    assert [pct(je[k], 2) for k in ((5, 1.0, 3), (5, 1.5, 0), (5, 1.5, 1))] == [0.6, 1.29, 1.25]
    alle_in_readme("1,212 → 1,207 %", "+0,62 → +0,60 %", "+1,30 → +1,29 %", "+1,27 → +1,25 %")


def test_lange_linie():
    def beste(z):
        return D.gewaehlte_form(z)["gewinn"]

    werte = {z["cv"]: (pct(beste(z), 2), pct(z["ein_platz"], 2)) for z in D.lade("bowl")["lang"]}
    assert werte == {0.5: (0.47, 0.47), 1.0: (0.8, 0.62), 1.5: (1.03, 0.74)}
    doppelt = D.lade("bowl")["lang_doppelt"][0]
    assert doppelt["teile"] == 2 * D.lade("bowl")["lang"][1]["teile"]
    assert (pct(beste(doppelt), 2), pct(doppelt["ein_platz"], 2)) == (0.83, 0.63)
    for z in D.lade("bowl")["lang"][1:] + [doppelt]:                              # cv = 1 und 1,5: Bowl gesichert vorn
        assert beste(z) - z["ein_platz"] > 7 * math.hypot(D.gewaehlte_form(z)["se"], z["ein_platz_se"])
    alle_in_readme("+0,80 % gegen +0,62 %", "+1,03 % gegen +0,74 %", "bei cv = 0,5 liegen beide bei +0,47 %", "+0,83 % gegen +0,63 %")


# --- Handbeispiel -----------------------------------------------------------------------------------------------------------------------------

def test_handbeispiel():
    hand = E.handbeispiel()
    a = E.abstimmung(hand, C.HANDBEISPIEL_TAKT)
    assert hand.summe == 38 and a["opt"]["m"] == 4 and [a["regeln"][r]["m"] for r in S.REGELN] == [5, 5, 5] and a["opt"]["mengen"] == 32
    assert (E.taktrechnung(hand, 4)["opt"]["c"], E.taktrechnung(hand, 5)["opt"]["c"]) == (10, 8)
    assert (pct(S.bandwirkungsgrad(hand, 4, 10), 0), pct(S.bandwirkungsgrad(hand, 5, 10), 0)) == (95, 76)
    alle_in_readme("38 Minuten Arbeit, Takt 10", "Bandwirkungsgrad 95 % statt 76 %", "32 vorgängerabgeschlossene Mengen")


# --- Grenzen, die App und README nennen ----------------------------------------------------------------------------------------------------

def test_rechengrenzen_in_den_texten():
    import mtl_texts as T

    assert S.MENGEN_GRENZE == 400_000 and K.ZUSTANDS_GRENZE == 3_000
    assert "400.000" in T.ANNAHMEN and "3.000" in T.ANNAHMEN
    alle_in_readme("höchstens 400.000 Mengen", "höchstens 3.000 Zustände", "vorgerechnet bis 20.000")
    assert "bis 20.000 Zustände" in T.ANNAHMEN


def test_ohne_streuung_gibt_es_keinen_gewinn_durch_puffer():
    inst = E.instanz("zufall", 30, 0.5, "gleichverteilt", 2)
    w = E.hebel_werte(E.hebel(inst, 35, 0.0, 1))
    assert w["platz_best"] == w["platz_schlecht"] == w["je_uebergang"] == w["halbe_streuung"] == 0
    assert np.isclose(E.ausgeglichen(5, 0.0, 3, 1)["anteil"], 1.0)


# --- Brücke ---------------------------------------------------------------------------------------------------------------------------------

def test_bruecke_zahlen_der_readme():
    k = D.bruecke_kennzahlen()
    assert k["instanzen"] == 48
    inst = D.bruecke_instanzen()
    assert sum(i["klasse"] == "30 Schritte" for i in inst) == 24
    for zeile in bruecke_tabellenzeilen(k):
        alle_in_readme(zeile)
    positiv = sum(z["mittel"] > 0 for z in k["zellen"].values())
    alle_in_readme(f"In {positiv} von {len(k['zellen'])} Zellen ist das Mittel positiv")
    assert (positiv, len(k["zellen"])) == (9, 16)
    assert (pct(k["max_mittel"], 2), pct(k["min_mittel"], 2)) == (1.0, -7.67)
    nahe_null = []
    for (klasse, form, cv, B), z in k["zellen"].items():
        werte = [e["gewinn"] for i in inst if i["klasse"] == klasse for e in i["ergebnisse"] if (e["form"], e["cv"], e["B"]) == (form, cv, B)]
        if abs(np.mean(werte)) <= 2 * np.std(werte, ddof=1) / np.sqrt(len(werte)):
            nahe_null.append((klasse, form, cv, B, z["positiv"], pct(z["mittel"])))
    assert nahe_null == [("60 Schritte", "bowl0.1", 0.3, 0, 12, 0.0)]
    assert {i["m"] for i in inst} == {9, 10}
    alle_in_readme("12 von 24 Instanzen positiv", "9 oder 10 Stationen")
    formen = ("bowl0.1", "bowl0.2")
    gut = [k["zellen"][(kl, f, 1.0, 0)]["mittel"] for kl in k["klassen"] for f in formen]
    schlecht = [k["zellen"][(kl, f, 0.3, 1)]["mittel"] for kl in k["klassen"] for f in formen]
    assert (pct(min(gut)), pct(max(gut))) == (0.6, 1.0) and (pct(max(schlecht)), pct(min(schlecht))) == (-2.0, -7.7)
    bewiesen = {n: sum(i["zuordnungen"][n]["status"] == "OPTIMAL" for i in inst if i["klasse"] == "60 Schritte") for n in ("glatt", "bowl0.1", "bowl0.2")}
    assert bewiesen == {"glatt": 13, "bowl0.1": 5, "bowl0.2": 6}
    assert all(z["status"] == "OPTIMAL" for i in inst if i["klasse"] == "30 Schritte" for z in i["zuordnungen"].values())
    alle_in_readme("glatt in 13, a = 0,1 in 5, a = 0,2 in 6 von 24 Instanzen", "+0,6 bis +1,0 %", "−2,0 bis −7,7 %", "das größte ist +1,0 %, das kleinste −7,7 %")


def bruecke_tabellenzeilen(k):
    """Die Zeilen der README-Tabelle: je Klasse und Zielprofil das Mittel über 24 Instanzen für die vier Kombinationen aus cv und Plätzen."""
    def zahl(x):
        return ("+" if x > 0 else "−") + f"{abs(100 * x):.1f}".replace(".", ",") + " %"

    zeilen = []
    for klasse in k["klassen"]:
        for form, a in (("bowl0.1", "0,1"), ("bowl0.2", "0,2")):
            werte = [zahl(k["zellen"][(klasse, form, cv, B)]["mittel"]) for cv, B in ((1.0, 0), (1.0, 1), (0.3, 0), (0.3, 1))]
            ueber = f"{100 * k['zellen'][(klasse, form, 1.0, 0)]['ueberlast']:.1f}".replace(".", ",") + " %"
            zeilen.append(f"| {klasse}, a = {a} | " + " | ".join(werte) + f" | {ueber} |")
    return zeilen
