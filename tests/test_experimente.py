"""Die Experimente (mtl_experimente) und die Bowl-Verteilungen (mtl_bowl): Rechenwege, Zweige, Randfälle und das Verhalten an den Reglergrenzen."""

import numpy as np
import pytest

import mtl_bowl as BW
import mtl_chain as K
import mtl_constants as C
import mtl_experimente as E
import mtl_line as L
import mtl_salbp as S


# --- Bowl-Formen ----------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("N", [3, 5, 9, 15, 61])
@pytest.mark.parametrize("form", BW.FORMEN)
def test_bowl_formen_haben_die_summe_n_sind_symmetrisch_und_bei_null_ausgeglichen(N, form):
    for a in C.UNWUCHT_GITTER:
        m = BW.mittel(N, a, form)
        assert m.sum() == pytest.approx(N) and np.allclose(m, m[::-1]) and m.min() > 0
    assert np.allclose(BW.mittel(N, 0, form), 1)
    schwer = BW.mittel(N, 0.2, form)
    assert schwer[0] > 1 > schwer[N // 2]


def test_bowl_formen_von_hand_und_abgelehnte_unwucht():
    assert BW.mittel(3, 0.3, "gekruemmt").tolist() == pytest.approx([1.1, 0.8, 1.1])
    assert BW.mittel(4, 0.2, "enden").tolist() == pytest.approx([1.2, 0.8, 0.8, 1.2])
    assert BW.mittel(2, 0.3, "enden").tolist() == [1, 1]
    with pytest.raises(ValueError):
        BW.mittel(3, 0.6, "enden")
    with pytest.raises(ValueError):
        BW.mittel(3, 2.0, "gekruemmt")
    with pytest.raises(ValueError):
        BW.mittel(3, 0.1, "unbekannt")
    s = BW.symmetrisches_mittel(5, [0.1, -0.2])
    assert s.sum() == pytest.approx(5) and np.allclose(s, s[::-1])


# --- Experimente 1 bis 3 -------------------------------------------------------------------------------------------------------------------

def test_abstimmung_und_taktrechnung_im_handbeispiel(hand):
    a = E.abstimmung(hand, 10)
    assert a["opt"]["m"] == 4 and a["opt"]["mengen"] == 32 and a["opt"]["fehler"] == []
    assert [a["regeln"][r]["m"] for r in S.REGELN] == [5, 5, 5]
    assert a["beste_regel"] == "positionsgewicht" and a["lb1"] == 4
    t = E.taktrechnung(hand, 4)
    assert t["opt"]["c"] == 10 and t["lb"] == 10
    assert E.taktrechnung(hand, 5)["opt"]["c"] == 8
    assert E.taktrechnung(hand, 0)["m"] == 1 and E.taktrechnung(hand, 99)["m"] == 8


def test_zu_grosse_instanz_meldet_kein_optimum(monkeypatch):
    def zu_gross(*a, **k):
        raise S.ZuGross("zu viele")

    monkeypatch.setattr(S, "Mengen", zu_gross)
    inst = S.erzeugen(12, 0.5, "gleichverteilt", 1)
    assert E.abstimmung(inst, 30)["opt"] is None
    assert E.taktrechnung(inst, 3)["opt"] is None


def test_ausgeglichene_linie_nennt_den_exakten_wert_nur_bei_exponentiellen_zeiten_und_kleiner_kette():
    e = E.ausgeglichen(3, 1.0, 0, 1)
    assert e["exakt"] == pytest.approx(22 / 39) and e["anteil"] == pytest.approx(22 / 39, abs=0.01)
    assert E.ausgeglichen(3, 0.5, 0, 1)["exakt"] is None
    assert E.ausgeglichen(15, 1.0, 3, 1)["exakt"] is None
    fest = E.ausgeglichen(5, 0.0, 0, 1)
    assert fest["anteil"] == pytest.approx(1.0) and fest["se"] == pytest.approx(0.0)
    assert e["zeitanteile"].sum(axis=1) == pytest.approx(1.0)
    assert e["verlauf"]["beginn"].shape == (3, C.ZEITSTRAHL_TEILE)


def test_jeder_regler_der_linie_aendert_das_ergebnis():
    basis = E.ausgeglichen(5, 1.0, 0, 1)["anteil"]
    assert E.ausgeglichen(6, 1.0, 0, 1)["anteil"] < basis
    assert E.ausgeglichen(5, 0.5, 0, 1)["anteil"] > basis
    assert E.ausgeglichen(5, 1.0, 1, 1)["anteil"] > basis
    assert E.ausgeglichen(5, 1.0, 0, 2)["anteil"] != basis


# --- Experiment 4 ----------------------------------------------------------------------------------------------------------------------------

def test_hebel_ohne_streuung_zaehlt_nur_die_hoechste_stationslast(hand):
    h = E.hebel(hand, 10, 0.0, 1)
    assert (h["m"], h["cstern"]) == (4, 10)
    assert h["anteil_ideal"] == 1.0
    assert E.hebel_werte(h)["platz_best"] == 0 and E.hebel_werte(h)["je_uebergang"] == 0 and E.hebel_werte(h)["halbe_streuung"] == 0
    assert h["regel_aenderung"][0] == pytest.approx(max(h["lasten_opt"]) / max(h["lasten_regel"]) - 1)


def test_hebel_mit_streuung_alle_aenderungen_gegen_dieselbe_linie(hand):
    h = E.hebel(hand, 10, 1.0, 3)
    w = E.hebel_werte(h)
    assert len(h["stellen"]) == h["m"] - 1
    assert w["platz_best"] == h["stellen"][h["platz_best"][1] - 1] and w["platz_schlecht"] == h["stellen"][h["platz_schlecht"][1] - 1]
    assert w["je_uebergang"] > w["platz_best"] > 0
    assert w["halbe_streuung"] > 0
    assert 0 < h["anteil_ideal"] < 1
    assert E.hebel_werte(E.hebel(hand, 10, 0.3, 3)) != w


def test_hebel_mit_einer_station_hat_keine_pufferstellen():
    inst = S.Instanz((3, 4), ((), (0,)))
    h = E.hebel(inst, 20, 1.0, 1)
    assert h["m"] == 1 and h["stellen"] == [] and h["platz_best"] == (0.0, 0) and h["je_uebergang"] == (0.0, 0.0)
    assert E.hebel(inst, 20, 0.0, 1)["platz_schlecht"] == (0.0, 0)


def test_stationszeiten_sind_die_summe_der_schrittzeiten(hand):
    G = np.ones((8, 2, 3))
    station = S.Mengen(hand).loese(10)[1]
    z = E.stationszeiten(hand, station, G)
    assert [z[k, 0, 0] for k in range(4)] == S.lasten(hand, station)


# --- Experiment 5 ----------------------------------------------------------------------------------------------------------------------------

def test_bowl_fall_nimmt_die_exakten_werte_nur_wo_sie_gerechnet_wurden():
    exakt = E.bowl_fall(5, 1.0, 0, 1)
    assert exakt["exakt"] and exakt["art"] == "exakt, vorgerechnet" and exakt["optimum"]
    assert exakt["ein_platz"] == pytest.approx(0.0686, abs=0.0001)
    for N, cv, B in ((5, 0.5, 0), (5, 1.0, 3), (8, 1.0, 1), (9, 1.0, 0)):
        b = E.bowl_fall(N, cv, B, 1)
        assert not b["exakt"] and b["art"] == "simuliert" and b["optimum"] is None


def test_exakte_bowl_kurve_gleich_neu_gerechneter_kette():
    b = E.bowl_fall(4, 1.0, 0, 1)
    basis = K.durchsatz([1.0] * 4, 0)
    for form in BW.FORMEN:
        for a, rel in b["kurven"][form]:
            assert K.durchsatz(BW.mittel(4, a, form), 0) / basis - 1 == pytest.approx(rel, abs=1e-9)


def test_simulierte_bowl_liegt_nahe_am_exakten_wert_und_die_regler_wirken():
    s = E.bowl_simulation(5, 1.0, 0, 1)
    assert s["ein_platz"] == pytest.approx(0.0686, abs=0.006)
    assert s["je_uebergang"] == pytest.approx(0.2507, abs=0.01)
    assert max(s["beste"][f]["gewinn"] for f in BW.FORMEN) == pytest.approx(0.012, abs=0.006)
    assert [p[0] for p in s["kurven"]["gekruemmt"]] == list(C.UNWUCHT_GITTER)
    assert s["kurven"]["gekruemmt"][C.UNWUCHT_GITTER.index(0.0)][1] == pytest.approx(0.0, abs=1e-12)
    assert E.bowl_simulation(5, 0.5, 0, 1)["ein_platz"] != s["ein_platz"]
    assert E.bowl_simulation(5, 1.0, 1, 1)["ein_platz"] != s["ein_platz"]
    # zu viel Unwucht kostet
    assert s["kurven"]["enden"][-1][1] < 0


def test_bowl_simulation_waehlt_auf_der_ersten_haelfte_und_gibt_standardfehler_fuer_den_vergleich():
    b = E.bowl_simulation(5, 0.5, 0, 3, teile=800, vorlauf=200, wdh=8)
    assert b["beste_form"] in BW.FORMEN
    assert b["ein_platz_se"] > 0 and b["diff_se"] > 0
    assert E.bowl_fall(5, 1.0, 0, 1)["diff_se"] == 0.0                       # exakte Werte haben keine Streuung


def test_hebel_liefert_gepaarte_standardfehler_der_unterschiede(hand):
    h = E.hebel(hand, 10, 1.0, 3)
    assert set(h["differenz_se"]) == {"halbe_streuung|je_uebergang", "halbe_streuung|platz_best", "je_uebergang|platz_best"}
    assert all(v > 0 for v in h["differenz_se"].values())
    assert E.hebel(hand, 10, 0.0, 3)["differenz_se"] == {}


def test_ordnungsstaerke_02_kann_bei_30_schritten_die_grenze_ueberschreiten():
    def zu_gross(seed):
        try:
            S.Mengen(S.erzeugen(30, 0.2, "gleichverteilt", seed))
        except S.ZuGross:
            return True
        return False

    assert any(zu_gross(seed) for seed in range(80))


def test_gemeinsame_zufallszahlen_machen_den_vergleich_mit_sich_selbst_zu_null():
    S_ = L.einheitszeiten(4, (4, 500, 3), 1.0)
    x = L.durchsatz(S_, np.zeros((2, 3), int), 50, np.ones((2, 4)))
    assert (x[0] == x[1]).all()


# --- Grenzen der Regler --------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("n, ordnung", [(C.SCHRITTE_MAX, 0.3), (C.ORDNUNG_KLEINE_N, 0.2), (C.SCHRITTE_MIN, 0.8)])
def test_groesste_instanzen_der_regler_bleiben_unter_der_grenze(n, ordnung):
    for art in ("gleichverteilt", "zweigipflig"):
        for seed in range(8):
            inst = S.erzeugen(n, ordnung, art, seed)
            assert S.Mengen(inst).zahl <= S.MENGEN_GRENZE


def test_groesste_linie_und_groesster_hebelfall_rechnen():
    e = E.ausgeglichen(C.LINIE_N_MAX, 1.5, 3, 1)
    assert 0 < e["anteil"] < 1
    inst = S.erzeugen(C.SCHRITTE_MAX, 0.3, "gleichverteilt", 1)
    h = E.hebel(inst, max(C.TAKT_MIN, inst.tmax), 1.0, 1)
    assert len(h["stellen"]) == h["m"] - 1


def test_pufferstelle_wird_auf_eigenem_satz_gewaehlt():
    """Die Stelle kommt aus dem Auswahlsatz, ihr Wert aus den Prüfläufen (nicht das Maximum der Prüfwerte)."""
    inst = E.instanz("zufall", 20, 0.5, "gleichverteilt", 1)
    c, seed, teile, vorlauf, wdh = max(C.TAKT_MIN, inst.tmax), 4, 400, 100, 6
    h = E.hebel(inst, c, 1.0, seed, teile, vorlauf, wdh)
    N = len(h["lasten_opt"])
    assert N > 2
    G = L.einheitszeiten(seed, (inst.n, teile, wdh), 1.0, zweck=L.STROM_AUSWAHL)
    assert not np.array_equal(G, L.einheitszeiten(seed, (inst.n, teile, wdh), 1.0))
    x = L.durchsatz(E.stationszeiten(inst, h["opt"], G), np.vstack([np.zeros((1, N - 1), int), L.ein_platz(N)]), vorlauf)
    mittel = (x[1:] / x[0] - 1).mean(axis=1)
    assert h["platz_best"] == (h["stellen"][int(np.argmax(mittel))], int(np.argmax(mittel)) + 1)
    assert h["platz_schlecht"] == (h["stellen"][int(np.argmin(mittel))], int(np.argmin(mittel)) + 1)
