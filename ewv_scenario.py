"""Szenarien: aus den Reglerwerten und dem Zufalls-Seed werden die Graphen der vier Teile gebaut."""

import ewv_constants as C
import ewv_graph as G
from ewv_graph import Graph, derived_rng

LETTERS = "abcdefghij"


def small_graph(kind: str, n: int, density: int, seed: int) -> Graph:
    if kind == "pfad4":
        return G.path(4)
    if kind == "fuenfeck":
        return G.cycle(5)
    if kind == "wuerfel":
        return G.cube(3)
    if kind == "gitter24":
        return G.grid(2, 4)
    if kind == "zufall":
        return G.gnp(n, density / 100, derived_rng(seed, C.TAG_SMALL_GRAPH, n, density))
    raise ValueError(f"unbekannter kleiner Graph {kind!r}")


def family_graph(family: str, rng) -> Graph:
    """Ein Graph der Messfamilien mit natürlicher Nummerierung."""
    if family == "grad4":
        return G.gnp_degree(C.LARGE_N, 4, rng)
    if family == "grad10":
        return G.gnp_degree(C.LARGE_N, 10, rng)
    if family == "dicht":
        return G.gnp(C.LARGE_N, 0.5, rng)
    if family == "regulaer4":
        return G.regular(C.LARGE_N, 4, rng)
    if family == "torus10":
        return G.torus(10, 10)
    if family == "torus9x11":
        return G.torus(9, 11)
    if family == "dreieck":
        return G.triangle_grid(10, 10)
    raise ValueError(f"unbekannte Familie {family!r}")


def large_graph(family: str, seed: int) -> Graph:
    """Graph der Familie, zufällig umnummeriert."""
    index = list(C.FAMILIES).index(family)
    graph = family_graph(family, derived_rng(seed, C.TAG_LARGE_GRAPH, index))
    return G.shuffled_labels(graph, derived_rng(seed, C.TAG_LARGE_LABELS, index))


def net_graph(net: str, seed: int) -> Graph:
    """Netz des kleinen Stichprobenraums; die Nummerierung wählt erst die Auswertung."""
    if net == "grad4":
        return G.gnp_degree(100, 4, derived_rng(seed, C.TAG_NET_GRAPH, 4))
    if net == "grad10":
        return G.gnp_degree(100, 10, derived_rng(seed, C.TAG_NET_GRAPH, 10))
    if net == "pfad63":
        return G.path(63)
    if net == "gitter8":
        return G.grid(8, 8)
    if net == "torus10":
        return G.torus(10, 10)
    raise ValueError(f"unbekanntes Netz {net!r}")


def deletion_family(family: str, n: int, rng) -> Graph:
    if family == "grad3":
        return G.gnp_degree(n, 3, rng)
    if family == "grad6":
        return G.gnp_degree(n, 6, rng)
    if family == "grad12":
        return G.gnp_degree(n, 12, rng)
    if family == "regulaer3":
        return G.regular(n, 3, rng)
    if family == "geometrisch":
        return G.geometric(n, rng)
    if family == "schief":
        return G.preferential(n, 3, rng)
    raise ValueError(f"unbekannte Familie {family!r}")


def deletion_graph(kind: str, n: int, eps_percent: float, seed: int) -> tuple[Graph, int]:
    """Graph für „Erst ziehen, dann löschen“ und die Zahl gestrichener Kanten (nur Blockkette, sonst 0).

    Familien werden zufällig umnummeriert; die Blockkette behält ihre blockweise Nummerierung."""
    if kind == "kette":
        full, _ = G.block_chain(C.CHAIN_BLOCK, C.CHAIN_LINKS)
        graph = G.strike_edges(full, eps_percent / 100, derived_rng(seed, C.TAG_DEL_STRIKE, int(round(eps_percent * 10))))
        return graph, full.m - graph.m
    index = list(C.DELETE_GRAPHS).index(kind)
    graph = deletion_family(kind, n, derived_rng(seed, C.TAG_DEL_GRAPH, index, n))
    return G.shuffled_labels(graph, derived_rng(seed, C.TAG_DEL_LABELS, index, n)), 0
