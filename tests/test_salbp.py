"""Abstimmung (mtl_salbp): Handbeispiel von Hand, Prüfer, Schranken, Randfälle und Eigenschaften."""

import random

import pytest

import mtl_constants as C
import mtl_experimente as E
import mtl_salbp as S


def nach_stationen(station):
    """Stationen als Mengen von Schrittnummern ab 1 (wie in der Handrechnung)."""
    return [{j + 1 for j, k in enumerate(station) if k == s} for s in range(max(station) + 1)]


def zufallsinstanz(rng, n, p=0.3, tmax=9):
    t = tuple(rng.randint(1, tmax) for _ in range(n))
    return S.Instanz(t, tuple(tuple(i for i in range(j) if rng.random() < p) for j in range(n)))


# --- Handbeispiel (8 Schritte, Takt 10) -----------------------------------------------------------------------------------------------------

def test_positionsgewichte_und_vorrang_im_handbeispiel(hand):
    assert hand.summe == 38
    assert S.positionsgewichte(hand) == [28, 27, 11, 17, 5, 3, 4, 7]
    assert S.ordnungsstaerke(hand) == pytest.approx(len([1 for m in S.alle_vorgaenger(hand) for i in range(8) if m >> i & 1]) / 28)


def test_die_drei_regeln_brauchen_im_handbeispiel_fuenf_stationen(hand):
    z = S.alle_regeln(hand, 10)
    assert nach_stationen(z["positionsgewicht"]) == [{1, 2}, {4}, {3, 5}, {6, 8}, {7}]
    assert nach_stationen(z["laengste"]) == [{2, 5}, {1, 4}, {8}, {3, 7}, {6}]
    assert max(z["nachfolger"]) + 1 == 5
    assert S.lasten(hand, z["positionsgewicht"]) == [8, 7, 9, 10, 4]


def test_exaktes_verfahren_findet_vier_stationen_und_die_kleinsten_takte(hand):
    mengen = S.Mengen(hand)
    assert mengen.zahl == 32
    m, station = mengen.loese(10)
    assert m == 4
    assert S.pruefe_zuordnung(hand, station, 10) == []
    assert mengen.kleinster_takt(4)[0] == 10
    assert mengen.kleinster_takt(5)[0] == 8
    assert S.lb1(hand, 10) == 4
    assert S.bandwirkungsgrad(hand, 4, 10) == pytest.approx(0.95)
    assert S.bandwirkungsgrad(hand, 5, 10) == pytest.approx(0.76)


def test_drei_sechser_bei_takt_zehn_brauchen_drei_stationen_obwohl_lb1_zwei_ist():
    inst = S.Instanz((6, 6, 6), ((), (), ()))
    assert (S.lb1(inst, 10), S.lb2(inst, 10)) == (2, 3)
    assert S.Mengen(inst).loese(10)[0] == 3


# --- Prüfer --------------------------------------------------------------------------------------------------------------------------------

def test_pruefer_meldet_vorrang_takt_und_fehlende_schritte(hand):
    gut = S.Mengen(hand).loese(10)[1]
    assert S.pruefe_zuordnung(hand, gut, 10) == []
    assert any("Takt" in f for f in S.pruefe_zuordnung(hand, gut, 9))
    falsch = list(gut)
    falsch[0] = max(gut) + 0
    falsch[2] = 0
    assert any("Vorrang" in f for f in S.pruefe_zuordnung(hand, falsch, 38))
    assert S.pruefe_zuordnung(hand, gut[:-1], 10)
    assert S.pruefe_zuordnung(hand, [-1] + gut[1:], 10)


# --- Randfälle ------------------------------------------------------------------------------------------------------------------------------

def test_ein_und_zwei_schritte():
    ein = S.Instanz((5,), ((),))
    assert S.Mengen(ein).loese(5) == (1, [0])
    zwei = S.Instanz((5, 5), ((), (0,)))
    assert S.Mengen(zwei).loese(10)[0] == 1
    assert S.Mengen(zwei).loese(9)[0] == 2
    assert S.Mengen(zwei).kleinster_takt(1)[0] == 10
    assert S.Mengen(zwei).kleinster_takt(2)[0] == 5


def test_schritt_so_lang_wie_der_takt_und_laenger(hand):
    inst = S.Instanz((7, 3), ((), ()))
    assert S.Mengen(inst).loese(7)[0] == 2
    with pytest.raises(ValueError, match="länger als der Takt"):
        S.Mengen(inst).loese(6)
    with pytest.raises(ValueError, match="länger als der Takt"):
        S.alle_regeln(inst, 6)
    a = E.abstimmung(hand, 6)
    assert not a["loesbar"] and a["tmax"] == 7 and "regeln" not in a


def test_gleichstand_entscheidet_zuerst_die_zweite_groesse_dann_die_kleinere_nummer():
    inst = S.Instanz((4, 4, 4), ((), (), ()))
    for regel in S.REGELN:
        assert S.regel_zuordnung(inst, 4, regel) == [0, 1, 2]


def test_zustandsgrenze_meldet_zugross():
    frei = S.Instanz(tuple([1] * 12), tuple(() for _ in range(12)))
    with pytest.raises(S.ZuGross):
        S.Mengen(frei, grenze=1000)
    assert S.Mengen(frei, grenze=4096).zahl == 4096
    with pytest.raises(S.ZuGross):
        S.Mengen(S.Instanz(tuple([1] * 63), tuple((i - 1,) if i else () for i in range(63))))


def test_glaetten_verlangt_eine_moegliche_stationszahl_und_nutzt_genau_m_stationen(hand):
    mengen = S.Mengen(hand)
    z = mengen.glaetten(4, 10)
    assert max(z) + 1 == 4 and S.pruefe_zuordnung(hand, z, 10) == []
    assert sum(x * x for x in S.lasten(hand, z)) == 10**2 + 10**2 + 8**2 + 10**2
    with pytest.raises(ValueError):
        mengen.glaetten(3, 10)
    with pytest.raises(ValueError):
        mengen.glaetten(4, 6)


def test_eine_regel_darf_beim_kleinsten_takt_weniger_stationen_nutzen_als_erlaubt():
    inst = S.Instanz((9, 1, 1), ((), (0,), (1,)))
    c, z, _ = S.regel_beste_zuordnung(inst, 3)
    assert c == 9 and max(z) + 1 < 3


# --- Erzeugung ------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("ordnung", [0.2, 0.5, 0.8])
def test_erzeugte_instanzen_treffen_die_ordnungsstaerke_und_sind_wiederholbar(ordnung):
    werte = []
    for seed in range(10):
        inst = S.erzeugen(40, ordnung, "gleichverteilt", seed)
        assert inst == S.erzeugen(40, ordnung, "gleichverteilt", seed)
        assert 1 <= min(inst.t) and inst.tmax <= 20
        assert all(i < j for i, j in inst.kanten())
        werte.append(S.ordnungsstaerke(inst))
    assert sum(werte) / len(werte) == pytest.approx(ordnung, abs=0.03)


def test_zweigipflige_zeiten_haben_nur_kurze_und_lange_schritte():
    t = [x for seed in range(20) for x in S.erzeugen(30, 0.5, "zweigipflig", seed).t]
    assert all(1 <= x <= 4 or 13 <= x <= 20 for x in t)
    assert 0.35 < sum(x <= 4 for x in t) / len(t) < 0.65
    with pytest.raises(ValueError):
        S.erzeugen(10, 0.5, "unbekannt", 1)


# --- Eigenschaften -------------------------------------------------------------------------------------------------------------------------

def test_eigenschaften_des_optimums_auf_zufallsinstanzen():
    rng = random.Random(1)
    for _ in range(60):
        inst = zufallsinstanz(rng, rng.randint(3, 10))
        c = rng.randint(inst.tmax, inst.tmax + 8)
        mengen = S.Mengen(inst)
        m = mengen.loese(c)[0]
        assert m >= max(S.lb1(inst, c), S.lb2(inst, c))
        assert all(max(z) + 1 >= m for z in S.alle_regeln(inst, c).values())
        # nicht steigend im Takt
        assert mengen.loese(c + 1)[0] <= m
        # eine zusätzliche Vorrangbeziehung senkt das Optimum nie
        j = rng.randrange(1, inst.n)
        i = rng.randrange(j)
        pred = list(inst.pred)
        pred[j] = tuple(sorted(set(pred[j]) | {i}))
        assert S.Mengen(S.Instanz(inst.t, tuple(pred))).loese(c)[0] >= m
        # Zeiten und Takt gleich skaliert: unverändert
        k = rng.randint(2, 5)
        assert S.Mengen(S.Instanz(tuple(k * x for x in inst.t), inst.pred)).loese(k * c)[0] == m


def test_umbenennen_der_schritte_aendert_das_optimum_nicht():
    rng = random.Random(2)
    for _ in range(40):
        inst = zufallsinstanz(rng, rng.randint(4, 10))
        fertig, folge = set(), []
        while len(folge) < inst.n:                      # zufällige andere vorrangtreue Reihenfolge
            j = rng.choice([x for x in range(inst.n) if x not in fertig and set(inst.pred[x]) <= fertig])
            folge.append(j)
            fertig.add(j)
        neu = {alt: k for k, alt in enumerate(folge)}
        anders = S.Instanz(tuple(inst.t[a] for a in folge), tuple(tuple(sorted(neu[i] for i in inst.pred[a])) for a in folge))
        c = inst.tmax + 3
        assert S.Mengen(anders).loese(c)[0] == S.Mengen(inst).loese(c)[0]


def test_nicht_topologische_nummerierung_wird_abgelehnt():
    with pytest.raises(ValueError, match="topologisch"):
        S.alle_vorgaenger(S.Instanz((1, 1), ((1,), ())))


def test_takt_der_messreihe_ist_nie_kuerzer_als_der_laengste_schritt():
    inst = S.Instanz((20, 1, 1, 1), ((), (), (), ()))
    assert S.takt_aus_stationszahl(inst, 1.0) == 20
    assert C.HANDBEISPIEL_TAKT == 10
