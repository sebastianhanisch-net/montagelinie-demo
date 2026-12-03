"""Orakel der Abstimmung auf anderem Rechenweg aus den Annahmen: Aufzählung aller vorrangtreuen Reihenfolgen und aller Zuordnungen, ein zweites
Programm für die drei Regeln und OR-Tools CP-SAT (nur in den Tests)."""

import itertools
import random

import pytest

import mtl_salbp as S


def zufallsinstanz(rng, n, p, tmax=9):
    t = tuple(rng.randint(1, tmax) for _ in range(n))
    return S.Instanz(t, tuple(tuple(i for i in range(j) if rng.random() < p) for j in range(n)))


def reihenfolgen(inst):
    def weiter(folge, offen):
        if not offen:
            yield folge
            return
        for j in sorted(offen):
            if not set(inst.pred[j]) & offen:
                yield from weiter(folge + [j], offen - {j})

    yield from weiter([], set(range(inst.n)))


def naechstpassend(inst, folge, c):
    k, last, station = 0, 0, [0] * inst.n
    for j in folge:
        if last + inst.t[j] > c:
            k, last = k + 1, 0
        station[j] = k
        last += inst.t[j]
    return k + 1, station


def zuordnungen(inst, c, m):
    """Alle zulässigen Zuordnungen auf Stationen 0..m-1 (auch leere Stationen)."""
    for station in itertools.product(range(m), repeat=inst.n):
        if any(station[i] > station[j] for j in range(inst.n) for i in inst.pred[j]):
            continue
        lasten = [0] * m
        for j, k in enumerate(station):
            lasten[k] += inst.t[j]
        if max(lasten) <= c:
            yield station, lasten


def test_exaktes_verfahren_gleich_aufzaehlung_aller_reihenfolgen():
    rng = random.Random(11)
    for _ in range(200):
        inst = zufallsinstanz(rng, rng.randint(2, 8), rng.choice([0.15, 0.35, 0.6]))
        c = rng.randint(inst.tmax, inst.tmax + 10)
        erwartet = min(naechstpassend(inst, f, c)[0] for f in reihenfolgen(inst))
        m, station = S.Mengen(inst).loese(c)
        assert m == erwartet, (inst, c)
        assert S.pruefe_zuordnung(inst, station, c) == []


def test_exaktes_verfahren_gleich_aufzaehlung_aller_zuordnungen_und_glaetten_gleich_kleinster_quadratsumme():
    rng = random.Random(12)
    for _ in range(60):
        inst = zufallsinstanz(rng, rng.randint(3, 7), rng.choice([0.2, 0.5]))
        c = rng.randint(inst.tmax, inst.tmax + 6)
        mengen = S.Mengen(inst)
        m = mengen.loese(c)[0]
        assert any(True for _ in zuordnungen(inst, c, m))
        if m > 1:
            assert not any(True for _ in zuordnungen(inst, c, m - 1))
        beste = min(sum(x * x for x in lasten) for station, lasten in zuordnungen(inst, c, m) if len(set(station)) == m)
        z = mengen.glaetten(m, c)
        assert S.pruefe_zuordnung(inst, z, c) == []
        assert sorted(set(z)) == list(range(m))
        assert sum(x * x for x in S.lasten(inst, z)) == beste, (inst, c, m)


def test_kleinster_takt_gleich_linearer_suche_ueber_alle_reihenfolgen():
    rng = random.Random(13)
    for _ in range(80):
        inst = zufallsinstanz(rng, rng.randint(2, 7), 0.3)
        m = rng.randint(1, inst.n)
        folgen = list(reihenfolgen(inst))
        erwartet = next(c for c in range(inst.tmax, inst.summe + 1) if min(naechstpassend(inst, f, c)[0] for f in folgen) <= m)
        c, station = S.Mengen(inst).kleinster_takt(m)
        assert c == erwartet
        assert S.pruefe_zuordnung(inst, station, c) == [] and max(station) + 1 <= m


# --- zweites Programm für die Regeln -------------------------------------------------------------------------------------------------------

def zweite_regel(inst, c, regel):
    nachfolger = {j: set() for j in range(inst.n)}

    def sammle(i):
        for j in range(inst.n):
            if i in inst.pred[j] and j not in nachfolger[i]:
                sammle(j)
                nachfolger[i] |= {j} | nachfolger[j]

    for i in range(inst.n):
        sammle(i)
    gewicht = {j: inst.t[j] + sum(inst.t[k] for k in nachfolger[j]) for j in range(inst.n)}
    rang = {
        "positionsgewicht": lambda j: (-gewicht[j], -inst.t[j], j),
        "laengste": lambda j: (-inst.t[j], -gewicht[j], j),
        "nachfolger": lambda j: (-len(nachfolger[j]), -inst.t[j], j),
    }[regel]
    stationen, verteilt = [[]], set()
    while len(verteilt) < inst.n:
        belegt = sum(inst.t[j] for j in stationen[-1])
        passend = sorted((j for j in range(inst.n) if j not in verteilt and set(inst.pred[j]) <= verteilt and belegt + inst.t[j] <= c), key=rang)
        if passend:
            stationen[-1].append(passend[0])
            verteilt.add(passend[0])
        else:
            stationen.append([])
    return [next(k for k, st in enumerate(stationen) if j in st) for j in range(inst.n)]


def test_die_drei_regeln_gleich_einem_zweiten_programm():
    rng = random.Random(14)
    for _ in range(300):
        inst = zufallsinstanz(rng, rng.randint(1, 14), rng.choice([0.1, 0.3, 0.6]), tmax=rng.choice([3, 9, 20]))
        c = rng.randint(inst.tmax, inst.tmax + 20)
        for regel, z in S.alle_regeln(inst, c).items():
            assert z == zweite_regel(inst, c, regel), (regel, inst, c)


# --- CP-SAT --------------------------------------------------------------------------------------------------------------------------------

def test_stationszahl_und_takt_gleich_cpsat_auf_zweihundert_instanzen():
    pytest.importorskip("ortools")
    import mtl_cpsat

    rng = random.Random(15)
    for k in range(200):
        inst = zufallsinstanz(rng, rng.randint(8, 14), rng.choice([0.1, 0.25, 0.5]), tmax=12)
        c = rng.randint(inst.tmax, inst.tmax + 12)
        mengen = S.Mengen(inst)
        m = mengen.loese(c)[0]
        m_cp, status, station = mtl_cpsat.salbp1(inst, c, inst.n, 20.0)
        assert status == "OPTIMAL" and m_cp == m, (k, inst, c)
        assert S.pruefe_zuordnung(inst, station, c) == []
        if k % 4 == 0:
            ziel_m = rng.randint(2, 5)
            c_cp, status, _ = mtl_cpsat.salbp2(inst, ziel_m, 20.0)
            assert status == "OPTIMAL" and c_cp == mengen.kleinster_takt(ziel_m)[0], (k, inst, ziel_m)
