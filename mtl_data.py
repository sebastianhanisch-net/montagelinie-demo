"""Vorgerechnete Messreihen (data/*.json, erzeugt mit tools/mtl_make_*.py) und die daraus gezählten Kennzahlen."""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

import mtl_salbp as S

DATA = Path(__file__).resolve().parent / "data"


@lru_cache(maxsize=None)
def lade(name: str) -> dict:
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


# --- Abstimmung -----------------------------------------------------------------------------------------------------------------------------

REGEL_SPALTEN = S.REGELN + ("beste", "zufall100")


def _wert(z: dict, name: str) -> int:
    return min(z[r] for r in S.REGELN) if name == "beste" else z[name]


def salbp_kennzahlen(zeilen: list | None = None) -> dict:
    """Zählungen über die bewiesen gelösten Instanzen (die unbewiesenen sind ausgeschlossen und gezählt)."""
    alle = lade("salbp")["instanzen"] if zeilen is None else zeilen
    bew = [z for z in alle if z["bewiesen"]]
    n = len(bew)
    regeln = {}
    for name in REGEL_SPALTEN:
        luecken = [_wert(z, name) - z["opt"] for z in bew]
        regeln[name] = {"optimal": sum(g == 0 for g in luecken), "anteil": sum(g == 0 for g in luecken) / n, "mittel": float(np.mean(luecken)), "max": max(luecken)}
    rpw_verfehlt = [z for z in bew if z["positionsgewicht"] > z["lb1"]]
    je_n = {}
    for nn in sorted({z["n"] for z in bew}):
        t = [z for z in bew if z["n"] == nn]
        je_n[nn] = {
            "instanzen": len(t),
            "beste_optimal": sum(_wert(z, "beste") == z["opt"] for z in t),
            "zufall_besser": sum(z["zufall100"] < _wert(z, "beste") for z in t),
            "zufall_schlechter": sum(z["zufall100"] > _wert(z, "beste") for z in t),
        }
    lb_diff = [z["opt"] - z["lb1"] for z in bew]
    lg = [z for z in bew if z["je"] == 6.0 and z["n"] == 70]
    takt = [z["takt"] for z in alle if z.get("takt") and z["takt"]["opt"] is not None]
    takt_kz = {"instanzen": len(takt), "gleich_lb": sum(t["opt"] == t["lb"] for t in takt)}
    ueber = [(t["opt"] - t["lb"]) / t["lb"] for t in takt]
    takt_kz["ueber_lb_mittel"], takt_kz["ueber_lb_max"] = float(np.mean(ueber)), float(max(ueber))
    for name in S.REGELN + ("beste",):
        g = [((min(t[r] for r in S.REGELN) if name == "beste" else t[name]) - t["opt"]) / t["opt"] for t in takt]
        takt_kz[name] = {"mittel": float(np.mean(g)), "max": float(max(g)), "optimal": sum(v == 0 for v in g)}
    return {
        "alle": len(alle),
        "bewiesen": n,
        "unbewiesen": len(alle) - n,
        "quelle_eigen": sum(z["quelle"] == "eigenes Verfahren" for z in alle),
        "beide_gleich": sum(z["cpsat_gleich_eigen"] for z in alle),
        "regeln": regeln,
        "verschieden": sum(len({z[r] for r in S.REGELN}) > 1 for z in alle),
        "lb1_trifft": sum(d == 0 for d in lb_diff),
        "lb_trifft": sum(z["opt"] == max(z["lb1"], z["lb2"]) for z in bew),
        "lb1_verteilung": {k: lb_diff.count(k) for k in sorted(set(lb_diff))},
        "lb1_max": max(lb_diff),
        "lb1_n70_je6": (sum(z["opt"] == z["lb1"] for z in lg), len(lg)),
        "rpw_verfehlt_lb": len(rpw_verfehlt),
        "rpw_verfehlt_trotzdem_optimal": sum(z["positionsgewicht"] == z["opt"] for z in rpw_verfehlt),
        "laengste_besser_pw": sum(z["laengste"] < z["positionsgewicht"] for z in bew),
        "laengste_schlechter_pw": sum(z["laengste"] > z["positionsgewicht"] for z in bew),
        "laengste_gleich_pw": sum(z["laengste"] == z["positionsgewicht"] for z in bew),
        "je_n": je_n,
        "takt": takt_kz,
    }


def vorzeichentest(besser: int, schlechter: int) -> float:
    """Zweiseitiger exakter Vorzeichentest (Gleichstände ausgeschlossen)."""
    n, k = besser + schlechter, min(besser, schlechter)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
    return min(1.0, 2 * p)


# --- Hebel ------------------------------------------------------------------------------------------------------------------------------------

HEBEL_NAMEN = ("regel", "platz_best", "platz_schlecht", "je_uebergang", "halbe_streuung")


def hebel_kennzahlen() -> dict:
    inst = lade("hebel")["instanzen"]
    out = {"instanzen": len(inst), "je_cv": {}}
    for k, eintrag in enumerate(inst[0]["je_cv"]):
        cv = eintrag["cv"]
        werte = {name: np.array([i["je_cv"][k][name] for i in inst]) for name in HEBEL_NAMEN}
        out["je_cv"][cv] = {
            name: {"mittel": float(v.mean()), "median": float(np.median(v)), "min": float(v.min()), "max": float(v.max()),
                   "positiv": int((v > 1e-12).sum()), "negativ": int((v < -1e-12).sum()), "null": int((np.abs(v) <= 1e-12).sum())}
            for name, v in werte.items()
        }
        out["je_cv"][cv]["anteil_ideal"] = float(np.mean([i["je_cv"][k]["anteil_ideal"] for i in inst]))
        out["je_cv"][cv]["je_uebergang_ueber_halb"] = int((werte["je_uebergang"] > werte["halbe_streuung"]).sum())
        out["je_cv"][cv]["regel_besser_sicher"] = sum(i["je_cv"][k]["regel"] > max(2 * i["je_cv"][k]["regel_se"], 1e-12) for i in inst)
    m = [i["m"] for i in inst]
    out["stationen"] = (min(m), max(m))
    return out


def je_station_kennzahlen() -> list:
    """Je Takt-Stufe (Schritte je Station): ein Platz je Übergang gegen die halbierte Streuung, Mittel und Zahl der Instanzen, in denen der Platz vorn liegt."""
    out = []
    for r in lade("hebel")["je_station_reihe"]:
        zeile = {"je_station": r["je_station"], "stationen": (min(r["stationen"]), max(r["stationen"])), "instanzen": len(r["stationen"]), "je_cv": {}}
        for e in r["je_cv"]:
            a, b = np.array(e["je_uebergang"]), np.array(e["halbe_streuung"])
            zeile["je_cv"][e["cv"]] = {"je_uebergang": float(a.mean()), "halbe_streuung": float(b.mean()), "uebergang_vorn": int((a > b).sum())}
        out.append(zeile)
    return out


# --- Bowl -------------------------------------------------------------------------------------------------------------------------------------

def bowl_exakt(N: int, B: int) -> dict | None:
    for f in lade("bowl")["exakt"]:
        if f["N"] == N and f["B"] == B:
            return f
    return None


def gewaehlte_form(zelle: dict) -> dict:
    """Werte der Bowl-Form, die auf dem Auswahlsatz gewählt wurde (bewertet auf dem Prüfsatz); nicht das Maximum über die Prüfwerte."""
    return zelle[zelle["form"]]


def zellen_kennzahlen() -> dict:
    z = lade("bowl")["zellen"]
    wahl = [gewaehlte_form(c) for c in z]
    sicher = [w["a"] > 0 and w["gewinn"] > 2 * w["se"] for w in wahl]
    ohne = [(c["cv"], c["B"], c["N"]) for c, w in zip(z, wahl) if w["a"] == 0]
    je = {(c["N"], c["cv"], c["B"]): w["gewinn"] for c, w in zip(z, wahl)}
    return {
        "zellen": len(z), "max": float(max(je.values())), "min": float(min(je.values())), "sicher": sum(sicher), "ohne_unwucht": ohne, "je": je,
    }


def platz_zelle(N: int, cv: float) -> dict | None:
    for c in lade("bowl")["platz"]:
        if c["N"] == N and c["cv"] == cv:
            return c
    return None


def lang_zelle(cv: float) -> dict | None:
    for c in lade("bowl")["lang"]:
        if c["cv"] == cv:
            return c
    return None


def platz_gegen_bowl() -> dict:
    """In wie vielen der 20 Zellen (N <= 31, B = 0) bringt ein Pufferplatz mehr als die gewählte Bowl-Form?"""
    kz = zellen_kennzahlen()["je"]
    daten = lade("bowl")["platz"]
    vorn = [(c["N"], c["cv"]) for c in daten if c["ein_platz"] > kz[(c["N"], c["cv"], 0)]]
    return {"zellen": len(daten), "platz_vorn": len(vorn), "bowl_vorn": [(c["N"], c["cv"]) for c in daten if (c["N"], c["cv"]) not in vorn]}


# --- Brücke -------------------------------------------------------------------------------------------------------------------------------------

def bruecke_instanzen() -> list:
    return lade("bruecke")["instanzen"]


def bruecke_zelle(klasse: str, form: str, cv: float, B: int) -> dict:
    """Mittel, Spanne und Zahl der positiven Instanzen einer Zelle (Klasse, Form, cv, B)."""
    werte = [e["gewinn"] for i in bruecke_instanzen() if i["klasse"] == klasse for e in i["ergebnisse"] if e["form"] == form and e["cv"] == cv and e["B"] == B]
    ueber = [max(i["zuordnungen"][form]["lasten"]) / i["cstern"] - 1 for i in bruecke_instanzen() if i["klasse"] == klasse]
    return {"mittel": float(np.mean(werte)), "min": float(min(werte)), "max": float(max(werte)), "positiv": sum(w > 0 for w in werte), "n": len(werte), "ueberlast": float(np.mean(ueber))}


def bruecke_kennzahlen() -> dict:
    zellen = {}
    klassen = sorted({i["klasse"] for i in bruecke_instanzen()})
    for klasse in klassen:
        for form in ("bowl0.1", "bowl0.2"):
            for cv in (0.3, 1.0):
                for B in (0, 1):
                    zellen[(klasse, form, cv, B)] = bruecke_zelle(klasse, form, cv, B)
    mittel = [z["mittel"] for z in zellen.values()]
    return {"instanzen": len(bruecke_instanzen()), "zellen": zellen, "max_mittel": max(mittel), "min_mittel": min(mittel), "positive_zellen": sum(m > 0 for m in mittel), "klassen": klassen}
