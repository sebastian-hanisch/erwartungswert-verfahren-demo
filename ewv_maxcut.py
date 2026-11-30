"""Größter Schnitt: schrittweises Festlegen (derandomisieren) mit bedingten Erwartungswerten, die Reihenfolgen dazu und die
Vergleichsverfahren. Jede Regel ist eine eigene Funktion.

Zähleinheit Aufwand: gelesene Einträge der Nachbarschaftslisten. Ein Lauf des Verfahrens liest jede Liste einmal, also 2m
Einträge (= 1 Durchgang). Nicht mitgezählt sind das Bilden der Reihenfolge und die Wahl des nächsten Knotens bzw. Zugs.

Gleichstand der Seite (c0 = c1): "null" (Seite 0), "zufall" oder "kleiner" (die bisher kleinere Seite, bei gleicher Größe 0).
Gleichstand der Knotenwahl bei "adaptiv": "zufall" oder "nummer" (kleinste Nummer)."""

import itertools
from dataclasses import dataclass
from fractions import Fraction

import numpy as np

import ewv_rng_np
from ewv_graph import Graph
from ewv_rng import SplitMix64

SIDE_TIES = ("null", "zufall", "kleiner")
NODE_TIES = ("zufall", "nummer")
OPEN = -1


@dataclass(frozen=True)
class Run:
    order: tuple[int, ...]
    sides: tuple[int, ...]
    counts: tuple[tuple[int, int], ...]   # je Schritt (c0, c1): schon gesetzte Nachbarn auf Seite 0 und 1
    cut: int
    reads: int                            # gelesene Einträge der Nachbarschaftslisten


def cut_value(graph: Graph, sides) -> int:
    """Geschnittene Kanten aus der Definition (unabhängig vom Verfahren)."""
    return sum(1 for a, b in graph.edges if sides[a] != sides[b])


def check_sides(graph: Graph, sides) -> bool:
    return len(sides) == graph.n and all(s in (0, 1) for s in sides)


def count_set_neighbours(graph: Graph, sides, v: int) -> tuple[int, int]:
    """(c0, c1): schon gesetzte Nachbarn von v auf Seite 0 bzw. 1 (offene zählen nicht)."""
    c0 = c1 = 0
    for u in graph.adj[v]:
        if sides[u] == 0:
            c0 += 1
        elif sides[u] == 1:
            c1 += 1
    return c0, c1


def choose_side(c0: int, c1: int, tie: str, sizes, rng: SplitMix64 | None = None) -> int:
    """Seitenregel: die Seite mit weniger gesetzten Nachbarn; bei c0 = c1 entscheidet die Gleichstandsregel."""
    if c0 > c1:
        return 1
    if c1 > c0:
        return 0
    if tie == "null":
        return 0
    if tie == "zufall":
        return rng.below(2)
    if tie == "kleiner":
        return 0 if sizes[0] <= sizes[1] else 1
    raise ValueError(f"unbekannte Gleichstandsregel {tie!r}")


def derandomize(graph: Graph, order, tie: str = "null", rng: SplitMix64 | None = None) -> Run:
    """Knoten in der Reihenfolge `order` festlegen, jeder auf die Seite mit weniger gesetzten Nachbarn."""
    sides = [OPEN] * graph.n
    sizes = [0, 0]
    counts, cut, reads = [], 0, 0
    for v in order:
        c0, c1 = count_set_neighbours(graph, sides, v)
        reads += len(graph.adj[v])
        side = choose_side(c0, c1, tie, sizes, rng)
        sides[v] = side
        sizes[side] += 1
        cut += c1 if side == 0 else c0
        counts.append((c0, c1))
    return Run(tuple(order), tuple(sides), tuple(counts), cut, reads)


def next_adaptive(open_nodes, c, rule: str, rng: SplitMix64 | None) -> int:
    """Knotenwahl der adaptiven Folge: ein offener Knoten mit größtem |c0 - c1|."""
    top = max(abs(c[0][v] - c[1][v]) for v in open_nodes)
    best = [v for v in open_nodes if abs(c[0][v] - c[1][v]) == top]
    if rule == "nummer":
        return best[0]
    if rule == "zufall":
        return best[rng.below(len(best))]
    raise ValueError(f"unbekannte Regel der Knotenwahl {rule!r}")


def adaptive(graph: Graph, node_rng: SplitMix64 | None, tie: str = "null", tie_rng: SplitMix64 | None = None, rule: str = "zufall") -> Run:
    """Verfahren mit adaptiver Folge: Die Reihenfolge entsteht während des Laufs (Auswahlregel wie bei SG3)."""
    sides = [OPEN] * graph.n
    sizes = [0, 0]
    c = [[0] * graph.n, [0] * graph.n]
    open_nodes = list(range(graph.n))
    order, counts, cut, reads = [], [], 0, 0
    while open_nodes:
        v = next_adaptive(open_nodes, c, rule, node_rng)
        open_nodes.remove(v)
        c0, c1 = c[0][v], c[1][v]
        side = choose_side(c0, c1, tie, sizes, tie_rng)
        sides[v] = side
        sizes[side] += 1
        cut += c1 if side == 0 else c0
        for u in graph.adj[v]:
            c[side][u] += 1
        reads += len(graph.adj[v])
        order.append(v)
        counts.append((c0, c1))
    return Run(tuple(order), tuple(sides), tuple(counts), cut, reads)


def doubled_expectation(graph: Graph, sides) -> int:
    """2 · E[Schnitt | Festlegungen]: 2 · geschnittene Kanten zwischen festgelegten Knoten + Kanten mit mindestens einem offenen Ende."""
    total = 0
    for a, b in graph.edges:
        if sides[a] == OPEN or sides[b] == OPEN:
            total += 1
        elif sides[a] != sides[b]:
            total += 2
    return total


def staircase(graph: Graph, run: Run) -> list[Fraction]:
    """Bedingter Erwartungswert vor dem ersten und nach jedem Schritt (n + 1 Werte), exakt."""
    sides = [OPEN] * graph.n
    out = [Fraction(doubled_expectation(graph, sides), 2)]
    for v in run.order:
        sides[v] = run.sides[v]
        out.append(Fraction(doubled_expectation(graph, sides), 2))
    return out


# --------------------------------------------------------------------------- feste Reihenfolgen
def order_degree_desc(graph: Graph, rng: SplitMix64 | None, ties: str = "zufall") -> list[int]:
    """Grad absteigend; Gleichstand: Zufall oder kleinste Nummer."""
    if ties == "nummer":
        return sorted(range(graph.n), key=lambda v: (-graph.degree(v), v))
    ranks = list(range(graph.n))
    rng.shuffle(ranks)
    return sorted(range(graph.n), key=lambda v: (-graph.degree(v), ranks[v]))


def order_bfs(graph: Graph, rng: SplitMix64 | None, ties: str = "zufall") -> list[int]:
    """Breitensuche; "zufall": zufälliger Start und gemischte Nachbarn, "nummer": ab kleinster Nummer, Nachbarn aufsteigend."""
    starts = list(range(graph.n))
    if ties == "zufall":
        rng.shuffle(starts)
    seen = [False] * graph.n
    out = []
    for start in starts:
        if seen[start]:
            continue
        seen[start] = True
        queue = [start]
        head = 0
        while head < len(queue):
            v = queue[head]
            head += 1
            fresh = [u for u in graph.adj[v] if not seen[u]]
            if ties == "zufall":
                rng.shuffle(fresh)
            for u in fresh:
                seen[u] = True
                queue.append(u)
        out.extend(queue)
    return out


# --------------------------------------------------------------------------- Vergleichsverfahren
def flip_gains(graph: Graph, sides) -> list[int]:
    """Gewinn eines Seitenwechsels je Knoten: gleich gefärbte minus verschieden gefärbte Nachbarn."""
    return [sum(1 if sides[u] == sides[v] else -1 for u in graph.adj[v]) for v in range(graph.n)]


def apply_flip(graph: Graph, sides: list, gains: list, v: int) -> None:
    """Knoten v wechselt die Seite; die Gewinne werden nachgeführt."""
    sides[v] ^= 1
    gains[v] = -gains[v]
    for u in graph.adj[v]:
        gains[u] += 2 if sides[u] == sides[v] else -2


def descend(graph: Graph, sides, rng: SplitMix64) -> tuple[int, list[int], int, int]:
    """Nachbessern (Lokalsuche): solange ein Wechsel gewinnt, den besten ausführen (Gleichstand Zufall).

    Liefert (Schnitt, Seiten, gelesene Einträge ohne den Aufbau der Gewinne, Zahl der Wechsel)."""
    sides = list(sides)
    gains = flip_gains(graph, sides)
    value = cut_value(graph, sides)
    reads = flips = 0
    while graph.n:
        top = max(gains)
        if top <= 0:
            break
        best = [v for v in range(graph.n) if gains[v] == top]
        v = best[rng.below(len(best))]
        value += top
        apply_flip(graph, sides, gains, v)
        reads += len(graph.adj[v])
        flips += 1
    return value, sides, reads, flips


def local_search(graph: Graph, rng: SplitMix64) -> tuple[int, int, int]:
    """Lokalsuche ab einem Wurf. Liefert (Schnitt, gelesene Einträge einschließlich 2m für den Start, Wechsel)."""
    start = [rng.below(2) for _ in range(graph.n)]
    value, _, reads, flips = descend(graph, start, rng)
    return value, reads + 2 * graph.m, flips


def tabu_allowed(until: int, step: int, value: int, gain: int, best: int) -> bool:
    """Zugfilter: gesperrt bis Zug `until`, außer der Zug ergäbe einen neuen Bestwert."""
    return until < step or value + gain > best


def tabu_search(graph: Graph, rng: SplitMix64, steps: int, marks=()) -> dict:
    """Tabu-Suche: je Zug der beste erlaubte Wechsel (alle n Knoten werden geprüft), Sperrdauer n // 10 + 0 bis 9.

    Liefert {"best": Bestwert, "reads": Einträge einschließlich 2m für den Start, "marks": {Zug: (Bestwert, Einträge)}}."""
    sides = [rng.below(2) for _ in range(graph.n)]
    gains = flip_gains(graph, sides)
    reads = 2 * graph.m
    value = best = cut_value(graph, sides)
    until = [0] * graph.n
    seen_marks = {}
    for step in range(1, steps + 1):
        top, candidates = None, []
        for v in range(graph.n):
            if not tabu_allowed(until[v], step, value, gains[v], best):
                continue
            if top is None or gains[v] > top:
                top, candidates = gains[v], [v]
            elif gains[v] == top:
                candidates.append(v)
        v = candidates[rng.below(len(candidates))] if candidates else rng.below(graph.n)
        value += gains[v]
        apply_flip(graph, sides, gains, v)
        reads += len(graph.adj[v])
        until[v] = step + graph.n // 10 + rng.below(10)
        best = max(best, value)
        if step in marks:
            seen_marks[step] = (best, reads)
    return {"best": best, "reads": reads, "marks": seen_marks}


# --------------------------------------------------------------------------- Würfe und exakte Verteilungen
def throw_values(graph: Graph, count: int, rng: SplitMix64, chunk: int = 2000) -> np.ndarray:
    """Schnitt von `count` Würfen (jede Seite unabhängig mit 1/2). Dieselbe Folge, egal wie groß die Blöcke sind."""
    edges = graph.edge_array
    out = np.empty(count, dtype=np.int64)
    done = 0
    while done < count:
        rows = min(chunk, count - done)
        coins = ewv_rng_np.coin_matrix(rng, rows, graph.n)
        out[done:done + rows] = (coins[:, edges[:, 0]] != coins[:, edges[:, 1]]).sum(axis=1)
        done += rows
    return out


def all_cut_values(graph: Graph) -> np.ndarray:
    """Schnitt jeder der 2^n Aufteilungen (nur für kleine Graphen, n <= 20)."""
    if graph.n > 20:
        raise ValueError("zu groß zum Aufzählen")
    codes = np.arange(1 << graph.n, dtype=np.int64)[:, None]
    bits = (codes >> np.arange(graph.n)) & 1
    edges = graph.edge_array
    return (bits[:, edges[:, 0]] != bits[:, edges[:, 1]]).sum(axis=1)


def throw_distribution(graph: Graph) -> dict[int, Fraction]:
    """Exakte Verteilung eines Wurfs."""
    values, counts = np.unique(all_cut_values(graph), return_counts=True)
    return {int(v): Fraction(int(c), 1 << graph.n) for v, c in zip(values, counts)}


def order_distribution(graph: Graph, tie: str = "null") -> dict[int, Fraction]:
    """Exakte Verteilung des Ergebnisses über eine gleichverteilte Reihenfolge (bei "zufall" auch über die Gleichstände).

    Zustandsrekursion über Teilbelegungen (höchstens 3^n statt n! Reihenfolgen). Gezählt wird ganzzahlig: jeder Zustand mit
    r offenen Knoten hat das Gewicht r! · 2^r; eine festliegende Wahl zählt doppelt, ein Gleichstand je Seite einfach."""
    if tie not in ("null", "zufall"):
        raise ValueError("nur die Regeln null und zufall hängen allein vom Zustand ab")
    memo: dict[tuple, np.ndarray] = {}

    def rec(sides: tuple) -> np.ndarray:
        if sides in memo:
            return memo[sides]
        open_nodes = [v for v in range(graph.n) if sides[v] == OPEN]
        total = np.zeros(graph.m + 1, dtype=np.int64)
        if not open_nodes:
            total[cut_value(graph, sides)] = 1
        for v in open_nodes:
            c0, c1 = count_set_neighbours(graph, sides, v)
            if c0 == c1 and tie == "zufall":
                for side in (0, 1):
                    total += rec(sides[:v] + (side,) + sides[v + 1:])
            else:
                side = 1 if c0 > c1 else 0
                total += 2 * rec(sides[:v] + (side,) + sides[v + 1:])
        memo[sides] = total
        return total

    counts = rec((OPEN,) * graph.n)
    weight = int(counts.sum())
    return {k: Fraction(int(c), weight) for k, c in enumerate(counts) if c}


def worst_order(graph: Graph) -> tuple[int, ...]:
    """Eine Reihenfolge mit dem kleinsten Ergebnis bei Gleichstand "Seite 0": die in der Knotenfolge erste (lexikographisch)."""
    memo: dict[tuple, int] = {}

    def lowest(sides: tuple) -> int:
        if sides in memo:
            return memo[sides]
        open_nodes = [v for v in range(graph.n) if sides[v] == OPEN]
        if not open_nodes:
            memo[sides] = cut_value(graph, sides)
        else:
            memo[sides] = min(lowest(_fix_null(graph, sides, v)) for v in open_nodes)
        return memo[sides]

    sides = (OPEN,) * graph.n
    goal = lowest(sides)
    order = []
    while len(order) < graph.n:
        for v in range(graph.n):
            if sides[v] == OPEN and lowest(_fix_null(graph, sides, v)) == goal:
                order.append(v)
                sides = _fix_null(graph, sides, v)
                break
    return tuple(order)


def _fix_null(graph: Graph, sides: tuple, v: int) -> tuple:
    c0, c1 = count_set_neighbours(graph, sides, v)
    return sides[:v] + (1 if c0 > c1 else 0,) + sides[v + 1:]


def max_cut_brute(graph: Graph) -> int:
    """Größter Schnitt durch Aufzählen (n <= 20)."""
    return int(all_cut_values(graph).max()) if graph.n else 0


def order_reaching_cut(graph: Graph, target_sides) -> list[int] | None:
    """Baut zu einer Aufteilung vorwärts eine Reihenfolge, in der die Regel "Seite 0" jeden Knoten auf seine Zielseite setzt;
    None, wenn kein passender Knoten mehr da ist."""
    sides = [OPEN] * graph.n
    order = []
    while len(order) < graph.n:
        for v in range(graph.n):
            if sides[v] != OPEN:
                continue
            c0, c1 = count_set_neighbours(graph, sides, v)
            if (1 if c0 > c1 else 0) == target_sides[v]:
                sides[v] = target_sides[v]
                order.append(v)
                break
        else:
            return None
    return order


def best_target_sides(graph: Graph) -> tuple[int, ...]:
    """Unter den größten Schnitten einer mit möglichst vielen Knoten auf Seite 0 (Voraussetzung des Satzes zur Reihenfolge)."""
    best, best_key = None, None
    for sides in itertools.product((0, 1), repeat=graph.n):
        key = (cut_value(graph, sides), sides.count(0))
        if best_key is None or key > best_key:
            best, best_key = sides, key
    return best
