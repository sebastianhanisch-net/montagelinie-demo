"""Orakel der Linie: eine zweite Markov-Kette mit anderem Zustandsraum (je Station wartet, arbeitet oder blockiert; je Übergang belegte Plätze),
dicht und in vertauschter Reihenfolge gelöst; Brüche aus der Handrechnung; Simulation gegen Kette; Eigenschaften."""

import random
from fractions import Fraction

import numpy as np
import pytest

import mtl_chain as K
import mtl_line as L

WARTET, ARBEITET, BLOCKIERT = 0, 1, 2


def nachfolgezustand(stationen, plaetze, fertig, B):
    """Station `fertig` beendet ihre Bearbeitung: Das Teil wandert, frei gewordene Stationen holen nach (ereignisweise aus den Regeln)."""
    stationen, plaetze = list(stationen), list(plaetze)
    N = len(stationen)

    def wird_frei(i):
        """Station i hat ihr Teil abgegeben und holt sich das nächste."""
        if i == 0:
            stationen[0] = ARBEITET                          # vor Station 1 liegt immer ein Teil
            return
        if plaetze[i - 1] > 0:
            stationen[i] = ARBEITET
            plaetze[i - 1] -= 1
            if stationen[i - 1] == BLOCKIERT:                # der frei gewordene Platz nimmt das wartende Teil
                plaetze[i - 1] += 1
                wird_frei(i - 1)
        elif stationen[i - 1] == BLOCKIERT:
            stationen[i] = ARBEITET
            wird_frei(i - 1)
        else:
            stationen[i] = WARTET

    if fertig == N - 1:
        wird_frei(fertig)
    elif stationen[fertig + 1] == WARTET:
        stationen[fertig + 1] = ARBEITET
        wird_frei(fertig)
    elif plaetze[fertig] < B[fertig]:
        plaetze[fertig] += 1
        wird_frei(fertig)
    else:
        stationen[fertig] = BLOCKIERT
    return tuple(stationen), tuple(plaetze)


def zweite_kette(mittel, B, misch=0):
    N = len(mittel)
    start = ((ARBEITET,) + (WARTET,) * (N - 1), (0,) * (N - 1))
    gefunden, offen, kanten = [start], [start], []
    bekannt = {start}
    while offen:
        z = offen.pop()
        for i, s in enumerate(z[0]):
            if s != ARBEITET:
                continue
            neu = nachfolgezustand(z[0], z[1], i, B)
            kanten.append((z, neu, i))
            if neu not in bekannt:
                bekannt.add(neu)
                gefunden.append(neu)
                offen.append(neu)
    random.Random(misch).shuffle(gefunden)
    nummer = {z: k for k, z in enumerate(gefunden)}
    Q = np.zeros((len(gefunden), len(gefunden)))
    for v, w, i in kanten:
        Q[nummer[v], nummer[w]] += 1 / mittel[i]
        Q[nummer[v], nummer[v]] -= 1 / mittel[i]
    A = np.vstack([Q.T, np.ones(len(gefunden))])
    b = np.zeros(len(gefunden) + 1)
    b[-1] = 1
    pi = np.linalg.lstsq(A, b, rcond=None)[0]
    return sum(pi[nummer[v]] / mittel[i] for v, _, i in kanten if i == N - 1), len(gefunden)


@pytest.mark.parametrize(
    "mittel, puffer, bruch",
    [
        ([1, 1], [0], Fraction(2, 3)),
        ([1, 1, 1], [0, 0], Fraction(22, 39)),
        ([1 + 1 / 12, 1 - 2 / 12, 1 + 1 / 12], [0, 0], Fraction(125902, 221979)),
        ([1 - 1 / 12, 1 + 2 / 12, 1 - 1 / 12], [0, 0], Fraction(181250, 326247)),
        ([1, 1, 1], [1, 0], Fraction(46, 75)),
        ([1, 1, 1], [0, 1], Fraction(46, 75)),
        ([1, 1, 1], [1, 1], Fraction(8529, 12721)),
    ],
)
def test_beide_ketten_geben_die_brueche_der_handrechnung(mittel, puffer, bruch):
    assert K.durchsatz(mittel, puffer) == pytest.approx(float(bruch), rel=1e-10)
    assert zweite_kette(mittel, puffer)[0] == pytest.approx(float(bruch), rel=1e-9)


@pytest.mark.parametrize("B", range(5))
def test_zwei_stationen_haben_den_durchsatz_b_plus_2_durch_b_plus_3(B):
    assert K.durchsatz([1, 1], [B]) == pytest.approx((B + 2) / (B + 3), rel=1e-12)


def test_zweite_kette_gleich_erster_auf_zufallsfaellen():
    rng = random.Random(21)
    for k in range(40):
        N = rng.randint(2, 5)
        mittel = [rng.uniform(0.4, 2.0) for _ in range(N)]
        B = [rng.randint(0, 2) for _ in range(N - 1)]
        x, zahl = zweite_kette(mittel, B, misch=k)
        assert K.durchsatz(mittel, B) == pytest.approx(x, rel=1e-8)
        assert zahl == len(K.zustaende(N, B)[0])


def test_eigenschaften_der_kette():
    rng = random.Random(22)
    for _ in range(30):
        N = rng.randint(2, 5)
        mittel = [rng.uniform(0.4, 2.0) for _ in range(N)]
        B = [rng.randint(0, 2) for _ in range(N - 1)]
        x = K.durchsatz(mittel, B)
        assert 0 < x <= 1 / max(mittel) + 1e-12
        i = rng.randrange(N - 1)
        mehr = list(B)
        mehr[i] += 1
        assert K.durchsatz(mittel, mehr) >= x - 1e-12
        assert K.durchsatz(mittel[::-1], B[::-1]) == pytest.approx(x, rel=1e-9)               # Spiegelung der Linie
        assert K.durchsatz([3 * m for m in mittel], B) == pytest.approx(x / 3, rel=1e-9)
    assert K.durchsatz([2.0], []) == 0.5


def test_grenze_der_zustandszahl():
    with pytest.raises(K.ZuGross):
        K.durchsatz([1.0] * 8, 3)
    assert K.zustandszahl(8, [3] * 7) is None
    assert K.zustandszahl(2, [0]) == 3
    with pytest.raises(ValueError):
        K.zustaende(3, [0])


@pytest.mark.parametrize("mittel, puffer", [([1, 1, 1], 0), ([1.2, 0.6, 1.2], 0), ([1, 1, 1, 1, 1], 1), ([0.5, 1.5, 1.0, 0.8], 2)])
def test_simulation_trifft_die_kette(mittel, puffer):
    N = len(mittel)
    S = L.einheitszeiten(9, (N, 6000, 30), 1.0)
    x = L.durchsatz(S, puffer, 1000, np.array([mittel], dtype=float))[0]
    se = x.std(ddof=1) / np.sqrt(x.size)
    assert abs(x.mean() - K.durchsatz(mittel, puffer)) < 4 * se + 2e-4
