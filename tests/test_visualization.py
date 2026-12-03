"""Abbildungen: Achsen fest, Zahl der Elemente, Zeichnung des Vorranggraphen ohne folgende Kanten."""

import random

import numpy as np

import mtl_bowl as BW
import mtl_experimente as E
import mtl_salbp as S
import mtl_visualization as G


def achsen_fest(fig):
    return all(a.fixedrange for a in list(fig.select_xaxes()) + list(fig.select_yaxes()))


def erreichbar(n, kanten):
    wege = {(i, j) for i, j in kanten}
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if (i, k) in wege and (k, j) in wege:
                    wege.add((i, j))
    return wege


def test_direkte_kanten_haben_dieselbe_erreichbarkeit_und_keine_ueberfluessige():
    rng = random.Random(3)
    for _ in range(40):
        n = rng.randint(2, 9)
        inst = S.Instanz((1,) * n, tuple(tuple(i for i in range(j) if rng.random() < 0.4) for j in range(n)))
        kurz = G.direkte_kanten(inst)
        assert erreichbar(n, kurz) == erreichbar(n, inst.kanten())
        for kante in kurz:
            assert kante not in erreichbar(n, [k for k in kurz if k != kante])


def test_lage_legt_nachfolger_weiter_rechts_und_keine_zwei_knoten_aufeinander(hand):
    pos = G.lage(hand)
    assert len(set(pos)) == hand.n
    assert all(pos[i][0] < pos[j][0] for i, j in hand.kanten())


def test_abbildungen_des_ersten_reiters(hand):
    station = S.Mengen(hand).loese(10)[1]
    fig = G.build_lasten(hand, [("exakt", station, 10), ("Regel", S.regel_zuordnung(hand, 10, "laengste"), 10)])
    assert len(fig.data) == 2 and achsen_fest(fig)
    assert sum(fig.data[0].y) == hand.summe
    assert max(b + h for b, h in zip(fig.data[0].base, fig.data[0].y)) == 10
    fig = G.build_vorrang(hand, station)
    assert len(fig.data[1].x) == 8 and achsen_fest(fig)
    assert achsen_fest(G.build_takte(["exakt", "a"], [10, 12], 10))


def test_abbildungen_der_linie():
    e = E.ausgeglichen(4, 1.0, 1, 1)
    fig = G.build_zeitstrahl(e["verlauf"])
    assert {t.name for t in fig.data} == {"wartet", "arbeitet", "blockiert"} and achsen_fest(fig)
    assert achsen_fest(G.build_anteile(e["zeitanteile"]))
    fig = G.build_hebel(["a", "b"], [0.1, -0.02], [0.001, 0.0], 1)
    assert list(fig.data[0].x) == [10.0, -2.0] and achsen_fest(fig)


def test_abbildungen_der_bowl_ansicht():
    assert achsen_fest(G.build_profil(BW.mittel(5, 0.2, "gekruemmt")))
    b = E.bowl_fall(5, 1.0, 0, 1)
    fig = G.build_kurven(b["kurven"], BW.FORM_NAMEN, b["ein_platz"], 0.15)
    assert len(fig.data) == 2 and fig.data[0].error_y.array is None and achsen_fest(fig)
    s = E.bowl_simulation(4, 0.5, 0, 1, teile=400, vorlauf=100, wdh=6)
    assert G.build_kurven(s["kurven"], BW.FORM_NAMEN, s["ein_platz"], 0.0).data[0].error_y.array is not None
    fig = G.build_bruecke([30, 29], [35, 24], 30)
    assert achsen_fest(fig) and np.allclose(fig.data[1].y, [35, 24])
