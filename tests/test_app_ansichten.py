"""Oberfläche je Ansicht (AppTest): Presets mit ihren Verdikten, Ränder der Regler, Knöpfe, vorgerechnete Zweige.
Der allgemeine Smoke-Test (test_app.py) sieht nur die Regler der Startansicht."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import mtl_constants as C

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def lauf(**params) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    for k, v in params.items():
        at.query_params[k] = str(v)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def preset(name) -> AppTest:
    at = lauf()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def meldungen(at) -> str:
    return "\n".join(e.value for art in ("success", "info", "warning", "error") for e in getattr(at, art))


ERWARTET = {
    "Handbeispiel: 8 Schritte, Takt 10": ["Das Optimum braucht 4 Stationen", "die Regeln brauchen mehr", "Die Untergrenze ist hier erreichbar"],
    "Regel verfehlt das Optimum (30 Schritte)": ["Das Optimum braucht 10 Stationen", "die Regeln brauchen mehr"],
    "Schranke nicht erreichbar": ["ist bei diesem Takt nicht erreichbar", "Die beste Regel trifft hier das Optimum"],
    "Ohne Streuung (Gegenfall)": ["Puffer ändern hier nichts", "Ohne Streuung zählt nur die höchste Stationslast"],
    "Starke Streuung, kein Puffer": ["des Ideals (simuliert, cv = 1,5)", "Bei cv = 1 je Arbeitsschritt"],
    "Ein Platz je Übergang": ["mit 1 Platz je Übergang", "ein Platz je Übergang"],
    "Bowl: fünf Stationen": ["N = 5, exponentiell, ohne Puffer", "ein einziger zusätzlicher Pufferplatz in der Linie", "Die Bowl-Zuordnung hat"],
    "Lange Linie (Gegenfall, eingefroren)": ["N = 61 Stationen", "Hier liegt die Bowl-Verteilung vorn"],
}


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_zeigt_seinen_befund(name):
    text = meldungen(preset(name))
    for teil in ERWARTET[name]:
        assert teil in text, (name, teil, text)


def test_ohne_streuung_meldet_keinen_gewinn_durch_puffer():
    at = preset("Ohne Streuung (Gegenfall)")
    tabelle = next(m for m in at.metric if m.label == C.AENDERUNG_NAMEN["platz_best"])
    assert tabelle.value == "0,00 %"
    assert next(m for m in at.metric if m.label == "Anteil am Ideal (simuliert)").value == "100,0 %"


@pytest.mark.parametrize("params", [
    {"quelle": "hand", "takt": 8}, {"takt": 8}, {"takt": 120}, {"n": 10, "takt": 120, "ziel": "takt"}, {"n": 10, "os": 0.2, "takt": 20},
    {"n": 30, "os": 0.3, "takt": 21, "zeiten": "zweigipflig"}, {"ziel": "takt", "m": 15}, {"ziel": "takt", "m": 2}, {"os": 0.8, "n": 30, "takt": 60},
    {"r": "streuung", "stationen": 2}, {"r": "streuung", "stationen": 15, "cv": 1.5, "puffer": 3, "cvschritt": 1.0},
    {"r": "streuung", "takt": 8}, {"r": "streuung", "takt": 120, "n": 10, "aenderung": "je_uebergang"},
    {"r": "streuung", "cv": 0, "cvschritt": 0.3, "quelle": "hand", "takt": 10, "aenderung": "regel"},
    {"r": "bowl", "bn": 3, "bcv": 0.1}, {"r": "bowl", "bn": 7, "bcv": 1.0, "bb": 1, "form": "enden", "a": 0.45},
    {"r": "bowl", "bn": 9, "bcv": 1.5, "bb": 3, "a": -0.2}, {"r": "bowl", "bn": 61, "bcv": 0.5}, {"r": "bowl", "bn": 61, "bcv": 1.5},
    {"r": "bowl", "brinst": 47, "brcv": 0.3, "brb": 1, "brform": "bowl0.2"},
])
def test_raender_der_regler_stuerzen_nicht_ab(params):
    at = lauf(**params)
    assert meldungen(at)


def test_takt_kuerzer_als_der_laengste_schritt_gibt_eine_meldung():
    at = lauf(takt=8)
    assert any("kürzer als der längste Arbeitsschritt" in e.value for e in at.error)
    at = lauf(r="streuung", takt=8)
    assert any("kürzer als der längste Arbeitsschritt" in e.value for e in at.info)


@pytest.mark.parametrize("takt, stationen", [(120, 1), (60, 2)])
def test_hebel_mit_einer_oder_zwei_stationen_sagt_was_es_gibt(takt, stationen):
    at = lauf(r="streuung", n=10, takt=takt)
    text = meldungen(at)
    kappe = next(c.value for c in at.caption if c.value.startswith("Ein Pufferplatz = genau ein Platz"))
    if stationen == 1:
        assert "nur eine Station" in text and "am meisten" not in text and "0 Plätze" not in kappe
    else:
        assert "am einzigen Übergang" in text and "an der besten Stelle" not in text and "1 Platz." in kappe


def test_bowl_mit_puffern_nennt_zusaetzliche_plaetze():
    namen = [m.label for m in lauf(r="bowl", bn=5, bcv=1.0, bb=1).metric]
    assert "ein zusätzlicher Pufferplatz, beste Stelle" in namen and "ein zusätzlicher Platz je Übergang (4 Plätze)" in namen
    assert "ein Pufferplatz, beste Stelle" in [m.label for m in lauf(r="bowl", bn=5, bcv=1.0, bb=0).metric]


def test_die_groesste_ansicht_der_bowl_simulation_rechnet():
    at = lauf(r="bowl", bn=15, bcv=1.5, bb=3)
    assert "N = 15" in meldungen(at)


def test_ziel_takt_zeigt_den_kleinsten_takt():
    at = lauf(quelle="hand", takt=10, ziel="takt", m=5)
    assert next(m for m in at.metric if m.label == "kleinste Taktzeit bei 5 Stationen").value == "8 min"
    assert "kleinste Taktzeit 8 Minuten" in meldungen(at)


def test_exakt_tab_rechnet_auf_knopfdruck_und_verfaellt_bei_aenderung():
    at = lauf(quelle="hand", takt=10)
    assert not [m for m in at.metric if m.label == "abgeschlossene Mengen"]
    at.button(key="exakt_start").click().run()
    assert next(m for m in at.metric if m.label == "abgeschlossene Mengen").value == "32"
    assert next(m for m in at.metric if m.label == "Prüfung der Zuordnung").value == "zulässig"
    at.sidebar.slider(key="takt_slider").set_value(12).run()
    assert not [m for m in at.metric if m.label == "abgeschlossene Mengen"]


@pytest.mark.parametrize("params, reiter", [({}, "ausgleichen"), ({"r": "streuung"}, "streuung"), ({"r": "bowl"}, "bowl"), ({"r": "bowl", "bn": 61}, "bowl")])
def test_pdf_wird_erst_auf_klick_erzeugt(params, reiter):
    at = lauf(**params)
    assert f"pdf_{reiter}" not in at.session_state
    at.button(key=f"pdf_erstellen_{reiter}").click().run()
    assert not at.exception
    assert at.session_state[f"pdf_{reiter}"][1].startswith(b"%PDF")


def test_zufalls_knoepfe_aendern_instanz_und_simulation():
    at = lauf(quelle="hand")
    at.sidebar.button[len(at.sidebar.button) - 1].click().run()
    assert not at.exception
    assert at.sidebar.radio(key="quelle_wahl").value == "zufall"
    at = lauf(r="streuung")
    vorher = at.sidebar.number_input(key="simseed_input").value
    at.sidebar.button[len(at.sidebar.button) - 1].click().run()
    assert at.sidebar.number_input(key="simseed_input").value != vorher


def test_drei_expander_in_der_vorgesehenen_reihenfolge():
    titel = [e.label for e in lauf().expander]
    assert titel == ["🔧 Wie wir das erreichen – vollständiger Methodenvergleich", "🚧 Wo die Annahmen enden", "📐 Mathematische Formulierung"]


def test_nur_die_gewaehlte_ansicht_rechnet():
    assert not [m for m in lauf().metric if m.label == "Anteil am Ideal (simuliert)"]
    assert not [m for m in lauf(r="streuung").metric if m.label == "Stationen im Optimum"]
