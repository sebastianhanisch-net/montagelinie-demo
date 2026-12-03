"""Die Hebel auf 20 Instanzen (vorgerechnet nach data/hebel.json): Regel statt Optimum, ein Pufferplatz, ein Platz je Übergang, halbe Streuung.

20 Zufalls-Instanzen mit 30 Arbeitsschritten, Ordnungsstärke 0,5, Zeiten 1..20, Takt aus 3,5 Schritten je Station; m = Optimum der Stationszahl
(eigenes exaktes Verfahren), c* = kleinste Taktzeit bei m, darunter kleinste Quadratsumme der Lasten. Zeiten je Arbeitsschritt gammaverteilt
(cv 0; 0,3; 1), Stationszeit = Summe, Blockieren nach der Bedienung, 50 Wiederholungen, 2500 Teile, Vorlauf 700. Bezug jeder Zahl: die optimal
abgestimmte Linie ohne Puffer beim selben cv.

Zweite Reihe "je_station_reihe": dieselben 20 Instanzen mit anderem Takt (2; 3,5; 5; 7,5; 10 Schritte je Station), cv 0,3 und 1: ein Platz je Übergang
gegen die halbierte Streuung. Die Rangfolge der beiden hängt an der Zahl der Schritte je Station.

Aufruf: python tools/mtl_make_hebel.py [--check]"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import mtl_experimente as E  # noqa: E402
import mtl_salbp as S  # noqa: E402

AUSGABE = ROOT / "data" / "hebel.json"
INSTANZEN = 20
SCHRITTE, ORDNUNG, ART, JE_STATION = 30, 0.5, "gleichverteilt", 3.5
TEILE, VORLAUF, WDH = 2500, 700, 50
CVS = (0.0, 0.3, 1.0)
SEED_BASIS = 7000
JE_STATION_REIHE = (2.0, 3.5, 5.0, 7.5, 10.0)
CVS_REIHE = (0.3, 1.0)


def rechne_instanz(i: int) -> dict:
    inst = S.erzeugen(SCHRITTE, ORDNUNG, ART, SEED_BASIS + i)
    c = S.takt_aus_stationszahl(inst, JE_STATION)
    out = {"seed": SEED_BASIS + i, "c": c, "je_cv": []}
    for cv in CVS:
        h = E.hebel(inst, c, cv, SEED_BASIS + i, TEILE, VORLAUF, WDH)
        out.update(m=h["m"], cstern=h["cstern"], c_regel=h["c_regel"], regel=h["regel"], lasten_opt=h["lasten_opt"], lasten_regel=h["lasten_regel"])
        werte = E.hebel_werte(h)
        out["je_cv"].append({"cv": cv, "anteil_ideal": h["anteil_ideal"], **werte, "regel_se": h["regel_aenderung"][1], "stelle_best": h["platz_best"][1]})
    return out


def rechne_reihe(je_station: float) -> dict:
    """Dieselben Instanzen mit dem Takt zu `je_station` Schritten je Station: je Übergang ein Platz gegen halbierte Streuung."""
    out = {"je_station": je_station, "stationen": [], "je_cv": [{"cv": cv, "je_uebergang": [], "halbe_streuung": []} for cv in CVS_REIHE]}
    for i in range(INSTANZEN):
        inst = S.erzeugen(SCHRITTE, ORDNUNG, ART, SEED_BASIS + i)
        c = S.takt_aus_stationszahl(inst, je_station)
        for eintrag in out["je_cv"]:
            h = E.hebel(inst, c, eintrag["cv"], SEED_BASIS + i, TEILE, VORLAUF, WDH)
            eintrag["je_uebergang"].append(h["je_uebergang"][0])
            eintrag["halbe_streuung"].append(h["halbe_streuung"][0])
        out["stationen"].append(h["m"])
    return out


def rechne(zeigen: bool = True) -> dict:
    zeilen = []
    for i in range(INSTANZEN):
        zeilen.append(rechne_instanz(i))
        if zeigen:
            print("Instanz", i, "m", zeilen[-1]["m"], "c*", zeilen[-1]["cstern"], flush=True)
    reihe = []
    for je in JE_STATION_REIHE:
        reihe.append(rechne_reihe(je))
        if zeigen:
            print("Schritte je Station", je, "Stationen", sorted(set(reihe[-1]["stationen"])), flush=True)
    return {"instanzen": zeilen, "je_station_reihe": reihe, "einstellungen": {"teile": TEILE, "vorlauf": VORLAUF, "wdh": WDH, "n": SCHRITTE, "ordnung": ORDNUNG, "je_station": JE_STATION}}


def main(check: bool) -> int:
    daten = json.loads(json.dumps(rechne()))
    if check:
        alt = json.loads(AUSGABE.read_text(encoding="utf-8"))
        fehler = 0
        for a, b in zip(alt["instanzen"], daten["instanzen"]):
            for k in ("seed", "c", "m", "cstern", "c_regel", "regel", "lasten_opt", "lasten_regel"):
                fehler += a[k] != b[k]
            for x, y in zip(a["je_cv"], b["je_cv"]):
                fehler += any(not np.isclose(x[k], y[k], rtol=1e-6, atol=1e-6) for k in ("anteil_ideal", "regel", "regel_se", "platz_best", "platz_schlecht", "je_uebergang", "halbe_streuung"))
        for a, b in zip(alt["je_station_reihe"], daten["je_station_reihe"]):
            fehler += a["stationen"] != b["stationen"] or a["je_station"] != b["je_station"]
            for x, y in zip(a["je_cv"], b["je_cv"]):
                fehler += any(not np.allclose(x[k], y[k], rtol=1e-6, atol=1e-6) for k in ("je_uebergang", "halbe_streuung"))
        fehler += len(alt["je_station_reihe"]) != len(daten["je_station_reihe"])
        print(f"GEPRÜFT: {len(daten['instanzen'])} Instanzen und {len(daten['je_station_reihe'])} Takt-Stufen, {fehler} Abweichungen")
        return 1 if fehler or len(alt["instanzen"]) != len(daten["instanzen"]) else 0
    AUSGABE.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    print("geschrieben", AUSGABE)
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv))
