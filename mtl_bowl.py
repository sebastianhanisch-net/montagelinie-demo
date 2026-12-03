"""Ungleiche Arbeitsverteilung bei gleicher Summe der mittleren Zeiten (Summe = N): zwei Formen.

"glatt gekrümmt": m_i = 1 + a * (x_i² - Mittel von x²) mit x_i gleichmäßig in [-1, 1]; "nur die Enden": Station 1 und N bekommen je a mehr, alle anderen gleich viel weniger.
a > 0 ist die Bowl-Verteilung (Enden schwerer, Mitte leichter), a < 0 die umgekehrte Verteilung."""

from __future__ import annotations

import numpy as np

FORMEN = ("gekruemmt", "enden")
FORM_NAMEN = {"gekruemmt": "glatt gekrümmt", "enden": "nur die Enden"}


def mittel(N: int, a: float, form: str) -> np.ndarray:
    """Mittlere Zeiten je Station (Summe N). Eine Unwucht, bei der ein Mittel <= 0 würde, wird abgelehnt."""
    if form == "gekruemmt":
        x = np.linspace(-1.0, 1.0, N)
        m = 1.0 + a * (x**2 - np.mean(x**2))
    elif form == "enden":
        if N < 3:
            m = np.ones(N)
        else:
            m = np.full(N, 1.0 - 2.0 * a / (N - 2))
            m[0] = m[-1] = 1.0 + a
    else:
        raise ValueError(form)
    if (m <= 0).any():
        raise ValueError("Unwucht so groß, dass eine Station keine Arbeit mehr hätte")
    return m


def symmetrisches_mittel(N: int, theta) -> np.ndarray:
    """Spiegelsymmetrische Mittel mit Summe N aus freien Zahlen theta (Länge (N-1)//2); für die exakte Optimierung."""
    halb = (N + 1) // 2
    w = np.exp(np.concatenate([[0.0], np.asarray(theta, dtype=float)])[:halb])
    voll = np.concatenate([w, w[: N // 2][::-1]])
    return N * voll / voll.sum()
