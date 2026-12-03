"""Serielle Linie mit Blockieren nach der Bedienung (blocking after service): Gamma-Zeiten und Rekursion der Abgangszeiten.

N Stationen in Reihe, vor Station 1 liegt immer ein nächstes Teil, hinter der letzten gibt es immer Platz. Zwischen Station i und i+1 liegen B_i
Pufferplätze (nur die Plätze zwischen den Stationen). Eine Station behält ein fertiges Teil, bis die Folgestation oder ein Pufferplatz es nimmt.

Rekursion für Teil n an Station i: Beginn = max(Abgang des Teils an Station i-1, Abgang des vorigen Teils an Station i); Ende = Beginn + Zeit;
Abgang = max(Ende, Abgang von Teil n - B_i - 1 an Station i+1). Vektorisiert über Konfigurationen (Puffer, Faktor je Station) und Wiederholungen."""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from scipy.special import gammainccinv, gammaincinv, gammaln, ndtr, ndtri

from mtl_zufall import gleichverteilt, strom

_STROM_ZEITEN = 201
STROM_AUSWAHL = 202    # eigener Satz Zeiten, auf dem nur gewählt wird (Pufferstelle); bewertet wird auf _STROM_ZEITEN
_Z_RAND = 8.5          # ndtri der Gleichverteilten liegt dazwischen (kleinster Wert über null: 2^-53)
_Z_SCHRITT = 1.0 / 128


@lru_cache(maxsize=None)
def _tabelle(k: float) -> np.ndarray:
    """Kubische Hermite-Koeffizienten je Abschnitt für y = log(Gamma-Quantil mit Form k) über z = ndtri(u). y ist in z glatt, auch in den Rändern."""
    z = -_Z_RAND + _Z_SCHRITT * np.arange(int(round(2 * _Z_RAND / _Z_SCHRITT)) + 1)
    x = np.where(z <= 0, gammaincinv(k, ndtr(z)), gammainccinv(k, ndtr(-z)))
    y = np.log(x)
    steigung = _Z_SCHRITT * np.exp(-0.5 * z * z - 0.5 * np.log(2 * np.pi) - k * y + x + gammaln(k))      # dy/dz = phi(z) / (x * Dichte(x))
    d, m0, m1 = np.diff(y), steigung[:-1], steigung[1:]
    return np.stack([y[:-1], m0, 3 * d - 2 * m0 - m1, m0 + m1 - 2 * d])


def gamma_quantil(k: float, u: np.ndarray) -> np.ndarray:
    """Wie `scipy.special.gammaincinv(k, u)`, aber über eine interpolierte Tabelle (relative Abweichung unter 1e-8, tests/test_line.py) und ein
    Vielfaches schneller: Die Umkehrfunktion je Wert war der größte Teil der Rechenzeit der App."""
    u = np.asarray(u, dtype=float)
    a0, a1, a2, a3 = _tabelle(float(k))
    t = (np.clip(ndtri(u), -_Z_RAND, _Z_RAND) + _Z_RAND) / _Z_SCHRITT
    i = np.minimum(t.astype(np.int64), a0.size - 1)
    t -= i
    y = a3[i]
    for a in (a2, a1, a0):
        y *= t
        y += a[i]
    np.exp(y, out=y)
    y[u <= 0] = 0.0
    return y


def einheitszeiten(seed: int, form: tuple, cv: float, zweck: int = _STROM_ZEITEN) -> np.ndarray:
    """Bearbeitungszeiten mit Mittel 1 und Variationskoeffizient cv (Gamma über die Umkehrfunktion) im Format `form`.
    Gleiche Zufalls-Seeds und gleiche Form geben für jedes cv dieselben Gleichverteilten. cv = 0: alle Zeiten 1."""
    if cv == 0:
        return np.ones(form)
    n = int(np.prod(form))
    u = gleichverteilt(strom(zweck, seed, *form), n).reshape(form)
    if cv == 1:
        return -np.log1p(-u)
    k = 1.0 / (cv * cv)
    x = gamma_quantil(k, u)
    x /= k
    return x


def durchsatz(S: np.ndarray, puffer, vorlauf: int, faktor=None) -> np.ndarray:
    """Durchsatz (Teile je Zeiteinheit) je Konfiguration und Wiederholung.

    S: Zeiten (Stationen, Teile, Wiederholungen); puffer: (Konfigurationen, Stationen-1) oder eine Zahl bzw. eine Liste für eine Konfiguration;
    faktor: optional (Konfigurationen, Stationen), multipliziert die Zeiten je Station. Gezählt werden die Teile nach `vorlauf`.
    Rückgabe (Konfigurationen, Wiederholungen)."""
    N, J, R = S.shape
    B = puffer_matrix(puffer, N, 1 if faktor is None else len(faktor))
    C = B.shape[0]
    if faktor is None:
        f = np.ones((C, N))
    else:
        f = np.asarray(faktor, dtype=float)
        if f.shape[0] == 1 and C > 1:
            f = np.repeat(f, C, axis=0)
    W = int(B.max(initial=0)) + 2
    d = np.zeros((N, W, C, R))                          # Ringpuffer der letzten W Abgangszeiten je Station
    spalten = np.arange(C)
    d_vor = None
    if not 0 < vorlauf < J:
        raise ValueError("Vorlauf muss zwischen 1 und der Zahl der Teile liegen")
    gleich = [bool((B[:, i] == B[0, i]).all()) for i in range(N - 1)]
    for n in range(J):
        davor = None
        for i in range(N):
            zuvor = d[i, (n - 1) % W]                    # Abgang des vorigen Teils an Station i
            beginn = zuvor if i == 0 else np.maximum(davor, zuvor)
            ende = beginn + f[:, i, None] * S[i, n]
            if i < N - 1:
                if gleich[i]:
                    k = n - B[0, i] - 1
                    if k >= 0:
                        np.maximum(ende, d[i + 1, k % W], out=ende)
                else:
                    k = n - B[:, i] - 1
                    nehmen = np.where(k[:, None] >= 0, d[i + 1, k % W, spalten], 0.0)
                    np.maximum(ende, nehmen, out=ende)
            d[i, n % W] = ende
            davor = ende
        if n == vorlauf - 1:
            d_vor = d[N - 1, n % W].copy()
    return (J - vorlauf) / (d[N - 1, (J - 1) % W] - d_vor)


def puffer_matrix(puffer, N: int, C: int = 1) -> np.ndarray:
    """Puffer als ganze Zahlen im Format (Konfigurationen, Stationen-1)."""
    if np.isscalar(puffer):
        return np.full((C, N - 1), int(puffer), dtype=np.int64)
    B = np.asarray(puffer, dtype=np.int64)
    if B.ndim == 1:
        B = np.tile(B, (C, 1))
    if B.shape[1] != N - 1 or (B < 0).any():
        raise ValueError("Puffer passen nicht zur Linie")
    return B


def ein_platz(N: int, basis: int = 0) -> np.ndarray:
    """Alle Verteilungen mit genau einem zusätzlichen Pufferplatz in der ganzen Linie: (N-1, N-1)."""
    return basis + np.eye(N - 1, dtype=np.int64)


def verlauf(S: np.ndarray, puffer) -> dict:
    """Eine Wiederholung für den Zeitstrahl: je Station und Teil Beginn, Ende der Bearbeitung und Abgang. S: (Stationen, Teile)."""
    N, J = S.shape
    B = puffer_matrix(puffer, N)[0]
    beginn = np.zeros((N, J))
    ende = np.zeros((N, J))
    abgang = np.zeros((N, J))
    for n in range(J):
        for i in range(N):
            ankunft = abgang[i - 1, n] if i else 0.0
            frei = abgang[i, n - 1] if n else 0.0
            beginn[i, n] = max(ankunft, frei)
            ende[i, n] = beginn[i, n] + S[i, n]
            d = ende[i, n]
            if i < N - 1 and n - B[i] - 1 >= 0:
                d = max(d, abgang[i + 1, n - B[i] - 1])
            abgang[i, n] = d
    return {"beginn": beginn, "ende": ende, "abgang": abgang}


def zeitanteile(v: dict) -> np.ndarray:
    """Je Station die Zeit (arbeitet, wartet auf ein Teil, blockiert) bis zum Abgang ihres letzten Teils im Verlauf."""
    beginn, ende, abgang = v["beginn"], v["ende"], v["abgang"]
    arbeit = (ende - beginn).sum(axis=1)
    blockiert = (abgang - ende).sum(axis=1)
    vorher = np.concatenate([np.zeros((abgang.shape[0], 1)), abgang[:, :-1]], axis=1)
    warten = (beginn - vorher).sum(axis=1)
    return np.stack([arbeit, warten, blockiert], axis=1)
