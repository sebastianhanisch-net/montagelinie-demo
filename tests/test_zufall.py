"""Zufall: vektorisierte SplitMix64-Ziehung gegen die skalare Vorlage, Teilströme, Gamma-Zeiten."""

import numpy as np
import pytest

import mtl_line as L
from mtl_rng import MASK, SplitMix64
from mtl_zufall import gleichverteilt, strom


@pytest.mark.parametrize("zustand", [0, 1, 7, 123456789, MASK, MASK - 5, 2**63])
def test_vektorisierte_ziehung_ist_bitgleich_zur_skalaren_vorlage(zustand):
    skalar = SplitMix64(zustand)
    erwartet = [skalar.random() for _ in range(500)]
    assert gleichverteilt(zustand, 500).tolist() == erwartet


def test_teilstroeme_unterscheiden_sich_und_sind_wiederholbar():
    assert strom(1, 2, 3) == strom(1, 2, 3)
    assert len({strom(1, s) for s in range(1000)}) == 1000
    assert strom(1, 2) != strom(2, 1)


def test_gamma_zeiten_haben_mittel_eins_und_den_gewuenschten_variationskoeffizienten():
    for cv in (0.25, 0.5, 1.0, 1.5):
        x = L.einheitszeiten(3, (4, 50_000), cv)
        assert x.min() >= 0
        assert x.mean() == pytest.approx(1.0, abs=0.02)
        assert x.std() == pytest.approx(cv, rel=0.03)


def test_cv_null_gibt_feste_zeiten_und_gleiche_seeds_dieselben_gleichverteilten():
    assert (L.einheitszeiten(5, (3, 4, 2), 0) == 1).all()
    a, b = L.einheitszeiten(5, (3, 200), 0.5), L.einheitszeiten(5, (3, 200), 1.0)
    # beide sind monotone Transformationen derselben Gleichverteilten: gleiche Rangfolge
    assert (np.argsort(a.ravel(), kind="stable") == np.argsort(b.ravel(), kind="stable")).all()
    assert not np.allclose(L.einheitszeiten(6, (3, 200), 0.5), a)
