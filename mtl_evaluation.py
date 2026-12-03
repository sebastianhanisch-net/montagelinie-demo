"""Verdikt-Sätze als reine Funktionen: Jeder Satz entsteht aus den gerechneten Zahlen und nennt seine Voraussetzung.

Rückgabe jeweils (Art, Text) für st.success/st.info/st.warning/st.error."""

from __future__ import annotations

import mtl_constants as C
import mtl_salbp as S

REGEL_NAMEN = {"positionsgewicht": "Positionsgewicht", "laengste": "längste Aufgabe zuerst", "nachfolger": "meiste Nachfolger"}


def zahl(x: float, stellen: int = 1) -> str:
    """Deutsche Schreibweise mit Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",")


def prozent(x: float, stellen: int = 1, vorzeichen: bool = False) -> str:
    """Anteil als Prozentzahl (0,256 -> '25,6 %'); mit Vorzeichen für Änderungen."""
    v = 100 * x
    if round(v, stellen) == 0:
        return f"{zahl(0, stellen)} %"
    s = zahl(v, stellen)
    return f"+{s} %" if vorzeichen and v > 0 else f"{s} %"


def mit_komma(x: float) -> str:
    """cv-Werte kurz: 1 statt 1,0."""
    return str(int(x)) if float(x).is_integer() else str(x).replace(".", ",")


def stationen(k: int) -> str:
    return "1 Station" if k == 1 else f"{k} Stationen"


def plaetze(k: int) -> str:
    return "1 Platz" if k == 1 else f"{k} Plätze"


def mit_plaetzen(k: int) -> str:
    return "mit 1 Platz" if k == 1 else f"mit {k} Plätzen"


# --- Experiment 1 -------------------------------------------------------------------------------------------------------------------------

def verdict_regel(a: dict, kz: dict | None) -> tuple:
    if not a["loesbar"]:
        return "error", f"Der Takt {a['c']} Minuten ist kürzer als der längste Arbeitsschritt ({a['tmax']} Minuten): Keine Zuordnung ist möglich."
    if a["opt"] is None:
        return "warning", "Für diese Instanz sind es zu viele abgeschlossene Mengen: Das exakte Verfahren rechnet nicht, ein Optimum wird nicht genannt."
    c, m = a["c"], a["opt"]["m"]
    je = {r: a["regeln"][r]["m"] for r in S.REGELN}
    beste = min(je.values())
    reihe = ""
    if kz:
        b = kz["regeln"]["beste"]
        reihe = (f" In der Messreihe ({kz['bewiesen']} bewiesen gelöste Zufalls-Instanzen, 20, 40 und 70 Schritte) ist die beste der drei Regeln in "
                 f"{b['optimal']} Instanzen optimal und nie mehr als {stationen(b['max'])} darüber.")
    kopf = f"Takt {c} Minuten, Untergrenze LB1 = {a['lb1']}: "
    if max(je.values()) == m:
        return "success", kopf + f"Alle drei Regeln brauchen {stationen(m)}, so viele wie das Optimum; eine Lücke gibt es hier nicht." + reihe
    if beste == m:
        treffer = [REGEL_NAMEN[r] for r in S.REGELN if je[r] == m]
        daneben = [f"{REGEL_NAMEN[r]} {je[r]}" for r in S.REGELN if je[r] > m]
        return "info", (kopf + f"Das Optimum ist {stationen(m)}; {' und '.join(treffer)} {'trifft' if len(treffer) == 1 else 'treffen'} es, "
                        f"{', '.join(daneben)} Stationen." + reihe)
    zeile = ", ".join(f"{REGEL_NAMEN[r]} {je[r]}" for r in S.REGELN)
    return "warning", (kopf + f"Das Optimum braucht {stationen(m)}, die Regeln brauchen mehr ({zeile}); selbst die beste liegt {stationen(beste - m)} darüber." + reihe)


# --- Experiment 2 -------------------------------------------------------------------------------------------------------------------------

def verdict_schranke(a: dict, kz: dict | None) -> tuple:
    if not a["loesbar"] or a["opt"] is None:
        return "info", "Ohne Optimum gibt es keinen Vergleich mit der Untergrenze."
    m, lb = a["opt"]["m"], max(a["lb1"], a["lb2"])
    beste = min(a["regeln"][r]["m"] for r in S.REGELN)
    reihe = ""
    if kz:
        reihe = (f" In der Messreihe verfehlt das Positionsgewicht LB1 in {kz['rpw_verfehlt_lb']} Instanzen und ist in "
                 f"{kz['rpw_verfehlt_trotzdem_optimal']} davon trotzdem optimal: Eine verfehlte Schranke beweist nichts.")
    if m > lb:
        satz = (f"Die Untergrenze max(LB1, LB2) = {lb} ist bei diesem Takt nicht erreichbar: Das Optimum braucht {stationen(m)}.")
        if beste == m:
            satz += " Die beste Regel trifft hier das Optimum, obwohl sie über der Untergrenze liegt."
        return "info", satz + reihe
    satz = f"Die Untergrenze ist hier erreichbar: Das Optimum braucht {stationen(m)}, so viele wie max(LB1, LB2) = {lb}."
    if beste > m:
        satz += f" Die beste Regel braucht {stationen(beste)}."
    return "success", satz + reihe


def verdict_takt(t: dict, kz: dict | None) -> tuple:
    if t["opt"] is None:
        return "warning", "Für diese Instanz rechnet das exakte Verfahren nicht: keine kleinste Taktzeit."
    m, c, lb = t["m"], t["opt"]["c"], t["lb"]
    beste = min(v["c"] for v in t["regeln"].values())
    satz = f"Bei {stationen(m)} ist die kleinste Taktzeit {c} Minuten (Untergrenze {lb}); "
    if beste == c:
        satz += "die beste Regel erreicht sie."
        art = "success"
    else:
        satz += f"die beste Regel braucht {beste} Minuten, {prozent(beste / c - 1)} mehr."
        art = "warning"
    if kz:
        k = kz["takt"]
        satz += (f" In der Messreihe (m = Optimum der Stationszahl, {k['instanzen']} Instanzen mit höchstens 40 Schritten) liegt die beste der drei "
                 f"Regeln im Mittel {prozent(k['beste']['mittel'])} über der kleinsten Taktzeit.")
    return art, satz


# --- Experiment 3 -------------------------------------------------------------------------------------------------------------------------

def verdict_falle(e: dict) -> tuple:
    N, cv, B = e["N"], e["cv"], e["B"]
    puffer = "ohne Puffer" if B == 0 else f"{mit_plaetzen(B)} je Übergang"
    if cv == 0:
        return "info", (f"Ohne Streuung schafft die Linie mit {N} gleich belasteten Stationen ({puffer}) das Ideal von 1 Teil je Takt: "
                        "Puffer ändern hier nichts, es zählt nur die höchste Stationslast.")
    teil = e["exakt"] if e["exakt"] is not None else e["anteil"]
    herkunft = "exakt gerechnet, exponentielle Zeiten" if e["exakt"] is not None else f"simuliert, cv = {mit_komma(cv)}"
    satz = (f"{N} gleich belastete Stationen, {puffer}: {prozent(teil)} des Ideals ({herkunft}), "
            "obwohl jede Station im Mittel genau im Takt liegt.")
    return ("warning" if teil < 0.9 else "info"), satz


# --- Experiment 4 -------------------------------------------------------------------------------------------------------------------------

def _regel_satz(regel: tuple) -> str:
    """Regel gegen die exakt abgestimmte Linie (exakt heißt hier: kleinste Höchstlast, nicht größter Durchsatz)."""
    if abs(regel[0]) <= 2 * regel[1] or regel[0] == 0:
        return f" Die Regel statt des exakten Optimums ändert den Durchsatz nicht messbar ({prozent(regel[0], 2, True)} ± {prozent(regel[1], 2)})."
    if regel[0] < 0:
        return f" Die Zuordnung der Regel schafft bei dieser Streuung {prozent(-regel[0], 1)} weniger Durchsatz als die exakt abgestimmte Linie."
    return f" Bei dieser Streuung schafft die Zuordnung der Regel sogar {prozent(regel[0], 1)} mehr Durchsatz als die exakt abgestimmte Linie."


def _gruppen(werte: dict, se: dict) -> list:
    """Hebel absteigend; ein Hebel kommt zur letzten Gruppe, wenn sein Abstand zu einem ihrer Mitglieder höchstens zwei Standardfehler (gepaart) beträgt.
    So wird zwischen zwei Gruppen keine Reihenfolge behauptet, die innerhalb der Rauschgrenze liegt."""
    gruppen = []
    for k in sorted(werte, key=lambda k: -werte[k]):
        if gruppen and any(werte[g] - werte[k] <= 2 * se.get("|".join(sorted((g, k))), 0.0) for g in gruppen[-1]):
            gruppen[-1].append(k)
        else:
            gruppen.append([k])
    return gruppen


def verdict_hebel(h: dict) -> tuple:
    cv = h["cv"]
    regel = h["regel_aenderung"]
    m = len(h["lasten_opt"])
    lo, lr = max(h["lasten_opt"]), max(h["lasten_regel"])
    if cv == 0:
        folge = "Es gibt nur eine Station und keinen Übergang." if m == 1 else "Puffer und halbe Streuung ändern nichts."
        if lr == lo:
            return "info", f"Ohne Streuung zählt nur die höchste Stationslast: Die Regel findet hier dieselbe Höchstlast von {lo} Minuten wie das Optimum. {folge}"
        return "info", (f"Ohne Streuung zählt nur die höchste Stationslast: Die Regel verliert {prozent(-regel[0])} Durchsatz (Höchstlast {lr} gegen {lo} Minuten). "
                        f"{folge}")
    if m == 1:
        return "info", ("Bei diesem Takt hat die Linie nur eine Station: Es gibt keinen Übergang, also keine Pufferstelle und keine Rangfolge der Hebel. "
                        "Der Durchsatz ist der Kehrwert der mittleren Stationszeit, und die ändert sich durch weniger Streuung nicht.")
    if m == 2:
        namen = {"je_uebergang": "ein Pufferplatz am einzigen Übergang (zugleich ein Platz je Übergang)", "halbe_streuung": "die halbierte Streuung"}
    else:
        namen = {"platz_best": "ein Pufferplatz an der besten Stelle", "je_uebergang": f"ein Platz je Übergang ({plaetze(m - 1)})",
                 "halbe_streuung": "die halbierte Streuung"}
    werte = {k: h[k][0] for k in namen}
    teile = []
    for gruppe in _gruppen(werte, h.get("differenz_se", {})):
        text = " und ".join(f"{namen[k]} ({prozent(werte[k], vorzeichen=True)})" for k in gruppe)
        if len(gruppe) > 1:
            text += ", gleichauf (Abstand innerhalb zweier Standardfehler)"
        teile.append(text)
    je = f" ({len(h['opt'])} Schritte auf {stationen(m)})" if "opt" in h else ""
    satz = f"Bei cv = {mit_komma(cv)} je Arbeitsschritt und dieser Instanz{je} bringt am meisten {'; dann '.join(teile)}."
    satz += " Die Reihenfolge gilt für diese Zuordnung; mit einer anderen Zahl von Schritten je Station kann sie anders ausfallen."
    return "info", satz + _regel_satz(regel)


# --- Experiment 5 -------------------------------------------------------------------------------------------------------------------------

def bowl_zahlen(b: dict) -> dict:
    """Die drei Hebel eines Bowl-Falls: Bowl-Form (exakt die bessere, simuliert die vorab gewählte), ein Pufferplatz, ein Platz je Übergang."""
    return {"bowl": b["beste_gewinn"], "ein_platz": b["ein_platz"], "je_uebergang": b["je_uebergang"], "se": b.get("beste_se", 0.0),
            "diff_se": b.get("diff_se", 0.0)}


def verdict_bowl(b: dict) -> tuple:
    N, cv, B = b["N"], b["cv"], b["B"]
    z = bowl_zahlen(b)
    zeiten = "exponentiell" if cv == 1 else f"cv = {mit_komma(cv)}"
    puffer = "ohne Puffer" if B == 0 else f"{mit_plaetzen(B)} je Übergang"
    kopf = f"N = {N}, {zeiten}, {puffer}: "
    stellen = 2 if abs(z["ein_platz"]) < 0.01 else 1                    # kleine Werte so fein wie die Bowl-Form, sonst wirken sie verschieden
    platz_text = f"ein einziger zusätzlicher Pufferplatz in der Linie {prozent(z['ein_platz'], stellen, True)}"
    if z["je_uebergang"] is not None:
        platz_text += f", ein zusätzlicher Platz an jedem der {N - 1} Übergänge {prozent(z['je_uebergang'], vorzeichen=True)}"
    art_bowl = b["art"]
    messbar = z["bowl"] > max(2 * z["se"], 5e-4)
    if not messbar:
        bowl_text = f"eine Bowl-Verteilung bringt hier keinen messbaren Gewinn ({art_bowl}: {prozent(z['bowl'], 2, True)})"
    else:
        name = "die beste der zwei Bowl-Formen" if b.get("exakt", True) else "die vorab gewählte Bowl-Form"
        bowl_text = f"{name} ({art_bowl}) bringt {prozent(z['bowl'], 2, True)}"
    satz = kopf + bowl_text + "; " + platz_text + "."
    abstand = z["bowl"] - z["ein_platz"]
    grenze = 2 * z["diff_se"]
    if messbar and abstand > grenze:
        return "warning", satz + f" Hier liegt die Bowl-Verteilung vor dem einzelnen Pufferplatz (N = {N}): Eine feste Rangfolge der Hebel gibt es nicht."
    if grenze > 0 and abs(abstand) <= grenze:
        satz += " Bowl-Form und einzelner Platz liegen hier gleichauf (Abstand innerhalb zweier Standardfehler)."
    return "info", satz


def verdict_lang(zelle: dict) -> tuple:
    cv = zelle["cv"]
    form = zelle["form"]                                                # auf eigenem Zufallssatz gewählt
    g, se = zelle[form]["gewinn"], zelle[form]["se"]
    p, pse = zelle["ein_platz"], zelle["ein_platz_se"]
    kopf = f"N = 61 Stationen, cv = {mit_komma(cv)}, ohne Puffer (vorgerechnet): "
    satz = (kopf + f"die vorab gewählte Bowl-Form bringt {prozent(g, 2, True)}, ein einziger Pufferplatz an der vorab gewählten Stelle (Übergang {zelle['stelle']}) "
            f"{prozent(p, 2, True)}, ein Platz an jedem der 60 Übergänge {prozent(zelle['je_uebergang'], 1, True)}.")
    if abs(g - p) <= 2 * (se**2 + pse**2) ** 0.5:
        satz += " Bowl und einzelner Platz liegen hier gleichauf."
        return "info", satz
    if g > p:
        return "warning", satz + (" Hier liegt die Bowl-Verteilung vorn, bei N = 5, 9, 15 und 31 lag der einzelne Platz vorn: "
                                  "Eine feste Rangfolge der Hebel gibt es nicht.")
    return "info", satz + " Hier liegt der einzelne Platz vorn."


# --- Experiment 6 -------------------------------------------------------------------------------------------------------------------------

def verdict_bruecke(rec: dict, cv: float, B: int, form: str, zelle: dict) -> tuple:
    e = next(x for x in rec["ergebnisse"] if x["cv"] == cv and x["B"] == B and x["form"] == form)
    hoch = max(rec["zuordnungen"][form]["lasten"])
    glatt = max(rec["zuordnungen"]["glatt"]["lasten"])
    puffer = "ohne Puffer" if B == 0 else "mit 1 Platz je Übergang"
    se = e["se"]
    richtung = "gewinnt" if e["gewinn"] > 0 else "verliert"
    satz = (f"Die Bowl-Zuordnung hat eine höhere Höchstlast ({hoch} gegen {glatt} Minuten, {prozent(hoch / rec['cstern'] - 1)} über der kleinsten Taktzeit "
            f"{rec['cstern']}). Bei cv = {mit_komma(cv)} je Arbeitsschritt und {puffer} {richtung} sie in dieser Instanz {prozent(abs(e['gewinn']), 2)} Durchsatz; "
            f"im Mittel der {zelle['n']} Instanzen ihrer Klasse ({rec['klasse']}) sind es {prozent(zelle['mittel'], 2, True)}, positiv in {zelle['positiv']} von {zelle['n']}.")
    if hoch <= glatt:
        satz = (f"Hier hat die Bowl-Zuordnung keine höhere Höchstlast ({hoch} Minuten). Bei cv = {mit_komma(cv)} je Arbeitsschritt und {puffer} "
                f"{richtung} sie {prozent(abs(e['gewinn']), 2)} Durchsatz; im Mittel der {zelle['n']} Instanzen ihrer Klasse {prozent(zelle['mittel'], 2, True)}.")
    if abs(e["gewinn"]) <= 2 * se:
        # unterhalb der Rauschgrenze wird für die Instanz keine Richtung genannt
        ohne = f"zeigt sie in dieser Instanz keinen messbaren Unterschied ({prozent(e['gewinn'], 2, True)} ± {prozent(se, 2)})"
        betrag = prozent(abs(e["gewinn"]), 2)
        satz = satz.replace(f"{richtung} sie in dieser Instanz {betrag} Durchsatz", ohne)
        satz = satz.replace(f"{richtung} sie {betrag} Durchsatz", ohne)
        return "info", satz
    return ("success" if e["gewinn"] > 0 else "warning"), satz


def bruecke_beweis(rec: dict, form: str) -> str:
    """Was für die beiden gezeigten Zuordnungen bewiesen ist: je Zuordnung der Status von CP-SAT bei der Erzeugung."""
    namen = {"glatt": "die glatte Zuordnung", form: "die Bowl-Zuordnung"}
    offen = [namen[n] for n in ("glatt", form) if rec["zuordnungen"][n]["status"] != "OPTIMAL"]
    if not offen:
        return "Beide Zuordnungen sind als beste zu ihrem Ziel bewiesen (OR-Tools CP-SAT, vorgerechnet)."
    return (f"Nicht als beste zu ihrem Ziel bewiesen: {' und '.join(offen)}. Gezeigt wird die beste, die OR-Tools CP-SAT in 10 s gefunden hat; "
            "die Grenze für die Höchstlast hält sie ein (vorgerechnet).")


def reiter_name(reiter: str) -> str:
    return C.REITER_NAMEN[reiter]
