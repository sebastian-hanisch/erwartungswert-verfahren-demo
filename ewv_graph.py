"""Graphen: ungerichtet, ohne Gewichte, ohne Schleifen und Mehrfachkanten. Alle Erzeuger sind eigene kleine Funktionen und
ziehen nur aus dem übergebenen `SplitMix64`; kein networkx zur Laufzeit.

Nachbarlisten sind aufsteigend sortiert, damit nirgends die Reihenfolge einer Menge das Ergebnis beeinflusst."""

import math
from collections import deque
from dataclasses import dataclass
from functools import cached_property

import numpy as np

from ewv_rng import SplitMix64


@dataclass(frozen=True)
class Graph:
    n: int
    edges: tuple[tuple[int, int], ...]   # (a, b) mit a < b, aufsteigend sortiert

    @property
    def m(self) -> int:
        return len(self.edges)

    @cached_property
    def adj(self) -> tuple[tuple[int, ...], ...]:
        lists = [[] for _ in range(self.n)]
        for a, b in self.edges:
            lists[a].append(b)
            lists[b].append(a)
        return tuple(tuple(sorted(x)) for x in lists)

    @cached_property
    def edge_array(self) -> np.ndarray:
        return np.array(self.edges, dtype=np.int64).reshape(-1, 2)

    def degree(self, v: int) -> int:
        return len(self.adj[v])


def make_graph(n: int, edges) -> Graph:
    """Kanten normalisieren (kleineres Ende zuerst), Schleifen und Doppelte ablehnen."""
    cleaned = []
    for a, b in edges:
        if a == b or not (0 <= a < n and 0 <= b < n):
            raise ValueError(f"ungültige Kante {(a, b)} bei n = {n}")
        cleaned.append((a, b) if a < b else (b, a))
    unique = sorted(set(cleaned))
    if len(unique) != len(cleaned):
        raise ValueError("Mehrfachkante")
    return Graph(n, tuple(unique))


def derived_rng(seed: int, *tags: int) -> SplitMix64:
    """Eigener Strom je Zweck: aus Zufalls-Seed und Marken wird über SplitMix64 ein neuer Startzustand gemischt.

    Direkte Summen wie seed + Marke gäben nur verschobene Kopien desselben Stroms."""
    state = SplitMix64(seed).next_u64()
    for tag in tags:
        state = SplitMix64((state + tag) & ((1 << 64) - 1)).next_u64()
    return SplitMix64(state)


def permutation(n: int, rng: SplitMix64) -> list[int]:
    order = list(range(n))
    rng.shuffle(order)
    return order


def relabel(graph: Graph, numbers) -> Graph:
    """Knoten v bekommt die Nummer numbers[v] (eine Permutation)."""
    if sorted(numbers) != list(range(graph.n)):
        raise ValueError("numbers ist keine Permutation")
    return make_graph(graph.n, [(numbers[a], numbers[b]) for a, b in graph.edges])


def shuffled_labels(graph: Graph, rng: SplitMix64) -> Graph:
    return relabel(graph, permutation(graph.n, rng))


# --------------------------------------------------------------------------- Zufallsfamilien
def gnp(n: int, p: float, rng: SplitMix64) -> Graph:
    """Jedes Paar ist mit Wahrscheinlichkeit p eine Kante."""
    return Graph(n, tuple((a, b) for a in range(n) for b in range(a + 1, n) if rng.random() < p))


def gnp_degree(n: int, degree: float, rng: SplitMix64) -> Graph:
    """Zufallsgraph mit mittlerem Grad `degree` im Erwartungswert (p = degree / (n - 1))."""
    return gnp(n, degree / (n - 1), rng)


def regular(n: int, d: int, rng: SplitMix64) -> Graph:
    """d-regulärer Zufallsgraph nach dem Paarungsmodell: Halbkanten mischen und paaren, bei Schleife oder Doppelkante neu ziehen.

    Jeder einfache d-reguläre Graph ist dabei gleich wahrscheinlich."""
    if n * d % 2 or d >= n:
        raise ValueError("kein d-regulärer Graph mit diesen Werten")
    stubs = [v for v in range(n) for _ in range(d)]
    for _ in range(100000):
        rng.shuffle(stubs)
        pairs = {(min(a, b), max(a, b)) for a, b in zip(stubs[0::2], stubs[1::2]) if a != b}
        if len(pairs) == n * d // 2:
            return Graph(n, tuple(sorted(pairs)))
    raise RuntimeError("Paarungsmodell ohne einfachen Graphen")


def geometric(n: int, rng: SplitMix64, mean_degree: float = 6.0) -> Graph:
    """Punkte im Einheitsquadrat; Kante, wenn der Abstand kleiner als r ist, mit pi r² n = mean_degree (Randeffekte senken den mittleren Grad)."""
    points = [(rng.random(), rng.random()) for _ in range(n)]
    r2 = mean_degree / (math.pi * n)
    edges = []
    for a in range(n):
        for b in range(a + 1, n):
            dx, dy = points[a][0] - points[b][0], points[a][1] - points[b][1]
            if dx * dx + dy * dy < r2:
                edges.append((a, b))
    return Graph(n, tuple(edges))


def preferential(n: int, k: int, rng: SplitMix64) -> Graph:
    """Schiefe Gradverteilung: Start als Stern mit k + 1 Knoten, dann hängt jeder neue Knoten an k verschiedene Knoten,
    gezogen proportional zum Grad (vorzugsweises Anhängen)."""
    if not 1 <= k < n:
        raise ValueError("1 <= k < n")
    edges = [(0, i) for i in range(1, k + 1)]
    ends = [0] * k + list(range(1, k + 1))
    for v in range(k + 1, n):
        targets = []
        while len(targets) < k:
            u = ends[rng.below(len(ends))]
            if u not in targets:
                targets.append(u)
        for u in sorted(targets):
            edges.append((u, v))
            ends += [u, v]
    return make_graph(n, edges)


# --------------------------------------------------------------------------- feste Netze (natürliche Nummerierung: der Reihe nach bzw. zeilenweise)
def path(n: int) -> Graph:
    return make_graph(n, [(i, i + 1) for i in range(n - 1)])


def cycle(n: int) -> Graph:
    return make_graph(n, [(i, (i + 1) % n) for i in range(n)])


def complete(n: int) -> Graph:
    return make_graph(n, [(a, b) for a in range(n) for b in range(a + 1, n)])


def complete_bipartite(a: int, b: int) -> Graph:
    return make_graph(a + b, [(i, a + j) for i in range(a) for j in range(b)])


def grid(rows: int, cols: int) -> Graph:
    edges = []
    for r in range(rows):
        for c in range(cols):
            v = r * cols + c
            if c + 1 < cols:
                edges.append((v, v + 1))
            if r + 1 < rows:
                edges.append((v, v + cols))
    return make_graph(rows * cols, edges)


def torus(rows: int, cols: int) -> Graph:
    """Gitter mit verbundenen Rändern (4-regulär); braucht je Richtung mindestens 3."""
    if rows < 3 or cols < 3:
        raise ValueError("Torus braucht mindestens 3 x 3")
    edges = []
    for r in range(rows):
        for c in range(cols):
            edges.append((r * cols + c, r * cols + (c + 1) % cols))
            edges.append((r * cols + c, ((r + 1) % rows) * cols + c))
    return make_graph(rows * cols, edges)


def triangle_grid(rows: int, cols: int) -> Graph:
    """Gitter mit je einer Diagonale pro Masche (Dreiecksgitter)."""
    edges = list(grid(rows, cols).edges)
    edges += [(r * cols + c, (r + 1) * cols + c + 1) for r in range(rows - 1) for c in range(cols - 1)]
    return make_graph(rows * cols, edges)


def cube(dim: int) -> Graph:
    n = 1 << dim
    return make_graph(n, [(v, v ^ (1 << i)) for v in range(n) for i in range(dim) if v < v ^ (1 << i)])


def block_chain(block: int, links: int) -> tuple[Graph, tuple[tuple[int, ...], ...]]:
    """Blockkette K - I - K - ... - K: abwechselnd Cliquen und unabhängige Blöcke der Größe `block`, benachbarte Blöcke
    vollständig verbunden. Liefert den Graphen und die Blöcke in Reihenfolge (Nummern blockweise)."""
    blocks = tuple(tuple(range(block * i, block * i + block)) for i in range(2 * links + 1))
    edges = []
    for i, members in enumerate(blocks):
        if i % 2 == 0:
            edges += [(a, b) for a in members for b in members if a < b]
        if i:
            edges += [(a, b) for a in blocks[i - 1] for b in members]
    return make_graph(block * len(blocks), edges), blocks


def block_chain_optimum(block: int, links: int) -> int:
    """Größte unabhängige Menge der ungestörten Blockkette: Rekursion über den Pfad der Blöcke (eine Clique zählt 1, ein I-Block `block`)."""
    without, with_ = 0, 0
    for i in range(2 * links + 1):
        gain = 1 if i % 2 == 0 else block
        without, with_ = max(without, with_), without + gain
    return max(without, with_)


def strike_edges(graph: Graph, share: float, rng: SplitMix64) -> Graph:
    """Streicht jede Kante unabhängig mit Wahrscheinlichkeit `share`."""
    if share <= 0:
        return graph
    return Graph(graph.n, tuple(e for e in graph.edges if rng.random() >= share))


# --------------------------------------------------------------------------- Eigenschaften
def is_connected(graph: Graph) -> bool:
    if graph.n == 0:
        return True
    seen = {0}
    queue = deque([0])
    while queue:
        v = queue.popleft()
        for u in graph.adj[v]:
            if u not in seen:
                seen.add(u)
                queue.append(u)
    return len(seen) == graph.n


def is_bipartite(graph: Graph) -> bool:
    colour = [-1] * graph.n
    for start in range(graph.n):
        if colour[start] >= 0:
            continue
        colour[start] = 0
        stack = [start]
        while stack:
            v = stack.pop()
            for u in graph.adj[v]:
                if colour[u] < 0:
                    colour[u] = 1 - colour[v]
                    stack.append(u)
                elif colour[u] == colour[v]:
                    return False
    return True


def is_connected_order(graph: Graph, order) -> bool:
    """Hat in der Reihenfolge jeder Knoten außer dem ersten schon einen früher gesetzten Nachbarn?"""
    done = set()
    for index, v in enumerate(order):
        if index and not any(u in done for u in graph.adj[v]):
            return False
        done.add(v)
    return True
