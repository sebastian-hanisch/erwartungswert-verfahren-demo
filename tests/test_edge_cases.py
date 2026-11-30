"""Randfälle der Kernroutinen (DEMO-PLAYBOOK §12)."""

from fractions import Fraction as F

import pytest

import ewv_deletion as D
import ewv_evaluation as E
import ewv_graph as G
import ewv_maxcut as M
import ewv_space as Sp
from ewv_graph import derived_rng, permutation


def test_ein_knoten_und_keine_kante():
    one = G.make_graph(1, [])
    run = M.derandomize(one, [0])
    assert run.cut == 0 and M.staircase(one, run) == [0, 0]
    assert M.order_distribution(one) == {0: F(1)}
    assert M.max_cut_brute(one) == 0
    assert M.adaptive(one, derived_rng(1)).cut == 0


def test_genau_zwei_knoten():
    edge = G.path(2)
    assert M.derandomize(edge, [1, 0]).cut == 1
    assert M.order_distribution(edge) == {1: F(1)}
    assert M.adaptive(edge, None, rule="nummer").cut == 1
    assert M.local_search(edge, derived_rng(2))[0] == 1
    assert M.tabu_search(edge, derived_rng(2), 40)["best"] == 1
    assert M.worst_order(edge) == (0, 1)


def test_isolierte_knoten_geben_eine_stufe_null():
    graph = G.make_graph(4, [(0, 1)])
    run = M.derandomize(graph, [2, 3, 0, 1])
    assert [abs(a - b) for a, b in run.counts] == [0, 0, 0, 1] and run.cut == 1


def test_leerer_graph_mit_mehreren_knoten():
    graph = G.make_graph(7, [])
    assert M.throw_distribution(graph) == {0: F(1)}
    assert M.throw_values(graph, 10, derived_rng(1)).tolist() == [0] * 10
    assert E.verdict_stairs(0, 0, {0: F(1)}, 0, "null", False) == (
        "info", "Dieser Graph hat keine Kante: Es gibt nichts zu schneiden, die Zusage ist 0.")


def test_zufallsgraph_mit_geringer_dichte_in_der_app():
    for seed in range(30):
        result = E.analyse_small("zufall", 6, 20, "ungeschickt", "zufall", seed)
        assert result.run.cut * 2 >= result.graph.m


def test_loeschen_voraussetzung_m_mindestens_n_halbe():
    sparse = G.make_graph(6, [(0, 1)])
    assert not D.precondition_ok(sparse)
    with pytest.raises(ValueError):
        D.promise(sparse)
    with pytest.raises(ValueError):
        D.derandomize_delete(sparse, range(6))
    assert not D.precondition_ok(G.make_graph(3, []))


def test_genau_m_gleich_n_halbe_gibt_p_eins():
    matching = G.make_graph(4, [(0, 1), (2, 3)])
    assert D.precondition_ok(matching) and D.probability(matching) == 1
    run = D.derandomize_delete(matching, range(4))
    assert D.independent(matching, run.chosen) and len(run.chosen) >= D.promise(matching) == 2   # n²/(4m) = 16/8


def test_analyse_meldet_die_verletzte_voraussetzung(monkeypatch):
    monkeypatch.setattr(E.S, "deletion_graph", lambda *a: (G.make_graph(6, [(0, 1)]), 0))
    result = E.analyse_deletion("grad3", 60, "zufall", "streng", "0", False, 1)
    assert not result.ok and result.run is None


def test_nachbarsumme_genau_eins_im_3_regulaeren():
    cube = G.cube(3)
    order = permutation(8, derived_rng(3, 1))
    state = D._State(cube)
    assert state.neighbours(order[0]) == (3, 0)
    assert not D.take_decision(3, 0, 8, 12, "streng") and D.take_decision(3, 0, 8, 12, "nehmen")


@pytest.mark.parametrize("n", [7, 8, 15, 16])
def test_raum_an_den_potenzen_von_zwei(n):
    path = G.path(n)
    values = Sp.space_values(path, range(n))
    assert len(values) == 2 ** n.bit_length() and n < len(values) <= 2 * n
    assert 2 * int(values.sum()) == path.m * len(values)


def test_wurf_verdikt_mit_einem_wurf():
    kind, text = E.verdict_throws(3, 3, 1, 4)
    assert kind == "info" and "der eine Wurf" in text and "1 Auswertung gegen" in text
