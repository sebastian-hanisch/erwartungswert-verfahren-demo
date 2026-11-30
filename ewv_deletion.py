"""Erst ziehen, dann löschen (unabhängige Menge): derandomisiert, die Mindestgrad-Gier als Messlatte und Kontrollen.

Jeder Knoten kommt mit p = n / (2m) in S (nur für m >= n/2, sonst wäre p > 1). Zugesagt ist E[|S| - |E(S)|] = n² / (4m).
Derandomisiert: Werte q je Knoten (p offen, 1 genommen, 0 verworfen), Schätzer Summe q_v - Summe über Kanten q_u q_v.
Ein Knoten wird genommen, wenn die Nachbarsumme kleiner als 1 ist, und verworfen, wenn sie größer ist. Bei genau 1 sind beide
Wahlen erlaubt: "streng" verwirft, "nehmen" nimmt, sofern kein Nachbar gewählt ist.

Alle Wahlen sind ganzzahlig: Mit 2m als Nenner ist die Nachbarsumme (offene · n + gewählte · 2m) / (2m)."""

from dataclasses import dataclass
from fractions import Fraction

import numpy as np

import ewv_rng_np
from ewv_graph import Graph
from ewv_rng import SplitMix64

DELETE_TIES = ("streng", "nehmen")
OPEN, TAKEN, DROPPED = -1, 1, 0


def precondition_ok(graph: Graph) -> bool:
    """m >= n/2 (und mindestens eine Kante), sonst ist p = n/(2m) größer als 1."""
    return graph.m > 0 and 2 * graph.m >= graph.n


def probability(graph: Graph) -> Fraction:
    if not precondition_ok(graph):
        raise ValueError("Voraussetzung m >= n/2 verletzt: p = n/(2m) wäre größer als 1")
    return Fraction(graph.n, 2 * graph.m)


def promise(graph: Graph) -> Fraction:
    """Zusage n² / (4m)."""
    probability(graph)
    return Fraction(graph.n * graph.n, 4 * graph.m)


def estimator(graph: Graph, q) -> Fraction:
    """Schätzer aus der Definition (zweiter Rechenweg zum schrittweisen Nachführen)."""
    return sum(q, Fraction(0)) - sum((q[a] * q[b] for a, b in graph.edges), Fraction(0))


def take_decision(open_nb: int, taken_nb: int, n: int, m: int, tie: str) -> bool:
    """Nehmen, wenn die Nachbarsumme unter 1 liegt; bei genau 1 nur mit "nehmen" und ohne gewählten Nachbarn."""
    if tie not in DELETE_TIES:
        raise ValueError(f"unbekannte Gleichstandsregel {tie!r}")
    total = open_nb * n + taken_nb * 2 * m
    if total < 2 * m:
        return True
    return total == 2 * m and tie == "nehmen" and taken_nb == 0


def independent(graph: Graph, chosen) -> bool:
    chosen = set(chosen)
    return all(not (a in chosen and b in chosen) for a, b in graph.edges)


def conflicts(graph: Graph, chosen) -> int:
    """Kanten innerhalb der Menge (so viele Konflikte müsste man noch löschen)."""
    chosen = set(chosen)
    return sum(1 for a, b in graph.edges if a in chosen and b in chosen)


@dataclass(frozen=True)
class DeleteRun:
    chosen: tuple[int, ...]
    order: tuple[int, ...]              # Reihenfolge, in der die Knoten festgelegt wurden
    trail: tuple[Fraction, ...]         # Schätzer vor dem ersten und nach jedem Schritt
    refused: int                        # nur Mindestgrad-Folge: Ablehnungen durch die Schwelle (nicht erzwungene Nachbarn)


class _State:
    """Werte je Knoten, mit dem Schätzer als ganzzahligem Zähler (Nenner 4m²) mitgeführt."""

    def __init__(self, graph: Graph):
        probability(graph)
        self.graph = graph
        self.value = [OPEN] * graph.n
        self.numerator = graph.n * graph.n * graph.m      # n² / (4m) mit Nenner 4m²
        self.trail = [self.estimate()]
        self.order = []

    def estimate(self) -> Fraction:
        return Fraction(self.numerator, 4 * self.graph.m * self.graph.m)

    def neighbours(self, v: int) -> tuple[int, int]:
        open_nb = taken_nb = 0
        for u in self.graph.adj[v]:
            if self.value[u] == OPEN:
                open_nb += 1
            elif self.value[u] == TAKEN:
                taken_nb += 1
        return open_nb, taken_nb

    def fix(self, v: int, take: bool) -> None:
        """Knoten v festlegen; der Schätzer ändert sich um (neu - p) · (1 - Nachbarsumme)."""
        n, m = self.graph.n, self.graph.m
        open_nb, taken_nb = self.neighbours(v)
        total = open_nb * n + taken_nb * 2 * m
        new = 2 * m if take else 0
        self.numerator += (new - n) * (2 * m - total)
        self.value[v] = TAKEN if take else DROPPED
        self.order.append(v)
        self.trail.append(self.estimate())

    def result(self, refused: int = 0) -> DeleteRun:
        chosen = tuple(v for v in range(self.graph.n) if self.value[v] == TAKEN)
        return DeleteRun(chosen, tuple(self.order), tuple(self.trail), refused)


def derandomize_delete(graph: Graph, order, tie: str = "streng") -> DeleteRun:
    """Derandomisierte Löschmethode in fester Reihenfolge."""
    state = _State(graph)
    for v in order:
        open_nb, taken_nb = state.neighbours(v)
        state.fix(v, take_decision(open_nb, taken_nb, graph.n, graph.m, tie))
    return state.result()


def pick_min_degree(rest_degree, alive, rank) -> int:
    """Auswahlregel Mindestgrad: kleinster Grad im Restgraphen, Gleichstand nach Vorrangzahl."""
    return min(alive, key=lambda v: (rest_degree[v], rank[v]))


def derandomize_min_degree(graph: Graph, rank, tie: str = "streng") -> DeleteRun:
    """Folge "kleinster Restgrad zuerst"; die Nachbarn eines genommenen Knotens werden sofort verworfen.

    Beides erlaubt der Beweis: die Reihenfolge ist frei, und bei Nachbarsumme >= 1 senkt Verwerfen den Schätzer nicht.
    Ein Knoten wird nur genommen, wenn sein Restgrad unter 2m/n liegt ("nehmen": auch bei Gleichheit)."""
    state = _State(graph)
    alive = list(range(graph.n))
    rest = [graph.degree(v) for v in range(graph.n)]
    refused = 0

    def remove(v):
        alive.remove(v)
        for u in graph.adj[v]:
            rest[u] -= 1

    while alive:
        v = pick_min_degree(rest, alive, rank)
        open_nb, taken_nb = state.neighbours(v)
        take = take_decision(open_nb, taken_nb, graph.n, graph.m, tie)
        remove(v)
        state.fix(v, take)
        if take:
            for u in graph.adj[v]:
                if state.value[u] == OPEN:
                    remove(u)
                    state.fix(u, False)
        else:
            refused += 1
    return state.result(refused)


def min_degree_greedy(graph: Graph, rank) -> tuple[int, ...]:
    """Mindestgrad-Gier: wiederholt den Knoten kleinsten Restgrads nehmen und seine Nachbarn entfernen."""
    rest = [graph.degree(v) for v in range(graph.n)]
    alive = set(range(graph.n))
    chosen = []
    while alive:
        v = pick_min_degree(rest, sorted(alive), rank)
        chosen.append(v)
        gone = [v] + [u for u in graph.adj[v] if u in alive]
        alive.difference_update(gone)
        for g in gone:
            for u in graph.adj[g]:
                rest[u] -= 1
    return tuple(sorted(chosen))


def greedy_in_order(graph: Graph, order, start=()) -> tuple[int, ...]:
    """Gier in fester Reihenfolge: nehmen, wenn kein Nachbar schon gewählt ist; mit `start` ist das das Auffüllen."""
    chosen = set(start)
    for v in order:
        if v not in chosen and not any(u in chosen for u in graph.adj[v]):
            chosen.add(v)
    return tuple(sorted(chosen))


def order_degree_asc(graph: Graph, ranks) -> list[int]:
    """Einmal nach Grad sortiert (aufsteigend), Gleichstand nach Vorrangzahl."""
    return sorted(range(graph.n), key=lambda v: (graph.degree(v), ranks[v]))


def derandomize_min_load(graph: Graph, ranks, tie: str = "streng") -> DeleteRun:
    """Messvariante: als Nächstes der offene Knoten mit der kleinsten Nachbarsumme (ohne Neuordnung nach Konflikten)."""
    state = _State(graph)
    open_nodes = list(range(graph.n))
    while open_nodes:
        def load(v):
            open_nb, taken_nb = state.neighbours(v)
            return (open_nb * graph.n + taken_nb * 2 * graph.m, ranks[v])

        v = min(open_nodes, key=load)
        open_nodes.remove(v)
        open_nb, taken_nb = state.neighbours(v)
        state.fix(v, take_decision(open_nb, taken_nb, graph.n, graph.m, tie))
    return state.result()


# --------------------------------------------------------------------------- ein Zug und danach löschen
def draw_matrix(graph: Graph, count: int, rng: SplitMix64) -> np.ndarray:
    """`count` Züge: Knoten j liegt im Zug i in S, wenn die Zufallszahl unter p = n/(2m) liegt (wie `rng.random() < p`)."""
    p = float(probability(graph))
    words = ewv_rng_np.block_u64(rng, count * graph.n)
    uniform = (words >> np.uint64(11)).astype(np.float64) / float(1 << 53)
    return (uniform < p).reshape(count, graph.n)


def delete_most_conflicts(graph: Graph, sample) -> tuple[int, ...]:
    """Löschregel "meiste Konflikte zuerst" (Gleichstand: kleinste Nummer), bis die Menge unabhängig ist."""
    rest = set(sample)
    degree = {v: sum(1 for u in graph.adj[v] if u in rest) for v in sorted(rest)}
    while degree:
        top, neg = max((d, -v) for v, d in degree.items())
        if top == 0:
            break
        v = -neg
        rest.remove(v)
        del degree[v]
        for u in graph.adj[v]:
            if u in degree:
                degree[u] -= 1
    return tuple(sorted(rest))


def delete_one_per_edge(graph: Graph, sample) -> tuple[int, ...]:
    """Löschregel "je Kante ein Endpunkt": Kanten der Reihe nach; sind beide Enden noch da, fällt das mit der größeren Nummer."""
    rest = set(sample)
    for a, b in graph.edges:
        if a in rest and b in rest:
            rest.remove(b)
    return tuple(sorted(rest))


def draw_shares(graph: Graph, count: int, rng: SplitMix64, rule: str = "konflikte") -> dict[str, int]:
    """Von `count` Zügen: wie oft liegt die Beweisgröße |S| - |E(S)| bzw. die Menge nach dem Löschen unter n²/(4m)?"""
    matrix = draw_matrix(graph, count, rng)
    edges = graph.edge_array
    inner = (matrix[:, edges[:, 0]] & matrix[:, edges[:, 1]]).sum(axis=1)
    proof = matrix.sum(axis=1) - inner
    delete = {"konflikte": delete_most_conflicts, "kante": delete_one_per_edge}[rule]
    sets = np.array([len(delete(graph, np.flatnonzero(row).tolist())) for row in matrix], dtype=np.int64)
    assert (sets >= proof).all(), "nach dem Löschen bleibt mindestens die Beweisgröße"
    # Vergleich ganzzahlig: x < n²/(4m)  <=>  4m·x < n²
    return {"count": count, "proof_below": int((4 * graph.m * proof < graph.n ** 2).sum()),
            "set_below": int((4 * graph.m * sets < graph.n ** 2).sum()), "proof_sum": int(proof.sum()), "set_sum": int(sets.sum())}


# --------------------------------------------------------------------------- Kontrolle der Falle: iterierte (1,2)-Tauschsuche (nur eingefroren)
def swap_descent(graph: Graph, chosen, rng: SplitMix64) -> set[int]:
    """(1,2)-Tausch bis zum lokalen Optimum: einen gewählten Knoten gegen zwei nicht benachbarte tauschen, deren einziger
    gewählter Nachbar er ist; danach in zufälliger Reihenfolge auffüllen."""
    chosen = set(greedy_in_order(graph, _shuffled(graph.n, rng), chosen))
    while True:
        members = sorted(chosen)
        rng.shuffle(members)
        for x in members:
            free = [u for u in graph.adj[x] if sum(1 for w in graph.adj[u] if w in chosen) == 1 and u not in chosen]
            pair = next(((a, b) for i, a in enumerate(free) for b in free[i + 1:] if b not in graph.adj[a]), None)
            if pair:
                chosen = set(greedy_in_order(graph, _shuffled(graph.n, rng), (chosen - {x}) | set(pair)))
                break
        else:
            return chosen


def iterated_search(graph: Graph, start, rng: SplitMix64, steps: int, target: int) -> tuple[int, int]:
    """Störung: einen Knoten außerhalb erzwingen, absteigen; gleich gut oder besser wird angenommen (selten auch schlechter).

    Liefert (beste Größe, Zahl der Störungen bis zum Ziel bzw. bis zum Abbruch). Eigener vereinfachter Nachbau."""
    current = swap_descent(graph, start, rng)
    best = len(current)
    for step in range(1, steps + 1):
        if best >= target:
            return best, step - 1
        outside = [v for v in range(graph.n) if v not in current]
        v = outside[rng.below(len(outside))]
        candidate = swap_descent(graph, (current - set(graph.adj[v])) | {v}, rng)
        if len(candidate) >= len(current) or rng.random() < 0.02:
            current = candidate
        best = max(best, len(current))
    return best, steps


def _shuffled(n: int, rng: SplitMix64) -> list[int]:
    order = list(range(n))
    rng.shuffle(order)
    return order
