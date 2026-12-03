"""Linie mit Blockieren nach der Bedienung (mtl_line): Handrechnung, vektorisierte Fassung gegen die einfache Schleife, Randfälle."""

import numpy as np
import pytest
from scipy.special import gammainc, gammaincinv

import mtl_line as L

ZEITEN = np.array([[1, 1, 1, 1], [3, 1, 1, 1]], dtype=float)


def schleife(S, B):
    """Abgangszeiten Teil für Teil aus der Definition (ohne Ringpuffer)."""
    N, J = len(S), len(S[0])
    D = [[0.0] * J for _ in range(N)]
    for n in range(J):
        for i in range(N):
            beginn = max(D[i - 1][n] if i else 0.0, D[i][n - 1] if n else 0.0)
            d = beginn + S[i][n]
            if i < N - 1 and n - B[i] - 1 >= 0:
                d = max(d, D[i + 1][n - B[i] - 1])
            D[i][n] = d
    return D


def test_handrechnung_zwei_stationen_mit_und_ohne_puffer():
    assert L.verlauf(ZEITEN, 0)["abgang"].tolist() == [[1, 4, 5, 6], [4, 5, 6, 7]]
    assert L.verlauf(ZEITEN, 1)["abgang"].tolist() == [[1, 2, 4, 5], [4, 5, 6, 7]]


def test_zeitanteile_im_handbeispiel():
    a = L.zeitanteile(L.verlauf(ZEITEN, 0))
    # Station 1: arbeitet 4, blockiert 2 (Teil 2: fertig 2, Abgang 4), nie wartend; Station 2: arbeitet 6, wartet 1 am Anfang
    assert a.tolist() == [[4, 0, 2], [6, 1, 0]]
    v = L.verlauf(ZEITEN, 0)
    assert np.allclose(a.sum(axis=1), v["abgang"][:, -1])


def test_vektorisierte_rekursion_gleich_einfacher_schleife_auch_mit_ungleichen_puffern():
    rng = np.random.default_rng(1)
    for _ in range(25):
        N, J, R = int(rng.integers(2, 7)), 60, 3
        S = rng.exponential(size=(N, J, R))
        puffer = rng.integers(0, 4, size=(5, N - 1))
        faktor = rng.uniform(0.5, 1.5, size=(5, N))
        x = L.durchsatz(S, puffer, 10, faktor)
        for c in range(5):
            for r in range(R):
                D = schleife((faktor[c, :, None] * S[:, :, r]).tolist(), puffer[c])
                assert x[c, r] == pytest.approx((J - 10) / (D[-1][-1] - D[-1][9]), rel=1e-12)
        # eine gemeinsame Pufferzahl je Konfiguration (zweiter Zweig) gibt dasselbe wie einzeln gerechnet
        gleich = np.full((3, N - 1), 2)
        assert np.allclose(L.durchsatz(S, gleich, 10), L.durchsatz(S, 2, 10), rtol=1e-12)


def test_ohne_streuung_zaehlt_nur_die_hoechste_mittlere_zeit():
    for mittel in ([4, 4, 4], [5, 2, 5], [1, 7, 2]):
        S = np.array([[m] * 60 for m in mittel], dtype=float)[:, :, None]
        for B in (0, 1, 3):
            assert L.durchsatz(S, B, 20)[0, 0] == pytest.approx(1 / max(mittel), rel=1e-12)


def test_eine_station_und_falsche_eingaben():
    S = np.full((1, 30, 2), 2.0)
    assert np.allclose(L.durchsatz(S, 0, 5), 0.5)
    with pytest.raises(ValueError, match="Vorlauf"):
        L.durchsatz(S, 0, 30)
    with pytest.raises(ValueError, match="Vorlauf"):
        L.durchsatz(S, 0, 0)
    with pytest.raises(ValueError, match="Puffer"):
        L.puffer_matrix([1, 1], 2)
    with pytest.raises(ValueError, match="Puffer"):
        L.puffer_matrix([-1], 2)


@pytest.mark.parametrize("cv", [0.1, 0.15, 0.25, 0.3, 0.5, 1.5])
def test_gamma_quantil_aus_der_tabelle_gleich_der_umkehrfunktion_und_der_verteilungsfunktion(cv):
    k = 1.0 / (cv * cv)
    rand = [2.0**-53, 1e-12, 1e-6, 0.5, 1 - 1e-6, 1 - 1e-12, 1 - 2.0**-53]
    u = np.concatenate([np.random.default_rng(2).random(20_000), rand])
    x = L.gamma_quantil(k, u)
    assert np.allclose(x, gammaincinv(k, u), rtol=1e-8, atol=0)
    assert np.abs(gammainc(k, x) - u).max() < 1e-8                      # Vorwärtsrichtung, ohne Umkehrfunktion
    assert L.gamma_quantil(k, np.array([0.0]))[0] == 0.0


def test_ein_platz_legt_genau_einen_zusaetzlichen_platz_in_die_linie():
    m = L.ein_platz(4)
    assert m.tolist() == [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    assert (L.ein_platz(4, 2).sum(axis=1) == 7).all()
