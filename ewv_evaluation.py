"""Kennzahlen der vier Teile und die Verdikte als reine Funktionen (Art, Text); die App ruft st.<Art>(Text)."""

import json
import math
import statistics
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import numpy as np

import ewv_constants as C
import ewv_deletion as D
import ewv_maxcut as M
import ewv_scenario as S
import ewv_space as Sp
from ewv_graph import Graph, derived_rng, is_bipartite, is_connected_order, permutation
from ewv_texte import fmt, fmt_ceil, fmt_half, fmt_int, fmt_signed, percent

MESSUNGEN = Path(__file__).resolve().parent / "ewv_messungen.json"


def load_measurements() -> dict:
    """Eingefrorene Messreihen (Erzeugung: tools/ewv_make_messungen.py)."""
    return json.loads(MESSUNGEN.read_text(encoding="utf-8"))


# =========================================================================== Treppe
@dataclass(frozen=True)
class SmallResult:
    graph: Graph
    run: M.Run
    stairs: tuple[Fraction, ...]
    order_dist: dict
    throw_dist: dict
    max_cut: int


def small_order(graph: Graph, kind: str, choice: str, seed: int) -> list[int]:
    if choice == "nummern":
        return list(range(graph.n))
    if choice == "zufall":
        return permutation(graph.n, derived_rng(seed, C.TAG_SMALL_ORDER))
    if choice == "ungeschickt":
        return list(C.PATH_BAD_ORDER) if kind == "pfad4" else list(M.worst_order(graph))
    raise ValueError(f"unbekannte Folge {choice!r}")


def analyse_small(kind: str, n: int, density: int, order: str, tie: str, seed: int) -> SmallResult:
    graph = S.small_graph(kind, n, density, seed)
    tie_rng = derived_rng(seed, C.TAG_SMALL_TIE)
    if order == "adaptiv":
        run = M.adaptive(graph, derived_rng(seed, C.TAG_SMALL_ORDER), tie, tie_rng)
    else:
        run = M.derandomize(graph, small_order(graph, kind, order, seed), tie, tie_rng)
    return SmallResult(graph, run, tuple(M.staircase(graph, run)), M.order_distribution(graph, tie), M.throw_distribution(graph),
                       M.max_cut_brute(graph))


# =========================================================================== großer Graph
@dataclass(frozen=True)
class LargeResult:
    graph: Graph
    order: str
    tie: str
    random_cuts: tuple[int, ...]       # 100 Zufallsfolgen mit der gewählten Seitenregel
    random_null: tuple[int, ...]       # dieselben Folgen mit "Seite 0"
    random_zufall: tuple[int, ...]     # dieselben Folgen mit "Zufall"
    singles: dict                      # "grad", "breite", "adaptiv" -> Schnitt (ein Lauf mit der gewählten Seitenregel)
    ls_cuts: tuple[int, ...]           # 20 Starts der Lokalsuche
    tabu_cut: int
    values: dict                       # die sieben gezeigten Werte als Brüche (Kanten)
    passes: dict                       # gelesene Einträge in Durchgängen (2m)
    one_pass: int                      # ein Durchgang der gewählten Folge
    connected: bool                    # gewählte Folge: einzelner Lauf, in dem jeder Knoten nach dem ersten einen gesetzten Nachbarn hat
    bipartite: bool
    adaptive_tie_diff: int             # adaptiv: "Zufall" minus "Seite 0", ein Lauf je Regel

    @property
    def m(self) -> int:
        return self.graph.m

    @property
    def chosen(self) -> Fraction:
        return self.values[self.order]


VALUE_KEYS = ("zufall", "grad", "breite", "adaptiv", "ls1", "ls20", "tabu")
VALUE_LABELS = {"zufall": "Zufallsfolge (Mittel von 100)", "grad": "Grad absteigend (1 Lauf)", "breite": "Breitensuche (1 Lauf)",
                "adaptiv": "adaptiv (1 Lauf)", "ls1": "Lokalsuche, 1 Start (Mittel über 20)", "ls20": "Lokalsuche, bester von 20 Starts",
                "tabu": "Tabu-Suche, 20n Züge (1 Lauf)"}


def random_order(graph: Graph, seed: int, index: int) -> list[int]:
    return permutation(graph.n, derived_rng(seed, C.TAG_ORDERS, index))


def random_order_cuts(graph: Graph, seed: int, tie: str, count: int = C.N_RANDOM_ORDERS) -> list[M.Run]:
    """Dieselben Zufallsfolgen für jede Seitenregel (gepaart); der Zufall bei Gleichstand hat einen eigenen Strom."""
    return [M.derandomize(graph, random_order(graph, seed, i), tie, derived_rng(seed, C.TAG_ORDER_TIES, i)) for i in range(count)]


def single_run(graph: Graph, order: str, tie: str, seed: int) -> tuple[M.Run, list[int]]:
    """Ein Lauf der Folgen "grad", "breite" oder "adaptiv"."""
    tie_rng = derived_rng(seed, C.TAG_SINGLE_TIE, list(C.ORDERS).index(order))
    if order == "adaptiv":
        run = M.adaptive(graph, derived_rng(seed, C.TAG_ADAPTIVE), tie, derived_rng(seed, C.TAG_ADAPTIVE_TIE))
        return run, list(run.order)
    if order == "grad":
        nodes = M.order_degree_desc(graph, derived_rng(seed, C.TAG_DEGREE))
    elif order == "breite":
        nodes = M.order_bfs(graph, derived_rng(seed, C.TAG_BFS))
    else:
        raise ValueError(f"unbekannte Folge {order!r}")
    return M.derandomize(graph, nodes, tie, tie_rng), nodes


def local_search_runs(graph: Graph, seed: int, count: int = C.N_LS_STARTS) -> list[tuple[int, int, int]]:
    return [M.local_search(graph, derived_rng(seed, C.TAG_LS, i)) for i in range(count)]


def tabu_run(graph: Graph, seed: int) -> dict:
    return M.tabu_search(graph, derived_rng(seed, C.TAG_TABU), C.TABU_FACTOR * graph.n)


def analyse_large(family: str, order: str, tie: str, seed: int) -> LargeResult:
    graph = S.large_graph(family, seed)
    passes_unit = 2 * graph.m or 1
    null_runs = random_order_cuts(graph, seed, "null")
    zufall_runs = random_order_cuts(graph, seed, "zufall")
    if tie == "null":
        chosen_runs = null_runs
    elif tie == "zufall":
        chosen_runs = zufall_runs
    else:
        chosen_runs = random_order_cuts(graph, seed, tie)
    singles, passes, connected = {}, {}, {}
    for name in ("grad", "breite", "adaptiv"):
        run, nodes = single_run(graph, name, tie, seed)
        singles[name] = run.cut
        passes[name] = run.reads / passes_unit
        connected[name] = is_connected_order(graph, nodes)
    passes["zufall"] = sum(r.reads for r in chosen_runs) / len(chosen_runs) / passes_unit
    ls = local_search_runs(graph, seed)
    tabu = tabu_run(graph, seed)
    passes["ls1"] = sum(r[1] for r in ls) / len(ls) / passes_unit
    passes["ls20"] = sum(r[1] for r in ls) / passes_unit
    passes["tabu"] = tabu["reads"] / passes_unit
    values = {"zufall": Fraction(sum(r.cut for r in chosen_runs), len(chosen_runs)), "grad": Fraction(singles["grad"]),
              "breite": Fraction(singles["breite"]), "adaptiv": Fraction(singles["adaptiv"]),
              "ls1": Fraction(sum(r[0] for r in ls), len(ls)), "ls20": Fraction(max(r[0] for r in ls)), "tabu": Fraction(tabu["best"])}
    adaptive_null, _ = single_run(graph, "adaptiv", "null", seed)
    adaptive_random, _ = single_run(graph, "adaptiv", "zufall", seed)
    one_pass = chosen_runs[0].cut if order == "zufall" else singles[order]
    return LargeResult(graph, order, tie, tuple(r.cut for r in chosen_runs), tuple(r.cut for r in null_runs),
                       tuple(r.cut for r in zufall_runs), singles, tuple(r[0] for r in ls), tabu["best"], values, passes, one_pass,
                       order != "zufall" and connected[order], is_bipartite(graph), adaptive_random.cut - adaptive_null.cut)


def throws(family: str, count: int, seed: int) -> np.ndarray:
    """Die ersten `count` Würfe eines festen Stroms: Mehr Würfe verlängern die Folge, sie ersetzen sie nicht."""
    return M.throw_values(S.large_graph(family, seed), count, derived_rng(seed, C.TAG_THROWS))


# =========================================================================== kleiner Stichprobenraum
@dataclass(frozen=True)
class SpaceResult:
    graph: Graph
    net: str
    numbering: str
    values: tuple[int, ...]
    best: int
    free_mean: Fraction
    adaptive: int
    compare_best: tuple[int, ...]
    differences: dict

    @property
    def points(self) -> int:
        return len(self.values)

    @property
    def mean_is_half(self) -> bool:
        return 2 * sum(self.values) == self.graph.m * len(self.values)

    @property
    def structured_natural(self) -> bool:
        return self.numbering == "reihe" and self.net in C.STRUCTURED_NETS


def net_numbering(graph: Graph, numbering: str, seed: int) -> list[int]:
    if numbering == "reihe":
        return list(range(graph.n))
    return permutation(graph.n, derived_rng(seed, C.TAG_NET_NUMBERING))


def compare_numberings(graph: Graph, net: str, count: int = C.N_COMPARE_NUMBERINGS) -> list[int]:
    """Bester Punkt je Vergleichsnummerierung (gemischt, fester Strom unabhängig vom Zufalls-Seed)."""
    index = list(C.NETS).index(net)
    return [int(Sp.space_values(graph, permutation(graph.n, derived_rng(C.COMPARE_SEED, index, i))).max()) for i in range(count)]


def free_throw_best_mean(graph: Graph, points: int, rng, repeats: int = C.N_FREE_REPEATS) -> Fraction:
    """Bester von `points` freien Würfen, gemittelt über `repeats` Wiederholungen (gleicher Aufwand wie der Raum)."""
    values = M.throw_values(graph, points * repeats, rng).reshape(repeats, points)
    return Fraction(int(values.max(axis=1).sum()), repeats)


def analyse_space(net: str, numbering: str, seed: int) -> SpaceResult:
    graph = S.net_graph(net, seed)
    numbers = net_numbering(graph, numbering, seed)
    values = [int(v) for v in Sp.space_values(graph, numbers)]
    adaptive_run = M.adaptive(graph, derived_rng(seed, C.TAG_NET_ADAPTIVE))
    return SpaceResult(graph, net, numbering, tuple(values), max(values),
                       free_throw_best_mean(graph, len(values), derived_rng(seed, C.TAG_NET_FREE)), adaptive_run.cut,
                       tuple(compare_numberings(graph, net)), Sp.difference_counts(graph, numbers))


# =========================================================================== erst ziehen, dann löschen
@dataclass(frozen=True)
class DeletionResult:
    graph: Graph
    kind: str
    order: str
    struck: int
    ok: bool                            # Voraussetzung m >= n/2
    run: D.DeleteRun | None = None
    chosen: tuple[int, ...] = ()        # derandomisiert, ggf. aufgefüllt
    greedy: tuple[int, ...] = ()
    random_greedy: tuple[int, ...] = ()
    promise: Fraction = Fraction(0)
    draws: dict | None = None

    @property
    def same_set(self) -> bool:
        return self.chosen == self.greedy


def delete_run(graph: Graph, order: str, tie: str, seed: int) -> D.DeleteRun:
    ranks = permutation(graph.n, derived_rng(seed, C.TAG_DEL_ORDER))
    if order == "zufall":
        return D.derandomize_delete(graph, ranks, tie)
    if order == "grad":
        return D.derandomize_delete(graph, D.order_degree_asc(graph, ranks), tie)
    if order == "nummern":
        return D.derandomize_delete(graph, range(graph.n), tie)
    if order == "mindest":
        return D.derandomize_min_degree(graph, greedy_ranks(graph, seed), tie)
    raise ValueError(f"unbekannte Folge {order!r}")


def greedy_ranks(graph: Graph, seed: int) -> list[int]:
    """Vorrangzahlen bei gleichem Restgrad: dieselben für die Gier und die derandomisierte Mindestgrad-Folge."""
    return permutation(graph.n, derived_rng(seed, C.TAG_DEL_RANK))


def analyse_deletion(kind: str, size: int, order: str, tie: str, eps: str, fill: bool, seed: int) -> DeletionResult:
    graph, struck = S.deletion_graph(kind, size, float(eps), seed)
    if not D.precondition_ok(graph):
        return DeletionResult(graph, kind, order, struck, False)
    run = delete_run(graph, order, tie, seed)
    chosen = D.greedy_in_order(graph, run.order, run.chosen) if fill else run.chosen
    greedy = D.min_degree_greedy(graph, greedy_ranks(graph, seed))
    random_greedy = D.greedy_in_order(graph, permutation(graph.n, derived_rng(seed, C.TAG_DEL_RANDOM_GREEDY)))
    draws = D.draw_shares(graph, C.N_DRAWS, derived_rng(seed, C.TAG_DEL_DRAWS))
    return DeletionResult(graph, kind, order, struck, True, run, chosen, greedy, random_greedy, D.promise(graph), draws)


# =========================================================================== Verdikte
def verdict_stairs(value: int, m: int, dist: dict, max_cut: int, tie: str, one_run: bool) -> tuple[str, str]:
    """Verdikt der Treppe: Ergebnis gegen die Zusage m/2 und gegen alle Reihenfolgen derselben Gleichstandsregel."""
    if m == 0:
        return "info", "Dieser Graph hat keine Kante: Es gibt nichts zu schneiden, die Zusage ist 0."
    if 2 * value < m:
        return "error", f"Das Ergebnis {value} liegt unter der Zusage {fmt_half(m)}. Das darf nicht vorkommen."
    low, high = min(dist), max(dist)
    run = "In diesem Lauf schneidet" if one_run else "Mit dieser Reihenfolge schneidet"
    text = f"{run} das Verfahren **{value} von {m} Kanten**; zugesagt waren mindestens {fmt_half(m)}. "
    every = "Jede Reihenfolge" if tie == "null" else "Jede Reihenfolge mit jeder Wahl bei Gleichstand"
    share = ("der Reihenfolgen" if tie == "null" else "Wahrscheinlichkeit über Reihenfolge und Gleichstände")
    best_note = (f"{high} ist auch der größte Schnitt dieses Graphen." if high == max_cut
                 else f"Der größte Schnitt dieses Graphen wäre {max_cut}.")
    if low == high:
        return "info", text + f"{every} ergibt hier genau {high}. {best_note}"
    top = percent(dist[high].numerator, dist[high].denominator)
    if value == high:
        return "success", text + f"Mehr geht mit keiner Reihenfolge ({top} {share} kommen auf {high}). {best_note}"
    if value == low:
        return "warning", text + f"Weniger geht mit keiner Reihenfolge; möglich sind bis zu {high} ({top} {share}). {best_note}"
    return "info", text + f"Je nach Reihenfolge sind {low} bis {high} möglich. {best_note}"


def verdict_throws(best: int, one_pass: int, k: int, m: int) -> tuple[str, str]:
    """Bester von k Würfen gegen einen Durchgang derselben Instanz (Fälle schließen sich aus und decken alles ab)."""
    who = "der eine Wurf" if k == 1 else f"der beste von {fmt_int(k)} Würfen"
    over = 100 * (one_pass - Fraction(m, 2)) / m
    tail = f" Das Verfahren liegt {fmt(over)} Punkte über der Hälfte der Kanten."
    if best < one_pass:
        gap = one_pass - best
        word = "eine Kante" if gap == 1 else f"{gap} Kanten"
        return "success", f"In diesem Lauf bleibt {who} {word} unter einem Durchgang." + tail
    if best == one_pass:
        return "info", (f"In diesem Lauf zieht {who} gleich, mit {fmt_int(k)} "
                        f"{'Auswertung' if k == 1 else 'Auswertungen'} gegen einen Durchgang." + tail)
    return "warning", f"In diesem Lauf liegt {who} vorn." + tail


def spread_points(values: dict, m: int) -> Fraction:
    """Abstand zwischen größtem und kleinstem der gezeigten Werte in Prozentpunkten der Kanten."""
    return 100 * (max(values.values()) - min(values.values())) / m


def verdict_order(values: dict, m: int, order: str, bipartite: bool, connected: bool, tabu_passes: float) -> tuple[str, str]:
    """Verdikt zur Reihenfolge; die Fälle werden in dieser Reihenfolge geprüft und decken jede Lage ab.

    `values` enthält genau die sieben gezeigten Werte (Brüche, in Kanten), `order` ist die gewählte Folge."""
    spread = spread_points(values, m)
    if spread <= C.SPREAD_LIMIT:
        return "info", f"Die sieben beschrifteten Werte (ohne die grauen Einzelfolgen) liegen höchstens {fmt_ceil(spread)} Punkte auseinander."
    chosen, ls1, ls20, tabu = values[order], values["ls1"], values["ls20"], values["tabu"]
    name = f"**{C.ORDERS[order]}:** "
    if bipartite and connected and chosen == m:
        return "success", (name + "Alle Kanten. Das folgt aus dem Graphen (zweiteilbar) und daraus, dass jeder Knoten nach dem "
                           "ersten einen gesetzten Nachbarn findet.")
    if chosen < ls1:
        return "warning", name + "Unter einem Lauf der Lokalsuche im Mittel."
    if chosen <= ls20:
        return "info", name + "Mindestens so gut wie ein Lauf der Lokalsuche im Mittel, nicht besser als der beste von 20 Neustarts in diesem Lauf."
    effort = f"({fmt(tabu_passes, 0)} Durchgänge an Einträgen, dazu in jedem Zug alle Knoten geprüft)"
    if chosen < tabu:
        return "info", name + f"Über beiden Werten der Lokalsuche, unter dem Tabu-Lauf {effort}."
    if chosen == tabu:
        return "info", name + f"Über beiden Werten der Lokalsuche, gleich viele Kanten wie der Tabu-Lauf {effort}."
    return "success", name + "Auf dieser Instanz vor allen gezeigten Verfahren der Suche."


def paired_difference(a, b, m: int) -> tuple[float, float]:
    """Mittel und Standardfehler von a - b (gepaart) in Prozentpunkten der Kanten."""
    diffs = [100 * (x - y) / m for x, y in zip(a, b)]
    mean = sum(diffs) / len(diffs)
    return mean, statistics.stdev(diffs) / math.sqrt(len(diffs))


def verdict_tie(order: str, mean: float, se: float, adaptive_points: Fraction) -> tuple[str, str]:
    """Zweite Zeile: „Seite 0“ gegen „Zufall“; bei adaptiv ein Lauf je Regel, sonst 100 Zufallsfolgen gepaart.

    Bei der adaptiven Folge ist die Differenz bei gleicher Knotenwahl immer 0 (siehe 📐); jede andere Zahl wäre ein Fehler."""
    if order == "adaptiv":
        if adaptive_points != 0:
            return "error", (f"Die Seitenregel ändert den adaptiven Lauf um {fmt_signed(adaptive_points)} Punkte. "
                             "Das darf bei gleicher Knotenwahl nicht vorkommen.")
        return "info", ("Bei der adaptiven Folge ändert die Seitenregel an der Zahl der geschnittenen Kanten nichts (hier ±0 Punkte "
                        "bei gleicher Knotenwahl): Gleichstand gibt es dort nur, wenn alle offenen Knoten ausgeglichen sind, und die "
                        "andere Seite ändert dann keinen späteren Betrag |c₀ − c₁|.")
    lead = "In Zufallsfolge (100 Folgen, beide Regeln auf denselben Folgen): "
    numbers = f"(Seite 0 minus Zufall {fmt_signed(mean, 2)} ± {fmt(se, 2)} Punkte, Standardfehler)"
    if abs(mean) <= 2 * se:
        return "info", lead + f"auf diesem Graphen nicht trennbar, höchstens 2 Standardfehler {numbers}."
    if mean > 0:
        return "info", lead + f"„Seite 0“ liegt im Mittel vorn {numbers}."
    return "info", lead + f"„Zufall“ liegt im Mittel vorn {numbers}."


def verdict_promise(small_value: int, small_m: int, large: dict, large_m: int) -> tuple[str, str]:
    """Kernfrage 1: Halten alle gezeigten Läufe des Verfahrens die Zusage m/2? `large` sind die Läufe auf dem großen Graphen."""
    worst_name = min(large, key=large.get)
    worst = large[worst_name]
    if 2 * small_value < small_m or 2 * worst < large_m:
        return "error", "Ein Lauf des Verfahrens liegt unter m/2. Das darf nicht vorkommen."
    return "success", (f"Ja. Treppe: **{small_value} von {small_m}** Kanten (Zusage {fmt_half(small_m)}). Großer Graph: Auch der schwächste "
                       f"gezeigte Lauf des Verfahrens ({worst_name}) schneidet **{worst} von {large_m}** (Zusage {fmt_half(large_m)}).")


def verdict_open(cuts, m: int) -> tuple[str, str]:
    """Kernfrage 2: Spanne über die 100 Zufallsfolgen derselben Instanz (keine Obergrenze für andere Reihenfolgen)."""
    low, high = min(cuts), max(cuts)
    above = " Gezielt gewählte Reihenfolgen können darüber liegen." if high < m else ""
    if low == high:
        return "info", f"Auf dieser Instanz schneiden alle {len(cuts)} Zufallsfolgen {low} von {m} Kanten ({percent(low, m)})." + above
    return "info", (f"Auf dieser Instanz schneiden {len(cuts)} Zufallsfolgen zwischen **{low} und {high}** von {m} Kanten "
                    f"({percent(low, m)} bis {percent(high, m)}). Zugesagt waren nur {fmt_half(m)} (50 %).") + above


def verdict_choice(res: LargeResult) -> tuple[str, str]:
    """Kernfrage 3: Seitenregel und Folge am selben Graphen."""
    m = res.m
    null = percent(sum(res.random_null), 100 * m)
    random_tie = percent(sum(res.random_zufall), 100 * m)
    parts = ", ".join(f"{C.ORDERS[k]} {percent(res.singles[k], m)}" for k in ("grad", "breite", "adaptiv"))
    return "info", (f"Am selben Graphen: Zufallsfolgen im Mittel {null} mit „Seite 0“ und {random_tie} mit „Zufall“ bei Gleichstand. "
                    f"Mit „{C.TIES[res.tie]}“ je ein Lauf: {parts}.")


def verdict_space(points: int, mean_is_half: bool, best: int, free_mean: Fraction, adaptive: int, compare_max: int,
                  structured_natural: bool) -> tuple[str, str]:
    """Kleiner Stichprobenraum: Mittel, Ausrichtung bzw. Vergleich mit gleich vielen freien Würfen, Vergleich mit einem Durchgang."""
    if not mean_is_half:
        return "error", "Das Mittel über den Raum ist nicht m/2. Das darf nicht vorkommen."
    lines = [f"Das Mittel über alle {points} Punkte ist genau m/2. Also schneidet mindestens einer der {points} Punkte mindestens m/2 Kanten."]
    if best > compare_max:
        if structured_natural:
            lines.append("**Die Nummern passen zur Struktur:** Der beste Punkt liegt über dem jeder der 100 gemischten "
                         "Vergleichsnummerierungen. Das ist die Ausrichtung, nicht das Verfahren.")
            kind = "warning"
        else:
            lines.append("Der beste Punkt liegt über dem jeder der 100 gemischten Vergleichsnummerierungen. Diese Wahl hat keine "
                         "Ordnung, zu der die Nummern passen könnten: Das ist Glück der Ziehung.")
            kind = "info"
    else:
        kind = "info"
        diff = best - free_mean
        free = fmt(free_mean)
        if abs(diff) <= 1:
            lines.append(f"Bester Punkt ({best}) und bester von {points} freien Würfen (im Mittel {free}) liegen höchstens 1 Kante auseinander.")
        elif diff > 0:
            lines.append(f"Der beste Punkt ({best}) liegt vor dem besten von {points} freien Würfen (im Mittel {free}).")
        else:
            lines.append(f"Der beste von {points} freien Würfen (im Mittel {free}) liegt vor dem besten Punkt des Raums ({best}).")
    if best > adaptive:
        lines.append(f"Gegen einen adaptiven Durchgang ({adaptive} Kanten): Der beste Punkt liegt darüber, mit {points} Auswertungen.")
    elif best == adaptive:
        lines.append(f"Gegen einen adaptiven Durchgang ({adaptive} Kanten): gleich viele Kanten, mit {points} Auswertungen statt eines Durchgangs.")
    else:
        lines.append(f"Gegen einen adaptiven Durchgang ({adaptive} Kanten): Der beste Punkt bleibt darunter, trotz {points} Auswertungen.")
    return kind, " ".join(lines)


def verdict_deletion(order: str, refused: int, derand: int, greedy: int, same_set: bool) -> tuple[str, str]:
    """Derandomisiert gegen die Mindestgrad-Gier auf demselben Graphen."""
    if order == "mindest" and refused == 0 and same_set:
        return "info", "Hier ist es Schritt für Schritt die Mindestgrad-Gier: Die Schwelle hat nie abgelehnt."
    if derand < greedy:
        return "warning", f"Auf diesem Graphen ist die Menge der Gier größer: {greedy} gegen {derand} Knoten."
    if derand == greedy:
        tail = ", in dieser Folge dieselbe Auswahl." if same_set else ", aber nicht dieselben Knoten."
        return "info", f"Gleich groß: je {derand} Knoten{tail}"
    return "success", f"Hier ist die derandomisierte Menge größer: {derand} gegen {greedy} Knoten der Mindestgrad-Gier."


def verdict_trap(struck: int, derand: int, greedy: int) -> tuple[str, str] | None:
    """Zusatzzeile zur Blockkette. Grenzen sind Setzungen: 20 % von 96 ohne Streichung, 77 und 20 Knoten mit Streichung."""
    if struck == 0:
        limit = Fraction(C.TRAP_LOW * C.CHAIN_OPTIMUM, 100)
        if greedy <= limit < derand:
            return "warning", ("Die Falle trifft die Mindestgrad-Gier. Dass diese Folge ihr hier entgeht, liegt nicht allein am "
                               "Festlegen: Auch eine einfache Gier in anderer Reihenfolge kann ihr entgehen.")
        if greedy <= limit and derand <= limit:
            return "warning", "Dieselbe Falle: Auch der Beweis erlaubt die Folge, die hineinläuft."
        return None
    note = " Das Optimum ist nach dem Streichen mindestens 96, nicht berechnet."
    struck_text = "Mit einer gestrichenen Kante" if struck == 1 else f"Mit {struck} gestrichenen Kanten"
    if greedy >= C.TRAP_GREEDY_FREE:
        return "info", f"{struck_text} findet die Gier hier {greedy} Knoten; in diese Falle läuft sie nicht mehr." + note
    if greedy <= C.TRAP_GREEDY_STUCK:
        return "warning", f"{struck_text}: Die Falle wirkt noch, die Gier findet {greedy} Knoten." + note
    return "info", f"{struck_text}: Die Falle wirkt teilweise, die Gier findet {greedy} Knoten." + note
