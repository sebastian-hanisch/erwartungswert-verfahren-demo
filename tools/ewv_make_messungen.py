"""Erzeugt die eingefrorenen Messreihen `ewv_messungen.json` (Quelle: Code dieser Demo, SplitMix64).

Aufruf:
    python tools/ewv_make_messungen.py                 alle Abschnitte neu rechnen und schreiben
    python tools/ewv_make_messungen.py maxcut kette    nur diese Abschnitte neu rechnen (Rest bleibt)
    python tools/ewv_make_messungen.py --check [...]   neu rechnen und mit der Datei vergleichen, nichts schreiben

Instanz-Seeds ab 1001: Jede Instanz der großen Graphen und der Löschfamilien lässt sich in der App mit diesem Zufalls-Seed
ansehen. Die Abschnitte sind unabhängig voneinander."""

import json
import math
import statistics as st
import sys
import time
from datetime import date
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import ewv_constants as C  # noqa: E402
import ewv_deletion as D  # noqa: E402
import ewv_evaluation as E  # noqa: E402
import ewv_graph as G  # noqa: E402
import ewv_maxcut as M  # noqa: E402
import ewv_scenario as S  # noqa: E402
import ewv_space as Sp  # noqa: E402
from ewv_graph import derived_rng, permutation  # noqa: E402

OUT = ROOT / "ewv_messungen.json"
SEEDS = tuple(range(1001, 1021))          # 20 Instanzen je Familie (Max-Schnitt)
DEL_SEEDS = tuple(range(1001, 1031))      # 30 Instanzen je Zelle (Löschen)
SPREAD_SEEDS = tuple(range(2001, 2061))   # 60 Instanzen je Familie für die Setzung „höchstens 4 Punkte“
KETTE_SEEDS = tuple(range(1001, 1301))    # 300 Instanzen je Anteil gestrichener Kanten
M_RUN = 900                               # Marken eigener Messströme


def r6(x):
    return round(float(x), 6)


def stat(diffs):
    """Mittel, Standardfehler, vorn/gleich/hinten (Differenzen in Punkten)."""
    mean = st.mean(diffs)
    se = st.stdev(diffs) / math.sqrt(len(diffs))
    return {"mean": r6(mean), "se": r6(se), "ahead": sum(d > 1e-9 for d in diffs),
            "equal": sum(abs(d) <= 1e-9 for d in diffs), "behind": sum(d < -1e-9 for d in diffs)}


def runs(graph, seed, tag, count, make):
    return [make(derived_rng(seed, M_RUN + tag, i)) for i in range(count)]


# --------------------------------------------------------------------------- Reihenfolgen (Tabelle C)
def section_maxcut(families=tuple(C.FAMILIES)):
    out = {}
    for family in families:
        per = []
        for seed in SEEDS:
            graph = S.large_graph(family, seed)
            m = graph.m
            share = lambda x: 100 * x / m  # noqa: E731
            random_cuts = [M.derandomize(graph, permutation(graph.n, r)).cut for r in runs(graph, seed, 1, 200, lambda r: r)]
            row = {
                "zufall": share(st.mean(random_cuts)),
                "best20": share(max(random_cuts[:20])),
                "best200": share(max(random_cuts)),
                "min200": share(min(random_cuts)),
                "grad": share(st.mean(runs(graph, seed, 2, 20, lambda r: M.derandomize(graph, M.order_degree_desc(graph, r)).cut))),
                "grad_nr": share(M.derandomize(graph, M.order_degree_desc(graph, None, "nummer")).cut),
                "breite": share(st.mean(runs(graph, seed, 3, 20, lambda r: M.derandomize(graph, M.order_bfs(graph, r)).cut))),
                "breite_nr": share(M.derandomize(graph, M.order_bfs(graph, None, "nummer")).cut),
                "adaptiv": share(st.mean(runs(graph, seed, 4, 20, lambda r: M.adaptive(graph, r).cut))),
                "adaptiv_nr": share(M.adaptive(graph, None, rule="nummer").cut),
            }
            ls = runs(graph, seed, 5, 20, lambda r: M.local_search(graph, r))
            row["ls1"] = share(st.mean(x[0] for x in ls))
            row["ls20"] = share(max(x[0] for x in ls))
            row["tabu"] = share(M.tabu_search(graph, derived_rng(seed, M_RUN + 6), C.TABU_FACTOR * graph.n)["best"])
            per.append(row)
        keys = per[0]
        means = {k: r6(st.mean(p[k] for p in per)) for k in keys}
        compare = {other: stat([p["adaptiv"] - p[other] for p in per])
                   for other in ("zufall", "grad", "breite", "ls1", "ls20", "tabu", "best20", "best200")}
        compare["tabu_vs_best20"] = stat([p["tabu"] - p["best20"] for p in per])
        compare["zufall_vs_ls1"] = stat([p["zufall"] - p["ls1"] for p in per])
        values = [p[k] for p in per for k in ("zufall", "grad", "breite", "adaptiv", "best20", "ls1", "ls20", "tabu")]
        spread = [max(p[k] for k in ("zufall", "grad", "breite", "adaptiv", "best20", "ls1", "ls20", "tabu"))
                  - min(p[k] for k in ("zufall", "grad", "breite", "adaptiv", "best20", "ls1", "ls20", "tabu")) for p in per]
        column_means = [means[k] for k in ("zufall", "grad", "breite", "adaptiv", "best20", "ls1", "ls20", "tabu")]
        out[family] = {"means": means, "compare": compare, "column_span": r6(max(column_means) - min(column_means)),
                       "max_instance_spread": r6(max(spread)), "values_min": r6(min(values))}
        print(f"  maxcut {family}", flush=True)
    return out


# --------------------------------------------------------------------------- Aufwand und Nachbessern (Tabelle C2)
def section_aufwand(families=("grad4", "grad10", "dicht")):
    out = {}
    for family in families:
        per = []
        for seed in SEEDS:
            graph = S.large_graph(family, seed)
            m = graph.m
            adaptive, improved, flips, traces = [], [], [], []
            for i in range(20):
                run = M.adaptive(graph, derived_rng(seed, M_RUN + 11, i))
                value, _, reads, count = M.descend(graph, run.sides, derived_rng(seed, M_RUN + 12, i))
                adaptive.append(100 * run.cut / m)
                improved.append(100 * value / m)
                flips.append(count)
                traces.append(M.tabu_search(graph, derived_rng(seed, M_RUN + 13, i), 2000, marks=(100, 200, 2000))["marks"])
            row = {"adaptiv": st.mean(adaptive), "nachbessern": st.mean(improved), "flips": st.mean(flips)}
            for mark in (100, 200, 2000):
                row[f"tabu{mark}"] = st.mean(100 * t[mark][0] / m for t in traces)
                row[f"tabu{mark}_passes"] = st.mean(t[mark][1] / (2 * m) for t in traces)
            per.append(row)
        means = {k: r6(st.mean(p[k] for p in per)) for k in per[0]}
        compare = {"tabu100_vs_adaptiv": stat([p["tabu100"] - p["adaptiv"] for p in per]),
                   "tabu200_vs_nachbessern": stat([p["tabu200"] - p["nachbessern"] for p in per]),
                   "tabu2000_vs_adaptiv": stat([p["tabu2000"] - p["adaptiv"] for p in per]),
                   "nachbessern_vs_adaptiv": stat([p["nachbessern"] - p["adaptiv"] for p in per])}
        out[family] = {"means": means, "compare": compare}
        print(f"  aufwand {family}", flush=True)
    return out


# --------------------------------------------------------------------------- Gleichstandsregeln (Befund E)
def section_gleichstand(families=tuple(C.FAMILIES)):
    out = {}
    for family in families:
        per = []
        for seed in SEEDS:
            graph = S.large_graph(family, seed)
            m = graph.m
            cuts = {tie: [] for tie in M.SIDE_TIES}
            for i in range(100):
                order = permutation(graph.n, derived_rng(seed, M_RUN + 21, i))
                for tie in M.SIDE_TIES:
                    cuts[tie].append(M.derandomize(graph, order, tie, derived_rng(seed, M_RUN + 22, i)).cut)
            ls = st.mean(M.local_search(graph, derived_rng(seed, M_RUN + 23, i))[0] for i in range(100))
            row = {tie: 100 * st.mean(v) / m for tie, v in cuts.items()}
            row["ls"] = 100 * ls / m
            for tie in ("null", "zufall"):
                row[f"adaptiv_{tie}"] = 100 * st.mean(M.adaptive(graph, derived_rng(seed, M_RUN + 24, i), tie,
                                                                  derived_rng(seed, M_RUN + 25, i)).cut for i in range(20)) / m
            per.append(row)
        means = {k: r6(st.mean(p[k] for p in per)) for k in per[0]}
        compare = {f"{a}_vs_{b}": stat([p[a] - p[b] for p in per]) for a, b in
                   (("null", "zufall"), ("null", "kleiner"), ("zufall", "kleiner"), ("null", "ls"), ("zufall", "ls"))}
        compare["adaptiv_null_vs_zufall"] = stat([p["adaptiv_null"] - p["adaptiv_zufall"] for p in per])
        out[family] = {"means": means, "compare": compare}
        print(f"  gleichstand {family}", flush=True)
    return out


# --------------------------------------------------------------------------- ein Wurf gegen ein Verfahren (Befund A)
WURF_SIZES = {20: (5, 4), 60: (6, 10), 200: (10, 20)}
WURF_FAMILIES = ("grad3", "grad10", "dicht", "regulaer3", "torus", "dreieck", "geometrisch")


def wurf_graph(family, n, seed):
    rng = derived_rng(seed, M_RUN + 31, n, WURF_FAMILIES.index(family))
    rows, cols = WURF_SIZES[n]
    if family == "grad3":
        graph = G.gnp_degree(n, 3, rng)
    elif family == "grad10":
        graph = G.gnp_degree(n, 10, rng)
    elif family == "dicht":
        graph = G.gnp(n, 0.5, rng)
    elif family == "regulaer3":
        graph = G.regular(n, 3, rng)
    elif family == "torus":
        graph = G.torus(rows, cols)
    elif family == "dreieck":
        graph = G.triangle_grid(rows, cols)
    else:
        graph = G.geometric(n, rng)
    return G.shuffled_labels(graph, derived_rng(seed, M_RUN + 32, n, WURF_FAMILIES.index(family)))


def section_wurf():
    out = {}
    for n in WURF_SIZES:
        shares, ratios = [], []
        reach = {100: 0, 1000: 0, 10000: 0}
        count = 0
        for family in WURF_FAMILIES:
            for seed in DEL_SEEDS:
                graph = wurf_graph(family, n, seed)
                m = graph.m
                if m == 0:
                    continue
                count += 1
                values = M.throw_values(graph, 10000, derived_rng(seed, M_RUN + 33, n))
                one = M.derandomize(graph, permutation(graph.n, derived_rng(seed, M_RUN + 34, n))).cut
                shares.append(float((2 * values >= m).mean()))
                ratios.append(float(values.var()) / (m / 4))
                for k in reach:
                    reach[k] += int(values[:k].max() >= one)
        out[str(n)] = {"instances": count, "share_at_least_half": r6(100 * st.mean(shares)), "variance_ratio": r6(st.mean(ratios)),
                       "reached": {str(k): v for k, v in reach.items()}}
        print(f"  wurf n={n}", flush=True)
    return out


# --------------------------------------------------------------------------- Setzung „höchstens 4 Punkte“
def section_spanne(families=tuple(C.FAMILIES)):
    out = {}
    for family in families:
        spans = []
        for seed in SPREAD_SEEDS:
            res = E.analyse_large(family, "adaptiv", "null", seed)
            spans.append(float(E.spread_points(res.values, res.m)))
        out[family] = {"min": r6(min(spans)), "max": r6(max(spans)), "within4": sum(s <= 4 for s in spans), "count": len(spans)}
        print(f"  spanne {family}", flush=True)
    return out


# --------------------------------------------------------------------------- kleiner Stichprobenraum (Befund G)
def section_raum():
    cells, nets = {}, {}
    for n in (20, 60, 100, 200):
        for degree in (4, 10):
            per = []
            for seed in SEEDS:
                graph = G.gnp_degree(n, degree, derived_rng(seed, M_RUN + 41, n, degree))
                m = graph.m
                space = st.mean(int(Sp.space_values(graph, permutation(n, derived_rng(seed, M_RUN + 42, i))).max()) for i in range(100))
                points = 1 << Sp.bits_needed(n)
                free = E.free_throw_best_mean(graph, points, derived_rng(seed, M_RUN + 43, n, degree))
                derand = st.mean(M.derandomize(graph, permutation(n, derived_rng(seed, M_RUN + 44, i))).cut for i in range(50))
                per.append({"space": 100 * space / m, "free": 100 * float(free) / m, "derand": 100 * derand / m, "points": points})
            means = {k: r6(st.mean(p[k] for p in per)) for k in ("space", "free", "derand")}
            cells[f"{n}/{degree}"] = {"points": per[0]["points"], "means": means,
                                       "space_minus_free": stat([p["space"] - p["free"] for p in per]),
                                       "derand_ahead_of_space": sum(p["derand"] > p["space"] for p in per)}
            print(f"  raum Zufall n={n} Grad {degree}", flush=True)
    fixed = {"Pfad 63": G.path(63), "Pfad 100": G.path(100), "Gitter 8x8": G.grid(8, 8), "Gitter 10x10": G.grid(10, 10),
             "Torus 8x8": G.torus(8, 8), "Torus 10x10": G.torus(10, 10), "Wuerfel Q6": G.cube(6), "K32,32": G.complete_bipartite(32, 32)}
    for index, (name, graph) in enumerate(fixed.items()):
        natural = int(Sp.space_values(graph, range(graph.n)).max())
        shuffled = [int(Sp.space_values(graph, permutation(graph.n, derived_rng(M_RUN + 45, index, i))).max()) for i in range(100)]
        points = 1 << Sp.bits_needed(graph.n)
        free = E.free_throw_best_mean(graph, points, derived_rng(M_RUN + 46, index), repeats=200)
        adaptive = st.mean(M.adaptive(graph, derived_rng(M_RUN + 47, index, i)).cut for i in range(20))
        random_order = st.mean(M.derandomize(graph, permutation(graph.n, derived_rng(M_RUN + 48, index, i))).cut for i in range(200))
        nets[name] = {"n": graph.n, "m": graph.m, "points": points, "natural": r6(100 * natural / graph.m),
                      "shuffled_mean": r6(100 * st.mean(shuffled) / graph.m), "shuffled_min": r6(100 * min(shuffled) / graph.m),
                      "shuffled_max": r6(100 * max(shuffled) / graph.m), "free": r6(100 * float(free) / graph.m),
                      "random_order": r6(100 * random_order / graph.m), "adaptive": r6(100 * adaptive / graph.m)}
    return {"cells": cells, "nets": nets}


# --------------------------------------------------------------------------- Erst ziehen, dann löschen (H3, H4)
def deletion_methods(graph, seed):
    ranks = permutation(graph.n, derived_rng(seed, C.TAG_DEL_ORDER))
    greedy_ranks = E.greedy_ranks(graph, seed)
    greedy = D.min_degree_greedy(graph, greedy_ranks)
    out = {"gier": greedy, "gier_nr": D.min_degree_greedy(graph, list(range(graph.n)))}
    random_run = D.derandomize_delete(graph, ranks, "streng")
    out["zufall"] = random_run.chosen
    out["zufall_fill"] = D.greedy_in_order(graph, ranks, random_run.chosen)
    take_run = D.derandomize_delete(graph, ranks, "nehmen")
    out["zufall_nehmen"] = take_run.chosen
    order = D.order_degree_asc(graph, ranks)
    degree_run = D.derandomize_delete(graph, order, "streng")
    out["grad"] = degree_run.chosen
    out["grad_fill"] = D.greedy_in_order(graph, order, degree_run.chosen)
    load_run = D.derandomize_min_load(graph, ranks, "streng")
    out["last"] = load_run.chosen
    out["last_fill"] = D.greedy_in_order(graph, load_run.order, load_run.chosen)
    out["zufallsgier"] = D.greedy_in_order(graph, permutation(graph.n, derived_rng(seed, C.TAG_DEL_RANDOM_GREEDY)))
    out["gier_sortiert"] = D.greedy_in_order(graph, order)
    for name, chosen in out.items():
        assert D.independent(graph, chosen), name
    for name in ("zufall", "zufall_nehmen", "grad", "last"):
        assert len(out[name]) >= D.promise(graph), name
    return out


def threshold_pair(graph, ranks, greedy, tie):
    """Derandomisierte Mindestgrad-Folge und Gier mit denselben Vorrangzahlen."""
    run = D.derandomize_min_degree(graph, ranks, tie)
    assert run.refused or run.chosen == greedy
    return run


def section_loeschen():
    cells = {}
    threshold = {tie: {} for tie in D.DELETE_TIES}
    for size in C.DELETE_SIZES:
        for family in ("grad3", "grad6", "grad12", "regulaer3", "geometrisch", "schief"):
            rows = []
            pairs = {tie: [] for tie in D.DELETE_TIES}
            pairs_numbers = {tie: [] for tie in D.DELETE_TIES}
            for seed in DEL_SEEDS:
                graph, _ = S.deletion_graph(family, size, 0, seed)
                methods = deletion_methods(graph, seed)
                row = {k: len(v) for k, v in methods.items()}
                row["promise"] = float(D.promise(graph))
                row["caro_wei"] = float(sum(Fraction(1, graph.degree(v) + 1) for v in range(graph.n)))
                rows.append(row)
                for tie in D.DELETE_TIES:
                    run = threshold_pair(graph, E.greedy_ranks(graph, seed), methods["gier"], tie)
                    pairs[tie].append((run.chosen == methods["gier"], run.refused, len(run.chosen) - len(methods["gier"])))
                    run_nr = threshold_pair(graph, list(range(graph.n)), methods["gier_nr"], tie)
                    pairs_numbers[tie].append((run_nr.chosen == methods["gier_nr"], run_nr.refused, len(run_nr.chosen) - len(methods["gier_nr"])))
            cell = f"{size}/{family}"
            cells[cell] = {k: r6(st.mean(r[k] for r in rows)) for k in rows[0]}
            for tie in D.DELETE_TIES:
                threshold[tie][cell] = {
                    "same": sum(p[0] for p in pairs[tie]), "never": sum(p[1] == 0 for p in pairs[tie]),
                    "diff": r6(st.mean(p[2] for p in pairs[tie])), "refused": r6(st.mean(p[1] for p in pairs[tie])),
                    "same_numbers": sum(p[0] for p in pairs_numbers[tie]), "never_numbers": sum(p[1] == 0 for p in pairs_numbers[tie]),
                    "diff_numbers": r6(st.mean(p[2] for p in pairs_numbers[tie]))}
            print(f"  loeschen {cell}", flush=True)
    return {"cells": cells, "threshold": threshold}


# --------------------------------------------------------------------------- ein Zug und danach löschen (H2)
def section_zuege():
    out = {}
    for size in C.DELETE_SIZES:
        for family in ("grad3", "grad6", "grad12", "regulaer3", "geometrisch", "schief"):
            totals = {"proof": 0, "konflikte": 0, "kante": 0, "draws": 0}
            for seed in DEL_SEEDS:
                graph, _ = S.deletion_graph(family, size, 0, seed)
                for rule in ("konflikte", "kante"):
                    shares = D.draw_shares(graph, 200, derived_rng(seed, M_RUN + 51), rule)
                    totals[rule] += shares["set_below"]
                totals["proof"] += shares["proof_below"]
                totals["draws"] += shares["count"]
            out[f"{size}/{family}"] = {k: r6(100 * totals[k] / totals["draws"]) for k in ("proof", "konflikte", "kante")}
            print(f"  zuege {size}/{family}", flush=True)
    return out


# --------------------------------------------------------------------------- Falle (H5, H6)
def section_falle():
    base, _ = G.block_chain(C.CHAIN_BLOCK, C.CHAIN_LINKS)
    rows = {k: [] for k in ("gier", "gier_best100", "mindest", "blockweise", "grad", "gier_sortiert", "zufallsgier", "zufallsgier_best100",
                            "tausch", "suche", "suche_stoerungen")}
    for i in range(30):
        graph = G.relabel(base, permutation(base.n, derived_rng(M_RUN + 61, i)))
        ranks = permutation(graph.n, derived_rng(M_RUN + 62, i))
        greedy = D.min_degree_greedy(graph, ranks)
        rows["gier"].append(len(greedy))
        rows["gier_best100"].append(max(len(D.min_degree_greedy(graph, permutation(graph.n, derived_rng(M_RUN + 63, i, j))))
                                        for j in range(100)))
        rows["mindest"].append(len(D.derandomize_min_degree(graph, ranks, "streng").chosen))
        order = D.order_degree_asc(graph, ranks)
        rows["grad"].append(len(D.derandomize_delete(graph, order, "streng").chosen))
        rows["gier_sortiert"].append(len(D.greedy_in_order(graph, order)))
        one = [len(D.greedy_in_order(graph, permutation(graph.n, derived_rng(M_RUN + 64, i, j)))) for j in range(100)]
        rows["zufallsgier"].append(one[0])
        rows["zufallsgier_best100"].append(max(one))
        rows["tausch"].append(len(D.swap_descent(graph, greedy, derived_rng(M_RUN + 65, i))))
        best, steps = D.iterated_search(graph, greedy, derived_rng(M_RUN + 66, i), 1000, C.CHAIN_OPTIMUM)
        rows["suche"].append(best)
        rows["suche_stoerungen"].append(steps)
    rows["blockweise"] = [len(D.derandomize_delete(base, range(base.n), "streng").chosen)]
    random_orders = [len(D.derandomize_delete(base, permutation(base.n, derived_rng(M_RUN + 67, i)), "streng").chosen) for i in range(300)]
    rows["zufall300"] = random_orders
    table = {}
    for name, values in rows.items():
        table[name] = {"count": len(values), "mean": r6(st.mean(values)), "median": r6(st.median(values)), "min": min(values),
                       "max": max(values), "optimum": sum(v == C.CHAIN_OPTIMUM for v in values)}
    print("  falle Tabelle", flush=True)
    fragile = {}
    for eps in (0.0, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0):
        greedy, derand, struck = [], [], []
        for seed in KETTE_SEEDS:
            graph, removed = S.deletion_graph("kette", 200, eps, seed)
            struck.append(removed)
            greedy.append(len(D.min_degree_greedy(graph, E.greedy_ranks(graph, seed))))
            derand.append(len(E.delete_run(graph, "zufall", "streng", seed).chosen))
        entry = {"struck_mean": r6(st.mean(struck))}
        for name, values in (("gier", greedy), ("zufall", derand)):
            entry[name] = {"median": r6(st.median(values)), "mean": r6(st.mean(values)), "min": min(values), "max": max(values),
                           "ge90": sum(v >= 90 for v in values), "ge77": sum(v >= 77 for v in values), "le20": sum(v <= 20 for v in values)}
        fragile[f"{eps:g}"] = entry
        print(f"  falle eps {eps}", flush=True)
    return {"table": table, "fragile": fragile, "instances": len(KETTE_SEEDS)}


SECTIONS = {"maxcut": section_maxcut, "aufwand": section_aufwand, "gleichstand": section_gleichstand, "wurf": section_wurf,
            "spanne": section_spanne, "raum": section_raum, "loeschen": section_loeschen, "zuege": section_zuege, "falle": section_falle}


def differences(old, new, where="", out=None):
    """Rekursiver Vergleich: Gleitkomma mit relativer Toleranz 1e-6, alles andere exakt."""
    out = [] if out is None else out
    if isinstance(old, dict) and isinstance(new, dict):
        for key in sorted(set(old) | set(new)):
            if key not in old or key not in new:
                out.append(f"{where}/{key}: fehlt auf einer Seite")
            else:
                differences(old[key], new[key], f"{where}/{key}", out)
    elif isinstance(old, float) or isinstance(new, float):
        if not math.isclose(old, new, rel_tol=1e-6, abs_tol=1e-6):
            out.append(f"{where}: {old} -> {new}")
    elif old != new:
        out.append(f"{where}: {old!r} -> {new!r}")
    return out


def main(argv):
    check = "--check" in argv
    names = [a for a in argv if a != "--check"] or list(SECTIONS)
    data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    failed = []
    for name in names:
        start = time.perf_counter()
        result = json.loads(json.dumps(SECTIONS[name]()))
        print(f"{name}: {time.perf_counter() - start:.0f} s", flush=True)
        if check:
            failed += differences(data.get(name, {}), result, name)
        else:
            data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
            data[name] = result
            data["_meta"] = {"quelle": "tools/ewv_make_messungen.py (Zufall SplitMix64, Instanz-Seeds ab 1001)", "stand": date.today().isoformat()}
            OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    if check:
        for line in failed[:40]:
            print("ABWEICHUNG", line)
        print(f"GESAMT: {len(names)} Abschnitte geprüft, {len(failed)} Abweichungen")
        return 1 if failed else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
