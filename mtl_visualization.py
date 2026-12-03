"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import mtl_constants as C
import mtl_salbp as S

STATIONSFARBEN = ("#4c78a8", "#f58518", "#54a24b", "#e45756", "#72b7b2", "#b279a2", "#eeca3b", "#9d755d", "#ff9da6", "#8c8c8c")


def stationsfarbe(k: int) -> str:
    return STATIONSFARBEN[k % len(STATIONSFARBEN)]


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360, legende=True):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), showlegend=legende, legend=dict(orientation="h", y=-0.2),
                      plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


# --- Reiter 1 ---------------------------------------------------------------------------------------------------------------------------

def direkte_kanten(inst) -> list:
    """Vorrangpaare ohne die, die schon aus anderen folgen (für eine lesbare Zeichnung)."""
    vor = S.alle_vorgaenger(inst)
    out = []
    for i, j in inst.kanten():
        if not any(vor[k] >> i & 1 for k in range(inst.n) if vor[j] >> k & 1):
            out.append((i, j))
    return out


def lage(inst) -> list:
    """Spalte = längster Weg vom Anfang; innerhalb einer Spalte nach Nummer, um die Mitte zentriert."""
    spalte = [0] * inst.n
    for j in range(inst.n):
        spalte[j] = 1 + max((spalte[i] for i in inst.pred[j]), default=-1)
    je = {}
    for j in range(inst.n):
        je.setdefault(spalte[j], []).append(j)
    pos = [None] * inst.n
    for s, knoten in je.items():
        for r, j in enumerate(knoten):
            pos[j] = (s, (len(knoten) - 1) / 2 - r)
    return pos


def build_vorrang(inst, station):
    pos = lage(inst)
    xs, ys = [], []
    for i, j in direkte_kanten(inst):
        xs += [pos[i][0], pos[j][0], None]
        ys += [pos[i][1], pos[j][1], None]
    fig = go.Figure(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=C.COLOR_OTHER, width=1), hoverinfo="skip"))
    farben = [stationsfarbe(station[j]) for j in range(inst.n)]
    fig.add_trace(go.Scatter(
        x=[p[0] for p in pos], y=[p[1] for p in pos], mode="markers+text", text=[str(j + 1) for j in range(inst.n)], textfont=dict(color="white", size=11),
        marker=dict(size=24, color=farben, line=dict(color="white", width=1)),
        customdata=[[inst.t[j], station[j] + 1] for j in range(inst.n)],
        hovertemplate="Schritt %{text}: %{customdata[0]} min, Station %{customdata[1]}<extra></extra>",
    ))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _base(fig, 320, legende=False)


def build_lasten(inst, varianten):
    """`varianten`: Liste aus (Name, Zuordnung, Taktzeit). Je Variante eine Zeile; je Station ein Balken aus den Schritten, gestrichelt die Taktzeit."""
    fig = make_subplots(rows=len(varianten), cols=1, shared_xaxes=True, subplot_titles=[v[0] for v in varianten], vertical_spacing=0.09)
    breite = max(max(z) + 1 for _, z, _ in varianten)
    for r, (_, station, c) in enumerate(varianten, start=1):
        unten = {}
        xs, hs, basis, farben, texte, infos = [], [], [], [], [], []
        for j in sorted(range(inst.n), key=lambda j: (station[j], j)):
            k = station[j]
            xs.append(k + 1)
            hs.append(inst.t[j])
            basis.append(unten.get(k, 0))
            unten[k] = unten.get(k, 0) + inst.t[j]
            farben.append(stationsfarbe(k))
            texte.append(str(j + 1))
            infos.append([j + 1, inst.t[j]])
        fig.add_trace(go.Bar(x=xs, y=hs, base=basis, marker=dict(color=farben, line=dict(color="white", width=1)), text=texte, textposition="inside",
                             insidetextanchor="middle", customdata=infos, hovertemplate="Schritt %{customdata[0]}: %{customdata[1]} min<extra></extra>"),
                      row=r, col=1)
        fig.add_hline(y=c, line=dict(color="#d62728", dash="dash", width=2), row=r, col=1)
        fig.update_yaxes(title_text="min", range=[0, 1.08 * c], row=r, col=1)
    fig.update_xaxes(range=[0.4, breite + 0.6], dtick=1)
    fig.update_xaxes(title_text="Station", row=len(varianten), col=1)
    fig.update_layout(barmode="overlay", uniformtext=dict(minsize=8, mode="hide"))
    return _base(fig, 170 * len(varianten) + 60, legende=False)


def build_takte(namen, werte, untergrenze):
    fig = go.Figure(go.Bar(x=namen, y=werte, marker_color=[C.COLOR_OPT if i == 0 else C.COLOR_REGEL for i in range(len(namen))],
                           text=[str(w) for w in werte], textposition="outside", hovertemplate="%{x}: %{y} min<extra></extra>"))
    fig.add_hline(y=untergrenze, line=dict(color="#d62728", dash="dash"), annotation_text=f"Untergrenze {untergrenze}", annotation_position="bottom right")
    fig.update_yaxes(title_text="kleinste Taktzeit (min)", range=[0, 1.18 * max(werte)])
    return _base(fig, 320, legende=False)


# --- Reiter 2 ---------------------------------------------------------------------------------------------------------------------------

def build_zeitstrahl(verlauf):
    """Die ersten Teile: je Station Balken für warten (grau), arbeiten und blockiert."""
    beginn, ende, abgang = verlauf["beginn"], verlauf["ende"], verlauf["abgang"]
    N, J = beginn.shape
    teile = {"wartet": ([], [], []), "arbeitet": ([], [], []), "blockiert": ([], [], [])}
    for i in range(N):
        frei = 0.0
        for n in range(J):
            for name, a, b in (("wartet", frei, beginn[i, n]), ("arbeitet", beginn[i, n], ende[i, n]), ("blockiert", ende[i, n], abgang[i, n])):
                if b - a > 1e-9:
                    xs, basis, ys = teile[name]
                    xs.append(round(float(b - a), 4))
                    basis.append(round(float(a), 4))
                    ys.append(f"Station {i + 1}")
            frei = abgang[i, n]
    farben = {"wartet": C.COLOR_WARTEN, "arbeitet": C.COLOR_ARBEIT, "blockiert": C.COLOR_BLOCKIERT}
    fig = go.Figure()
    for name, (xs, basis, ys) in teile.items():
        fig.add_trace(go.Bar(x=xs, base=basis, y=ys, orientation="h", name=name, marker=dict(color=farben[name], line=dict(color="white", width=0.5)),
                             hovertemplate=name + ": %{x:.2f}<extra>%{y}</extra>"))
    fig.update_layout(barmode="overlay")
    fig.update_yaxes(categoryorder="array", categoryarray=[f"Station {i + 1}" for i in range(N - 1, -1, -1)])
    fig.update_xaxes(title_text="Zeit in Takten")
    return _base(fig, max(240, 30 * N + 110))


def build_anteile(anteile):
    """Zeitanteile je Station (arbeiten, warten, blockiert) in Prozent."""
    N = anteile.shape[0]
    xs = [str(i + 1) for i in range(N)]
    fig = go.Figure()
    for k, (name, farbe) in enumerate((("arbeitet", C.COLOR_ARBEIT), ("wartet", C.COLOR_WARTEN), ("blockiert", C.COLOR_BLOCKIERT))):
        fig.add_trace(go.Bar(x=xs, y=[round(100 * float(anteile[i, k]), 1) for i in range(N)], name=name, marker_color=farbe,
                             hovertemplate=name + ": %{y:.1f} %<extra>Station %{x}</extra>"))
    fig.update_layout(barmode="stack")
    fig.update_xaxes(title_text="Station", type="category")
    fig.update_yaxes(title_text="Zeitanteil (%)", range=[0, 100])
    return _base(fig, 300)


def build_hebel(namen, werte, fehler, gewaehlt):
    """Waagerechte Balken: relative Durchsatzänderung je Hebel; der gewählte ist hervorgehoben."""
    farben = [C.COLOR_OPT if i == gewaehlt else C.COLOR_OTHER for i in range(len(namen))]
    fig = go.Figure(go.Bar(x=[round(100 * w, 3) for w in werte], y=namen, orientation="h", marker_color=farben,
                           error_x=dict(type="data", array=[round(200 * f, 3) for f in fehler], visible=True),
                           hovertemplate="%{y}: %{x:.2f} %<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title_text="Änderung des Durchsatzes gegen die optimal abgestimmte Linie ohne Puffer (%)", zeroline=True, zerolinecolor="#888")
    return _base(fig, 300, legende=False)


# --- Reiter 3 ---------------------------------------------------------------------------------------------------------------------------

def build_profil(mittel):
    xs = [str(i + 1) for i in range(len(mittel))]
    fig = go.Figure(go.Bar(x=xs, y=[round(float(v), 4) for v in mittel], marker_color=C.COLOR_BOWL, hovertemplate="Station %{x}: %{y:.3f}<extra></extra>"))
    fig.add_hline(y=1.0, line=dict(color="#888", dash="dash"))
    fig.update_xaxes(title_text="Station", type="category")
    fig.update_yaxes(title_text="mittlere Zeit (ausgeglichen = 1)", range=[0, max(1.5, 1.1 * float(max(mittel)))])
    return _base(fig, 280, legende=False)


def build_kurven(kurven, form_namen, ein_platz, a_gewaehlt, platz_name="ein Pufferplatz, beste Stelle"):
    """Änderung des Durchsatzes über die Unwucht a je Form; gestrichelt der Gewinn eines einzigen zusätzlichen Pufferplatzes."""
    fig = go.Figure()
    farben = {"gekruemmt": C.COLOR_BOWL, "enden": C.COLOR_REGEL}
    for form, punkte in kurven.items():
        fehler = [round(200 * p[2], 3) for p in punkte] if len(punkte[0]) > 2 else None
        fig.add_trace(go.Scatter(x=[p[0] for p in punkte], y=[round(100 * p[1], 3) for p in punkte], mode="lines+markers", name=form_namen[form],
                                 line=dict(color=farben[form], width=2), error_y=None if fehler is None else dict(type="data", array=fehler, thickness=1),
                                 hovertemplate="a = %{x}: %{y:.2f} %<extra></extra>"))
    unten = min(100 * p[1] for punkte in kurven.values() for p in punkte)
    oben = max(max(100 * p[1] for punkte in kurven.values() for p in punkte), 100 * ein_platz)
    fig.add_hline(y=100 * ein_platz, line=dict(color=C.COLOR_ARBEIT, dash="dash"), annotation_text=platz_name, annotation_position="top left")
    fig.add_hline(y=0, line=dict(color="#888", width=1))
    fig.add_vline(x=a_gewaehlt, line=dict(color="#888", dash="dot"))
    fig.update_yaxes(title_text="Änderung des Durchsatzes (%)", range=[max(unten, -3 * max(oben, 1.0)) - 0.2, 1.25 * oben + 0.2])
    fig.update_xaxes(title_text="Unwucht a (positiv: Mitte leichter)")
    return _base(fig, 360)


def build_bruecke(glatt, bowl, cstern):
    xs = [str(i + 1) for i in range(len(glatt))]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=xs, y=glatt, name="glatte Zuordnung", marker_color=C.COLOR_OPT, hovertemplate="Station %{x}: %{y} min<extra>glatt</extra>"))
    fig.add_trace(go.Bar(x=xs, y=bowl, name="Bowl-Zuordnung", marker_color=C.COLOR_BOWL, hovertemplate="Station %{x}: %{y} min<extra>Bowl</extra>"))
    fig.add_hline(y=cstern, line=dict(color="#d62728", dash="dash"), annotation_text=f"kleinste Taktzeit {cstern}", annotation_position="top left")
    fig.update_layout(barmode="group")
    fig.update_xaxes(title_text="Station", type="category")
    fig.update_yaxes(title_text="Stationslast (min)", range=[0, 1.2 * max(max(bowl), cstern)])
    return _base(fig, 320)
