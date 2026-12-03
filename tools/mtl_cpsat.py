"""CP-SAT-Modelle (OR-Tools) für Werkzeuge und Tests, nie für die App. Nur der Status OPTIMAL gilt als bewiesen."""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ortools.sat.python import cp_model  # noqa: E402

import mtl_salbp as S  # noqa: E402


def _loeser(zeit: float, arbeiter: int = 4):
    loeser = cp_model.CpSolver()
    loeser.parameters.max_time_in_seconds = zeit
    loeser.parameters.num_workers = arbeiter
    loeser.parameters.random_seed = 1
    return loeser


def _stationen(model, inst, m, fruehest=None, spaetest=None):
    """Zuordnungsvariablen x[j,k] und Stationsnummer s[j] mit Vorrang."""
    n = inst.n
    x = {}
    s = []
    for j in range(n):
        lo = 0 if fruehest is None else fruehest[j]
        hi = m - 1 if spaetest is None else spaetest[j]
        for k in range(lo, hi + 1):
            x[j, k] = model.NewBoolVar(f"x{j}_{k}")
        model.AddExactlyOne(x[j, k] for k in range(lo, hi + 1))
        v = model.NewIntVar(lo, hi, f"s{j}")
        model.Add(v == sum(k * x[j, k] for k in range(lo, hi + 1)))
        s.append(v)
    for j in range(n):
        for i in inst.pred[j]:
            model.Add(s[i] <= s[j])
    return x, s


def _last(inst, x, k):
    return sum(inst.t[j] * x[j, k] for j in range(inst.n) if (j, k) in x)


def salbp1(inst, c: int, obergrenze: int, zeit: float = 15.0):
    """Kleinste Stationszahl zur Taktzeit c. Rückgabe (m oder None, Status, Zuordnung oder None)."""
    n = inst.n
    vor, nach = S.alle_vorgaenger(inst), S.alle_nachfolger(inst)
    M = obergrenze
    fruehest = [math.ceil((inst.t[j] + sum(inst.t[i] for i in range(n) if vor[j] >> i & 1)) / c) - 1 for j in range(n)]
    spaetest = [M - math.ceil((inst.t[j] + sum(inst.t[k] for k in range(n) if nach[j] >> k & 1)) / c) for j in range(n)]
    model = cp_model.CpModel()
    x, s = _stationen(model, inst, M, fruehest, spaetest)
    for k in range(M):
        if any((j, k) in x for j in range(n)):
            model.Add(_last(inst, x, k) <= c)
    m = model.NewIntVar(S.lb1(inst, c), M, "m")
    for j in range(n):
        model.Add(m >= s[j] + 1)
    model.Minimize(m)
    loeser = _loeser(zeit)
    status = loeser.Solve(model)
    name = loeser.StatusName(status)
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return int(loeser.Value(m)), name, [int(loeser.Value(v)) for v in s]
    return None, name, None


def salbp2(inst, m: int, zeit: float = 15.0):
    """Kleinste Taktzeit für höchstens m Stationen. Rückgabe (c oder None, Status, Zuordnung oder None)."""
    model = cp_model.CpModel()
    x, s = _stationen(model, inst, m)
    c = model.NewIntVar(S.lb_takt(inst, m), inst.summe, "c")
    for k in range(m):
        model.Add(_last(inst, x, k) <= c)
    model.Minimize(c)
    loeser = _loeser(zeit)
    status = loeser.Solve(model)
    name = loeser.StatusName(status)
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return int(loeser.Value(c)), name, [int(loeser.Value(v)) for v in s]
    return None, name, None


def profil(inst, m: int, hoechstlast: int, ziel: list, zeit: float = 10.0):
    """Zuordnung auf genau m Stationen mit Höchstlast <= hoechstlast, die die Summe der quadrierten Abweichungen von den Ziellasten minimiert.
    Rückgabe (Zuordnung oder None, Status)."""
    model = cp_model.CpModel()
    x, s = _stationen(model, inst, m)
    quadrate = []
    for k in range(m):
        last = model.NewIntVar(1, hoechstlast, f"l{k}")
        model.Add(last == _last(inst, x, k))
        d = model.NewIntVar(-inst.summe, inst.summe, f"d{k}")
        model.Add(d == last - int(round(ziel[k])))
        q = model.NewIntVar(0, inst.summe * inst.summe, f"q{k}")
        model.AddMultiplicationEquality(q, [d, d])
        quadrate.append(q)
    model.Minimize(sum(quadrate))
    loeser = _loeser(zeit)
    status = loeser.Solve(model)
    name = loeser.StatusName(status)
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return [int(loeser.Value(v)) for v in s], name
    return None, name
