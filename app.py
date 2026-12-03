# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
"""Montagelinie: ausgleichen und dann simulieren - interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Drei Ansichten: Arbeitsschritte auf Stationen verteilen (SALBP), dieselbe Linie mit streuenden Zeiten und Pufferplätzen simulieren,
Arbeit ungleich verteilen (Bowl). Nur die gewählte Ansicht rechnet.

Lauffähig mit: streamlit run app.py
"""

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import pandas as pd
import streamlit as st

import mtl_bowl as BW
import mtl_chain as K
import mtl_constants as C
import mtl_data as D
import mtl_evaluation as V
import mtl_experimente as E
import mtl_pdf_export
import mtl_salbp as S
import mtl_texts as T
import mtl_visualization as G
from mtl_layout import dunkles_design, kopf_css
from mtl_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    merke,
    neuer_instanz_seed,
    neuer_sim_seed,
    seed_widget,
    sidebar_presets,
    sync_query_params,
    wert,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Montagelinie – Sebastian Hanisch", layout="wide")

LANG_CV = (0.5, 1.0, 1.5)


# --- gecachte Rechnungen ----------------------------------------------------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def _instanz(key):
    return E.instanz(*key)


@st.cache_data(show_spinner=False)
def _abstimmung(key, c):
    return E.abstimmung(_instanz(key), c)


@st.cache_data(show_spinner=False)
def _takt(key, m):
    return E.taktrechnung(_instanz(key), m)


@st.cache_data(show_spinner=False)
def _linie(N, cv, B, seed):
    return E.ausgeglichen(N, cv, B, seed)


@st.cache_data(show_spinner=False)
def _hebel(key, c, cv, seed):
    try:
        return E.hebel(_instanz(key), c, cv, seed)
    except (S.ZuGross, K.ZuGross):
        return None


@st.cache_data(show_spinner=False)
def _bowl(N, cv, B, seed):
    return E.bowl_fall(N, cv, B, seed)


@st.cache_data(show_spinner=False)
def _kz_salbp():
    return D.salbp_kennzahlen()


@st.cache_data(show_spinner=False)
def _kz_hebel():
    return D.hebel_kennzahlen()


@st.cache_data(show_spinner=False)
def _kz_bruecke():
    return D.bruecke_kennzahlen()


# --- Bausteine ----------------------------------------------------------------------------------------------------------------------------

def regler(art, key, label, **kw):
    """Regler nach dem KEPT-Muster: Zustand vor dem Zeichnen setzen, den gezeigten Wert danach merken."""
    seed_widget(key)
    value = art(label, key=key, **kw)
    merke(key, value)
    return value


def auswahl_begrenzen(key, optionen):
    """Einen Wert, der unter den aktuellen Einstellungen nicht angeboten wird, vor dem Zeichnen auf den nächstliegenden erlaubten setzen."""
    seed_widget(key)
    if st.session_state[key] not in optionen:
        alt = st.session_state[key]
        st.session_state[key] = min(optionen, key=lambda o: abs(o - alt))


def grenzen(key):
    lo, hi = bounds(key)
    return {"min_value": lo, "max_value": hi}


def verdikt(art_text):
    art, text = art_text
    getattr(st, art)(text)


def tabelle(zeilen, spalten=None):
    st.dataframe(pd.DataFrame(zeilen, columns=spalten), hide_index=True, width="stretch")


def pdf_knopf(reiter, signatur, titel, einstellungen, kennzahlen, absaetze):
    """PDF erst auf Klick erzeugen; ändert sich die Einstellung, verschwindet der Download wieder."""
    if st.button("📄 PDF-Bericht erstellen", key=f"pdf_erstellen_{reiter}"):
        st.session_state[f"pdf_{reiter}"] = (signatur, mtl_pdf_export.bericht(titel, einstellungen, kennzahlen, absaetze))
    gespeichert = st.session_state.get(f"pdf_{reiter}")
    if gespeichert and gespeichert[0] == signatur:
        st.download_button("PDF herunterladen", gespeichert[1], file_name=f"montagelinie-{reiter}.pdf", mime="application/pdf", key=f"pdf_laden_{reiter}")


def aufgaben_je_station(station):
    return " | ".join(f"{k + 1}: " + ", ".join(str(j + 1) for j, s in enumerate(station) if s == k) for k in range(max(station) + 1))


def instanz_schluessel():
    if wert("quelle_wahl") == "hand":
        return ("hand", 8, 0.0, "gleichverteilt", 0)
    n = int(wert("schritte_slider"))
    ordnung = wert("ordnung_wahl")
    if n > C.ORDNUNG_KLEINE_N and ordnung == C.ORDNUNGEN[0]:
        ordnung = C.ORDNUNGEN[1]
    return ("zufall", n, ordnung, wert("art_wahl"), int(wert("seed_input")))


# --- Kopf ----------------------------------------------------------------------------------------------------------------------------------

st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🏭 Montagelinie: ausgleichen und dann simulieren")
st.markdown(T.EINLEITUNG)
st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

reiter = st.segmented_control("Ansicht", options=list(C.REITER), format_func=C.REITER_NAMEN.get, key="reiter", label_visibility="collapsed")
reiter = reiter or st.session_state.get("_reiter_letzter", C.REITER[0])

# --- Seitenleiste ---------------------------------------------------------------------------------------------------------------------------

with st.sidebar:
    sidebar_presets()
    st.header("⚙️ Einstellungen")
    if reiter == "ausgleichen":
        st.markdown("**Instanz**")
        quelle = regler(st.radio, "quelle_wahl", "Quelle", options=list(C.QUELLEN), format_func=C.QUELLEN_NAMEN.get, help="Zufalls-Instanz oder das kleine Handbeispiel.")
        if quelle == "zufall":
            n = regler(st.slider, "schritte_slider", "Arbeitsschritte n", **grenzen("schritte_slider"), help="Zahl der Arbeitsschritte.")
            optionen = [o for o in C.ORDNUNGEN if n <= C.ORDNUNG_KLEINE_N or o != C.ORDNUNGEN[0]]
            auswahl_begrenzen("ordnung_wahl", optionen)
            regler(st.select_slider, "ordnung_wahl", "Ordnungsstärke", options=optionen, format_func=V.mit_komma,
                   help="Anteil der Schrittpaare, deren Reihenfolge durch Vorrang festliegt. 0,2 nur bis 20 Schritte (bei größeren Instanzen kann die Zahl "
                        "der Mengen die Grenze des exakten Verfahrens überschreiten).")
            regler(st.selectbox, "art_wahl", "Verteilung der Zeiten", options=["gleichverteilt", "zweigipflig"],
                   format_func={"gleichverteilt": "gleichverteilt 1 bis 20", "zweigipflig": "zweigipflig: 1 bis 4 oder 13 bis 20"}.get)
            regler(st.number_input, "seed_input", "Zufalls-Seed der Instanz", **grenzen("seed_input"), step=1)
        st.markdown("**Takt**")
        regler(st.slider, "takt_slider", "Taktzeit c (min)", **grenzen("takt_slider"), help="Höchste erlaubte Last je Station.")
        ziel = regler(st.radio, "ziel_wahl", "Ziel", options=list(C.ZIELE), format_func=C.ZIEL_NAMEN.get)
        if ziel == "takt":
            regler(st.selectbox, "m_takt_wahl", "Stationen m", options=list(C.STATIONEN_TAKT),
                   format_func=lambda m: "wie das Optimum zum Takt" if m == 0 else str(m), help="Für diese Stationszahl wird der kleinste Takt gesucht.")
        st.button("🎲 Neue Instanz generieren", width="stretch", on_click=neuer_instanz_seed)
    elif reiter == "streuung":
        st.markdown("**Gleich belastete Linie**")
        regler(st.slider, "linie_n_slider", "Stationen N", **grenzen("linie_n_slider"))
        regler(st.select_slider, "cv_wahl", "Streuung je Station (cv)", options=list(C.CV_WERTE), format_func=V.mit_komma,
               help="Variationskoeffizient der Gamma-Zeiten: 0 = fest, 1 = exponentiell.")
        regler(st.select_slider, "puffer_wahl", "Pufferplätze je Übergang", options=list(C.PUFFER_WERTE))
        st.markdown("**Hebel auf der Instanz aus Ansicht 1**")
        regler(st.select_slider, "cv_aufgabe_wahl", "Streuung je Arbeitsschritt (cv)", options=list(C.CV_AUFGABE_WERTE), format_func=V.mit_komma)
        regler(st.selectbox, "aenderung_wahl", "Gewählte Änderung", options=list(C.AENDERUNGEN), format_func=C.AENDERUNG_NAMEN.get)
        st.markdown("**Simulation**")
        regler(st.number_input, "simseed_input", "Zufalls-Seed der Simulation", **grenzen("simseed_input"), step=1)
        st.button("🎲 Neuen Simulations-Seed ziehen", width="stretch", on_click=neuer_sim_seed)
    else:
        st.markdown("**Bowl-Verteilung**")
        bn = regler(st.selectbox, "bowl_n_wahl", "Stationen N", options=list(C.BOWL_N),
                    format_func=lambda v: f"{v} (nur vorgerechnet)" if v == C.BOWL_N_LANG else str(v))
        cv_optionen = list(LANG_CV) if bn == C.BOWL_N_LANG else list(C.BOWL_CV)
        auswahl_begrenzen("bowl_cv_wahl", cv_optionen)
        regler(st.select_slider, "bowl_cv_wahl", "Streuung je Station (cv)", options=cv_optionen, format_func=V.mit_komma)
        if bn != C.BOWL_N_LANG:
            regler(st.select_slider, "bowl_b_wahl", "Pufferplätze je Übergang", options=list(C.BOWL_B))
            regler(st.radio, "form_wahl", "Form im Lastprofil", options=list(BW.FORMEN), format_func=BW.FORM_NAMEN.get)
            regler(st.select_slider, "unwucht_slider", "Unwucht a im Lastprofil", options=list(C.UNWUCHT_GITTER), format_func=V.mit_komma,
                   help="Positiv: Mitte leichter, Enden schwerer. Negativ: umgekehrt.")
        st.markdown("**Brücke: ganze Arbeitsschritte (vorgerechnet)**")
        instanzen = D.bruecke_instanzen()
        regler(st.selectbox, "br_inst_wahl", "Instanz", options=list(range(len(instanzen))),
               format_func=lambda i: f"{instanzen[i]['klasse']}, Zufalls-Seed {instanzen[i]['seed']}")
        regler(st.select_slider, "br_cv_wahl", "Streuung je Arbeitsschritt (cv)", options=list(C.BRUECKE_CV), format_func=V.mit_komma)
        regler(st.select_slider, "br_b_wahl", "Pufferplätze je Übergang (Brücke)", options=list(C.BRUECKE_B))
        regler(st.radio, "br_form_wahl", "Zielprofil der Bowl-Zuordnung", options=list(C.BRUECKE_FORMEN), format_func=C.BRUECKE_FORM_NAMEN.get)
        st.markdown("**Simulation**")
        regler(st.number_input, "simseed_input", "Zufalls-Seed der Simulation", **grenzen("simseed_input"), step=1)
        st.button("🎲 Neuen Simulations-Seed ziehen", width="stretch", on_click=neuer_sim_seed)

sync_query_params()


# --- Ansicht 1: Ausgleichen ----------------------------------------------------------------------------------------------------------------

def ansicht_ausgleichen():
    key = instanz_schluessel()
    inst = _instanz(key)
    c = int(wert("takt_slider"))
    ziel = wert("ziel_wahl")
    with st.spinner("Rechne Regeln und exaktes Verfahren..."):
        a = _abstimmung(key, c)
    kz = _kz_salbp()

    st.markdown("## 🎯 Ergebnis")
    herkunft = "Handbeispiel" if key[0] == "hand" else f"Zufalls-Seed {key[4]}"
    st.caption(f"{inst.n} Arbeitsschritte, {inst.summe} Minuten Arbeit, Ordnungsstärke {V.zahl(a['ordnung'], 2)}, {herkunft}.")
    if not a["loesbar"]:
        verdikt(V.verdict_regel(a, kz))
        return
    t = None
    if ziel == "takt":
        m_wunsch = int(wert("m_takt_wahl")) or (a["opt"]["m"] if a["opt"] else a["regeln"][a["beste_regel"]]["m"])
        with st.spinner("Suche den kleinsten Takt..."):
            t = _takt(key, m_wunsch)

    beste = a["regeln"][a["beste_regel"]]
    if t is None:
        k1, k2, k3, k4 = st.columns(4)
        if a["opt"]:
            k1.metric("Stationen im Optimum", a["opt"]["m"])
            k2.metric("beste Regel", beste["m"], delta=f"{beste['m'] - a['opt']['m']:+d} gegen das Optimum", delta_color="inverse")
            k4.metric("Bandwirkungsgrad (Optimum)", V.prozent(S.bandwirkungsgrad(inst, a["opt"]["m"], c)))
        else:
            k1.metric("Stationen im Optimum", "nicht gerechnet")
            k2.metric("beste Regel", beste["m"])
            k4.metric("Bandwirkungsgrad (beste Regel)", V.prozent(S.bandwirkungsgrad(inst, beste["m"], c)))
        k3.metric("Untergrenze LB1", a["lb1"])
        varianten = []
        if a["opt"]:
            varianten.append((f"exaktes Verfahren: {V.stationen(a['opt']['m'])}", a["opt"]["station"], c))
        for r in S.REGELN:
            varianten.append((f"{V.REGEL_NAMEN[r]}: {V.stationen(a['regeln'][r]['m'])}", a["regeln"][r]["station"], c))
        kennzahlen = [("Untergrenze LB1", a["lb1"])] + [(V.REGEL_NAMEN[r], V.stationen(a["regeln"][r]["m"])) for r in S.REGELN]
        if a["opt"]:
            kennzahlen.insert(0, ("Optimum", V.stationen(a["opt"]["m"])))
    else:
        beste_c = min(v["c"] for v in t["regeln"].values())
        k1, k2, k3 = st.columns(3)
        if t["opt"]:
            k1.metric(f"kleinste Taktzeit bei {V.stationen(t['m'])}", f"{t['opt']['c']} min")
            k2.metric("beste Regel", f"{beste_c} min", delta=f"{beste_c - t['opt']['c']:+d} min gegen das Optimum", delta_color="inverse")
        else:
            k1.metric(f"kleinste Taktzeit bei {V.stationen(t['m'])}", "nicht gerechnet")
            k2.metric("beste Regel", f"{beste_c} min")
        k3.metric("Untergrenze", f"{t['lb']} min")
        varianten = []
        if t["opt"]:
            varianten.append((f"exaktes Verfahren: Takt {t['opt']['c']}", t["opt"]["station"], t["opt"]["c"]))
        for r in S.REGELN:
            varianten.append((f"{V.REGEL_NAMEN[r]}: Takt {t['regeln'][r]['c']}", t["regeln"][r]["station"], t["regeln"][r]["c"]))
        kennzahlen = [("Stationen", t["m"]), ("Untergrenze Takt", t["lb"])] + [(V.REGEL_NAMEN[r], f"{t['regeln'][r]['c']} min") for r in S.REGELN]
        if t["opt"]:
            kennzahlen.insert(2, ("kleinste Taktzeit", f"{t['opt']['c']} min"))

    st.plotly_chart(G.build_lasten(inst, varianten), width="stretch", key="chart_lasten")
    st.caption("Je Station ein Balken aus ihren Arbeitsschritten (Zahl = Nummer des Schritts), gestrichelt die Taktzeit.")
    station_bild = (t["opt"]["station"] if t and t["opt"] else a["opt"]["station"] if a["opt"] else beste["station"])
    st.plotly_chart(G.build_vorrang(inst, station_bild), width="stretch", key="chart_vorrang")
    st.caption("Vorranggraph von links nach rechts (nur direkte Beziehungen); die Farbe ist die Station in der obersten Zuordnung des Balkendiagramms.")
    tabelle(
        [[name.split(":")[0], max(z) + 1, ct, aufgaben_je_station(z)] for name, z, ct in varianten],
        ["Verfahren", "Stationen", "Taktzeit", "Schritte je Station (Station: Schritte)"],
    )
    texte = [V.verdict_regel(a, kz)[1], V.verdict_schranke(a, kz)[1]] + ([V.verdict_takt(t, kz)[1]] if t else [])
    einstellungen = [("Instanz", f"{inst.n} Schritte, {herkunft}"), ("Taktzeit", f"{c} min")]
    pdf_knopf("ausgleichen", (key, c, ziel, wert("m_takt_wahl")), "Montagelinie: Abstimmung", einstellungen, kennzahlen, texte)

    st.markdown(f"## ❓ Kernfrage: {T.KERNFRAGE_1}")
    verdikt(V.verdict_regel(a, kz))

    st.subheader("🔬 Schranke und Takt")
    verdikt(V.verdict_schranke(a, kz))
    if t:
        verdikt(V.verdict_takt(t, kz))
        namen = (["exakt"] if t["opt"] else []) + [V.REGEL_NAMEN[r] for r in S.REGELN]
        werte = ([t["opt"]["c"]] if t["opt"] else []) + [t["regeln"][r]["c"] for r in S.REGELN]
        st.plotly_chart(G.build_takte(namen, werte, t["lb"]), width="stretch", key="chart_takte")
    else:
        st.caption("Für den kleinsten Takt bei fester Stationszahl links als Ziel „Takt minimieren“ wählen.")

    st.subheader("📊 Messreihe (vorgerechnet)")
    st.markdown(
        f"{kz['alle']} Zufalls-Instanzen mit 20, 40 und 70 Schritten (Ordnungsstärke 0,2, 0,5 und 0,8; beide Zeitverteilungen; 3 oder 6 Schritte je "
        f"Station); in {kz['bewiesen']} ist das Optimum bewiesen, die übrigen {kz['unbewiesen']} sind nicht mitgezählt."
    )
    namen = dict(V.REGEL_NAMEN, beste="beste der drei", zufall100="beste von 100 Zufallsrängen")
    tabelle(
        [[namen[r], kz["regeln"][r]["optimal"], round(100 * kz["regeln"][r]["anteil"], 1), round(kz["regeln"][r]["mittel"], 2), kz["regeln"][r]["max"]]
         for r in D.REGEL_SPALTEN],
        ["Verfahren", "optimal in Instanzen", "Anteil in %", "mittlere Zusatzstationen", "höchstens"],
    )
    tabelle(
        [[nn, v["instanzen"], v["beste_optimal"], v["zufall_besser"], v["zufall_schlechter"]] for nn, v in kz["je_n"].items()],
        ["Schritte", "Instanzen", "beste der drei optimal", "100 Zufallsränge besser", "100 Zufallsränge schlechter"],
    )
    st.caption(
        f"Zweiseitiger Vorzeichentest längste Aufgabe zuerst gegen Positionsgewicht: in {kz['laengste_besser_pw']} Instanzen besser, in "
        f"{kz['laengste_schlechter_pw']} schlechter, in {kz['laengste_gleich_pw']} gleich (p = "
        f"{D.vorzeichentest(kz['laengste_besser_pw'], kz['laengste_schlechter_pw']):.1e}). "
        f"Die Untergrenze LB1 wird in {kz['lb1_trifft']} Instanzen erreicht, max(LB1, LB2) in {kz['lb_trifft']}."
    )


# --- Ansicht 2: Streuung und Puffer ----------------------------------------------------------------------------------------------------------

def ansicht_streuung():
    N, cv, B, seed = int(wert("linie_n_slider")), wert("cv_wahl"), int(wert("puffer_wahl")), int(wert("simseed_input"))
    cv_a, aenderung = wert("cv_aufgabe_wahl"), wert("aenderung_wahl")
    with st.spinner("Simuliere die Linie..."):
        e = _linie(N, cv, B, seed)

    st.markdown("## 🎯 Ergebnis: Eine ausgeglichene Linie ist nicht ausgelastet" if cv > 0 else "## 🎯 Ergebnis: Ohne Streuung ist die ausgeglichene Linie ausgelastet")
    k1, k2, k3 = st.columns(3)
    k1.metric("Anteil am Ideal (simuliert)", V.prozent(e["anteil"]), delta=f"± {V.prozent(e['se'])} Standardfehler", delta_color="off")
    k2.metric("exakt (Markov-Kette)", V.prozent(e["exakt"]) if e["exakt"] is not None else "nicht gerechnet",
              help="Nur für exponentielle Zeiten (cv = 1) und höchstens 3.000 Zustände.")
    k3.metric("mittlere Zeit blockiert", V.prozent(float(e["zeitanteile"][:, 2].mean())))
    st.plotly_chart(G.build_zeitstrahl(e["verlauf"]), width="stretch", key="chart_zeitstrahl")
    st.caption(f"Die ersten {C.ZEITSTRAHL_TEILE} Teile einer Wiederholung (leere Linie am Anfang). Grau: Station wartet auf ein Teil; rot: fertiges Teil, aber kein Platz dahinter.")
    st.plotly_chart(G.build_anteile(e["zeitanteile"]), width="stretch", key="chart_anteile")
    st.caption(f"Zeitanteile je Station in dieser einen Wiederholung über alle {C.LINIE_TEILE} Teile; der Anteil am Ideal oben mittelt {C.LINIE_WDH} Wiederholungen nach dem Vorlauf.")

    st.markdown(f"## ❓ Kernfrage: {T.KERNFRAGE_2}")
    verdikt(V.verdict_falle(e))

    st.markdown(f"## ❓ Kernfrage: {T.KERNFRAGE_3}")
    key = instanz_schluessel()
    inst = _instanz(key)
    c = int(wert("takt_slider"))
    herkunft = "Handbeispiel" if key[0] == "hand" else f"Zufalls-Seed {key[4]}"
    st.caption(
        f"Instanz aus Ansicht 1 ({inst.n} Schritte, {herkunft}, Takt {c}): so viele Stationen wie im Optimum, kleinste Taktzeit, möglichst gleiche Lasten. "
        f"Jeder Arbeitsschritt streut mit cv = {V.mit_komma(cv_a)}; die Stationszeit ist die Summe seiner Schritte."
    )
    h = None
    kennzahlen = [("Anteil am Ideal, gleich belastete Linie", V.prozent(e["anteil"]))]
    texte = [V.verdict_falle(e)[1]]
    if inst.tmax > c:
        st.info(f"Der Takt {c} ist kürzer als der längste Arbeitsschritt ({inst.tmax} min): Für diese Instanz gibt es keine Zuordnung. Takt in Ansicht 1 erhöhen.")
    else:
        with st.spinner("Rechne die Hebel (alle Pufferstellen; bei vielen Stationen ein bis zwei Sekunden, auf langsamen Rechnern länger)..."):
            h = _hebel(key, c, cv_a, seed)
        if h is None:
            st.warning("Für diese Instanz sind es zu viele abgeschlossene Mengen: Ohne Optimum wird hier nichts verglichen.")
    if h:
        m = len(h["lasten_opt"])
        werte = E.hebel_werte(h)
        fehler = {"regel": h["regel_aenderung"][1], "je_uebergang": h["je_uebergang"][1], "halbe_streuung": h["halbe_streuung"][1],
                  "platz_best": 0.0, "platz_schlecht": 0.0}
        if h.get("stellen_se"):
            fehler["platz_best"] = h["stellen_se"][h["platz_best"][1] - 1]
            fehler["platz_schlecht"] = h["stellen_se"][h["platz_schlecht"][1] - 1]
        m1, m2, m3 = st.columns(3)
        m1.metric("optimal abgestimmt, ohne Puffer", V.prozent(h["anteil_ideal"]), delta=f"{V.stationen(m)}, Takt {h['cstern']} min", delta_color="off",
                  help="Durchsatz als Anteil an 1 Teil je kleinster Taktzeit.")
        m2.metric("beste Regel, höchste Stationslast", f"{max(h['lasten_regel'])} min",
                  delta=f"{max(h['lasten_regel']) - max(h['lasten_opt']):+d} min gegen das Optimum", delta_color="inverse")
        m3.metric(C.AENDERUNG_NAMEN[aenderung], V.prozent(werte[aenderung], 2, True), delta="Durchsatz gegen optimal abgestimmt ohne Puffer", delta_color="off")
        namen = [C.AENDERUNG_NAMEN[a] for a in C.AENDERUNGEN]
        st.plotly_chart(G.build_hebel(namen, [werte[a] for a in C.AENDERUNGEN], [fehler[a] for a in C.AENDERUNGEN], C.AENDERUNGEN.index(aenderung)),
                        width="stretch", key="chart_hebel")
        stellen = ""
        if m == 1:
            stellen = " Diese Linie hat nur eine Station, also keinen Übergang."
        elif m == 2:
            stellen = " Diese Linie hat nur einen Übergang: Die drei Pufferbalken zeigen dieselbe Änderung."
        else:
            stellen = (f" Beste Stelle für den einen Platz: Übergang {h['platz_best'][1]}, schlechteste: Übergang {h['platz_schlecht'][1]}; "
                       "gewählt auf einem eigenen Satz Zufallszeiten, bewertet auf den Läufen, die auch die anderen Balken zeigen.")
        je_ueb = f" Ein Platz je Übergang = {V.plaetze(m - 1)}." if m > 1 else ""
        st.caption(f"Ein Pufferplatz = genau ein Platz in der ganzen Linie.{je_ueb}{stellen} Balken mit zwei "
                   "Standardfehlern. Optimum heißt hier: kleinste höchste Stationslast, nicht größter Durchsatz.")
        verdikt(V.verdict_hebel(h))
        kennzahlen += [(C.AENDERUNG_NAMEN[a], V.prozent(werte[a], 2, True)) for a in C.AENDERUNGEN]
        texte.append(V.verdict_hebel(h)[1])
    einstellungen = [("Gleich belastete Linie", f"N = {N}, cv = {V.mit_komma(cv)}, B = {B}"), ("Instanz", f"{inst.n} Schritte, {herkunft}, Takt {c}"),
                     ("cv je Arbeitsschritt", V.mit_komma(cv_a)), ("Zufalls-Seed der Simulation", seed)]
    pdf_knopf("streuung", (N, cv, B, seed, cv_a, aenderung, key, c), "Montagelinie: Streuung und Puffer", einstellungen, kennzahlen, texte)

    kh = _kz_hebel()
    st.subheader("📊 Messreihe (vorgerechnet)")
    st.markdown(f"{kh['instanzen']} Zufalls-Instanzen mit 30 Arbeitsschritten (3,5 Schritte je Station), Änderung des Durchsatzes gegen die optimal "
                "abgestimmte Linie ohne Puffer beim selben cv je Arbeitsschritt; Mittel über die Instanzen.")
    tabelle(
        [[C.AENDERUNG_NAMEN[a]] + [round(100 * kh["je_cv"][v][a]["mittel"], 2) for v in C.CV_AUFGABE_WERTE] for a in C.AENDERUNGEN],
        ["Änderung"] + [f"cv = {V.mit_komma(v)} (%)" for v in C.CV_AUFGABE_WERTE],
    )
    st.caption(
        f"Ein Platz je Übergang bringt bei 3,5 Schritten je Station mehr als die halbierte Streuung bei cv = 0,3 in "
        f"{kh['je_cv'][0.3]['je_uebergang_ueber_halb']} und bei cv = 1 in {kh['je_cv'][1.0]['je_uebergang_ueber_halb']} von {kh['instanzen']} Instanzen."
    )
    st.markdown("Diese Rangfolge hängt an der Zahl der Schritte je Station. Dieselben Instanzen mit anderem Takt (Mittel in %):")
    tabelle(
        [[V.mit_komma(z["je_station"]), " bis ".join(str(m) for m in dict.fromkeys(z["stationen"])), V.mit_komma(v), round(100 * w["je_uebergang"], 1),
          round(100 * w["halbe_streuung"], 1), f"{w['uebergang_vorn']} von {z['instanzen']}"]
         for z in D.je_station_kennzahlen() for v, w in z["je_cv"].items()],
        ["Ziel: Schritte je Station", "Stationen", "cv", "ein Platz je Übergang (%)", "halbe Streuung (%)", "Platz je Übergang vorn"],
    )


# --- Ansicht 3: Bowl ----------------------------------------------------------------------------------------------------------------------------

def bruecke_abschnitt():
    st.subheader("🔬 Brücke: Bowl mit ganzen Arbeitsschritten (vorgerechnet)")
    rec = D.bruecke_instanzen()[int(wert("br_inst_wahl"))]
    cv, B, form = wert("br_cv_wahl"), int(wert("br_b_wahl")), wert("br_form_wahl")
    kz = _kz_bruecke()
    st.markdown(
        f"Arbeit lässt sich nur in ganzen Schritten verschieben. Instanz: {rec['n']} Schritte, Zufalls-Seed {rec['seed']}, {V.stationen(rec['m'])}, "
        f"kleinste Taktzeit {rec['cstern']} min. **Glatt**: Höchstlast höchstens {rec['cstern']}, Lasten möglichst gleich. **Bowl**: Lasten möglichst nah "
        "am Zielprofil (auf ganze Minuten gerundet), Höchstlast höchstens das 1,3-Fache der kleinsten Taktzeit."
    )
    st.plotly_chart(G.build_bruecke(rec["zuordnungen"]["glatt"]["lasten"], rec["zuordnungen"][form]["lasten"], rec["cstern"]), width="stretch", key="chart_bruecke")
    st.caption(V.bruecke_beweis(rec, form))
    zeilen = [x for x in rec["ergebnisse"] if x["form"] == form]
    tabelle(
        [[V.mit_komma(x["cv"]), x["B"], round(100 * x["gewinn"], 2), round(100 * x["se"], 2)] for x in zeilen],
        ["cv je Schritt", "Plätze je Übergang", "Bowl gegen glatt (%)", "Standardfehler (%)"],
    )
    zelle = kz["zellen"][(rec["klasse"], form, cv, B)]
    verdikt(V.verdict_bruecke(rec, cv, B, form, zelle))
    st.caption(f"Alle {kz['instanzen']} Instanzen: Mittel je Zelle (Klasse, Zielprofil, cv, Plätze), vorgerechnet mit 50 Wiederholungen.")
    tabelle(
        [[k, C.BRUECKE_FORM_NAMEN[f], V.mit_komma(v), b, round(100 * z["mittel"], 2), f"{z['positiv']} von {z['n']}", round(100 * z["ueberlast"], 1)]
         for (k, f, v, b), z in kz["zellen"].items()],
        ["Klasse", "Zielprofil", "cv", "Plätze", "Mittel (%)", "positiv", "Höchstlast über Takt (%)"],
    )


def ansicht_bowl():
    N, cv = int(wert("bowl_n_wahl")), wert("bowl_cv_wahl")
    seed = int(wert("simseed_input"))
    if N == C.BOWL_N_LANG:
        cv = min(LANG_CV, key=lambda v: abs(v - cv))
        ansicht_lang(cv)
        bruecke_abschnitt()
        return
    B, form, a = int(wert("bowl_b_wahl")), wert("form_wahl"), wert("unwucht_slider")
    with st.spinner("Rechne die Bowl-Verteilungen (bei vielen Stationen etwa eine Sekunde)..."):
        b = _bowl(N, cv, B, seed)

    st.markdown("## 🎯 Ergebnis")
    punkt = next(p for p in b["kurven"][form] if p[0] == a)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Unwucht im Lastprofil", V.prozent(punkt[1], 2, True), delta=f"a = {V.mit_komma(a)}, {BW.FORM_NAMEN[form]}", delta_color="off")
    name_bowl = "beste der zwei Bowl-Formen" if b["exakt"] else "vorab gewählte Bowl-Form"
    k2.metric(name_bowl, V.prozent(b["beste_gewinn"], 2, True), delta=f"a = {V.mit_komma(b['beste_a'])}, {BW.FORM_NAMEN[b['beste_form']]}", delta_color="off")
    zusatz = "" if B == 0 else "zusätzlicher "
    k3.metric(f"ein {zusatz}Pufferplatz, beste Stelle", V.prozent(b["ein_platz"], 2, True), delta=f"Übergang {b['stelle']}", delta_color="off")
    k4.metric(f"ein {zusatz}Platz je Übergang ({N - 1} Plätze)", "nicht gerechnet" if b["je_uebergang"] is None else V.prozent(b["je_uebergang"], 1, True))
    auswahl = "" if b["exakt"] else " Unwucht, Form und Stelle werden auf der ersten Hälfte der Wiederholungen gewählt und auf der zweiten bewertet."
    st.caption(f"Änderung des Durchsatzes gegen die ausgeglichene Linie mit demselben B ({b['art']}; ausgeglichen {V.zahl(b['durchsatz'], 3)} Teile je "
               f"mittlerer Zeit). Verglichen werden zwei Formen auf einem Gitter der Unwucht, nicht alle Verteilungen.{auswahl}")
    st.plotly_chart(G.build_profil(BW.mittel(N, a, form)), width="stretch", key="chart_profil")
    st.plotly_chart(G.build_kurven(b["kurven"], BW.FORM_NAMEN, b["ein_platz"], a, f"ein {zusatz}Pufferplatz, beste Stelle"), width="stretch",
                    key="chart_kurven")
    st.caption("Die Summe der mittleren Zeiten ist bei jeder Unwucht gleich. Zu viel Unwucht kostet Durchsatz.")
    if b["optimum"]:
        st.markdown(
            f"Beste gefundene spiegelsymmetrische Verteilung (numerische Suche auf der Markov-Kette, kein Beweis): "
            f"{', '.join(V.zahl(m, 3) for m in b['optimum']['mittel'])} ({V.prozent(b['optimum']['gewinn'], 2, True)})."
        )
    texte = [V.verdict_bowl(b)[1]]
    pdf_knopf(
        "bowl", (N, cv, B, seed, form, a), "Montagelinie: Bowl-Verteilung",
        [("Stationen", N), ("cv", V.mit_komma(cv)), ("Plätze je Übergang", B), ("Art", b["art"]), ("Zufalls-Seed der Simulation", seed)],
        [(name_bowl, V.prozent(b["beste_gewinn"], 2, True)), (f"ein {zusatz}Pufferplatz", V.prozent(b["ein_platz"], 2, True)),
         (f"ein {zusatz}Platz je Übergang", "nicht gerechnet" if b["je_uebergang"] is None else V.prozent(b["je_uebergang"], 1, True))],
        texte,
    )

    st.markdown(f"## ❓ Kernfrage: {T.KERNFRAGE_4}")
    verdikt(V.verdict_bowl(b))
    bruecke_abschnitt()
    messreihe_bowl()


def ansicht_lang(cv):
    z = D.lang_zelle(cv)
    st.markdown("## 🎯 Ergebnis: lange Linie (vorgerechnet)")
    k1, k2, k3, k4 = st.columns(4)
    form = z["form"]
    k1.metric("vorab gewählte Bowl-Form", V.prozent(z[form]["gewinn"], 2, True), delta=f"a = {V.mit_komma(z[form]['a'])}, {BW.FORM_NAMEN[form]}", delta_color="off")
    k2.metric("ein Pufferplatz, vorab gewählte Stelle", V.prozent(z["ein_platz"], 2, True), delta=f"Übergang {z['stelle']}", delta_color="off")
    k3.metric("ein Pufferplatz in der Mitte", V.prozent(z["mitte"], 2, True))
    k4.metric("ein Platz je Übergang (60 Plätze)", V.prozent(z["je_uebergang"], 1, True))
    st.plotly_chart(G.build_profil(BW.mittel(C.BOWL_N_LANG, z[form]["a"], form)), width="stretch", key="chart_profil_lang")
    st.caption(f"Lastprofil der gewählten Form (Wahl von Form und Unwucht auf einem eigenen Zufallssatz). Ausgeglichen ohne Puffer: {V.zahl(z['durchsatz'], 3)} Teile je mittlerer Zeit; {z['teile']} Teile, {z['wdh']} Wiederholungen.")
    pdf_knopf(
        "bowl", ("lang", cv), "Montagelinie: lange Linie", [("Stationen", C.BOWL_N_LANG), ("cv", V.mit_komma(cv)), ("Art", "vorgerechnet")],
        [("vorab gewählte Bowl-Form", V.prozent(z[form]["gewinn"], 2, True)), ("ein Pufferplatz", V.prozent(z["ein_platz"], 2, True))],
        [V.verdict_lang(z)[1]],
    )
    st.markdown(f"## ❓ Kernfrage: {T.KERNFRAGE_4}")
    verdikt(V.verdict_lang(z))
    messreihe_bowl()


def messreihe_bowl():
    kz = D.zellen_kennzahlen()
    st.subheader("📊 Messreihe (vorgerechnet)")
    st.markdown(
        f"Gewählte Bowl-Form in {kz['zellen']} Fällen (simuliert; Form und Unwucht werden auf einem Zufallssatz gewählt und auf einem zweiten "
        "bewertet), Änderung gegen ausgeglichen in %:"
    )
    zeilen = []
    for N in (5, 9, 15, 31):
        for B in (0, 1, 3):
            zeilen.append([N, B] + [round(100 * kz["je"][(N, v, B)], 2) for v in C.BOWL_CV])
    tabelle(zeilen, ["N", "Plätze je Übergang"] + [f"cv = {V.mit_komma(v)}" for v in C.BOWL_CV])
    pg = D.platz_gegen_bowl()
    st.markdown(
        f"Ein einziger Pufferplatz gegen die Bowl-Form (Stelle, Form und Unwucht auf einem eigenen Zufallssatz gewählt), ohne weitere Puffer, in %. Bei N = 5, 9, "
        f"15 und 31 liegt der Platz in {pg['platz_vorn']} von {pg['zellen']} Fällen vorn; bei N = 61 gilt das nicht für alle cv. Zwischen 31 und 61 "
        "Stationen wurde nicht gemessen."
    )
    zeilen = [[z["N"], V.mit_komma(z["cv"]), round(100 * z["ein_platz"], 2), round(100 * kz["je"][(z["N"], z["cv"], 0)], 2)] for z in D.lade("bowl")["platz"]]
    zeilen += [[C.BOWL_N_LANG, V.mit_komma(z["cv"]), round(100 * z["ein_platz"], 2), round(100 * D.gewaehlte_form(z)["gewinn"], 2)]
               for z in D.lade("bowl")["lang"]]
    tabelle(zeilen, ["N", "cv", "ein Pufferplatz (%)", "gewählte Bowl-Form (%)"])


# --- Hauptteil ---------------------------------------------------------------------------------------------------------------------------------

if reiter == "ausgleichen":
    ansicht_ausgleichen()
elif reiter == "streuung":
    ansicht_streuung()
else:
    ansicht_bowl()

st.markdown("---")

with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    tab_regeln, tab_exakt, tab_linie, tab_bowl = st.tabs(["Prioritätsregeln", "🧮 Exakt (abgeschlossene Mengen)", "Linie und Puffer", "Bowl-Formen"])
    with tab_regeln:
        st.markdown(T.VERFAHREN_ABSTIMMUNG)
    with tab_exakt:
        # Der Tab ist selbstständig: eigener Button, Spinner und Ergebnis, gegen die aktuelle Instanz geprüft.
        key = instanz_schluessel()
        c = int(wert("takt_slider"))
        st.markdown(
            "Dynamische Programmierung über alle **vorgängerabgeschlossenen Mengen** (Mengen von Schritten, die mit jedem Schritt auch seine Vorgänger "
            "enthalten): für jede Menge die kleinste Zahl von Stationen und darunter die kleinste Last der offenen Station. Kein Löser."
        )
        if st.button("Aktuelle Instanz exakt nachrechnen", key="exakt_start"):
            st.session_state["exakt_stand"] = (key, c)
        if st.session_state.get("exakt_stand") == (key, c):
            inst = _instanz(key)
            if inst.tmax > c:
                st.info(f"Der Takt {c} ist kürzer als der längste Arbeitsschritt ({inst.tmax} min).")
            else:
                with st.spinner("Zähle die abgeschlossenen Mengen..."):
                    a = _abstimmung(key, c)
                if a["opt"] is None:
                    st.warning("Mehr als 400.000 abgeschlossene Mengen: Hier rechnet das Verfahren nicht.")
                else:
                    anzahl = f"{a['opt']['mengen']:,}".replace(",", ".")
                    x1, x2, x3 = st.columns(3)
                    x1.metric("abgeschlossene Mengen", anzahl)
                    x2.metric("Stationen im Optimum", a["opt"]["m"])
                    x3.metric("Prüfung der Zuordnung", "zulässig" if not a["opt"]["fehler"] else "verletzt")
    with tab_linie:
        st.markdown(T.VERFAHREN_LINIE)
    with tab_bowl:
        st.markdown(T.VERFAHREN_BOWL)

with st.expander("🚧 Wo die Annahmen enden"):
    st.markdown(T.ANNAHMEN)

with st.expander("📐 Mathematische Formulierung"):
    st.markdown("**Lesehilfe**")
    st.markdown(T.LESEHILFE)
    for titel, formel in T.FORMELN:
        if titel:
            st.markdown(titel)
        st.latex(formel)
    st.markdown(T.NACH_DEN_FORMELN)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
