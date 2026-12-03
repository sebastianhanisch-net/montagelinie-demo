"""Vorgerechnete Messreihen (data/*.json): innere Stimmigkeit und Stichproben, neu gerechnet. Der volle Neulauf steht in tools/mtl_make_*.py --check."""

import math

import numpy as np
import pytest

import mtl_bowl as BW
import mtl_chain as K
import mtl_data as D
import mtl_line as L
import mtl_make_bowl as MBo
import mtl_make_bruecke as MB
import mtl_make_hebel as MH
import mtl_salbp as S


def test_salbp_zeilen_stichprobe_neu_gerechnet():
    zeilen = D.lade("salbp")["instanzen"]
    assert len(zeilen) == 432
    for z in zeilen[::17]:
        inst = S.erzeugen(z["n"], z["ordnung"], z["art"], z["seed"])
        c = S.takt_aus_stationszahl(inst, z["je"])
        assert (c, inst.summe, S.lb1(inst, c), S.lb2(inst, c)) == (z["c"], z["summe"], z["lb1"], z["lb2"])
        for r, station in S.alle_regeln(inst, c).items():
            assert max(station) + 1 == z[r]
        if z["bewiesen"] and z["n"] == 20:
            assert S.Mengen(inst).loese(c)[0] == z["opt"]


def test_salbp_zeilen_sind_in_sich_stimmig():
    for z in D.lade("salbp")["instanzen"]:
        if z["opt"] is None:
            assert not z["bewiesen"]
            continue
        assert z["opt"] >= max(z["lb1"], z["lb2"])
        assert z["opt"] <= min(z["positionsgewicht"], z["laengste"], z["nachfolger"], z["zufall100"])
        t = z.get("takt")
        if t:
            assert t["lb"] <= t["opt"] <= min(t[r] for r in S.REGELN)


def test_kennzahlen_zaehlen_von_hand():
    zeile = {"bewiesen": True, "opt": 4, "lb1": 3, "lb2": 4, "positionsgewicht": 5, "laengste": 4, "nachfolger": 5, "zufall100": 5, "n": 20, "je": 3.0,
             "quelle": "eigenes Verfahren", "cpsat_gleich_eigen": True, "takt": {"opt": 10, "lb": 8, "positionsgewicht": 11, "laengste": 10, "nachfolger": 12}}
    offen = dict(zeile, bewiesen=False, takt=None, quelle="CP-SAT", cpsat_gleich_eigen=False)
    k = D.salbp_kennzahlen([zeile, offen])
    assert (k["alle"], k["bewiesen"], k["unbewiesen"]) == (2, 1, 1)
    assert k["regeln"]["beste"] == {"optimal": 1, "anteil": 1.0, "mittel": 0.0, "max": 0}
    assert k["regeln"]["positionsgewicht"]["max"] == 1 and k["rpw_verfehlt_lb"] == 1 and k["rpw_verfehlt_trotzdem_optimal"] == 0
    assert (k["laengste_besser_pw"], k["laengste_schlechter_pw"]) == (1, 0)
    assert k["lb1_verteilung"] == {1: 1} and k["lb_trifft"] == 1 and k["lb1_trifft"] == 0
    assert k["je_n"][20] == {"instanzen": 1, "beste_optimal": 1, "zufall_besser": 0, "zufall_schlechter": 1}
    assert k["takt"]["instanzen"] == 1 and k["takt"]["ueber_lb_mittel"] == pytest.approx(0.25)
    assert k["takt"]["beste"] == {"mittel": 0.0, "max": 0.0, "optimal": 1}


def test_vorzeichentest_von_hand():
    assert D.vorzeichentest(0, 5) == pytest.approx(2 / 32)
    assert D.vorzeichentest(5, 0) == pytest.approx(2 / 32)
    assert D.vorzeichentest(3, 3) == 1.0
    assert D.vorzeichentest(1, 9) == pytest.approx(2 * 11 / 1024)


def test_eine_hebel_instanz_neu_gerechnet():
    alt = D.lade("hebel")["instanzen"]
    assert len(alt) == MH.INSTANZEN
    neu = MH.rechne_instanz(5)
    for k in ("seed", "c", "m", "cstern", "c_regel", "regel", "lasten_opt", "lasten_regel"):
        assert neu[k] == alt[5][k], k
    for x, y in zip(neu["je_cv"], alt[5]["je_cv"]):
        for k in ("anteil_ideal", "regel", "platz_best", "platz_schlecht", "je_uebergang", "halbe_streuung"):
            assert x[k] == pytest.approx(y[k], abs=1e-6), (x["cv"], k)


def test_exakte_bowl_zeilen_neu_gerechnet():
    for N, B in ((3, 0), (4, 1), (5, 0), (5, 1)):
        f = D.bowl_exakt(N, B)
        basis = K.durchsatz([1.0] * N, B)
        assert f["durchsatz"] == pytest.approx(basis, rel=1e-9)
        for i, wert in enumerate(f["ein_platz"]):
            puffer = [B] * (N - 1)
            puffer[i] += 1
            assert K.durchsatz([1.0] * N, puffer) / basis - 1 == pytest.approx(wert, abs=1e-9)
        m = np.array(f["optimum"]["mittel"])
        assert m.sum() == pytest.approx(N) and np.allclose(m, m[::-1], atol=1e-6)
        assert K.durchsatz(m, B) / basis - 1 == pytest.approx(f["optimum"]["gewinn"], abs=1e-7)
        beste_form = max(v for form in BW.FORMEN for _, v in f["kurven"][form])
        assert f["optimum"]["gewinn"] >= beste_form - 1e-9
    assert D.bowl_exakt(8, 1) is None and D.bowl_exakt(9, 0) is None


def test_bowl_zellen_sind_vollstaendig_und_stimmig():
    daten = D.lade("bowl")
    assert len(daten["zellen"]) == 60 and len(daten["platz"]) == 20 and len(daten["lang"]) == 3
    for c in daten["zellen"]:
        for form in BW.FORMEN:
            assert c[form]["a"] >= 0 and c[form]["se"] >= 0 and -0.01 < c[form]["gewinn"] < 0.05
    for c in daten["zellen"] + daten["lang"] + daten["lang_doppelt"]:                 # die Form kommt aus den Werten des Auswahlsatzes
        assert c["form"] == max(BW.FORMEN, key=lambda f: c[f]["wahl"])
    kz = D.zellen_kennzahlen()
    assert kz["zellen"] == 60 and kz["max"] == max(kz["je"].values())
    for c in daten["zellen"]:
        assert kz["je"][(c["N"], c["cv"], c["B"])] == c[c["form"]]["gewinn"]
    assert D.platz_zelle(5, 1.0)["N"] == 5 and D.platz_zelle(7, 1.0) is None
    assert D.lang_zelle(1.0)["N"] == 61 and D.lang_zelle(0.1) is None


def test_form_wird_auf_dem_auswahlsatz_gewaehlt_nicht_auf_dem_pruefsatz(monkeypatch):
    """Attrappe: Auswahlsatz bevorzugt "enden", Prüfsatz "gekruemmt". Berichtet werden muss der Prüfwert von "enden"."""
    gewinn = {MBo.SEED_AUSWAHL: {"gekruemmt": 0.01, "enden": 0.02}, MBo.SEED_PRUEFUNG: {"gekruemmt": 0.03, "enden": -0.005}}

    def durchsatz(satz, puffer, vorlauf, faktoren=None):
        werte = np.ones(len(puffer))
        for i, m in enumerate(faktoren if faktoren is not None else []):
            if not np.allclose(m, 1.0):
                werte[i] += gewinn[satz]["enden" if math.isclose(m[1], m[2]) else "gekruemmt"]
        return np.repeat(werte[:, None], 4, axis=1)

    monkeypatch.setattr(MBo, "zeiten", lambda N, cv, satz, teile, wdh: satz)
    monkeypatch.setattr(MBo.L, "durchsatz", durchsatz)
    for rec in MBo.zellen_fuer(5, 1.0) + [MBo.platz_zelle(5, 1.0, 10, 2, 4, MBo.LANG_GITTER)]:
        assert rec["form"] == "enden"
        assert D.gewaehlte_form(rec)["gewinn"] == pytest.approx(-0.005)
        assert rec["gekruemmt"]["gewinn"] == pytest.approx(0.03)


def test_bruecke_stichprobe_zulaessig_und_neu_simuliert():
    instanzen = D.bruecke_instanzen()
    assert len(instanzen) == 48 and sorted({i["klasse"] for i in instanzen}) == ["30 Schritte", "60 Schritte"]
    for rec in instanzen:
        inst = S.Instanz(tuple(rec["t"]), tuple(tuple(p) for p in rec["pred"]))
        assert S.erzeugen(rec["n"], 0.5, "gleichverteilt", rec["seed"]) == inst
        for name, z in rec["zuordnungen"].items():
            deckel = rec["cstern"] if name == "glatt" else math.floor(1.3 * rec["cstern"])
            assert S.pruefe_zuordnung(inst, z["station"], deckel) == []
            assert max(z["station"]) + 1 == rec["m"] and S.lasten(inst, z["station"]) == z["lasten"]
    for rec in (instanzen[0], instanzen[30]):
        for alt, neu in zip(rec["ergebnisse"], MB.simuliere(rec)):
            assert neu["gewinn"] == pytest.approx(alt["gewinn"], abs=1e-6)


def test_bruecke_kleinster_takt_und_stationszahl_ohne_loeser_nachgerechnet():
    for rec in D.bruecke_instanzen()[:6]:
        inst = S.Instanz(tuple(rec["t"]), tuple(tuple(p) for p in rec["pred"]))
        mengen = S.Mengen(inst)
        assert mengen.loese(rec["c"])[0] == rec["m"] and mengen.kleinster_takt(rec["m"])[0] == rec["cstern"]


def test_bruecken_zellen_aus_den_instanzen_gezaehlt():
    k = D.bruecke_kennzahlen()
    assert k["instanzen"] == 48 and len(k["zellen"]) == 2 * 2 * 2 * 2
    z = k["zellen"][("30 Schritte", "bowl0.1", 1.0, 0)]
    werte = [e["gewinn"] for i in D.bruecke_instanzen() if i["klasse"] == "30 Schritte" for e in i["ergebnisse"]
             if (e["form"], e["cv"], e["B"]) == ("bowl0.1", 1.0, 0)]
    assert z["n"] == 24 and z["mittel"] == pytest.approx(np.mean(werte)) and z["positiv"] == sum(w > 0 for w in werte)


def test_gemeinsame_zufallszahlen_der_bruecke_sind_je_instanz_verschieden():
    a = L.einheitszeiten(8000, (30, 20, 2), 1.0)
    b = L.einheitszeiten(8001, (30, 20, 2), 1.0)
    assert not np.allclose(a, b)
