"""Presets und Permalink (mtl_presets): erlaubte Werte, Begrenzen und Einrasten."""

import pytest

import mtl_constants as C
import mtl_presets as P


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_setzt_nur_bekannte_regler_auf_erlaubte_werte(name):
    assert C.PRESETS[name]["reiter"] in C.REITER and name in C.PRESET_HELP
    werte = P.preset_werte(name)
    assert set(werte) == set(P.SETTING_SPECS)
    for key, value in werte.items():
        spec = P.SETTING_SPECS[key]
        assert P.parse(spec, str(value)) == value, (key, value)


def test_presets_unterscheiden_sich_je_ansicht():
    schluessel = [(C.PRESETS[n]["reiter"], tuple(sorted(P.preset_werte(n).items()))) for n in C.PRESETS]
    assert len(set(schluessel)) == len(schluessel)


def test_standardwerte_sind_erlaubt_und_der_start_entspricht_einem_preset():
    for spec in P.SETTING_SPECS.values():
        assert P.parse(spec, str(spec.default)) == spec.default
    assert P.preset_werte("Regel verfehlt das Optimum (30 Schritte)") == {k: s.default for k, s in P.SETTING_SPECS.items()}


def test_url_namen_sind_eindeutig():
    namen = [s.url_param for s in P.SETTING_SPECS.values()] + [P.REITER_PARAM]
    assert len(namen) == len(set(namen))


@pytest.mark.parametrize(
    "key, roh, erwartet",
    [
        ("schritte_slider", "5", C.SCHRITTE_MIN), ("schritte_slider", "999", C.SCHRITTE_MAX), ("schritte_slider", "x", None),
        ("takt_slider", "-3", C.TAKT_MIN), ("seed_input", "10000000", C.SEED_MAX),
        ("cv_wahl", "0.9", 1.0), ("cv_wahl", "nan", None), ("cv_wahl", "inf", None), ("puffer_wahl", "9", 3),
        ("quelle_wahl", "hand", "hand"), ("quelle_wahl", "netz", None), ("aenderung_wahl", "regel", "regel"), ("unwucht_slider", "0.13", 0.15),
        ("br_inst_wahl", "99", 47),
    ],
)
def test_werte_aus_der_adresszeile_werden_begrenzt_oder_verworfen(key, roh, erwartet):
    assert P.parse(P.SETTING_SPECS[key], roh) == erwartet


def test_grenzen_der_regler():
    assert P.bounds("schritte_slider") == (C.SCHRITTE_MIN, C.SCHRITTE_MAX)
    assert P.bounds("takt_slider") == (C.TAKT_MIN, C.TAKT_MAX)
    assert P.bounds("linie_n_slider") == (C.LINIE_N_MIN, C.LINIE_N_MAX)
