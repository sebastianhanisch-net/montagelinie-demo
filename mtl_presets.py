"""Permalink (Begrenzen und Einrasten), Presets, ausblendbare Regler (KEPT) und Zufalls-Button.

Welche Regler gezeichnet werden, hängt am gewählten Reiter. Ein nicht gezeichneter Regler verliert seinen Zustand; darum halten KEPT-Schlüssel
die Werte, Permalink und Preset schreiben nur dorthin, und `seed_widget` setzt den Reglerzustand unmittelbar vor dem Zeichnen."""

import random
from dataclasses import dataclass

import streamlit as st

import mtl_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    options: tuple | None = None


SETTING_SPECS = {
    # Reiter 1
    "quelle_wahl": SettingSpec("quelle", str, "zufall", options=C.QUELLEN),
    "schritte_slider": SettingSpec("n", int, C.SCHRITTE_STANDARD, C.SCHRITTE_MIN, C.SCHRITTE_MAX),
    "ordnung_wahl": SettingSpec("os", float, C.ORDNUNG_STANDARD, options=C.ORDNUNGEN),
    "art_wahl": SettingSpec("zeiten", str, C.ZEITART_STANDARD, options=("gleichverteilt", "zweigipflig")),
    "seed_input": SettingSpec("seed", int, C.SEED_STANDARD, 0, C.SEED_MAX),
    "takt_slider": SettingSpec("takt", int, C.TAKT_STANDARD, C.TAKT_MIN, C.TAKT_MAX),
    "ziel_wahl": SettingSpec("ziel", str, "stationen", options=C.ZIELE),
    "m_takt_wahl": SettingSpec("m", int, 0, options=C.STATIONEN_TAKT),
    # Reiter 2
    "linie_n_slider": SettingSpec("stationen", int, C.LINIE_N_STANDARD, C.LINIE_N_MIN, C.LINIE_N_MAX),
    "cv_wahl": SettingSpec("cv", float, C.CV_STANDARD, options=C.CV_WERTE),
    "puffer_wahl": SettingSpec("puffer", int, 0, options=C.PUFFER_WERTE),
    "simseed_input": SettingSpec("simseed", int, C.SIMSEED_STANDARD, 0, C.SEED_MAX),
    "cv_aufgabe_wahl": SettingSpec("cvschritt", float, C.CV_AUFGABE_STANDARD, options=C.CV_AUFGABE_WERTE),
    "aenderung_wahl": SettingSpec("aenderung", str, C.AENDERUNG_STANDARD, options=C.AENDERUNGEN),
    # Reiter 3
    "bowl_n_wahl": SettingSpec("bn", int, C.BOWL_N_STANDARD, options=C.BOWL_N),
    "bowl_cv_wahl": SettingSpec("bcv", float, C.BOWL_CV_STANDARD, options=C.BOWL_CV),
    "bowl_b_wahl": SettingSpec("bb", int, 0, options=C.BOWL_B),
    "unwucht_slider": SettingSpec("a", float, C.UNWUCHT_STANDARD, options=C.UNWUCHT_GITTER),
    "form_wahl": SettingSpec("form", str, C.FORM_STANDARD, options=("gekruemmt", "enden")),
    "br_inst_wahl": SettingSpec("brinst", int, 0, 0, 47),
    "br_cv_wahl": SettingSpec("brcv", float, 1.0, options=C.BRUECKE_CV),
    "br_b_wahl": SettingSpec("brb", int, 0, options=C.BRUECKE_B),
    "br_form_wahl": SettingSpec("brform", str, "bowl0.1", options=C.BRUECKE_FORMEN),
}
# Preset-Schlüssel (in mtl_constants.PRESETS) -> Reglerschlüssel
PRESET_KEYS = {spec.url_param: state_key for state_key, spec in SETTING_SPECS.items()}
PRESET_KEYS.update(
    {
        "quelle": "quelle_wahl", "takt": "takt_slider", "seed": "seed_input", "cv": "cv_wahl", "puffer": "puffer_wahl",
        "cv_aufgabe": "cv_aufgabe_wahl", "aenderung": "aenderung_wahl", "bowl_n": "bowl_n_wahl", "bowl_cv": "bowl_cv_wahl", "bowl_b": "bowl_b_wahl",
    }
)
KEPT = {key: f"_kept_{key}" for key in SETTING_SPECS}
REITER_PARAM = "r"


def preset_werte(name: str) -> dict:
    """Reglerschlüssel -> Wert für ein Preset; nicht genannte Regler stehen auf dem Standardwert."""
    werte = {key: spec.default for key, spec in SETTING_SPECS.items()}
    for pkey, wert in C.PRESETS[name].items():
        if pkey != "reiter":
            werte[PRESET_KEYS[pkey]] = wert
    return werte


def wert(state_key):
    """Aktueller Wert eines Reglers, ob er gerade gezeichnet ist oder nicht."""
    spec = SETTING_SPECS[state_key]
    return st.session_state.get(state_key, st.session_state.get(KEPT[state_key], spec.default))


def seed_widget(state_key):
    """Unmittelbar vor dem Zeichnen aufrufen: setzt den Reglerzustand aus KEPT, falls der Regler noch keinen hat."""
    if state_key not in st.session_state:
        st.session_state[state_key] = st.session_state.get(KEPT[state_key], SETTING_SPECS[state_key].default)


def merke(state_key, value):
    st.session_state[KEPT[state_key]] = value


def init_session_state_defaults():
    if st.session_state.get("reiter") not in C.REITER:
        st.session_state["reiter"] = st.session_state.get("_reiter_letzter", C.REITER[0])
    st.session_state["_reiter_letzter"] = st.session_state["reiter"]


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def parse(spec: SettingSpec, raw):
    """Wert aus der Adresszeile: umwandeln, auf die Grenzen begrenzen bzw. auf eine erlaubte Option einrasten; None, wenn unbrauchbar."""
    try:
        value = spec.caster(raw)
    except (ValueError, TypeError):
        return None
    if spec.options is not None:
        if spec.caster is str:
            return value if value in spec.options else None
        if value != value or value in (float("inf"), float("-inf")):
            return None
        return min(spec.options, key=lambda o: abs(o - value))
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile in die KEPT-Schlüssel übernehmen."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = parse(spec, qp[spec.url_param])
            if value is not None:
                st.session_state[KEPT[state_key]] = value
    if REITER_PARAM in qp and qp[REITER_PARAM] in C.REITER:
        st.session_state["reiter"] = qp[REITER_PARAM]
    st.session_state["permalink_loaded"] = True


def sync_query_params():
    """Die Adresszeile spiegelt Reiter und alle vom Standard abweichenden Regler."""
    try:
        st.query_params[REITER_PARAM] = st.session_state["reiter"]
        for state_key, spec in SETTING_SPECS.items():
            value = wert(state_key)
            if value != spec.default:
                st.query_params[spec.url_param] = str(value)
            elif spec.url_param in st.query_params:
                del st.query_params[spec.url_param]
    except Exception:
        pass


def apply_preset(name):
    for state_key, value in preset_werte(name).items():
        st.session_state[KEPT[state_key]] = value
        st.session_state.pop(state_key, None)                # der Regler nimmt den Wert aus KEPT, sobald er gezeichnet wird
    st.session_state["reiter"] = C.PRESETS[name]["reiter"]
    st.session_state["_reiter_letzter"] = C.PRESETS[name]["reiter"]


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen und dessen Reiter gerade gezeigt wird, sonst None."""
    for name in C.PRESETS:
        if C.PRESETS[name]["reiter"] != st.session_state.get("reiter", C.REITER[0]):
            continue
        if all(wert(state_key) == value for state_key, value in preset_werte(name).items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def neuer_instanz_seed():
    """Neue Zufalls-Instanz (schaltet vom Handbeispiel auf die Zufalls-Instanz um)."""
    neu = random.randint(0, C.SEED_MAX)
    for key, value in (("seed_input", neu), ("quelle_wahl", "zufall")):
        st.session_state[KEPT[key]] = value
        st.session_state.pop(key, None)


def neuer_sim_seed():
    neu = random.randint(0, C.SEED_MAX)
    st.session_state[KEPT["simseed_input"]] = neu
    st.session_state.pop("simseed_input", None)
