"""Zufall der Demo: Teilströme aus ganzen Zahlen und eine vektorisierte SplitMix64-Ziehung.

`mtl_rng.SplitMix64` ist die skalare Vorlage (Kopie aus dem Website-Repo, tools/templates/rng_splitmix64_exact.py). `gleichverteilt` rechnet dieselbe Folge
in numpy-Ganzzahlen (uint64, Überlauf gewollt) und ist bitgleich zur skalaren Vorlage (tests/test_zufall.py). Zufalls-Seeds sind ganze Zahlen; ein Teilstrom
je Zweck entsteht durch wiederholtes Mischen, nie durch Python-`hash()`."""

from __future__ import annotations

import numpy as np

from mtl_rng import MASK, SplitMix64

_GOLD = np.uint64(0x9E3779B97F4A7C15)
_M1 = np.uint64(0xBF58476D1CE4E5B9)
_M2 = np.uint64(0x94D049BB133111EB)


def strom(*teile: int) -> int:
    """Startzustand eines Teilstroms aus ganzen Zahlen (Zweck, Zufalls-Seed, Parameter)."""
    s = 0x6D746C
    for teil in teile:
        s = SplitMix64((s ^ (int(teil) & MASK)) & MASK).next_u64()
    return s


def gleichverteilt(zustand: int, n: int) -> np.ndarray:
    """Die ersten n Werte in [0, 1) der SplitMix64-Folge zum Startzustand, wie `SplitMix64(zustand).random()` n-mal."""
    with np.errstate(over="ignore"):
        z = np.uint64(zustand & MASK) + _GOLD * np.arange(1, n + 1, dtype=np.uint64)
        z = (z ^ (z >> np.uint64(30))) * _M1
        z = (z ^ (z >> np.uint64(27))) * _M2
        z = z ^ (z >> np.uint64(31))
    return (z >> np.uint64(11)).astype(np.float64) / float(1 << 53)
