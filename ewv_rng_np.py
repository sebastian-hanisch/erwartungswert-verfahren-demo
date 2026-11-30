"""Vektorisierter numpy-Baustein zu `ewv_rng.SplitMix64`: viele Zufallswörter auf einmal, bitgleich zur skalaren Vorlage.

SplitMix64 ist ein Zählerverfahren (Zustand k = Startzustand + k * Gamma), deshalb lässt sich ein Block ohne Schleife
berechnen. `tests/test_rng.py` prüft die Gleichheit mit der skalaren Vorlage Wort für Wort. Dieser Baustein wird in jede
Demo, die ihn braucht, unverändert kopiert."""

import numpy as np

from ewv_rng import SplitMix64

GAMMA = 0x9E3779B97F4A7C15
MASK = (1 << 64) - 1


def block_u64(rng: SplitMix64, count: int) -> np.ndarray:
    """Die nächsten `count` Werte von `rng.next_u64()` als uint64-Feld; der Zustand von `rng` rückt genauso weit vor."""
    if count < 0:
        raise ValueError("count muss nichtnegativ sein")
    start = np.uint64(rng.state)
    with np.errstate(over="ignore"):
        z = start + np.arange(1, count + 1, dtype=np.uint64) * np.uint64(GAMMA)
        z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        z = z ^ (z >> np.uint64(31))
    rng.state = (rng.state + count * GAMMA) & MASK
    return z


def coin_matrix(rng: SplitMix64, rows: int, cols: int) -> np.ndarray:
    """`rows` x `cols` faire Münzwürfe (0/1, uint8). Je Zeile werden ceil(cols / 64) Wörter verbraucht, Spalte j ist Bit j % 64 im Wort j // 64."""
    words = (cols + 63) // 64
    raw = block_u64(rng, rows * words).reshape(rows, words)
    column = np.arange(cols)
    shift = (column % 64).astype(np.uint64)
    return ((raw[:, column // 64] >> shift) & np.uint64(1)).astype(np.uint8)
