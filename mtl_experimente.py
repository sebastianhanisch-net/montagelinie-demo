"""Die sechs Experimente als reine Rechnungen (ohne Streamlit). Anzeige und Verdikte liegen in app.py und mtl_evaluation.py."""

from __future__ import annotations

import numpy as np

import mtl_bowl as BW
import mtl_chain as K
import mtl_constants as C
import mtl_data as D
import mtl_line as L
import mtl_salbp as S


def handbeispiel() -> S.Instanz:
    return S.Instanz(C.HANDBEISPIEL_T, C.HANDBEISPIEL_PRED)


def instanz(quelle: str, n: int, ordnung: float, art: str, seed: int) -> S.Instanz:
    if quelle == "hand":
        return handbeispiel()
    return S.erzeugen(n, ordnung, art, seed)


# --- Experimente 1 und 2: Abstimmung ------------------------------------------------------------------------------------------------------

def abstimmung(inst: S.Instanz, c: int) -> dict:
    """Prioritätsregeln, exaktes Verfahren und Schranken zur Taktzeit c. Ist ein Schritt länger als c, ist die Aufgabe nicht lösbar."""
    out = {"loesbar": inst.tmax <= c, "tmax": inst.tmax, "lb1": S.lb1(inst, c), "lb2": S.lb2(inst, c), "ordnung": S.ordnungsstaerke(inst), "c": c}
    if not out["loesbar"]:
        return out
    regeln = {}
    for r, z in S.alle_regeln(inst, c).items():
        regeln[r] = {"m": max(z) + 1, "station": z, "lasten": S.lasten(inst, z), "fehler": S.pruefe_zuordnung(inst, z, c)}
    out["regeln"] = regeln
    out["beste_regel"] = min(S.REGELN, key=lambda r: (regeln[r]["m"], S.REGELN.index(r)))
    try:
        mengen = S.Mengen(inst)
        m, z = mengen.loese(c)
        out["opt"] = {"m": m, "station": z, "lasten": S.lasten(inst, z), "fehler": S.pruefe_zuordnung(inst, z, c), "mengen": mengen.zahl}
    except S.ZuGross:
        out["opt"] = None
    return out


def taktrechnung(inst: S.Instanz, m: int) -> dict:
    """SALBP-2: kleinste Taktzeit bei m Stationen: exakt, je Regel und Untergrenze."""
    m = max(1, min(m, inst.n))
    out = {"m": m, "lb": S.lb_takt(inst, m), "regeln": {r: {"c": v[0], "station": v[1]} for r, v in S.regel_taktzeiten(inst, m).items()}}
    try:
        c, z = S.Mengen(inst).kleinster_takt(m)
        out["opt"] = {"c": c, "station": z, "lasten": S.lasten(inst, z), "fehler": S.pruefe_zuordnung(inst, z, c)}
    except S.ZuGross:
        out["opt"] = None
    return out


# --- Experiment 3: die ausgeglichene Linie ------------------------------------------------------------------------------------------------

def ausgeglichen(N: int, cv: float, B: int, seed: int) -> dict:
    """Gleiche mittlere Zeiten 1 je Station: Durchsatz als Anteil am Ideal (1 Teil je Takt), simuliert; bei cv = 1 daneben exakt, wenn die Kette klein genug ist."""
    S_ = L.einheitszeiten(seed, (N, C.LINIE_TEILE, C.LINIE_WDH), cv)
    x = L.durchsatz(S_, B, C.LINIE_VORLAUF)[0]
    exakt = None
    if cv == 1.0 and K.zustandszahl(N, [B] * (N - 1)) is not None:
        exakt = K.durchsatz([1.0] * N, B)
    verlauf = L.verlauf(S_[:, :, 0], B)
    anteile = L.zeitanteile(verlauf)
    anteile = anteile / anteile.sum(axis=1, keepdims=True)
    kurz = {k: v[:, : C.ZEITSTRAHL_TEILE] for k, v in verlauf.items()}
    return {
        "N": N, "cv": cv, "B": B, "anteil": float(x.mean()), "se": float(x.std(ddof=1) / np.sqrt(x.size)), "exakt": exakt,
        "verlauf": kurz, "zeitanteile": anteile,
    }


# --- Experiment 4: die Hebel in einer Einheit -----------------------------------------------------------------------------------------------

def stationszeiten(inst: S.Instanz, station: list, G: np.ndarray) -> np.ndarray:
    """Zeit je Station = Summe der Zeiten ihrer Schritte; G[j] sind die zufälligen Zeiten des Schritts j (Mittel 1) mal t_j."""
    k = max(station) + 1
    out = np.zeros((k,) + G.shape[1:])
    for j in range(inst.n):
        out[station[j]] += inst.t[j] * G[j]
    return out


def abstimmungen_fuer_hebel(inst: S.Instanz, c: int):
    """Optimal abgestimmte Linie (m = Optimum zum Takt c, kleinste Taktzeit c*, darunter kleinste Quadratsumme) und beste Regel bei m Stationen."""
    mengen = S.Mengen(inst)
    m = mengen.loese(c)[0]
    cstern = mengen.kleinster_takt(m)[0]
    opt = mengen.glaetten(m, cstern)
    c_regel, regel_z, regel = S.regel_beste_zuordnung(inst, m)
    return {"m": m, "cstern": cstern, "opt": opt, "c_regel": c_regel, "regel_station": regel_z, "regel": regel}


def hebel(inst: S.Instanz, c: int, cv: float, seed: int, teile: int = C.HEBEL_TEILE, vorlauf: int = C.HEBEL_VORLAUF, wdh: int = C.HEBEL_WDH) -> dict:
    """Relative Durchsatzänderung gegen die optimal abgestimmte Linie ohne Puffer beim selben cv je Arbeitsschritt.
    Ein Pufferplatz: genau ein Platz in der ganzen Linie, an jeder Stelle geprüft. Ein Platz je Übergang: m - 1 Plätze.
    Beste und schlechteste Stelle werden auf einem eigenen Satz Zeiten gewählt und auf den Prüfläufen bewertet (dieselben wie alle anderen Hebel);
    `stellen` enthält die Prüfwerte aller Stellen, die gewählte beste muss dort nicht das Maximum sein."""
    ab = abstimmungen_fuer_hebel(inst, c)
    lo, lr = S.lasten(inst, ab["opt"]), S.lasten(inst, ab["regel_station"])
    out = dict(ab, lasten_opt=lo, lasten_regel=lr, cv=cv)
    N = len(lo)
    form = (inst.n, teile, wdh)
    if cv == 0:
        stellen = [0.0] * (N - 1)
        out.update(
            durchsatz_opt=1.0 / max(lo), anteil_ideal=1.0, regel_aenderung=(max(lo) / max(lr) - 1, 0.0), stellen=stellen,
            je_uebergang=(0.0, 0.0), halbe_streuung=(0.0, 0.0), differenz_se={},
        )
        wahl_best = wahl_schlecht = 0
    else:
        G = L.einheitszeiten(seed, form, cv)
        S_opt = stationszeiten(inst, ab["opt"], G)
        if N > 1:
            puffer = np.vstack([np.zeros((1, N - 1), int), L.ein_platz(N), np.ones((1, N - 1), int)])
        else:
            puffer = np.zeros((1, 0), int)
        x = L.durchsatz(S_opt, puffer, vorlauf)
        basis = x[0]

        def rel(y):
            d = y / basis - 1
            return float(d.mean()), float(d.std(ddof=1) / np.sqrt(d.size))

        S_regel = stationszeiten(inst, ab["regel_station"], G)
        x_regel = L.durchsatz(S_regel, 0, vorlauf)[0]
        halb = stationszeiten(inst, ab["opt"], L.einheitszeiten(seed, form, cv / 2))
        x_halb = L.durchsatz(halb, 0, vorlauf)[0]
        stellen = [rel(x[1 + i]) for i in range(N - 1)]
        # Wahl der Pufferstelle auf eigenem Auswahlsatz (sonst wäre der Wert der „besten“ Stelle zu günstig)
        wahl_best = wahl_schlecht = 0
        if N > 1:
            S_wahl = stationszeiten(inst, ab["opt"], L.einheitszeiten(seed, form, cv, zweck=L.STROM_AUSWAHL))
            w = L.durchsatz(S_wahl, puffer[:-1], vorlauf)
            mittel = (w[1:] / w[0] - 1).mean(axis=1)
            wahl_best, wahl_schlecht = int(np.argmax(mittel)), int(np.argmin(mittel))
        # Standardfehler der Unterschiede zweier Hebel, gepaart je Wiederholung (alle sehen dieselben Zufallszahlen)
        beste = 1 + wahl_best if stellen else 0
        reihen = {"je_uebergang": x[-1] / basis - 1, "halbe_streuung": x_halb / basis - 1, "platz_best": x[beste] / basis - 1}
        differenz_se = {}
        for a in reihen:
            for b in reihen:
                if a < b:
                    d = reihen[a] - reihen[b]
                    differenz_se[f"{a}|{b}"] = float(d.std(ddof=1) / np.sqrt(d.size))
        out.update(differenz_se=differenz_se)
        out.update(
            durchsatz_opt=float(basis.mean()), anteil_ideal=float(basis.mean() * ab["cstern"]), regel_aenderung=rel(x_regel),
            stellen=[s[0] for s in stellen], stellen_se=[s[1] for s in stellen], je_uebergang=rel(x[-1]) if N > 1 else (0.0, 0.0),
            halbe_streuung=rel(x_halb),
        )
    stellen = out["stellen"]
    if stellen:
        out["platz_best"] = (stellen[wahl_best], wahl_best + 1)
        out["platz_schlecht"] = (stellen[wahl_schlecht], wahl_schlecht + 1)
    else:
        out["platz_best"] = out["platz_schlecht"] = (0.0, 0)
    return out


def hebel_werte(h: dict) -> dict:
    """Die fünf Änderungen als Zahlen (relative Durchsatzänderung)."""
    return {
        "regel": h["regel_aenderung"][0], "platz_best": h["platz_best"][0], "platz_schlecht": h["platz_schlecht"][0],
        "je_uebergang": h["je_uebergang"][0], "halbe_streuung": h["halbe_streuung"][0],
    }


# --- Experiment 5: Bowl (simuliert) ----------------------------------------------------------------------------------------------------------

def bowl_fall(N: int, cv: float, B: int, seed: int) -> dict:
    """Bowl-Kennzahlen eines Falls: vorgerechnet und exakt, wo die Markov-Kette dafür gerechnet wurde (exponentielle Zeiten), sonst simuliert."""
    f = D.bowl_exakt(N, B) if cv == 1.0 else None
    if f is None:
        b = bowl_simulation(N, cv, B, seed)
        form = b["beste_form"]
        b.update(beste_a=b["beste"][form]["a"], beste_gewinn=b["beste"][form]["gewinn"], beste_se=b["beste"][form]["se"], art="simuliert", optimum=None)
        return b
    punkte = [(p[1], form, p[0]) for form in BW.FORMEN for p in f["kurven"][form] if p[0] >= 0]
    gewinn, form, a = max(punkte, key=lambda t: t[0])
    stelle = int(np.argmax(f["ein_platz"]))
    return {
        "N": N, "cv": cv, "B": B, "durchsatz": f["durchsatz"], "kurven": f["kurven"], "beste_form": form, "beste_a": a, "beste_gewinn": gewinn, "beste_se": 0.0,
        "ein_platz": f["ein_platz"][stelle], "ein_platz_se": 0.0, "diff_se": 0.0, "stelle": stelle + 1, "je_uebergang": f["je_uebergang"],
        "art": "exakt, vorgerechnet", "exakt": True,
        "optimum": f["optimum"],
    }


def bowl_simulation(N: int, cv: float, B: int, seed: int, teile: int = C.BOWL_TEILE, vorlauf: int = C.BOWL_VORLAUF, wdh: int = C.BOWL_WDH) -> dict:
    """Relative Änderung des Durchsatzes gegen die ausgeglichene Linie mit demselben B: beide Formen über das Unwucht-Gitter, ein Pufferplatz
    zusätzlich (jede Stelle) und einer je Übergang. Die erste Hälfte der Wiederholungen wählt Unwucht, Form und Stelle, die zweite bewertet.
    `diff_se` ist der Standardfehler des Unterschieds gewählte Form minus einzelner Platz, gepaart je Wiederholung."""
    S_ = L.einheitszeiten(seed, (N, teile, wdh), cv)
    gitter = list(C.UNWUCHT_GITTER)
    faktoren = [np.ones(N)] + [BW.mittel(N, a, f) for f in BW.FORMEN for a in gitter]
    x = L.durchsatz(S_, np.full((len(faktoren), N - 1), B), vorlauf, np.array(faktoren))
    puffer = np.vstack([np.full((1, N - 1), B), L.ein_platz(N, B), np.full((1, N - 1), B + 1)])
    y = L.durchsatz(S_, puffer, vorlauf)
    halb = wdh // 2
    basis = x[0]
    kurven, beste, bewertet, auf_auswahl = {}, {}, {}, {}
    for k, form in enumerate(BW.FORMEN):
        teil = x[1 + k * len(gitter): 1 + (k + 1) * len(gitter)]
        rel = teil / basis - 1
        kurven[form] = [[a, float(rel[i].mean()), float(rel[i].std(ddof=1) / np.sqrt(wdh))] for i, a in enumerate(gitter)]
        wahl = int(np.argmax([rel[i, :halb].mean() if a >= 0 else -np.inf for i, a in enumerate(gitter)]))
        werte = rel[wahl, halb:]
        beste[form] = {"a": gitter[wahl], "gewinn": float(werte.mean()), "se": float(werte.std(ddof=1) / np.sqrt(werte.size))}
        bewertet[form], auf_auswahl[form] = werte, float(rel[wahl, :halb].mean())
    rel_y = y / y[0] - 1
    stellen = rel_y[1:N]
    wahl = int(np.argmax(stellen[:, :halb].mean(axis=1)))
    platz = stellen[wahl, halb:]
    beste_form = max(BW.FORMEN, key=auf_auswahl.get)
    unterschied = bewertet[beste_form] - platz
    return {
        "N": N, "cv": cv, "B": B, "durchsatz": float(basis.mean()), "kurven": kurven, "beste": beste, "beste_form": beste_form,
        "ein_platz": float(platz.mean()), "ein_platz_se": float(platz.std(ddof=1) / np.sqrt(platz.size)),
        "diff_se": float(unterschied.std(ddof=1) / np.sqrt(unterschied.size)),
        "stelle": wahl + 1, "je_uebergang": float(rel_y[N, halb:].mean()), "exakt": False,
    }
