"""Fließbandabstimmung (simple assembly line balancing, SALBP): Instanzen, Prioritätsregeln, Prüfer, Schranken und exaktes Verfahren.

Konvention: n Arbeitsschritte 0..n-1 mit ganzzahligen Zeiten t_j, Vorrang als gerichteter Graph ohne Kreise (topologisch nummeriert: i vor j heißt i < j),
Stationen 1..m hintereinander; ein Schritt liegt nie in einer früheren Station als ein Vorgänger, die Stationslast ist höchstens die Taktzeit c.
SALBP-1: c gegeben, Stationszahl minimal. SALBP-2: m gegeben, Taktzeit minimal.

Exaktes Verfahren: dynamische Programmierung über die vorgängerabgeschlossenen Mengen (Mengen, die mit jedem Schritt auch seine Vorgänger enthalten),
Schicht für Schicht mit numpy, ohne Löser. Wert je Menge: (Stationen, Last der offenen Station), lexikografisch kleinster Wert."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from mtl_rng import SplitMix64
from mtl_zufall import strom

ZEITARTEN = ("gleichverteilt", "zweigipflig")
REGELN = ("positionsgewicht", "laengste", "nachfolger")
MENGEN_GRENZE = 400_000          # so viele abgeschlossene Mengen rechnet die App höchstens
_STROM_INSTANZ = 101


class ZuGross(Exception):
    """Die Zahl der abgeschlossenen Mengen übersteigt die Grenze des exakten Verfahrens."""


@dataclass(frozen=True)
class Instanz:
    t: tuple            # Zeiten t_j (ganze Minuten)
    pred: tuple         # je Schritt die direkten Vorgänger als sortiertes Tupel

    @property
    def n(self) -> int:
        return len(self.t)

    @property
    def summe(self) -> int:
        return sum(self.t)

    @property
    def tmax(self) -> int:
        return max(self.t)

    def kanten(self) -> list:
        return [(i, j) for j in range(self.n) for i in self.pred[j]]


# --- Vorrang ------------------------------------------------------------------------------------------------------------------------------

def alle_vorgaenger(inst: Instanz) -> list:
    """Je Schritt die Menge aller direkten und indirekten Vorgänger (Bitmaske)."""
    maske = [0] * inst.n
    for j in range(inst.n):
        for i in inst.pred[j]:
            if i >= j:
                raise ValueError("Vorrang nicht topologisch nummeriert")
            maske[j] |= maske[i] | (1 << i)
    return maske


def alle_nachfolger(inst: Instanz) -> list:
    """Je Schritt die Menge aller direkten und indirekten Nachfolger (Bitmaske)."""
    vor = alle_vorgaenger(inst)
    nach = [0] * inst.n
    for j in range(inst.n):
        for i in range(j):
            if vor[j] >> i & 1:
                nach[i] |= 1 << j
    return nach


def ordnungsstaerke(inst: Instanz) -> float:
    """Zahl der direkten und indirekten Vorrangpaare geteilt durch n(n-1)/2."""
    if inst.n < 2:
        return 0.0
    return sum(bin(m).count("1") for m in alle_vorgaenger(inst)) / (inst.n * (inst.n - 1) / 2)


# --- Instanzen ----------------------------------------------------------------------------------------------------------------------------

def zeiten(n: int, art: str, rng: SplitMix64) -> list:
    """Gleichverteilt auf 1..20 oder zweigipflig (je zur Hälfte 1..4 und 13..20)."""
    if art == "gleichverteilt":
        return [1 + rng.below(20) for _ in range(n)]
    if art == "zweigipflig":
        return [1 + rng.below(4) if rng.random() < 0.5 else 13 + rng.below(8) for _ in range(n)]
    raise ValueError(art)


def zufalls_vorrang(n: int, ziel: float, rng: SplitMix64) -> tuple:
    """Zufalls-DAG: Kante i->j (i < j), wenn ein fester Zufallswert unter p liegt; p wird per Intervallhalbierung so gewählt, dass die Ordnungsstärke
    möglichst nah am Ziel liegt (Annahme dieser Demo). Rückgabe: Vorgängertupel je Schritt."""
    u = {(i, j): rng.random() for j in range(n) for i in range(j)}
    lo, hi = 0.0, 1.0
    best = None
    for _ in range(30):
        p = (lo + hi) / 2
        pred = tuple(tuple(i for i in range(j) if u[i, j] < p) for j in range(n))
        o = ordnungsstaerke(Instanz((1,) * n, pred))
        if best is None or abs(o - ziel) < abs(best[1] - ziel):
            best = (pred, o)
        if abs(o - ziel) < 0.01:
            break
        if o < ziel:
            lo = p
        else:
            hi = p
    return best[0]


def erzeugen(n: int, ordnung: float, art: str, seed: int) -> Instanz:
    """Zufalls-Instanz zum Zufalls-Seed; Zeiten und Vorrang aus getrennten Teilströmen."""
    t = zeiten(n, art, SplitMix64(strom(_STROM_INSTANZ, seed, n, 1, ZEITARTEN.index(art))))
    pred = zufalls_vorrang(n, ordnung, SplitMix64(strom(_STROM_INSTANZ, seed, n, 2)))
    return Instanz(tuple(t), pred)


def takt_aus_stationszahl(inst: Instanz, je_station: float) -> int:
    """Takt der Messreihe: max(t_max, aufgerundet Summe durch Ziel-Stationszahl)."""
    m_ziel = max(2, round(inst.n / je_station))
    return max(inst.tmax, math.ceil(inst.summe / m_ziel))


# --- Prüfer und Schranken -----------------------------------------------------------------------------------------------------------------

def lasten(inst: Instanz, station: list) -> list:
    """Last je Station (Stationen 0..max)."""
    out = [0] * (max(station) + 1)
    for j, k in enumerate(station):
        out[k] += inst.t[j]
    return out


def pruefe_zuordnung(inst: Instanz, station: list, c: int) -> list:
    """Unabhängiger Prüfer aus der Definition: Liste der verletzten Regeln (leer = zulässig)."""
    fehler = []
    if len(station) != inst.n or any(k < 0 for k in station):
        return ["nicht jeder Schritt ist genau einer Station zugeordnet"]
    for j in range(inst.n):
        for i in inst.pred[j]:
            if station[i] > station[j]:
                fehler.append(f"Vorrang verletzt: Schritt {i + 1} liegt nach Schritt {j + 1}")
    for k, last in enumerate(lasten(inst, station)):
        if last > c:
            fehler.append(f"Station {k + 1} hat {last} Minuten, Takt {c}")
    return fehler


def lb1(inst: Instanz, c: int) -> int:
    """Untergrenze LB1 = aufgerundet Summe der Zeiten durch Takt."""
    return -(-inst.summe // c)


def lb2(inst: Instanz, c: int) -> int:
    """Untergrenze LB2 = Zahl der Schritte, die länger als der halbe Takt sind (zwei davon passen nie in eine Station)."""
    return sum(1 for t in inst.t if 2 * t > c)


def lb_takt(inst: Instanz, m: int) -> int:
    """Untergrenze der Taktzeit bei m Stationen: max(längster Schritt, aufgerundet Summe durch m)."""
    return max(inst.tmax, -(-inst.summe // m))


def bandwirkungsgrad(inst: Instanz, m: int, c: int) -> float:
    return inst.summe / (m * c)


# --- Prioritätsregeln ---------------------------------------------------------------------------------------------------------------------

def positionsgewichte(inst: Instanz) -> list:
    """Positionsgewicht: eigene Zeit plus Zeiten aller direkten und indirekten Nachfolger."""
    nach = alle_nachfolger(inst)
    return [inst.t[j] + sum(inst.t[k] for k in range(inst.n) if nach[j] >> k & 1) for j in range(inst.n)]


def regel_schluessel(inst: Instanz, regel: str) -> list:
    """Sortierschlüssel je Schritt (größer wird zuerst genommen); bei völligem Gleichstand gewinnt die kleinere Nummer."""
    pw = positionsgewichte(inst)
    if regel == "positionsgewicht":
        return [(pw[j], inst.t[j]) for j in range(inst.n)]
    if regel == "laengste":
        return [(inst.t[j], pw[j]) for j in range(inst.n)]
    if regel == "nachfolger":
        nach = alle_nachfolger(inst)
        return [(bin(nach[j]).count("1"), inst.t[j]) for j in range(inst.n)]
    raise ValueError(regel)


def stationsregel(inst: Instanz, c: int, schluessel: list) -> list:
    """Stationsorientiert: eine Station offen; aus den vorrangfreien, passenden Schritten den mit größtem Schlüssel nehmen, bis keiner mehr passt.
    Rückgabe: Stationsnummer je Schritt (ab 0)."""
    if inst.tmax > c:
        raise ValueError("ein Schritt ist länger als der Takt")
    station = [-1] * inst.n
    rest, k = inst.n, 0
    while rest:
        frei = c
        while True:
            kand = [j for j in range(inst.n) if station[j] < 0 and inst.t[j] <= frei and all(station[i] >= 0 for i in inst.pred[j])]
            if not kand:
                break
            j = max(kand, key=lambda x: (schluessel[x], -x))
            station[j] = k
            frei -= inst.t[j]
            rest -= 1
        k += 1
    return station


def regel_zuordnung(inst: Instanz, c: int, regel: str) -> list:
    return stationsregel(inst, c, regel_schluessel(inst, regel))


def alle_regeln(inst: Instanz, c: int) -> dict:
    """Regel -> Zuordnung."""
    return {r: regel_zuordnung(inst, c, r) for r in REGELN}


def regel_taktzeiten(inst: Instanz, m: int) -> dict:
    """Je Regel die kleinste ganzzahlige Taktzeit, bei der sie mit höchstens m Stationen auskommt. Die Regeln sind in c nicht monoton, darum wird
    von der Untergrenze an Takt für Takt geprüft."""
    schluessel = {r: regel_schluessel(inst, r) for r in REGELN}
    out = {}
    for c in range(lb_takt(inst, m), inst.summe + 1):
        for r in REGELN:
            if r not in out:
                z = stationsregel(inst, c, schluessel[r])
                if max(z) + 1 <= m:
                    out[r] = (c, z)
        if len(out) == len(REGELN):
            break
    return out


def regel_beste_zuordnung(inst: Instanz, m: int) -> tuple:
    """Zuordnung der besten Regel bei m Stationen: kleinste Taktzeit; bei mehreren Regeln mit demselben Takt die kleinste Quadratsumme der Lasten.
    Rückgabe (Taktzeit, Zuordnung, Regel)."""
    je = regel_taktzeiten(inst, m)
    c = min(v[0] for v in je.values())
    kand = [(sum(x * x for x in lasten(inst, z)), REGELN.index(r), r, z) for r, (cr, z) in je.items() if cr == c]
    _, _, regel, z = min(kand)
    return c, z, regel


# --- Exaktes Verfahren --------------------------------------------------------------------------------------------------------------------

class Mengen:
    """Alle vorgängerabgeschlossenen Mengen, nach Größe geschichtet, mit den Übergängen "Menge plus ein freier Schritt"."""

    def __init__(self, inst: Instanz, grenze: int = MENGEN_GRENZE):
        n = inst.n
        if n > 62:
            raise ZuGross("mehr als 62 Schritte")
        self.inst = inst
        direkt = [sum(1 << i for i in inst.pred[j]) for j in range(n)]
        self.schichten = [np.zeros(1, dtype=np.int64)]
        self.uebergaenge = []                                       # je Schicht (Quelle, Schritt, Anfang je Zielmenge, Zahl der Ziele)
        zahl = 1
        for _ in range(n):
            aktuell = self.schichten[-1]
            quelle, schritt, neu = [], [], []
            for j in range(n):
                bit, vor = np.int64(1 << j), np.int64(direkt[j])
                idx = np.nonzero(((aktuell & bit) == 0) & ((aktuell & vor) == vor))[0]
                if idx.size:
                    quelle.append(idx)
                    schritt.append(np.full(idx.size, j, dtype=np.int64))
                    neu.append(aktuell[idx] | bit)
            quelle, schritt, neu = np.concatenate(quelle), np.concatenate(schritt), np.concatenate(neu)
            ziele, ziel_index = np.unique(neu, return_inverse=True)
            zahl += ziele.size
            if zahl > grenze:
                raise ZuGross(f"mehr als {grenze} abgeschlossene Mengen")
            ordnung = np.argsort(ziel_index, kind="stable")
            anfang = np.searchsorted(ziel_index[ordnung], np.arange(ziele.size))
            self.uebergaenge.append((quelle[ordnung], schritt[ordnung], ziel_index[ordnung], anfang))
            self.schichten.append(ziele)
        self.zahl = zahl

    def loese(self, c: int) -> tuple:
        """SALBP-1 zur Taktzeit c: (Stationszahl, Zuordnung). Lexikografisch kleinster Wert (Stationen, Last der offenen Station)."""
        inst = self.inst
        if inst.tmax > c:
            raise ValueError("ein Schritt ist länger als der Takt")
        n, basis = inst.n, c + 1
        t = np.array(inst.t, dtype=np.int64)
        wert = np.array([basis], dtype=np.int64)                    # eine Station, Last 0
        wahl = []
        for quelle, schritt, _, anfang in self.uebergaenge:
            v = wert[quelle]
            last = v % basis
            tj = t[schritt]
            neu = np.where(last + tj <= c, v + tj, v - last + basis + tj)
            schluessel = neu * n + schritt                          # Gleichstand: kleinere Nummer des Schritts
            best = np.minimum.reduceat(schluessel, anfang)
            wert = best // n
            wahl.append(best % n)
        m = int(wert[0] // basis)
        folge = []
        menge = int(self.schichten[-1][0])
        for ebene in range(n, 0, -1):
            i = int(np.searchsorted(self.schichten[ebene], menge))
            j = int(wahl[ebene - 1][i])
            folge.append(j)
            menge ^= 1 << j
        folge.reverse()
        station, k, last = [0] * n, 0, 0
        for j in folge:                                             # nächste passende Station in dieser Reihenfolge
            if last + inst.t[j] > c:
                k, last = k + 1, 0
            station[j] = k
            last += inst.t[j]
        assert k + 1 == m
        return m, station

    def kleinster_takt(self, m: int) -> tuple:
        """SALBP-2: kleinste Taktzeit für höchstens m Stationen per Intervallhalbierung über das exakte SALBP-1-Verfahren."""
        lo, hi = lb_takt(self.inst, m), self.inst.summe
        while lo < hi:
            mitte = (lo + hi) // 2
            if self.loese(mitte)[0] <= m:
                hi = mitte
            else:
                lo = mitte + 1
        return lo, self.loese(lo)[1]

    def glaetten(self, m: int, c: int) -> list:
        """Unter allen Zuordnungen auf genau m Stationen mit Höchstlast <= c die mit der kleinsten Quadratsumme der Lasten.
        Zustand (Menge, Stationszahl, Last der offenen Station), Wert Quadratsumme der geschlossenen Stationen. Gekappt wird, wo die verschenkte
        Zeit der geschlossenen Stationen die insgesamt freie Zeit m*c - Summe übersteigt."""
        inst = self.inst
        t = np.array(inst.t, dtype=np.int64)
        frei = m * c - inst.summe
        if frei < 0 or inst.tmax > c:
            raise ValueError("kein Takt für diese Stationszahl")
        k = np.array([1], dtype=np.int64)
        last = np.array([0], dtype=np.int64)
        quad = np.array([0], dtype=np.int64)
        menge = np.array([0], dtype=np.int64)                       # Index in der Schicht
        fertig_zeit = np.zeros(1, dtype=np.int64)
        spur = []
        for ebene, (quelle, schritt, ziel, _) in enumerate(self.uebergaenge):
            # Übergänge nach Quelle sortieren, dann je Zustand alle Übergänge seiner Menge anhängen
            ordnung = np.argsort(quelle, kind="stable")
            q, s, z = quelle[ordnung], schritt[ordnung], ziel[ordnung]
            von = np.searchsorted(q, np.arange(self.schichten[ebene].size))
            bis = np.searchsorted(q, np.arange(self.schichten[ebene].size), side="right")
            anzahl = (bis - von)[menge]
            herkunft = np.repeat(np.arange(menge.size), anzahl)
            stelle = von[menge][herkunft] + (np.arange(herkunft.size) - np.repeat(np.cumsum(anzahl) - anzahl, anzahl))
            j, ziel_menge = s[stelle], z[stelle]
            tj = t[j]
            zeit = fertig_zeit[herkunft] + tj
            # (a) zur offenen Station, (b) neue Station
            passt = last[herkunft] + tj <= c
            neu = (last[herkunft] > 0) & (k[herkunft] < m)
            k_neu = np.concatenate([k[herkunft][passt], k[herkunft][neu] + 1])
            last_neu = np.concatenate([(last[herkunft] + tj)[passt], tj[neu]])
            quad_neu = np.concatenate([quad[herkunft][passt], (quad[herkunft] + last[herkunft] ** 2)[neu]])
            menge_neu = np.concatenate([ziel_menge[passt], ziel_menge[neu]])
            zeit_neu = np.concatenate([zeit[passt], zeit[neu]])
            vorher = np.concatenate([herkunft[passt], herkunft[neu]])
            schritt_neu = np.concatenate([j[passt], j[neu]])
            neue_station = np.concatenate([np.zeros(int(passt.sum()), dtype=bool), np.ones(int(neu.sum()), dtype=bool)])
            ok = (k_neu - 1) * c - (zeit_neu - last_neu) <= frei
            k_neu, last_neu, quad_neu, menge_neu = k_neu[ok], last_neu[ok], quad_neu[ok], menge_neu[ok]
            zeit_neu, vorher, schritt_neu, neue_station = zeit_neu[ok], vorher[ok], schritt_neu[ok], neue_station[ok]
            schluessel = (menge_neu * (m + 1) + k_neu) * (c + 1) + last_neu
            o = np.lexsort((schritt_neu, quad_neu, schluessel))
            erste = np.ones(o.size, dtype=bool)
            erste[1:] = schluessel[o][1:] != schluessel[o][:-1]
            o = o[erste]
            k, last, quad, menge, fertig_zeit = k_neu[o], last_neu[o], quad_neu[o], menge_neu[o], zeit_neu[o]
            spur.append((vorher[o], schritt_neu[o], neue_station[o]))
        voll = np.nonzero(k == m)[0]
        if voll.size == 0:
            raise ValueError("keine Zuordnung auf genau m Stationen")
        i = int(voll[np.argmin((quad + last ** 2)[voll])])
        station = [0] * inst.n
        ebene_station = m - 1
        for vorher, schritt, neue_station in reversed(spur):
            j = int(schritt[i])
            station[j] = ebene_station
            if neue_station[i]:
                ebene_station -= 1
            i = int(vorher[i])
        assert ebene_station == 0
        return station
