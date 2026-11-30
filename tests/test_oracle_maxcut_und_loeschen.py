"""Orakel: jede Kernroutine gegen einen anderen Rechenweg (eigene Aufzählung, Brüche, networkx), ohne denselben Code.

Die eigenen Gegenstücke in dieser Datei lesen nur Kantenlisten; Graphen und Wahrheiten kommen aus networkx."""

import itertools
import random
from fractions import Fraction as F
from functools import lru_cache

import pytest

import ewv_deletion as D
import ewv_graph as G
import ewv_maxcut as M
import ewv_space as Sp
from ewv_graph import derived_rng, permutation

nx = pytest.importorskip("networkx")


def own_cut(edges, sides):
    return sum(sides[a] != sides[b] for a, b in edges)


def own_greedy(n, edges, order, ties):
    """Eigene Fassung: Seite mit weniger gesetzten Nachbarn, bei Gleichstand ties(v)."""
    sides = {}
    for v in order:
        c = [0, 0]
        for a, b in edges:
            if a == v and b in sides:
                c[sides[b]] += 1
            if b == v and a in sides:
                c[sides[a]] += 1
        sides[v] = 1 if c[0] > c[1] else 0 if c[1] > c[0] else ties(v)
    return sides


def expectation_by_enumeration(n, edges, fixed):
    free = [v for v in range(n) if v not in fixed]
    total = 0
    for bits in itertools.product((0, 1), repeat=len(free)):
        sides = dict(fixed)
        sides.update(zip(free, bits))
        total += own_cut(edges, sides)
    return F(total, 2 ** len(free))


def atlas(low, high, connected=False):
    for g in nx.graph_atlas_g():
        n = g.number_of_nodes()
        if low <= n <= high and (not connected or nx.is_connected(g)):
            yield n, [tuple(sorted(e)) for e in g.edges()]


def as_graph(n, edges):
    return G.make_graph(n, edges)


def random_graph(seed, low=3, high=9):
    rng = random.Random(seed)
    n = rng.randint(low, high)
    p = rng.choice((0.2, 0.4, 0.7))
    return n, [(a, b) for a in range(n) for b in range(a + 1, n) if rng.random() < p]


def test_treppe_gegen_aufzaehlen_aller_restwuerfe():
    for seed in range(60):
        n, edges = random_graph(seed, 3, 8)
        graph = as_graph(n, edges)
        order = permutation(n, derived_rng(seed, 1))
        run = M.derandomize(graph, order, "zufall", derived_rng(seed, 2))
        stairs = M.staircase(graph, run)
        for k in range(n + 1):
            fixed = {v: run.sides[v] for v in order[:k]}
            assert stairs[k] == expectation_by_enumeration(n, graph.edges, fixed)
        assert all(b >= a for a, b in zip(stairs, stairs[1:]))
        assert run.cut == own_cut(graph.edges, run.sides) >= (graph.m + 1) // 2


def test_jede_reihenfolge_erreicht_die_haelfte_auf_allen_graphen_bis_5_knoten_mit_jeder_gleichstandswahl():
    for n, edges in atlas(2, 5):
        graph = as_graph(n, edges)
        for order in itertools.permutations(range(n)):
            for bits in ((0,) * n, (1,) * n, tuple(i % 2 for i in range(n))):
                own = own_greedy(n, graph.edges, order, lambda v: bits[v])
                assert 2 * own_cut(graph.edges, own) >= graph.m
            assert M.derandomize(graph, order, "null").sides == tuple(own_greedy(n, graph.edges, order, lambda v: 0)[v] for v in range(n))


def test_beliebige_graphen_umnummerieren_laesst_den_wert_und_seitentausch_den_schnitt_gleich():
    for seed in range(40):
        n, edges = random_graph(seed, 4, 12)
        graph = as_graph(n, edges)
        order = permutation(n, derived_rng(seed, 3))
        run = M.derandomize(graph, order, "null")
        labels = permutation(n, derived_rng(seed, 4))
        moved = G.relabel(graph, labels)
        assert M.derandomize(moved, [labels[v] for v in order], "null").cut == run.cut
        swapped = [1 - s for s in run.sides]
        assert own_cut(graph.edges, swapped) == run.cut
        # „Seite 0“ und „Seite 1“ als feste Regel sind gleichwertig (Seitennamen vertauscht)
        other = own_greedy(n, graph.edges, order, lambda v: 1)
        assert own_cut(graph.edges, other) == run.cut


@pytest.mark.parametrize("tie", ["null", "zufall"])
def test_verteilung_ueber_reihenfolgen_gegen_alle_permutationen(tie):
    graphs = [g for g in atlas(2, 5)] + [random_graph(s, 6, 6) for s in range(6)]
    for n, edges in graphs:
        graph = as_graph(n, edges)
        totals = {}
        orders = list(itertools.permutations(range(n)))
        for order in orders:
            def walk(k, sides, weight):
                if k == n:
                    cut = own_cut(graph.edges, sides)
                    totals[cut] = totals.get(cut, F(0)) + weight
                    return
                v = order[k]
                c = [sum(1 for a, b in graph.edges if v in (a, b) and sides.get(a + b - v) == s) for s in (0, 1)]
                if c[0] == c[1]:
                    choices = [0] if tie == "null" else [0, 1]
                else:
                    choices = [1 if c[0] > c[1] else 0]
                for side in choices:
                    walk(k + 1, {**sides, v: side}, weight / len(choices))
            walk(0, {}, F(1, len(orders)))
        assert M.order_distribution(graph, tie) == {k: v for k, v in totals.items() if v}


def test_wurfverteilung_und_groesster_schnitt_gegen_eigene_aufzaehlung():
    for seed in range(30):
        n, edges = random_graph(seed, 2, 9)
        graph = as_graph(n, edges)
        values = [own_cut(graph.edges, bits) for bits in itertools.product((0, 1), repeat=n)]
        assert M.max_cut_brute(graph) == max(values)
        dist = M.throw_distribution(graph)
        assert dist == {k: F(values.count(k), 2 ** n) for k in set(values)}
        assert sum(k * p for k, p in dist.items()) == F(graph.m, 2)


def test_groesster_schnitt_ueber_eine_reihenfolge_mit_seite_0():
    """Satz aus 📐: zu jedem Graphen gibt es eine Folge, in der „Seite 0“ einen größten Schnitt liefert."""
    count = 0
    for n, edges in atlas(2, 6):
        graph = as_graph(n, edges)
        target = M.best_target_sides(graph)
        order = M.order_reaching_cut(graph, target)
        assert order is not None
        assert M.derandomize(graph, order, "null").cut == max(own_cut(graph.edges, b) for b in itertools.product((0, 1), repeat=n))
        count += 1
    assert count == 207
    for seed in range(60):
        n, edges = random_graph(seed, 4, 10)
        graph = as_graph(n, edges)
        order = M.order_reaching_cut(graph, M.best_target_sides(graph))
        assert M.derandomize(graph, order, "null").cut == M.max_cut_brute(graph)


def test_zusammenhaengende_folge_auf_zweiteilbarem_graphen_schneidet_alles_auch_mit_tiefensuche():
    count = 0
    for n, edges in atlas(2, 6, connected=True):
        if not nx.is_bipartite(nx.Graph(edges)):
            continue
        graph = as_graph(n, edges)
        for order in itertools.permutations(range(n)):
            if not G.is_connected_order(graph, order):
                continue
            for bits in ((0,) * n, (1,) * n, tuple(i % 2 for i in range(n))):
                own = own_greedy(n, graph.edges, order, lambda v: bits[v])
                assert own_cut(graph.edges, own) == graph.m
        dfs = list(nx.dfs_preorder_nodes(nx.Graph(edges), 0))
        assert M.derandomize(graph, dfs).cut == graph.m
        assert M.adaptive(graph, derived_rng(n, len(edges))).cut == graph.m
        count += 1
    assert count == 27
    # ohne die Bedingung gilt es nicht: Pfad in der Folge a, d, b, c
    assert M.derandomize(G.path(4), (0, 3, 1, 2)).cut == 2


def adaptive_all_runs(n, edges):
    """Alle Läufe der adaptiven Folge mit jeder Knotenwahl und jeder Seitenwahl bei Gleichstand (eigener Code)."""
    neighbours = [{a + b - v for a, b in edges if v in (a, b)} for v in range(n)]

    def walk(sides, order, cut):
        if len(order) == n:
            yield tuple(order), cut
            return
        c = {v: [sum(1 for u in neighbours[v] if sides.get(u) == s) for s in (0, 1)] for v in range(n) if v not in sides}
        top = max(abs(a - b) for a, b in c.values())
        for v, (c0, c1) in c.items():
            if abs(c0 - c1) != top:
                continue
            for side in ((1,) if c0 > c1 else (0,) if c1 > c0 else (0, 1)):
                yield from walk({**sides, v: side}, order + [v], cut + (c1 if side == 0 else c0))

    return walk({}, [], 0)


def test_adaptiv_schnitt_haengt_bei_fester_knotenfolge_nie_an_der_seitenwahl():
    graphs = 0
    for n, edges in atlas(2, 5):
        per_order = {}
        for order, cut in adaptive_all_runs(n, edges):
            per_order.setdefault(order, set()).add(cut)
        assert all(len(v) == 1 for v in per_order.values()), edges
        graphs += 1
    assert graphs == 51


def test_adaptiv_erreicht_nur_werte_die_auch_der_eigene_durchlauf_erreicht():
    for seed in range(30):
        n, edges = random_graph(seed, 4, 7)
        graph = as_graph(n, edges)
        possible = {cut for _, cut in adaptive_all_runs(n, graph.edges)}
        for s in range(10):
            assert M.adaptive(graph, derived_rng(seed, s)).cut in possible


def test_torus_9x11_ringschranke():
    """20 kantendisjunkte ungerade Ringe: je mindestens eine ungeschnittene Kante, Schachbrett erreicht 198 - 20 = 178."""
    graph = G.torus(9, 11)
    rings = [[(y * 11 + x, y * 11 + (x + 1) % 11) for x in range(11)] for y in range(9)]
    rings += [[(y * 11 + x, ((y + 1) % 9) * 11 + x) for y in range(9)] for x in range(11)]
    keys = [frozenset(e) for ring in rings for e in ring]
    assert len(rings) == 20 and len(keys) == len(set(keys)) == graph.m == 198
    assert {frozenset(e) for e in graph.edges} == set(keys)
    assert all(len(ring) % 2 == 1 for ring in rings)
    chess = [(v // 11 + v % 11) % 2 for v in range(99)]
    assert M.cut_value(graph, chess) == 178 == graph.m - len(rings)


def test_raum_gegen_bitweise_schleife_und_varianzformel():
    for seed in range(60):
        n, edges = random_graph(seed, 3, 14)
        graph = as_graph(n, edges)
        numbers = permutation(n, derived_rng(seed, 5))
        bits = n.bit_length()
        own = []
        for r in range(2 ** bits):
            side = [bin(r & (numbers[v] + 1)).count("1") % 2 for v in range(n)]
            own.append(own_cut(graph.edges, side))
        assert [int(v) for v in Sp.space_values(graph, numbers)] == own
        assert F(sum(own), len(own)) == F(graph.m, 2)
        counts = Sp.difference_counts(graph, numbers)
        assert Sp.variance_of(own) == Sp.variance_formula(counts) >= F(graph.m, 4)
        assert (Sp.variance_formula(counts) == F(graph.m, 4)) == (len(counts) == graph.m)


def test_bits_paarweise_unabhaengig():
    table = Sp.parity_table(range(1, 16), 4)
    for i, j in itertools.combinations(range(15), 2):
        pairs = [(int(table[r, i]), int(table[r, j])) for r in range(16)]
        assert all(pairs.count(v) == 4 for v in itertools.product((0, 1), repeat=2))


def estimator_fraction(edges, q):
    return sum(q) - sum(q[a] * q[b] for a, b in edges)


def delete_fraction(n, edges, order, tie):
    """Eigene Fassung in Brüchen: nehmen, wenn die Nachbarsumme < 1; bei genau 1 je nach Regel."""
    p = F(n, 2 * len(edges))
    q = [p] * n
    chosen = set()
    trail = [estimator_fraction(edges, q)]
    for v in order:
        neighbours = [a + b - v for a, b in edges if v in (a, b)]
        load = sum(q[u] for u in neighbours)
        take = load < 1 or (tie == "nehmen" and load == 1 and not chosen & set(neighbours))
        q[v] = F(1) if take else F(0)
        if take:
            chosen.add(v)
        trail.append(estimator_fraction(edges, q))
    return tuple(sorted(chosen)), trail


def test_loeschen_ganzzahlig_gegen_brueche_und_loescht_nie():
    checked = 0
    for seed in range(250):
        n, edges = random_graph(seed, 2, 11)
        if 2 * len(edges) < n:
            continue
        graph = as_graph(n, edges)
        order = permutation(n, derived_rng(seed, 6))
        for tie in D.DELETE_TIES:
            run = D.derandomize_delete(graph, order, tie)
            chosen, trail = delete_fraction(n, graph.edges, order, tie)
            assert run.chosen == chosen and list(run.trail) == trail
            assert D.conflicts(graph, run.chosen) == 0
            assert run.trail[-1] == len(run.chosen) >= F(n * n, 4 * graph.m)
            assert all(b >= a for a, b in zip(run.trail, run.trail[1:]))
        checked += 1
    assert checked > 150


def test_mindestgrad_folge_gegen_gier_mit_gleichen_vorrangzahlen():
    never = 0
    for seed in range(200):
        n, edges = random_graph(seed, 4, 13)
        if 2 * len(edges) < n:
            continue
        graph = as_graph(n, edges)
        rank = permutation(n, derived_rng(seed, 7))
        for tie in D.DELETE_TIES:
            run = D.derandomize_min_degree(graph, rank, tie)
            assert D.independent(graph, run.chosen) and len(run.chosen) >= D.promise(graph)
            assert list(run.trail) == delete_fraction(n, graph.edges, run.order, tie)[1]
            assert run.chosen == delete_fraction(n, graph.edges, run.order, tie)[0]
            if run.refused == 0:
                never += 1
                assert run.chosen == D.min_degree_greedy(graph, rank)
    assert never > 80


def test_mindestgrad_gier_erreicht_caro_wei():
    for seed in range(150):
        n, edges = random_graph(seed, 2, 14)
        graph = as_graph(n, edges)
        chosen = D.min_degree_greedy(graph, permutation(n, derived_rng(seed, 8)))
        assert D.independent(graph, chosen)
        assert len(chosen) >= sum(F(1, graph.degree(v) + 1) for v in range(n))


def exact_random_order(block, glieder, tie):
    """Exakte Verteilung über eine gleichverteilte Zufallsfolge auf K3-I3-K3-I3-K3 über Blockzähler (eigene Rekursion)."""
    blocks = 2 * glieder + 1
    n = block * blocks
    m = (glieder + 1) * block * (block - 1) // 2 + (blocks - 1) * block * block
    p = F(n, 2 * m)

    @lru_cache(maxsize=None)
    def rec(open_counts, chosen_counts):
        rest = sum(open_counts)
        if rest == 0:
            return ((sum(chosen_counts), F(1)),)
        out = {}
        for i in range(blocks):
            if not open_counts[i]:
                continue
            adjacent = [j for j in (i - 1, i + 1) if 0 <= j < blocks]
            load = sum(p * open_counts[j] + chosen_counts[j] for j in adjacent)
            near = any(chosen_counts[j] for j in adjacent)
            if i % 2 == 0:
                load += p * (open_counts[i] - 1) + chosen_counts[i]
                near |= chosen_counts[i] > 0
            take = load < 1 or (tie == "nehmen" and load == 1 and not near)
            o2 = open_counts[:i] + (open_counts[i] - 1,) + open_counts[i + 1:]
            c2 = chosen_counts[:i] + (chosen_counts[i] + take,) + chosen_counts[i + 1:]
            for size, q in rec(o2, c2):
                out[size] = out.get(size, F(0)) + q * F(open_counts[i], rest)
        return tuple(sorted(out.items()))

    return dict(rec((block,) * blocks, (0,) * blocks))


@pytest.mark.parametrize("tie,mean,six", [("streng", 3.3802, 0.0500), ("nehmen", 4.2311, 0.2495)])
def test_k3_kette_exakte_verteilung_und_stichprobe(tie, mean, six):
    graph, _ = G.block_chain(3, 2)
    dist = exact_random_order(3, 2, tie)
    assert sum(dist.values()) == 1
    assert abs(float(sum(k * q for k, q in dist.items())) - mean) < 5e-5
    assert abs(float(dist[6]) - six) < 5e-5
    rounds = 3000
    seen = {}
    for s in range(rounds):
        size = len(D.derandomize_delete(graph, permutation(graph.n, derived_rng(s, 9)), tie).chosen)
        seen[size] = seen.get(size, 0) + 1
    assert set(seen) <= set(dist)
    for size, q in dist.items():
        assert abs(seen.get(size, 0) / rounds - float(q)) < 4 * (float(q) * (1 - float(q)) / rounds) ** 0.5 + 1e-3


def test_k3_kette_ein_zug_exakt_ueber_alle_ziehungen():
    """Alle 2^15 Ziehungen mit Bruchgewichten: Beweisgröße bzw. Menge unter n²/(4m) = 5/4."""
    graph, _ = G.block_chain(3, 2)
    p = F(1, 6)
    bound = F(5, 4)
    proof_below = set_below = expectation = F(0)
    for bits in range(2 ** graph.n):
        sample = [v for v in range(graph.n) if bits >> v & 1]
        weight = p ** len(sample) * (1 - p) ** (graph.n - len(sample))
        inside = sum(1 for a, b in graph.edges if bits >> a & 1 and bits >> b & 1)
        rest = D.delete_most_conflicts(graph, sample)
        assert D.independent(graph, rest) and len(rest) >= len(sample) - inside
        expectation += weight * (len(sample) - inside)
        proof_below += weight * (len(sample) - inside < bound)
        set_below += weight * (len(rest) < bound)
    assert expectation == bound
    assert abs(float(proof_below) - 0.5981) < 5e-5 and abs(float(set_below) - 0.3979) < 5e-5


def test_optimum_der_blockketten_gegen_aufzaehlen():
    for block, links in ((2, 2), (3, 1), (3, 2)):
        graph, _ = G.block_chain(block, links)
        best = max(bin(x).count("1") for x in range(2 ** graph.n)
                   if not any(x >> a & 1 and x >> b & 1 for a, b in graph.edges))
        assert G.block_chain_optimum(block, links) == best
    graph, blocks = G.block_chain(6, 16)
    free = [v for i in range(1, 33, 2) for v in blocks[i]]
    assert len(free) == 96 and D.independent(graph, free)
    # zweiter Weg: gewichtete unabhängige Menge auf dem Pfad der 33 Blöcke (K zählt 1, I zählt 6) mit networkx' Cliquensuche
    blockweg = nx.path_graph(33)
    weights = {i: 1 if i % 2 == 0 else 6 for i in range(33)}
    komplement = nx.complement(blockweg)
    nx.set_node_attributes(komplement, weights, "weight")
    assert nx.max_weight_clique(komplement)[1] == 96 == G.block_chain_optimum(6, 16)


def test_iterierte_suche_findet_nie_mehr_als_das_optimum():
    for seed in range(15):
        n, edges = random_graph(seed, 6, 12)
        graph = as_graph(n, edges)
        optimum = len(max((c for r in range(n + 1) for c in itertools.combinations(range(n), r)
                           if D.independent(graph, c)), key=len))
        best, _ = D.iterated_search(graph, (), derived_rng(seed, 10), 20, n + 1)
        assert best <= optimum


def weighted_greedy(n, weights, order, tie_side):
    sides = {}
    for v in order:
        c = [0, 0]
        for (a, b), w in weights.items():
            if v in (a, b) and a + b - v in sides:
                c[sides[a + b - v]] += w
        sides[v] = 1 if c[0] > c[1] else 0 if c[1] > c[0] else tie_side(v)
    return sides


def weighted_cut(weights, sides):
    return sum(w for (a, b), w in weights.items() if sides[a] != sides[b])


def weighted_instance(seed):
    rng = random.Random(seed)
    n = rng.randint(2, 8)
    return n, {(a, b): rng.randint(0, 5) for a in range(n) for b in range(a + 1, n) if rng.random() < 0.6}, rng


def test_mit_nichtnegativen_gewichten_haelt_jede_folge_die_haelfte():
    """Aussage in App und README: die Zusage gilt auch mit nichtnegativen Gewichten (die Demo rechnet nur ungewichtet)."""
    for seed in range(200):
        n, weights, rng = weighted_instance(seed)
        order = list(range(n))
        rng.shuffle(order)
        bits = [rng.randint(0, 1) for _ in range(n)]
        sides = weighted_greedy(n, weights, order, lambda v: bits[v])
        assert 2 * weighted_cut(weights, sides) >= sum(weights.values())


def test_mit_nichtnegativen_gewichten_gibt_es_eine_folge_mit_groesstem_schnitt():
    """Satz aus 📐 mit Gewichten: Konstruktion aus dem Beweis (eigener Code) gegen Aufzählung."""
    for seed in range(200):
        n, weights, _ = weighted_instance(1000 + seed)
        target = max(itertools.product((0, 1), repeat=n), key=lambda s: (weighted_cut(weights, s), s.count(0)))
        order, done = [], set()
        while len(order) < n:
            for v in range(n):
                if v in done:
                    continue
                load = [0, 0]
                for (a, b), w in weights.items():
                    u = a + b - v
                    if v in (a, b) and u in done:
                        load[target[u]] += w
                if (1 if load[0] > load[1] else 0) == target[v]:
                    order.append(v)
                    done.add(v)
                    break
            else:
                pytest.fail("kein passender Knoten: der Beweis wäre falsch")
        sides = weighted_greedy(n, weights, order, lambda v: 0)
        assert weighted_cut(weights, sides) == weighted_cut(weights, target)


def test_caro_wei_ist_unter_der_voraussetzung_mindestens_n_quadrat_durch_4m():
    for seed in range(300):
        n, edges = random_graph(seed, 2, 14)
        if 2 * len(edges) < n:
            continue
        graph = as_graph(n, edges)
        assert sum(F(1, graph.degree(v) + 1) for v in range(n)) >= D.promise(graph)


def test_graphpruefer_gegen_networkx():
    for seed in range(80):
        n, edges = random_graph(seed, 2, 11)
        graph = as_graph(n, edges)
        g = nx.Graph(edges)
        g.add_nodes_from(range(n))
        assert G.is_connected(graph) == nx.is_connected(g)
        assert G.is_bipartite(graph) == nx.is_bipartite(g)
        assert [graph.degree(v) for v in range(n)] == [g.degree(v) for v in range(n)]
    for graph, other in ((G.torus(5, 6), nx.grid_2d_graph(5, 6, periodic=True)), (G.grid(3, 7), nx.grid_2d_graph(3, 7)),
                         (G.cube(4), nx.hypercube_graph(4)), (G.complete_bipartite(3, 5), nx.complete_bipartite_graph(3, 5))):
        mine = nx.Graph(graph.edges)
        assert nx.is_isomorphic(mine, other)
