"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.

Welche Regler die Seitenleiste zeigt, hängt an der Ansicht. Die Hervorhebung ist zustandslos (`aktives_preset` vergleicht jeden Regler aus
SETTING_SPECS mit dem Preset und die Ansicht mit der des Presets). Die Tests stellen sicher, dass jeder Regler der Seitenleiste dort steht."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import mtl_constants as C
import mtl_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")
STANDARD = "Regel verfehlt das Optimum (30 Schritte)"
# Ansicht, in deren Seitenleiste der Regler steht, mit dem Preset, von dem aus geändert wird, und einem anderen erlaubten Wert
AENDERUNGEN = {
    "quelle_wahl": (STANDARD, "hand"),
    "schritte_slider": (STANDARD, 12),
    "ordnung_wahl": (STANDARD, 0.8),
    "art_wahl": (STANDARD, "zweigipflig"),
    "seed_input": (STANDARD, 3),
    "takt_slider": (STANDARD, 40),
    "ziel_wahl": (STANDARD, "takt"),
    "linie_n_slider": ("Starke Streuung, kein Puffer", 3),
    "cv_wahl": ("Starke Streuung, kein Puffer", 0.5),
    "puffer_wahl": ("Starke Streuung, kein Puffer", 2),
    "cv_aufgabe_wahl": ("Starke Streuung, kein Puffer", 0.3),
    "aenderung_wahl": ("Starke Streuung, kein Puffer", "regel"),
    "simseed_input": ("Starke Streuung, kein Puffer", 5),
    "bowl_n_wahl": ("Bowl: fünf Stationen", 4),
    "bowl_cv_wahl": ("Bowl: fünf Stationen", 0.5),
    "bowl_b_wahl": ("Bowl: fünf Stationen", 1),
    "form_wahl": ("Bowl: fünf Stationen", "enden"),
    "unwucht_slider": ("Bowl: fünf Stationen", 0.3),
    "br_inst_wahl": ("Bowl: fünf Stationen", 5),
    "br_cv_wahl": ("Bowl: fünf Stationen", 0.3),
    "br_b_wahl": ("Bowl: fünf Stationen", 1),
    "br_form_wahl": ("Bowl: fünf Stationen", "bowl0.2"),
}


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    """Button-Typ je Preset-Name (die Preset-Buttons der Seitenleiste)."""
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _primaer(at) -> list:
    return [name for name, typ in _typen(at).items() if typ == "primary"]


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at.sidebar, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} steht nicht in der Seitenleiste")


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)  # die ersten Buttons der Seitenleiste
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))  # das Stylesheet setzt an der Klasse des Containers an
    assert at.title[0].value


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    assert _primaer(_app()) == [STANDARD]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es_im_naechsten_lauf(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert _primaer(at) == [name]
    at.run()
    assert _primaer(at) == [name]


def test_der_zufalls_button_ist_das_letzte_element_der_seitenleiste():
    for name, label in ((STANDARD, "🎲 Neue Instanz generieren"), ("Starke Streuung, kein Puffer", "🎲 Neuen Simulations-Seed ziehen"),
                        ("Bowl: fünf Stationen", "🎲 Neuen Simulations-Seed ziehen")):
        at = _app()
        at.sidebar.button(key=f"preset_{name}").click().run()
        assert at.sidebar.button[len(at.sidebar.button) - 1].label == label


def test_jeder_regler_aller_ansichten_steht_in_setting_specs_und_in_der_aenderungsliste():
    schluessel = set()
    for name in (STANDARD, "Starke Streuung, kein Puffer", "Bowl: fünf Stationen"):
        at = _app()
        at.sidebar.button(key=f"preset_{name}").click().run()
        if name == STANDARD:
            at.sidebar.radio(key="ziel_wahl").set_value("takt").run()
        schluessel |= {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
    assert schluessel == set(P.SETTING_SPECS), "Regler und SETTING_SPECS laufen auseinander: ihre Änderung hebt das aktive Preset nicht auf"
    assert set(AENDERUNGEN) | {"m_takt_wahl"} == set(P.SETTING_SPECS)


@pytest.mark.parametrize("state_key", list(AENDERUNGEN))
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(state_key):
    name, neu = AENDERUNGEN[state_key]
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _primaer(at) == [name]
    regler = _regler(at, state_key)
    assert regler.value != neu
    regler.set_value(neu).run()
    assert not at.exception, [str(e) for e in at.exception]
    assert _primaer(at) == []
    # erneutes Anklicken markiert wieder
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _primaer(at) == [name]


def test_aenderung_der_stationszahl_fuer_den_takt_hebt_die_hervorhebung_auf():
    at = _app()
    at.sidebar.radio(key="ziel_wahl").set_value("takt").run()
    at.sidebar.selectbox(key="m_takt_wahl").set_value(6).run()
    assert not at.exception
    assert _primaer(at) == []
    at.sidebar.button(key=f"preset_{STANDARD}").click().run()
    assert _primaer(at) == [STANDARD]


def test_werte_bleiben_beim_wechsel_der_ansicht_erhalten():
    """Ein nicht gezeichneter Regler verliert seinen Zustand; KEPT hält den Wert."""
    at = _app()
    at.sidebar.slider(key="takt_slider").set_value(50).run()
    at.session_state["reiter"] = "streuung"
    at.run()
    at.sidebar.slider(key="linie_n_slider").set_value(7).run()
    at.session_state["reiter"] = "ausgleichen"
    at.run()
    assert not at.exception
    assert at.sidebar.slider(key="takt_slider").value == 50
    at.session_state["reiter"] = "streuung"
    at.run()
    assert at.sidebar.slider(key="linie_n_slider").value == 7


def test_wer_die_ansicht_abwaehlt_bleibt_auf_der_letzten():
    at = _app()
    at.session_state["reiter"] = "streuung"
    at.run()
    at.session_state["reiter"] = None
    at.run()
    assert not at.exception
    assert at.session_state["reiter"] == "streuung"


@pytest.mark.parametrize("wert, erwartet", [("0", 3), ("999", 61), ("abc", 5), ("nan", 5)])
def test_permalink_wird_auf_erlaubte_werte_gebracht(wert, erwartet):
    at = AppTest.from_file(APP, default_timeout=300)
    at.query_params["r"] = "bowl"
    at.query_params["bn"] = wert
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.sidebar.selectbox(key="bowl_n_wahl").value == erwartet


def test_permalink_mit_nicht_angebotener_kombination_stuerzt_nicht_ab():
    """Ordnungsstärke 0,2 gibt es nur bis 20 Schritte; N = 61 kennt nur drei cv-Werte."""
    at = AppTest.from_file(APP, default_timeout=300)
    at.query_params["os"] = "0.2"
    at.query_params["n"] = "30"
    at.run()
    assert not at.exception
    assert at.sidebar.select_slider(key="ordnung_wahl").value == 0.3
    at = AppTest.from_file(APP, default_timeout=300)
    at.query_params["r"] = "bowl"
    at.query_params["bn"] = "61"
    at.query_params["bcv"] = "0.1"
    at.run()
    assert not at.exception
    assert at.sidebar.select_slider(key="bowl_cv_wahl").value == 0.5
