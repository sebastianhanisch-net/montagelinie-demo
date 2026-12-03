"""Messreihe Abstimmung: Prioritätsregeln gegen Optimum und Untergrenze (vorgerechnet nach data/salbp.json).

432 Instanzen: n in {20, 40, 70} x Ordnungsstärke {0,2; 0,5; 0,8} x Zeiten {gleichverteilt, zweigipflig} x {3; 6} Aufgaben je Station x 12 Zufalls-Seeds.
Takt je Instanz: max(längster Schritt, aufgerundet Summe durch die Ziel-Stationszahl). Optimum: eigenes exaktes Verfahren, solange höchstens
DP_GRENZE abgeschlossene Mengen, sonst CP-SAT (15 s, nur Status OPTIMAL zählt). Wo beide laufen, müssen sie übereinstimmen.
SALBP-2 (kleinste Taktzeit bei m = Optimum) für n <= 40. Zum Vergleich: beste von 100 zufälligen Prioritäten (Zufalls-Seed aus dem Instanz-Seed).

Aufruf: python tools/mtl_make_salbp.py [--check]. Braucht OR-Tools (requirements-dev.txt). --check rechnet alles neu und vergleicht."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import mtl_salbp as S  # noqa: E402
from mtl_rng import SplitMix64  # noqa: E402
from mtl_zufall import strom  # noqa: E402

AUSGABE = ROOT / "data" / "salbp.json"
N_WERTE = (20, 40, 70)
ORDNUNGEN = (0.2, 0.5, 0.8)
JE_STATION = (3.0, 6.0)
SEEDS_JE_ZELLE = 12
DP_GRENZE = 400_000
ZUFALL_LAEUFE = 100
ZEIT_CPSAT = 15.0


def zellen() -> list:
    out = []
    nummer = 0
    for n in N_WERTE:
        for ordnung in ORDNUNGEN:
            for art in S.ZEITARTEN:
                for je in JE_STATION:
                    for s in range(SEEDS_JE_ZELLE):
                        out.append({"n": n, "ordnung": ordnung, "art": art, "je": je, "seed": 10_000 + nummer * 100 + s})
                    nummer += 1
    return out


def zufall_beste(inst, c: int, seed: int) -> int:
    rng = SplitMix64(strom(301, seed))
    beste = 10**9
    for _ in range(ZUFALL_LAEUFE):
        schluessel = [(rng.random(),) for _ in range(inst.n)]
        beste = min(beste, max(S.stationsregel(inst, c, schluessel)) + 1)
    return beste


def rechne(zelle: dict, mit_cpsat: bool = True) -> dict:
    import mtl_cpsat

    inst = S.erzeugen(zelle["n"], zelle["ordnung"], zelle["art"], zelle["seed"])
    c = S.takt_aus_stationszahl(inst, zelle["je"])
    regeln = {r: max(z) + 1 for r, z in S.alle_regeln(inst, c).items()}
    zuf = zufall_beste(inst, c, zelle["seed"])
    out = dict(zelle)
    out.update(
        os_ist=round(S.ordnungsstaerke(inst), 4), c=c, summe=inst.summe, lb1=S.lb1(inst, c), lb2=S.lb2(inst, c), zufall100=zuf, **regeln
    )
    ub = min(min(regeln.values()), zuf)
    mengen = None
    try:
        mengen = S.Mengen(inst, DP_GRENZE)
    except S.ZuGross:
        pass
    m_dp = None
    if mengen is not None:
        m_dp, station = mengen.loese(c)
        assert not S.pruefe_zuordnung(inst, station, c)
    m_cp, status = None, None
    if mit_cpsat:
        m_cp, status, station = mtl_cpsat.salbp1(inst, c, ub, ZEIT_CPSAT)
        if station is not None:
            assert not S.pruefe_zuordnung(inst, station, c)
        if m_dp is not None and status == "OPTIMAL":
            assert m_dp == m_cp, (zelle, m_dp, m_cp)
    if m_dp is not None:
        out.update(opt=m_dp, quelle="eigenes Verfahren", bewiesen=True)
    elif status == "OPTIMAL":
        out.update(opt=m_cp, quelle="CP-SAT", bewiesen=True)
    else:
        out.update(opt=m_cp, quelle="CP-SAT", bewiesen=False)
    out["cpsat_gleich_eigen"] = bool(m_dp is not None and status == "OPTIMAL")
    # SALBP-2 bei m = Optimum
    if zelle["n"] <= 40 and out["bewiesen"]:
        m = out["opt"]
        je = S.regel_taktzeiten(inst, m)
        c2, c2_status = None, None
        if mengen is not None:
            c2 = mengen.kleinster_takt(m)[0]
            c2_status = "eigenes Verfahren"
        elif mit_cpsat:
            wert, st, _ = mtl_cpsat.salbp2(inst, m, ZEIT_CPSAT)
            if st == "OPTIMAL":
                c2, c2_status = wert, "CP-SAT"
        out["takt"] = {"m": m, "opt": c2, "quelle": c2_status, "lb": S.lb_takt(inst, m), **{r: v[0] for r, v in je.items()}}
    return out


def main(check: bool) -> int:
    zeilen = []
    for k, zelle in enumerate(zellen()):
        zeilen.append(rechne(zelle))
        if k % 36 == 35:
            print(f"{k + 1} Instanzen", flush=True)
    daten = {"instanzen": zeilen, "dp_grenze": DP_GRENZE, "zufall_laeufe": ZUFALL_LAEUFE, "zeit_cpsat": ZEIT_CPSAT}
    if check:
        alt = json.loads(AUSGABE.read_text(encoding="utf-8"))["instanzen"]
        fehler = 0
        for a, b in zip(alt, zeilen):
            # Unbewiesene CP-SAT-Lösungen hängen an der Rechenzeit; verglichen wird dort nur, dass sie unbewiesen bleiben darf
            felder = set(a) | set(b)
            if not (a["bewiesen"] and b["bewiesen"]):
                felder -= {"opt", "bewiesen", "takt", "quelle", "cpsat_gleich_eigen"}
            felder -= {"quelle", "cpsat_gleich_eigen"}
            for f in felder:
                x, y = a.get(f), b.get(f)
                if f == "takt" and x and y:
                    x = {k: v for k, v in x.items() if k != "quelle"}
                    y = {k: v for k, v in y.items() if k != "quelle"}
                if x != y:
                    fehler += 1
                    print("Abweichung", a["seed"], f, x, y)
        print(f"GEPRÜFT: {len(zeilen)} Instanzen, {fehler} Abweichungen")
        return 1 if fehler or len(alt) != len(zeilen) else 0
    AUSGABE.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    print("geschrieben", AUSGABE, len(zeilen), "Instanzen")
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv))
