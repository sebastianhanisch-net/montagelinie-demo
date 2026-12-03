"""Exakte Markov-Kette der Linie für exponentielle Bearbeitungszeiten (Blockieren nach der Bedienung).

Zustand q = (q_1, ..., q_{N-1}): q_i zählt die Teile, die Station i fertig hat und Station i+1 noch nicht. q_i liegt zwischen 0 und B_i + 2.
Station i+1 ist blockiert, wenn q_{i+1} den größten Wert erreicht, den ihr Folgeabschnitt zulässt; eine Station arbeitet, wenn sie nicht blockiert ist
und (außer Station 1) ein Teil vor sich hat. Eine fertige Bearbeitung an Station i verschiebt q_i um +1 und q_{i-1} um -1. Der Durchsatz ist die
stationäre Rate der letzten Station."""

from __future__ import annotations

import numpy as np
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import spsolve

ZUSTANDS_GRENZE = 3_000          # bis hierhin rechnet die App die Kette live (darüber wird der Löser langsam)


class ZuGross(Exception):
    """Die Kette hat mehr Zustände als erlaubt."""


def arbeitet(q: tuple, puffer: list) -> list:
    """Welche Stationen im Zustand q arbeiten (Station 1 hat immer ein Teil)."""
    N = len(q) + 1
    blockiert = [False] * N
    for i in range(N - 2, -1, -1):
        blockiert[i] = q[i] >= puffer[i] + 2 - blockiert[i + 1]
    return [(not blockiert[i]) and (i == 0 or q[i - 1] >= 1) for i in range(N)]


def zustaende(N: int, puffer: list, grenze: int = ZUSTANDS_GRENZE):
    """Alle vom leeren Zustand erreichbaren Zustände und Übergänge (Quelle, Ziel, Station)."""
    if len(puffer) != N - 1:
        raise ValueError("Puffer passen nicht zur Linie")
    start = (0,) * (N - 1)
    liste, nummer, kanten = [start], {start: 0}, []
    k = 0
    while k < len(liste):
        q = liste[k]
        for i, an in enumerate(arbeitet(q, puffer)):
            if not an:
                continue
            neu = list(q)
            if i < N - 1:
                neu[i] += 1
            if i > 0:
                neu[i - 1] -= 1
            neu = tuple(neu)
            j = nummer.get(neu)
            if j is None:
                if len(liste) >= grenze:
                    raise ZuGross(f"mehr als {grenze} Zustände")
                j = nummer[neu] = len(liste)
                liste.append(neu)
            kanten.append((k, j, i))
        k += 1
    return liste, kanten


def zustandszahl(N: int, puffer: list, grenze: int = ZUSTANDS_GRENZE):
    """Zahl der Zustände oder None, wenn über der Grenze."""
    try:
        return len(zustaende(N, puffer, grenze)[0])
    except ZuGross:
        return None


def durchsatz(mittel, puffer, grenze: int = ZUSTANDS_GRENZE) -> float:
    """Durchsatz (Teile je Zeiteinheit) bei exponentiellen Zeiten mit Mittel m_i; puffer: Zahl oder Liste der Länge N-1."""
    N = len(mittel)
    if N == 1:
        return 1.0 / float(mittel[0])
    puffer = [int(puffer)] * (N - 1) if np.isscalar(puffer) else [int(b) for b in puffer]
    liste, kanten = zustaende(N, puffer, grenze)
    rate = 1.0 / np.asarray(mittel, dtype=float)
    S = len(liste)
    quelle = np.array([k[0] for k in kanten])
    ziel = np.array([k[1] for k in kanten])
    station = np.array([k[2] for k in kanten])
    r = rate[station]
    # pi Q = 0, also Q^T pi = 0; die erste Gleichung ersetzt die Normierung Summe pi = 1
    zeile = np.concatenate([ziel, quelle])
    spalte = np.concatenate([quelle, quelle])
    werte = np.concatenate([r, -r])
    behalten = zeile != 0
    zeile = np.concatenate([zeile[behalten], np.zeros(S, dtype=np.int64)])
    spalte = np.concatenate([spalte[behalten], np.arange(S)])
    werte = np.concatenate([werte[behalten], np.ones(S)])
    A = csc_matrix((werte, (zeile, spalte)), shape=(S, S))
    b = np.zeros(S)
    b[0] = 1.0
    pi = spsolve(A, b)
    ausgang = station == N - 1
    return float((pi[quelle[ausgang]] * rate[N - 1]).sum())
