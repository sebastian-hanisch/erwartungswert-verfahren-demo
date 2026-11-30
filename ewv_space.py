"""Kleiner Stichprobenraum: paarweise unabhängige Bits aus b Startbits (2^b Punkte statt 2^n Würfe).

Bit des Knotens mit Nummer v bei Startwert r: Parität von r AND (v + 1), r = 0 … 2^b - 1, b = Bitlänge von n. Damit sind die
Bits zweier Knoten gleichverteilt und unabhängig, also ist der Mittelwert des Schnitts über alle 2^b Punkte genau m/2."""

from fractions import Fraction

import numpy as np

from ewv_graph import Graph


def bits_needed(n: int) -> int:
    """b = Bitlänge von n: 2^b liegt über n und ist höchstens 2n."""
    return int(n).bit_length()


def parity(x: np.ndarray) -> np.ndarray:
    """Parität der gesetzten Bits je Eintrag (0 oder 1)."""
    x = x.copy()
    out = np.zeros_like(x)
    while x.any():
        out ^= x & 1
        x >>= 1
    return out


def parity_table(numbers: np.ndarray, bits: int) -> np.ndarray:
    """Matrix 2^bits x len(numbers): Eintrag (r, i) ist die Parität von r AND numbers[i]."""
    r = np.arange(1 << bits, dtype=np.int64)[:, None]
    return parity(r & np.asarray(numbers, dtype=np.int64)[None, :]).astype(np.uint8)


def codes(graph: Graph, numbering) -> np.ndarray:
    """Code je Knoten: Nummer + 1 (nie 0); `numbering[v]` ist die Nummer von Knoten v."""
    if sorted(numbering) != list(range(graph.n)):
        raise ValueError("numbering ist keine Permutation")
    return np.asarray(numbering, dtype=np.int64) + 1


def space_values(graph: Graph, numbering) -> np.ndarray:
    """Schnitt für jeden der 2^b Startwerte."""
    table = parity_table(codes(graph, numbering), bits_needed(graph.n))
    edges = graph.edge_array
    return (table[:, edges[:, 0]] != table[:, edges[:, 1]]).sum(axis=1)


def difference_counts(graph: Graph, numbering) -> dict[int, int]:
    """c_d: Zahl der Kanten, deren Codes sich bitweise (XOR) in d unterscheiden."""
    c = codes(graph, numbering)
    out: dict[int, int] = {}
    for a, b in graph.edges:
        d = int(c[a] ^ c[b])
        out[d] = out.get(d, 0) + 1
    return out


def variance_formula(counts: dict[int, int]) -> Fraction:
    """Varianz des Schnitts über den Raum: ein Viertel der Summe der c_d-Quadrate."""
    return Fraction(sum(k * k for k in counts.values()), 4)


def variance_of(values) -> Fraction:
    """Varianz aus allen Punkten, exakt (Gesamtheit, nicht Stichprobe)."""
    values = [int(v) for v in values]
    mean = Fraction(sum(values), len(values))
    return sum((v - mean) ** 2 for v in values) / len(values)
