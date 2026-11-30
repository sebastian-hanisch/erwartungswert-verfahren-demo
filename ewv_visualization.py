"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import math
from collections import Counter

import plotly.graph_objects as go

import ewv_constants as C
from ewv_scenario import LETTERS
from ewv_texte import fmt, fmt_int

MARGIN = dict(l=10, r=10, t=10, b=10)


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=320, legend=True):
    fig.update_layout(height=height, margin=MARGIN, showlegend=legend, legend=dict(orientation="h", y=-0.25),
                      plot_bgcolor="rgba(0,0,0,0)", separators=", ")
    return lock_axes(fig)


def small_positions(kind: str, n: int) -> list[tuple[float, float]]:
    """Feste Lage der Knoten der kleinen Graphen (ohne Layout-Bibliothek)."""
    if kind == "pfad4":
        return [(float(i), 0.0) for i in range(n)]
    if kind == "wuerfel":
        return [((v & 1) * 2.0 + ((v >> 2) & 1) * 0.9, ((v >> 1) & 1) * 2.0 + ((v >> 2) & 1) * 0.7) for v in range(n)]
    if kind == "gitter24":
        return [(float(v % 4), -float(v // 4)) for v in range(n)]
    return [(math.cos(math.pi / 2 - 2 * math.pi * i / n), math.sin(math.pi / 2 - 2 * math.pi * i / n)) for i in range(n)]


def _segments(positions, edges):
    xs, ys = [], []
    for a, b in edges:
        xs += [positions[a][0], positions[b][0], None]
        ys += [positions[a][1], positions[b][1], None]
    return xs, ys


def build_small_graph(graph, kind, sides, next_node=None, counts=None):
    """Zustand nach den bisherigen Schritten: Seiten als Farben, geschnittene Kanten rot, der nächste Knoten mit c0 und c1."""
    positions = small_positions(kind, graph.n)
    fixed = [(a, b) for a, b in graph.edges if sides[a] >= 0 and sides[b] >= 0]
    groups = [([e for e in graph.edges if e not in set(fixed)], "#9a9a9a", 1.5, "dot", "offen"),
              ([(a, b) for a, b in fixed if sides[a] == sides[b]], "#9a9a9a", 3, "solid", "nicht geschnitten"),
              ([(a, b) for a, b in fixed if sides[a] != sides[b]], C.COLOR_CUT, 4, "solid", "geschnitten")]
    fig = go.Figure()
    for edges, colour, width, dash, name in groups:
        xs, ys = _segments(positions, edges)
        fig.add_trace(go.Scatter(x=xs or [None], y=ys or [None], mode="lines", line=dict(color=colour, width=width, dash=dash), name=name,
                                 hoverinfo="skip"))
    colours = [C.COLOR_OPEN if s < 0 else (C.COLOR_SIDE0 if s == 0 else C.COLOR_SIDE1) for s in sides]
    fig.add_trace(go.Scatter(
        x=[p[0] for p in positions], y=[p[1] for p in positions], mode="markers+text", text=list(LETTERS[:graph.n]),
        textfont=dict(color=["#222" if s < 0 or s == 1 else "#fff" for s in sides], size=15),
        marker=dict(size=34, color=colours, line=dict(color=[C.COLOR_MARK if v == next_node else "#555" for v in range(graph.n)],
                                                        width=[5 if v == next_node else 1 for v in range(graph.n)])),
        customdata=["offen" if s < 0 else f"Seite {s}" for s in sides], hovertemplate="%{text}: %{customdata}<extra></extra>",
        showlegend=False))
    if next_node is not None and counts is not None:
        x, y = positions[next_node]
        fig.add_annotation(x=x, y=y, text=f"nächster: c₀ = {counts[0]}, c₁ = {counts[1]}", showarrow=True, ax=0, ay=-42,
                           bgcolor="rgba(255,255,255,0.92)", font=dict(color="#222", size=12), arrowcolor=C.COLOR_MARK)
    xs, ys = [p[0] for p in positions], [p[1] for p in positions]
    pad_x, pad_y = 0.35 + 0.05 * (max(xs) - min(xs)), 0.7
    fig.add_trace(go.Scatter(x=[min(xs) - pad_x, max(xs) + pad_x], y=[min(ys) - 0.4, max(ys) + pad_y], mode="markers",
                             marker=dict(opacity=0), hoverinfo="skip", showlegend=False))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _base(fig, 330)


def build_staircase(stairs, m, step):
    """Bedingter Erwartungswert nach jedem Schritt; die gestrichelte Linie ist m/2."""
    xs = list(range(len(stairs)))
    values = [float(s) for s in stairs]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs[:step + 1], y=values[:step + 1], mode="lines+markers", line=dict(color=C.COLOR_SIDE0, width=3, shape="hv"),
                             name="E[Schnitt | Festlegungen]", hovertemplate="Schritt %{x}: %{y}<extra></extra>"))
    fig.add_trace(go.Scatter(x=xs, y=[m / 2] * len(xs), mode="lines", line=dict(color=C.COLOR_LINE, width=2, dash="dash"),
                             name="Zusage m/2", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[step], y=[values[step]], mode="markers", marker=dict(size=13, color=C.COLOR_MARK), name="aktueller Schritt",
                             hoverinfo="skip"))
    fig.update_xaxes(title_text="Schritt", range=[-0.2, len(stairs) - 0.8], dtick=1)
    fig.update_yaxes(title_text="Kanten", range=[-0.3, m + 0.5])
    return _base(fig, 330)


def build_distributions(order_dist, throw_dist, value):
    """Exakte Verteilung des Ergebnisses über alle Reihenfolgen und die eines Wurfs, in Prozent."""
    fig = go.Figure()
    for dist, name, colour in ((order_dist, "Verfahren, alle Reihenfolgen", C.COLOR_SIDE0), (throw_dist, "ein Wurf", C.COLOR_GREY)):
        keys = sorted(dist)
        fig.add_trace(go.Bar(x=keys, y=[100 * float(dist[k]) for k in keys], name=name, marker_color=colour,
                             hovertemplate="%{x} Kanten: %{y:.1f} %<extra>" + name + "</extra>"))
    fig.add_vline(x=value, line=dict(color=C.COLOR_MARK, width=2, dash="dot"))
    fig.update_xaxes(title_text="geschnittene Kanten (gepunktet: diese Reihenfolge)", dtick=1)
    fig.update_yaxes(title_text="Anteil (%)")
    fig.update_layout(barmode="group")
    return _base(fig, 280)


def _count_bars(values, colour, name):
    counts = Counter(int(v) for v in values)
    keys = sorted(counts)
    return go.Bar(x=keys, y=[counts[k] for k in keys], marker_color=colour, name=name, width=0.9,
                  hovertemplate="%{x} Kanten: %{y} mal<extra></extra>")


def _marker_line(fig, x, text, colour, row_y, dash="solid"):
    fig.add_vline(x=x, line=dict(color=colour, width=2, dash=dash))
    fig.add_annotation(x=x, y=row_y, yref="paper", text=text, showarrow=False, bgcolor="rgba(255,255,255,0.9)",
                       font=dict(color=colour, size=12))


def build_throws(values, m, one_pass):
    """Häufigkeit der Schnitte in diesem Lauf von k Würfen, mit m/2 und einem Durchgang des Verfahrens."""
    fig = go.Figure(_count_bars(values, C.COLOR_GREY, "Würfe"))
    _marker_line(fig, m / 2, "m/2", C.COLOR_LINE, 1.04, "dash")
    _marker_line(fig, one_pass, f"ein Durchgang: {one_pass}", C.COLOR_MARK, 0.9)
    low = min(int(values.min()), int(m / 2)) - 3
    fig.update_xaxes(title_text="geschnittene Kanten", range=[low, max(int(values.max()), one_pass) + 3])
    fig.update_yaxes(title_text="Würfe")
    return _base(fig, 300, legend=False)


def build_orders(res, labels):
    """Die sieben Werte der Instanz in Prozent der Kanten; grau darunter die 100 Zufallsfolgen einzeln."""
    m = res.m
    keys = list(labels)
    names = [labels[k] for k in keys]
    values = [100 * float(res.values[k]) / m for k in keys]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[100 * c / m for c in res.random_cuts], y=[labels["zufall"]] * len(res.random_cuts), mode="markers",
                             marker=dict(size=6, color=C.COLOR_GREY, symbol="line-ns-open"), name="100 Zufallsfolgen einzeln",
                             hovertemplate="%{x:.1f} %<extra>eine Zufallsfolge</extra>"))
    colours = [C.COLOR_MARK if k == res.order else C.COLOR_SIDE0 if k in C.ORDERS else C.COLOR_LINE for k in keys]
    fig.add_trace(go.Scatter(x=values, y=names, mode="markers+text", marker=dict(size=13, color=colours),
                             text=[f"{fmt(v)} %" for v in values], textposition="middle right", name="Wert",
                             hovertemplate="%{y}: %{x:.1f} %<extra></extra>", showlegend=False))
    low = min(min(values), 100 * min(res.random_cuts) / m, 50)
    high = max(values)
    fig.add_vline(x=50, line=dict(color=C.COLOR_LINE, width=2, dash="dash"))
    fig.update_xaxes(title_text="geschnittene Kanten (%; gestrichelt: die zugesagten 50 %)", range=[low - 1.5, high + 0.18 * (high - low) + 1])
    fig.update_yaxes(categoryorder="array", categoryarray=names[::-1])
    return _base(fig, 330, legend=False)


def build_space(res):
    """Alle 2^b Punkte des kleinen Raums."""
    fig = go.Figure(_count_bars(res.values, C.COLOR_SIDE0, "Punkte"))
    half = res.graph.m / 2
    _marker_line(fig, half, "Mittel = m/2", C.COLOR_LINE, 1.04, "dash")
    _marker_line(fig, res.best, f"bester Punkt: {res.best}", C.COLOR_CUT, 0.9)
    _marker_line(fig, res.adaptive, f"adaptiv: {res.adaptive}", C.COLOR_MARK, 0.76, "dot")
    low = min(min(res.values), int(half)) - 3
    fig.update_xaxes(title_text="geschnittene Kanten", range=[low, max(res.best, res.adaptive) + 3])
    fig.update_yaxes(title_text="Punkte des Raums")
    return _base(fig, 300, legend=False)


def build_deletion_bars(res):
    names = ["Zusage n²/(4m)", "derandomisiert", "Mindestgrad-Gier", "Zufallsgier"]
    values = [float(res.promise), len(res.chosen), len(res.greedy), len(res.random_greedy)]
    texts = [fmt(values[0]), str(values[1]), str(values[2]), str(values[3])]
    fig = go.Figure(go.Bar(x=names, y=values, text=texts, textposition="outside",
                           marker_color=[C.COLOR_LINE, C.COLOR_SIDE0, C.COLOR_SIDE1, C.COLOR_GREY],
                           hovertemplate="%{x}: %{text} Knoten<extra></extra>"))
    fig.update_yaxes(title_text="Größe der Menge (Knoten)", range=[0, max(values) * 1.18 + 1])
    return _base(fig, 300, legend=False)


def build_estimator(res):
    """Schätzer nach jedem Festlegen: Er fällt nie und endet bei der Größe der Menge vor dem Auffüllen."""
    trail = [float(x) for x in res.run.trail]
    fig = go.Figure(go.Scatter(x=list(range(len(trail))), y=trail, mode="lines", line=dict(color=C.COLOR_SIDE0, width=3, shape="hv"),
                               name="Schätzer", hovertemplate="Schritt %{x}: %{y:.2f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=[0, len(trail) - 1], y=[float(res.promise)] * 2, mode="lines",
                             line=dict(color=C.COLOR_LINE, dash="dash"), name="Zusage n²/(4m)", hoverinfo="skip"))
    fig.update_xaxes(title_text="festgelegte Knoten")
    fig.update_yaxes(title_text="Schätzer")
    return _base(fig, 260)


def chain_counts(chosen, blocks) -> list[int]:
    chosen = set(chosen)
    return [sum(v in chosen for v in members) for members in blocks]


def build_chain(blocks, derand, greedy):
    """Blockschema der Kette: je Block (K = Clique, I = unabhängig) die Zahl gewählter Knoten."""
    fig = go.Figure()
    xs = list(range(len(blocks)))
    kinds = ["K" if i % 2 == 0 else "I" for i in xs]
    for row, (name, chosen) in enumerate((("Gier", greedy), ("derandomisiert", derand))):
        counts = chain_counts(chosen, blocks)
        fig.add_trace(go.Scatter(
            x=xs, y=[row] * len(xs), mode="markers+text", text=[str(c) if c else "" for c in counts],
            textfont=dict(color="#222", size=11),
            marker=dict(symbol="square", size=17, color=[C.COLOR_SIDE1 if c else ("#e8e8e8" if k == "K" else "#bfd3e6")
                                                        for c, k in zip(counts, kinds)],
                        line=dict(color=["#555" if k == "K" else C.COLOR_LINE for k in kinds], width=1)),
            customdata=list(zip(kinds, counts)), hovertemplate="Block %{x} (%{customdata[0]}): %{customdata[1]} gewählt<extra>" + name + "</extra>",
            showlegend=False))
        fig.add_annotation(x=-0.9, y=row, text=name, showarrow=False, xanchor="right")
    fig.update_xaxes(range=[-8, len(blocks)], visible=False)
    fig.update_yaxes(range=[-0.6, 1.6], visible=False)
    return _base(fig, 120, legend=False)


def throws_caption(k: int) -> str:
    return f"{fmt_int(k)} Würfe dieses Laufs (Aufwand: {fmt_int(k)} Auswertungen aller m Kanten)."
