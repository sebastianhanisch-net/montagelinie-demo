"""Literaturwert zur Bowl-Verteilung, so weit gelesen.

Kirkavak und Dinçer, „The general behavior of pull production systems: The allocation problems“, European Journal of Operational Research 119
(1999) 479-494, geben in der Einleitung wieder: Hillier und Boling (Management Science 25(8), 1979) berichten durch ungleiche Arbeitsverteilung
einen Gewinn von bis zu 1,37 % bei sechs Stationen. Die Originalarbeit wurde nicht gelesen; die Pufferzahl nennt der wiedergegebene Satz nicht.
Hier gerechnet: sechs Stationen, exponentielle Zeiten, kein Puffer, exakte Markov-Kette, beste spiegelsymmetrische Verteilung."""

import pytest
from scipy.optimize import minimize

import mtl_bowl as BW
import mtl_chain as K
import mtl_data as D

LITERATUR = 0.0137


def test_sechs_stationen_ohne_puffer_gewinnen_rund_1_37_prozent():
    basis = K.durchsatz([1.0] * 6, 0)
    ergebnis = minimize(lambda th: -K.durchsatz(BW.symmetrisches_mittel(6, th), 0), [0.0, 0.0], method="Nelder-Mead",
                        options={"xatol": 1e-6, "fatol": 1e-11})
    gewinn = -ergebnis.fun / basis - 1
    assert gewinn == pytest.approx(LITERATUR, abs=0.00005)
    mittel = BW.symmetrisches_mittel(6, ergebnis.x)
    assert mittel[0] > mittel[1] > mittel[2] and sum(mittel) == pytest.approx(6)


def test_der_vorgerechnete_wert_ist_derselbe():
    assert D.bowl_exakt(6, 0)["optimum"]["gewinn"] == pytest.approx(LITERATUR, abs=0.00005)
