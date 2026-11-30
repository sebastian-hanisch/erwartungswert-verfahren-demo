"""Einheiten des Kerns an Mini-Instanzen mit Handwerten (Brüche, wo möglich) und Zweig-Tests: Jede Variante weicht auf
mindestens einer Instanz von der Nachbarvariante ab."""

import itertools
from fractions import Fraction as F

import pytest

import ewv_deletion as D
import ewv_evaluation as E
import ewv_graph as G
import ewv_maxcut as M
import ewv_scenario as S
import ewv_space as Sp
from ewv_graph import derived_rng, permutation

LETTERS = "abcd"


# --------------------------------------------------------------------------- Seitenregel und Verfahren
def test_seitenregel_weniger_nachbarn_gewinnt_und_gleichstand_nach_regel():
    assert M.choose_side(2, 1, "null", [0, 0]) == 1
    assert M.choose_side(1, 2, "null", [0, 0]) == 0
    assert M.choose_side(1, 1, "null", [5, 0]) == 0
    assert M.choose_side(1, 1, "kleiner", [5, 0]) == 1
    assert M.choose_side(1, 1, "kleiner", [2, 2]) == 0
    assert {M.choose_side(0, 0, "zufall", [0, 0], derived_rng(s)) for s in range(20)} == {0, 1}
    with pytest.raises(ValueError):
        M.choose_side(1, 1, "sonst", [0, 0])


@pytest.mark.parametrize("order,stairs,steps", [
    ((0, 3, 1, 2), [F(3, 2), F(3, 2), F(3, 2), F(2), F(2)], [0, 0, 1, 0]),
    ((0, 1, 2, 3), [F(3, 2), F(3, 2), F(2), F(5, 2), F(3)], [0, 1, 1, 1]),
])
def test_treppe_auf_dem_pfad_von_hand(pfad, order, stairs, steps):
    run = M.derandomize(pfad, order)
    assert M.staircase(pfad, run) == stairs
    assert [abs(a - b) for a, b in run.counts] == steps
    assert 2 * run.cut == pfad.m + sum(steps)
    assert run.cut == M.cut_value(pfad, run.sides) == stairs[-1]
    assert run.reads == 2 * pfad.m


def test_alle_24_reihenfolgen_des_pfads(pfad):
    values = {"".join(LETTERS[v] for v in order): M.derandomize(pfad, order).cut for order in itertools.permutations(range(4))}
    assert sorted(k for k, v in values.items() if v == 2) == ["abdc", "adbc", "adcb", "dabc", "dacb", "dcab"]
    assert sum(v == 3 for v in values.values()) == 18
    assert M.order_distribution(pfad) == {2: F(1, 4), 3: F(3, 4)}
    assert sum(k * p for k, p in M.order_distribution(pfad).items()) == F(11, 4)


def test_ein_wurf_auf_dem_pfad(pfad):
    dist = M.throw_distribution(pfad)
    assert dist == {0: F(1, 8), 1: F(3, 8), 2: F(3, 8), 3: F(1, 8)}
    mean = sum(k * p for k, p in dist.items())
    assert mean == F(3, 2)
    assert sum((k - mean) ** 2 * p for k, p in dist.items()) == F(3, 4)


def test_wuerfel_40320_reihenfolgen(wuerfel):
    assert M.order_distribution(wuerfel) == {8: F(2880, 40320), 9: F(7200, 40320), 12: F(30240, 40320)}


def test_fuenfeck_jede_reihenfolge_vier():
    assert M.order_distribution(G.cycle(5)) == {4: F(1)}
    assert M.order_distribution(G.cycle(5), "zufall") == {4: F(1)}


@pytest.mark.parametrize("n", range(2, 8))
def test_vollstaendiger_graph_jede_folge_groesster_schnitt(n):
    assert M.order_distribution(G.complete(n)) == {(n // 2) * ((n + 1) // 2): F(1)}


def test_schlechteste_folge_ist_wirklich_die_schlechteste(wuerfel):
    for graph in (wuerfel, G.grid(2, 4), G.cycle(5), G.path(4)):
        order = M.worst_order(graph)
        assert M.derandomize(graph, order).cut == min(M.order_distribution(graph))
    assert M.derandomize(wuerfel, M.worst_order(wuerfel)).cut == 8


def test_feste_gegenfolge_des_pfads_ist_eine_schlechteste(pfad):
    from ewv_constants import PATH_BAD_ORDER
    assert M.derandomize(pfad, PATH_BAD_ORDER).cut == 2 == min(M.order_distribution(pfad))


def test_seite_0_kostet_auf_a_d_b_c_sicher_eine_kante_zufall_im_mittel_nicht(pfad):
    """H10: mit „Seite 0“ sicher 2, mit Zufall bei Gleichstand im Mittel 5/2 (2 oder 3 je zur Hälfte)."""
    order = (0, 3, 1, 2)
    assert M.derandomize(pfad, order, "null").cut == 2
    def expectation(k, sides):
        if k == 4:
            return {M.cut_value(pfad, sides): F(1)}
        v = order[k]
        c0, c1 = M.count_set_neighbours(pfad, sides, v)
        choices = [1] if c0 > c1 else [0] if c1 > c0 else [0, 1]
        out = {}
        for side in choices:
            for cut, p in expectation(k + 1, sides[:v] + [side] + sides[v + 1:]).items():
                out[cut] = out.get(cut, F(0)) + p / len(choices)
        return out
    assert expectation(0, [-1] * 4) == {2: F(1, 2), 3: F(1, 2)}
    cuts = {M.derandomize(pfad, order, "zufall", derived_rng(s, 9)).cut for s in range(40)}
    assert cuts == {2, 3}


# --------------------------------------------------------------------------- Reihenfolgen
def test_breitensuche_mit_kleinster_nummer(wuerfel):
    assert M.order_bfs(wuerfel, None, "nummer") == [0, 1, 2, 4, 3, 5, 6, 7]


def test_grad_absteigend_mit_kleinster_nummer():
    graph = G.make_graph(4, [(0, 1), (1, 2), (1, 3), (2, 3)])
    assert M.order_degree_desc(graph, None, "nummer") == [1, 2, 3, 0]


def test_adaptiv_waehlt_groesstes_gefaelle(pfad):
    run = M.adaptive(pfad, None, rule="nummer")
    assert run.order == (0, 1, 2, 3) and run.cut == 3
    c = [[0, 2, 0], [0, 0, 1]]
    assert M.next_adaptive([0, 1, 2], c, "nummer", None) == 1
    with pytest.raises(ValueError):
        M.next_adaptive([0], c, "sonst", None)


def test_lokalsuche_endet_ohne_gewinnenden_wechsel():
    graph = G.gnp(30, 0.2, derived_rng(4, 1))
    for s in range(10):
        value, sides, _, _ = M.descend(graph, [0] * graph.n, derived_rng(s))
        assert value == M.cut_value(graph, sides)
        assert max(M.flip_gains(graph, sides)) <= 0


def test_delta_eines_wechsels_gleicht_der_neubewertung():
    graph = G.gnp(20, 0.3, derived_rng(8, 1))
    rng = derived_rng(8, 2)
    sides = [rng.below(2) for _ in range(graph.n)]
    gains = M.flip_gains(graph, sides)
    for _ in range(200):
        v = rng.below(graph.n)
        before = M.cut_value(graph, sides)
        delta = gains[v]
        M.apply_flip(graph, sides, gains, v)
        assert M.cut_value(graph, sides) - before == delta
        assert gains == M.flip_gains(graph, sides)


def test_tabu_zugfilter_mit_ausnahme_fuer_neuen_bestwert():
    assert M.tabu_allowed(until=3, step=4, value=10, gain=-1, best=12)
    assert not M.tabu_allowed(until=5, step=4, value=10, gain=2, best=12)
    assert M.tabu_allowed(until=5, step=4, value=10, gain=3, best=12)


def test_tabu_bestwert_hoechstens_der_groesste_schnitt_und_zaehlt_eintraege():
    graph = G.gnp(12, 0.4, derived_rng(2, 5))
    result = M.tabu_search(graph, derived_rng(2, 6), 240, marks=(1, 240))
    assert result["best"] <= M.max_cut_brute(graph)
    assert result["marks"][240] == (result["best"], result["reads"])
    assert result["marks"][1][1] > 2 * graph.m


# --------------------------------------------------------------------------- Zweig-Tests: jede Variante wirkt
def test_gleichstandsregeln_weichen_auf_dem_torus_ab():
    graph = S.large_graph("torus10", 1)
    cuts = {tie: [M.derandomize(graph, permutation(graph.n, derived_rng(s, 1)), tie, derived_rng(s, 2)).cut for s in range(10)]
            for tie in M.SIDE_TIES}
    assert cuts["null"] != cuts["zufall"] != cuts["kleiner"] != cuts["null"]


def test_reihenfolgen_weichen_voneinander_ab(pfad):
    graph = S.large_graph("regulaer4", 1)
    rng = derived_rng(1, 3)
    values = {"zufall": M.derandomize(graph, permutation(graph.n, derived_rng(1, 4))).cut,
              "grad": M.derandomize(graph, M.order_degree_desc(graph, rng)).cut,
              "breite": M.derandomize(graph, M.order_bfs(graph, rng)).cut,
              "adaptiv": M.adaptive(graph, rng).cut}
    assert values["adaptiv"] != values["breite"] != values["zufall"]
    assert M.derandomize(pfad, (0, 3, 1, 2)).cut != M.adaptive(pfad, None, rule="nummer").cut


def test_knotenwahl_regeln_weichen_ab():
    graph = S.large_graph("grad4", 3)
    assert M.adaptive(graph, None, rule="nummer").order != M.adaptive(graph, derived_rng(3, 1)).order


def test_adaptiv_bei_gleicher_knotenwahl_aendert_die_seitenregel_den_schnitt_nie_aber_die_seiten():
    """Der Satz aus der 📐-Rubrik; der Zweig läuft: die Seiten unterscheiden sich, der Schnitt nicht."""
    graph = S.large_graph("regulaer4", 5)
    a = M.adaptive(graph, derived_rng(5, 1), "null")
    sides_differ = False
    for s in range(20):
        for tie in ("zufall", "kleiner"):
            b = M.adaptive(graph, derived_rng(5, 1), tie, derived_rng(s, 2))
            assert b.cut == a.cut and b.order == a.order
            assert [abs(x - y) for x, y in b.counts] == [abs(x - y) for x, y in a.counts]
            sides_differ |= b.sides != a.sides
    assert sides_differ
    assert sum(c0 == c1 for c0, c1 in a.counts) > 1


# --------------------------------------------------------------------------- kleiner Stichprobenraum (H4)
def test_raum_auf_dem_pfad_mit_7_knoten():
    path = G.path(7)
    assert Sp.difference_counts(path, range(7)) == {1: 3, 3: 2, 7: 1}
    values = [int(v) for v in Sp.space_values(path, range(7))]
    assert values == [0, 6, 3, 3, 1, 5, 2, 4]
    assert F(sum(values), 8) == 3 == F(path.m, 2)
    assert Sp.variance_of(values) == F(7, 2) == Sp.variance_formula(Sp.difference_counts(path, range(7)))
    assert values[1] == path.m
    codes = [1, 2, 4, 3, 6, 7, 5]
    other = [c - 1 for c in codes]
    values2 = [int(v) for v in Sp.space_values(path, other)]
    assert sorted(values2) == [0, 3, 3, 3, 3, 4, 4, 4]
    assert Sp.variance_of(values2) == F(3, 2) == F(path.m, 4)


def test_bitzahl_des_raums():
    assert [Sp.bits_needed(n) for n in (1, 7, 8, 63, 64, 100)] == [1, 3, 4, 6, 7, 7]


@pytest.mark.parametrize("n", [2, 5, 31, 64, 100, 200])
def test_fortlaufend_nummerierter_pfad_r_gleich_1_schneidet_alles(n):
    path = G.path(n)
    assert int(Sp.space_values(path, range(n))[1]) == path.m


def test_nummerierung_muss_eine_permutation_sein():
    with pytest.raises(ValueError):
        Sp.space_values(G.path(3), [0, 0, 1])


def test_natuerliche_und_gemischte_nummern_weichen_ab():
    path = G.path(63)
    assert max(Sp.space_values(path, range(63))) == 62
    assert max(Sp.space_values(path, permutation(63, derived_rng(1, 2)))) < 62


# --------------------------------------------------------------------------- erst ziehen, dann löschen (H5, H6, H11)
def test_k3_kette_von_hand():
    graph, blocks = G.block_chain(3, 2)
    assert (graph.n, graph.m) == (15, 45)
    assert D.probability(graph) == F(1, 6) and D.promise(graph) == F(5, 4)
    assert [graph.degree(b[0]) for b in blocks] == [5, 6, 8, 6, 5]
    assert [graph.degree(b[0]) * D.probability(graph) for b in blocks] == [F(5, 6), 1, F(4, 3), 1, F(5, 6)]
    order = blocks[2] + blocks[1] + blocks[3] + blocks[0] + blocks[4]
    run = D.derandomize_delete(graph, order, "streng")
    assert run.chosen == tuple(sorted(blocks[1] + blocks[3]))
    assert run.trail[0] == F(5, 4) and run.trail[-1] == 6
    assert run.trail[1] - run.trail[0] == F(1, 18)
    rank = list(range(graph.n))
    min_run = D.derandomize_min_degree(graph, rank, "streng")
    assert len(min_run.chosen) == 3 and min_run.chosen == D.min_degree_greedy(graph, rank)
    assert D.derandomize_delete(graph, min_run.order, "streng").chosen == min_run.chosen
    assert G.block_chain_optimum(3, 2) == 6 and G.block_chain_optimum(6, 16) == 96


def test_entscheidungsregel_in_ganzen_zahlen():
    # n = 15, m = 45: ein offener Nachbar zählt 15, ein gewählter 90, die Grenze ist 90
    assert D.take_decision(5, 0, 15, 45, "streng")
    assert not D.take_decision(6, 0, 15, 45, "streng")
    assert D.take_decision(6, 0, 15, 45, "nehmen")
    assert not D.take_decision(0, 1, 15, 45, "nehmen")       # Summe genau 1, aber ein Nachbar ist gewählt
    assert not D.take_decision(7, 0, 15, 45, "nehmen")
    with pytest.raises(ValueError):
        D.take_decision(0, 0, 3, 3, "sonst")


def test_gegenbeispiel_bei_gleichstand_immer_nehmen():
    """Eine Kante, p = 1: „<= 1 immer nehmen“ nähme beide Enden; beide Regeln der Seite nehmen nur eines."""
    edge = G.path(2)
    assert D.probability(edge) == 1
    for tie in D.DELETE_TIES:
        assert len(D.derandomize_delete(edge, [0, 1], tie).chosen) == 1


def test_wuerfel_schwelle_greift_beim_ersten_schritt(wuerfel):
    """H11: 3-regulär, streng: Restgrad 3 = 2m/n, also wird die erste Wahl abgelehnt."""
    rank = list(range(8))
    run = D.derandomize_min_degree(wuerfel, rank, "streng")
    assert run.refused >= 1 and run.chosen != D.min_degree_greedy(wuerfel, rank)
    take = D.derandomize_min_degree(wuerfel, rank, "nehmen")
    assert take.refused == 0 and take.chosen == D.min_degree_greedy(wuerfel, rank)


def test_blockkette_mindestgradfolge_ist_die_gier_und_findet_17():
    graph, _ = G.block_chain(6, 16)
    assert (graph.n, graph.m) == (198, 1407)
    assert F(2 * graph.m, graph.n) == F(469, 33)
    rank = list(range(graph.n))
    run = D.derandomize_min_degree(graph, rank, "streng")
    assert run.refused == 0 and run.chosen == D.min_degree_greedy(graph, rank) and len(run.chosen) == 17
    assert len(D.derandomize_delete(graph, range(graph.n), "streng").chosen) == 17


def test_streng_und_nehmen_weichen_ab():
    graph, _ = S.deletion_graph("regulaer3", 200, 0, 1001)
    order = permutation(graph.n, derived_rng(1001, 1))
    assert D.derandomize_delete(graph, order, "streng").chosen != D.derandomize_delete(graph, order, "nehmen").chosen


def test_auffuellen_wirkt_und_verkleinert_nie():
    gained = 0
    for seed in range(1001, 1011):
        graph, _ = S.deletion_graph("regulaer3", 60, 0, seed)
        run = D.derandomize_delete(graph, permutation(graph.n, derived_rng(seed, 1)), "streng")
        filled = D.greedy_in_order(graph, run.order, run.chosen)
        assert set(run.chosen) <= set(filled) and D.independent(graph, filled)
        gained += len(filled) - len(run.chosen)
    assert gained > 0


def test_mindestgrad_folge_und_zufallsfolge_weichen_ab():
    a = E.analyse_deletion("grad12", 200, "mindest", "streng", "0", False, 1)
    b = E.analyse_deletion("grad12", 200, "zufall", "streng", "0", False, 1)
    assert a.chosen != b.chosen


def test_loeschregeln_machen_unabhaengig_und_weichen_ab():
    graph = G.gnp(30, 0.2, derived_rng(7, 1))
    sample = range(30)
    a, b = D.delete_most_conflicts(graph, sample), D.delete_one_per_edge(graph, sample)
    assert D.independent(graph, a) and D.independent(graph, b) and a != b
    star = G.make_graph(4, [(0, 1), (0, 2), (0, 3)])
    assert D.delete_most_conflicts(star, range(4)) == (1, 2, 3)
    assert D.delete_one_per_edge(star, range(4)) == (0,)


def test_ein_zug_zahlen_und_menge_mindestens_beweisgroesse():
    graph, _ = G.block_chain(3, 2)
    shares = D.draw_shares(graph, 4000, derived_rng(1, 2))
    assert shares["set_sum"] >= shares["proof_sum"]
    assert abs(shares["proof_sum"] / 4000 - 1.25) < 4 * 1.6 / 4000 ** 0.5
    assert abs(shares["proof_below"] / 4000 - 0.5981) < 4 * (0.25 / 4000) ** 0.5
    assert abs(shares["set_below"] / 4000 - 0.3979) < 4 * (0.25 / 4000) ** 0.5


def test_zuege_entsprechen_der_skalaren_ziehung():
    graph = G.path(9)
    rng = derived_rng(3, 3)
    expected = [[rng.random() < graph.n / (2 * graph.m) for _ in range(graph.n)] for _ in range(20)]
    assert D.draw_matrix(graph, 20, derived_rng(3, 3)).tolist() == expected


def test_tauschsuche_endet_unabhaengig_und_maximal():
    graph = G.gnp(25, 0.15, derived_rng(5, 5))
    chosen = D.swap_descent(graph, (), derived_rng(5, 6))
    assert D.independent(graph, chosen)
    assert D.greedy_in_order(graph, range(graph.n), chosen) == tuple(sorted(chosen))


# --------------------------------------------------------------------------- Graphen und Prüfer
def test_graphen_eigenschaften():
    assert all(G.torus(10, 10).degree(v) == 4 for v in range(100)) and G.torus(9, 11).m == 198
    assert G.is_bipartite(G.torus(10, 10)) and not G.is_bipartite(G.torus(9, 11))
    assert G.triangle_grid(10, 10).m == 261
    assert G.complete_bipartite(3, 4).m == 12
    assert G.is_connected_order(G.path(4), (0, 1, 2, 3)) and not G.is_connected_order(G.path(4), (0, 3, 1, 2))
    graph = G.regular(40, 3, derived_rng(1, 1))
    assert all(graph.degree(v) == 3 for v in range(40))
    scale = G.preferential(60, 3, derived_rng(1, 1))
    assert scale.m == 3 + 3 * (60 - 4)


@pytest.mark.parametrize("bad", [[(0, 0)], [(0, 5)], [(0, 1), (1, 0)]])
def test_ungueltige_graphen_werden_abgelehnt(bad):
    with pytest.raises(ValueError):
        G.make_graph(3, bad)


def test_pruefer_der_seiten(pfad):
    assert M.check_sides(pfad, (0, 1, 0, 1))
    assert not M.check_sides(pfad, (0, 1, 0)) and not M.check_sides(pfad, (0, 1, -1, 1))


def test_gestrichene_kanten_zaehlen_mit_der_differenz():
    graph, struck = S.deletion_graph("kette", 200, 5, 1)
    assert graph.m + struck == 1407 and struck > 0
    full, zero = S.deletion_graph("kette", 200, 0, 1)
    assert zero == 0 and full.m == 1407
