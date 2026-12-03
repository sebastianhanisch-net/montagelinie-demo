"""Vorrechnen der Bowl- und Pufferzahlen nach data/bowl.json (alles mit gleicher Summe der mittleren Zeiten = Zahl der Stationen).

Teil "exakt" (Markov-Kette, exponentielle Zeiten): Kurven über die Unwucht, ein Pufferplatz an jeder Stelle, ein Platz je Übergang, beste symmetrische
Verteilung (Nelder-Mead). Teil "zellen" (Simulation, Gamma): 60 Zellen N x cv x B, Unwucht je Form und die Form selbst auf einem Zufallssatz
gewählt und auf einem unabhängigen bewertet. Teil "platz": ein Pufferplatz (beste Stelle aus allen Stellen, ebenso auf dem Auswahlsatz gewählt) gegen die Bowl-Formen,
N bis 31. Teil "lang": N = 61, dazu eine Gegenprobe mit doppelter Länge.

Aufruf: python tools/mtl_make_bowl.py [--check] (nur numpy und scipy). --check rechnet alles neu und vergleicht (Brüche der Kette relativ 1e-7,
Optimierung absolut 1e-4 auf die Mittel, Simulation absolut 1e-6 auf Anteile)."""

from __future__ import annotations

import json
import math
import sys
from itertools import product
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import mtl_bowl as BW  # noqa: E402
import mtl_chain as K  # noqa: E402
import mtl_constants as C  # noqa: E402
import mtl_line as L  # noqa: E402

AUSGABE = ROOT / "data" / "bowl.json"
GRENZE = 20_000
N_ZELLEN = (5, 9, 15, 31)
CV_ZELLEN = (0.1, 0.25, 0.5, 1.0, 1.5)
B_ZELLEN = (0, 1, 3)
GITTER = {"gekruemmt": (0.0, 0.025, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3, 0.45), "enden": (0.0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.6)}
TEILE, VORLAUF, WDH = 4000, 1000, 80
LANG_N, LANG_CV = 61, (0.5, 1.0, 1.5)
LANG_TEILE, LANG_VORLAUF, LANG_WDH = 8000, 2000, 40
SEED_AUSWAHL, SEED_PRUEFUNG = 11, 12


def mittelwert_fehler(werte: np.ndarray) -> tuple:
    return float(werte.mean()), float(werte.std(ddof=1) / math.sqrt(werte.size))


# --- exakt --------------------------------------------------------------------------------------------------------------------------------

def beste_symmetrisch(N: int, B: int) -> dict:
    """Beste spiegelsymmetrische Verteilung (Summe N) für exponentielle Zeiten; mehrere Startpunkte."""
    frei = (N + 1) // 2 - 1

    def ziel(theta):
        return -K.durchsatz(BW.symmetrisches_mittel(N, theta), B, GRENZE)

    starts = [np.zeros(frei), np.full(frei, -0.2), np.linspace(-0.1, -0.35, frei)]
    best = None
    for s in starts:
        r = minimize(ziel, s, method="Nelder-Mead", options={"xatol": 1e-6, "fatol": 1e-11, "maxiter": 600 * max(1, frei)})
        if best is None or r.fun < best.fun:
            best = r
    basis = K.durchsatz([1.0] * N, B, GRENZE)
    return {"mittel": [float(v) for v in BW.symmetrisches_mittel(N, best.x)], "durchsatz": float(-best.fun), "gewinn": float(-best.fun / basis - 1)}


def exakt_fall(N: int, B: int) -> dict:
    basis = K.durchsatz([1.0] * N, B, GRENZE)
    out = {"N": N, "B": B, "durchsatz": basis, "kurven": {}}
    for form in BW.FORMEN:
        out["kurven"][form] = [[float(a), float(K.durchsatz(BW.mittel(N, a, form), B, GRENZE) / basis - 1)] for a in C.UNWUCHT_GITTER]
    stellen = []
    for i in range(N - 1):
        puffer = [B] * (N - 1)
        puffer[i] += 1
        stellen.append(float(K.durchsatz([1.0] * N, puffer, GRENZE) / basis - 1))
    out["ein_platz"] = stellen
    try:
        out["je_uebergang"] = float(K.durchsatz([1.0] * N, B + 1, GRENZE) / basis - 1)
    except K.ZuGross:
        out["je_uebergang"] = None
    out["optimum"] = beste_symmetrisch(N, B)
    return out


def plaetze_insgesamt() -> list:
    """N = 5, k Pufferplätze insgesamt, jeweils die beste Verteilung (ohne Puffer als Bezug)."""
    N = 5
    basis = K.durchsatz([1.0] * N, 0)
    out = []
    for k in (1, 2, 3, 4, 8):
        alle = [p for p in product(range(k + 1), repeat=N - 1) if sum(p) == k]
        werte = [(K.durchsatz([1.0] * N, list(p), GRENZE) / basis - 1, p) for p in alle]
        g, p = max(werte)
        out.append({"plaetze": k, "gewinn": float(g), "verteilung": list(p), "verteilungen": len(alle)})
    return out


# --- Simulation ---------------------------------------------------------------------------------------------------------------------------

def zeiten(N, cv, satz, teile, wdh):
    return L.einheitszeiten(satz * 1000 + int(round(cv * 100)), (N, teile, wdh), cv)


def zellen_fuer(N: int, cv: float) -> list:
    """Alle B einer Zelle (N, cv): Unwucht je Form und die Form ("form") auf dem Auswahlsatz wählen, beide Formen auf dem Prüfsatz bewerten."""
    faktoren, namen = [], []
    for form, gitter in GITTER.items():
        for a in gitter:
            faktoren.append(BW.mittel(N, a, form))
            namen.append((form, a))
    faktoren = np.array(faktoren)
    puffer = {B: np.full((len(namen), N - 1), B) for B in B_ZELLEN}
    S_wahl = zeiten(N, cv, SEED_AUSWAHL, TEILE, WDH)
    S_pruef = zeiten(N, cv, SEED_PRUEFUNG, TEILE, WDH)
    out = []
    for B in B_ZELLEN:
        x_wahl = L.durchsatz(S_wahl, puffer[B], VORLAUF, faktoren)
        x_pruef = L.durchsatz(S_pruef, puffer[B], VORLAUF, faktoren)
        basis_i = namen.index(("gekruemmt", 0.0))
        rec = {"N": N, "cv": cv, "B": B, "durchsatz": float(x_pruef[basis_i].mean())}
        for form, gitter in GITTER.items():
            idx = [namen.index((form, a)) for a in gitter]
            wahl = [float((x_wahl[i] / x_wahl[basis_i]).mean()) for i in idx]
            k = idx[int(np.argmax(wahl))]
            g, se = mittelwert_fehler(x_pruef[k] / x_pruef[basis_i] - 1)
            rec[form] = {"a": namen[k][1], "gewinn": g, "se": se, "wahl": max(wahl) - 1}
        rec["form"] = max(GITTER, key=lambda f: rec[f]["wahl"])        # Auswahlsatz, nicht Prüfsatz
        out.append(rec)
    return out


def platz_zelle(N: int, cv: float, teile: int, vorlauf: int, wdh: int, formen_gitter=None) -> dict:
    """Ein Pufferplatz (Stelle auf dem Auswahlsatz aus allen Stellen gewählt) und ein Platz je Übergang, bewertet auf dem Prüfsatz; B = 0 sonst."""
    S_wahl = zeiten(N, cv, SEED_AUSWAHL, teile, wdh)
    puffer = np.vstack([np.zeros((1, N - 1), int), L.ein_platz(N)])
    x_wahl = L.durchsatz(S_wahl, puffer, vorlauf)
    stelle = int(np.argmax((x_wahl[1:] / x_wahl[0]).mean(axis=1)))
    del x_wahl
    faktoren = [np.ones(N)]
    namen = [("keine", 0.0)]
    if formen_gitter:
        for form, gitter in formen_gitter.items():
            for a in gitter:
                faktoren.append(BW.mittel(N, a, form))
                namen.append((form, a))
    bowl_wahl = {}
    if formen_gitter:
        x = L.durchsatz(S_wahl, np.zeros((len(namen), N - 1), int), vorlauf, np.array(faktoren))
        for form, gitter in formen_gitter.items():
            idx = [namen.index((form, a)) for a in gitter]
            wahl = [float((x[i] / x[0]).mean()) for i in idx]
            bowl_wahl[form] = (namen[idx[int(np.argmax(wahl))]][1], max(wahl) - 1)
    del S_wahl
    S = zeiten(N, cv, SEED_PRUEFUNG, teile, wdh)
    eins = np.zeros(N - 1, int)
    eins[stelle] = 1
    mitte = np.zeros(N - 1, int)
    mitte[(N - 2) // 2] = 1
    x = L.durchsatz(S, np.vstack([np.zeros(N - 1, int), eins, mitte, np.ones(N - 1, int)]), vorlauf)
    g1, s1 = mittelwert_fehler(x[1] / x[0] - 1)
    gm, sm = mittelwert_fehler(x[2] / x[0] - 1)
    gj, sj = mittelwert_fehler(x[3] / x[0] - 1)
    out = {
        "N": N, "cv": cv, "teile": teile, "wdh": wdh, "durchsatz": float(x[0].mean()), "stelle": stelle + 1,
        "ein_platz": g1, "ein_platz_se": s1, "mitte": gm, "mitte_se": sm, "je_uebergang": gj, "je_uebergang_se": sj,
    }
    if formen_gitter:
        faktoren = [np.ones(N)] + [BW.mittel(N, a, form) for form, (a, _) in bowl_wahl.items()]
        x = L.durchsatz(S, np.zeros((len(faktoren), N - 1), int), vorlauf, np.array(faktoren))
        for k, (form, (a, wahl)) in enumerate(bowl_wahl.items(), start=1):
            g, se = mittelwert_fehler(x[k] / x[0] - 1)
            out[form] = {"a": a, "gewinn": g, "se": se, "wahl": wahl}
        out["form"] = max(bowl_wahl, key=lambda f: out[f]["wahl"])    # Auswahlsatz, nicht Prüfsatz
    return out


LANG_GITTER = {"gekruemmt": (0.05, 0.1, 0.15, 0.2, 0.3), "enden": (0.1, 0.2, 0.3, 0.4, 0.6)}


def rechne(zeigen: bool = True) -> dict:
    def sag(*a):
        if zeigen:
            print(*a, flush=True)

    exakt = []
    for B, Ns in ((0, range(3, 9)), (1, range(3, 8))):
        for N in Ns:
            exakt.append(exakt_fall(N, B))
            sag("exakt", N, B, "fertig")
    daten = {"exakt": exakt, "plaetze_insgesamt": plaetze_insgesamt()}
    daten["zellen"] = []
    for N in N_ZELLEN:
        for cv in CV_ZELLEN:
            daten["zellen"] += zellen_fuer(N, cv)
            sag("zellen", N, cv, "fertig")
    daten["platz"] = []
    for N in N_ZELLEN:
        for cv in CV_ZELLEN:
            daten["platz"].append(platz_zelle(N, cv, TEILE, VORLAUF, WDH))
            sag("platz", N, cv, "fertig")
    daten["lang"] = []
    for cv in LANG_CV:
        daten["lang"].append(platz_zelle(LANG_N, cv, LANG_TEILE, LANG_VORLAUF, LANG_WDH, LANG_GITTER))
        sag("lang", cv, "fertig")
    daten["lang_doppelt"] = [platz_zelle(LANG_N, 1.0, 2 * LANG_TEILE, 2 * LANG_VORLAUF, LANG_WDH, LANG_GITTER)]
    sag("lang_doppelt fertig")
    daten["einstellungen"] = {
        "teile": TEILE, "vorlauf": VORLAUF, "wdh": WDH, "lang_teile": LANG_TEILE, "lang_vorlauf": LANG_VORLAUF, "lang_wdh": LANG_WDH,
        "gitter": {k: list(v) for k, v in GITTER.items()}, "lang_gitter": {k: list(v) for k, v in LANG_GITTER.items()},
    }
    return daten


def vergleiche(a, b, pfad="", fehler=None) -> list:
    fehler = [] if fehler is None else fehler
    if isinstance(a, dict):
        for k in set(a) | set(b or {}):
            vergleiche(a.get(k), (b or {}).get(k), f"{pfad}.{k}", fehler)
    elif isinstance(a, list):
        if not isinstance(b, list) or len(a) != len(b):
            fehler.append((pfad, "Länge"))
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                vergleiche(x, y, f"{pfad}[{i}]", fehler)
    elif isinstance(a, float) or isinstance(b, float):
        tol = 1e-4 if "optimum.mittel" in pfad else (1e-6 if ".se" not in pfad else 1e-6)
        if a is None or b is None or abs(a - b) > tol:
            fehler.append((pfad, a, b))
    elif a != b:
        fehler.append((pfad, a, b))
    return fehler


def main(check: bool) -> int:
    daten = rechne()
    if check:
        alt = json.loads(AUSGABE.read_text(encoding="utf-8"))
        fehler = vergleiche(alt, json.loads(json.dumps(daten)))
        for f in fehler[:30]:
            print("Abweichung", *f)
        print(f"GEPRÜFT: {len(fehler)} Abweichungen")
        return 1 if fehler else 0
    AUSGABE.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    print("geschrieben", AUSGABE)
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv))
