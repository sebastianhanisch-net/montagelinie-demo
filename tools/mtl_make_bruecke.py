"""Die Brücke (vorgerechnet nach data/bruecke.json): Bowl-Verteilung mit ganzen Arbeitsschritten gegen die glatte Zuordnung.

24 Instanzen mit 30 Arbeitsschritten (3,5 je Station) und 24 mit 60 (6 je Station), Ordnungsstärke 0,5, Zeiten 1..20. m = kleinste Stationszahl
zum Takt, c* = kleinste Taktzeit bei m (beides CP-SAT, nur Status OPTIMAL; Instanzen ohne Beweis werden ersetzt und gezählt). Zuordnungen auf
genau m Stationen: "glatt" = kleinste Summe quadrierter Abweichungen vom Lastmittel bei Höchstlast <= c*; "bowl a" = Ziellasten
Mittel * (1 + a * g_i)/Mittel(1 + a g) mit g_i = x_i² - Mittel(x²), Höchstlast <= 1,3 c*. Arbeitsschrittzeiten gammaverteilt (cv 0,3; 1),
50 Wiederholungen, 2500 Teile, Vorlauf 700, B = 0 und 1, gemeinsame Zufallszahlen je Arbeitsschritt. Gewinn je Instanz: Mittel der
Verhältnisse bowl/glatt - 1 je Wiederholung.
Die Zuordnungen "glatt" und "bowl a" sind nur beim Status OPTIMAL als beste zu ihrem Ziel bewiesen; bei FEASIBLE ist es die beste, die in der
Zeitgrenze (ZEIT_PROFIL) gefunden wurde. Der Status steht je Zuordnung in der Datei; die Höchstlastgrenze hält jede Zuordnung ein.

Aufruf: python tools/mtl_make_bruecke.py [--check]. Braucht OR-Tools (requirements-dev.txt). --check prüft die gespeicherten Zuordnungen
(Zulässigkeit, c* neu bewiesen) und rechnet die Simulation auf ihnen neu (nicht die Zuordnungen selbst: bei Gleichständen wählt CP-SAT beliebig)."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import mtl_experimente as E  # noqa: E402
import mtl_line as L  # noqa: E402
import mtl_salbp as S  # noqa: E402

AUSGABE = ROOT / "data" / "bruecke.json"
KLASSEN = (("30 Schritte", 30, 3.5), ("60 Schritte", 60, 6.0))
JE_KLASSE = 24
FORMEN = {"glatt": 0.0, "bowl0.1": 0.1, "bowl0.2": 0.2}
CVS, BS = (0.3, 1.0), (0, 1)
TEILE, VORLAUF, WDH = 2500, 700, 50
ZEIT_EXAKT, ZEIT_PROFIL = 20.0, 10.0
SEED_BASIS = 8000


def ziellasten(summe: int, m: int, a: float) -> np.ndarray:
    x = np.linspace(-1, 1, m)
    w = 1 + a * (x**2 - np.mean(x**2))
    return summe * w / w.sum()


def zuordnen(n: int, je: float, seed: int):
    """Instanz samt bewiesenem m und c* und den drei Zuordnungen; None, wenn m oder c* nicht bewiesen sind."""
    import mtl_cpsat

    inst = S.erzeugen(n, 0.5, "gleichverteilt", seed)
    c = S.takt_aus_stationszahl(inst, je)
    ub = min(max(z) + 1 for z in S.alle_regeln(inst, c).values())
    m, status, _ = mtl_cpsat.salbp1(inst, c, ub, ZEIT_EXAKT)
    if status != "OPTIMAL":
        return None
    cstern, status, _ = mtl_cpsat.salbp2(inst, m, ZEIT_EXAKT)
    if status != "OPTIMAL":
        return None
    out = {"n": n, "seed": seed, "c": c, "m": m, "cstern": cstern, "t": list(inst.t), "pred": [list(p) for p in inst.pred], "zuordnungen": {}}
    for name, a in FORMEN.items():
        deckel = cstern if name == "glatt" else math.floor(1.3 * cstern)
        station, st = mtl_cpsat.profil(inst, m, deckel, ziellasten(inst.summe, m, a), ZEIT_PROFIL)
        assert station is not None, (seed, name, st)
        assert not S.pruefe_zuordnung(inst, station, deckel)
        out["zuordnungen"][name] = {"station": station, "lasten": S.lasten(inst, station), "status": st}
    return out


def simuliere(rec: dict) -> list:
    inst = S.Instanz(tuple(rec["t"]), tuple(tuple(p) for p in rec["pred"]))
    ergebnisse = []
    for cv in CVS:
        G = L.einheitszeiten(rec["seed"], (inst.n, TEILE, WDH), cv)
        for B in BS:
            x = {}
            for name, z in rec["zuordnungen"].items():
                x[name] = L.durchsatz(E.stationszeiten(inst, z["station"], G), B, VORLAUF)[0]
            for name in FORMEN:
                if name == "glatt":
                    continue
                d = x[name] / x["glatt"] - 1
                ergebnisse.append(
                    {"cv": cv, "B": B, "form": name, "gewinn": float(d.mean()), "se": float(d.std(ddof=1) / math.sqrt(WDH)), "x_glatt": float(x["glatt"].mean())}
                )
    return ergebnisse


def rechne(zeigen: bool = True) -> dict:
    instanzen, ausgelassen = [], []
    for k, (klasse, n, je) in enumerate(KLASSEN):
        seed = SEED_BASIS + 1000 * k
        zahl = 0
        while zahl < JE_KLASSE:
            rec = zuordnen(n, je, seed)
            if rec is None:
                ausgelassen.append({"klasse": klasse, "seed": seed})
            else:
                rec["klasse"] = klasse
                rec["ergebnisse"] = simuliere(rec)
                instanzen.append(rec)
                zahl += 1
                if zeigen:
                    print(klasse, zahl, "m", rec["m"], "c*", rec["cstern"], {n_: max(z["lasten"]) for n_, z in rec["zuordnungen"].items()}, flush=True)
            seed += 1
    return {"instanzen": instanzen, "ausgelassen": ausgelassen, "einstellungen": {"teile": TEILE, "vorlauf": VORLAUF, "wdh": WDH}}


def pruefe(daten: dict) -> int:
    import mtl_cpsat

    fehler = 0
    for rec in daten["instanzen"]:
        inst = S.Instanz(tuple(rec["t"]), tuple(tuple(p) for p in rec["pred"]))
        neu = S.erzeugen(rec["n"], 0.5, "gleichverteilt", rec["seed"])
        fehler += neu != inst
        ub = min(max(z) + 1 for z in S.alle_regeln(inst, rec["c"]).values())
        m, status, _ = mtl_cpsat.salbp1(inst, rec["c"], ub, ZEIT_EXAKT)
        fehler += not (status == "OPTIMAL" and m == rec["m"])
        cstern, status, _ = mtl_cpsat.salbp2(inst, rec["m"], ZEIT_EXAKT)
        fehler += not (status == "OPTIMAL" and cstern == rec["cstern"])
        for name, z in rec["zuordnungen"].items():
            deckel = rec["cstern"] if name == "glatt" else math.floor(1.3 * rec["cstern"])
            fehler += bool(S.pruefe_zuordnung(inst, z["station"], deckel))
            fehler += max(z["station"]) + 1 != rec["m"]
            fehler += S.lasten(inst, z["station"]) != z["lasten"]
        for a, b in zip(rec["ergebnisse"], simuliere(rec)):
            fehler += abs(a["gewinn"] - b["gewinn"]) > 1e-6
        print("geprüft", rec["klasse"], rec["seed"], "Fehler bisher", fehler, flush=True)
    return fehler


def main(check: bool) -> int:
    if check:
        daten = json.loads(AUSGABE.read_text(encoding="utf-8"))
        fehler = pruefe(daten)
        print(f"GEPRÜFT: {len(daten['instanzen'])} Instanzen, {fehler} Abweichungen")
        return 1 if fehler else 0
    daten = rechne()
    AUSGABE.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    print("geschrieben", AUSGABE, len(daten["instanzen"]), "Instanzen,", len(daten["ausgelassen"]), "ausgelassen")
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv))
