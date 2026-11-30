"""Jede Messzahl der README und der App-Texte: Tabellenzeilen wörtlich aus `ewv_messungen.json`, die Sätze dazu als Zählungen
über alle Zellen, und die Messreihen als Stichprobe oder ganz neu gerechnet."""

import re
import statistics as st
from pathlib import Path

import pytest

import ewv_constants as C
import ewv_deletion as D
import ewv_evaluation as E
import ewv_graph as G
import ewv_make_messungen as M_
import ewv_maxcut as M
import ewv_scenario as S
import ewv_space as Sp
import readme_rows as R
from ewv_graph import derived_rng, permutation
from ewv_texte import fmt, fmt_ceil, fmt_signed

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
APP = (ROOT / "app.py").read_text(encoding="utf-8")
DATA = E.load_measurements()
FAMILIES = list(C.FAMILIES)


def in_readme(*texts):
    for text in texts:
        assert text in README, text


@pytest.mark.parametrize("table", list(R.TABLES))
def test_jede_tabellenzeile_steht_in_der_readme(table):
    for line in R.TABLES[table](DATA):
        assert line in README, (table, line)


def test_meta_und_vollstaendigkeit_der_datei():
    assert DATA["_meta"]["quelle"].startswith("tools/ewv_make_messungen.py")
    assert set(M_.SECTIONS) <= set(DATA)


# --------------------------------------------------------------------------- Kernbotschaft und Kontrolle
def test_kernbotschaft_reihenfolge_und_kontrolle():
    g4 = DATA["maxcut"]["grad4"]["means"]
    in_readme(f"{fmt(g4['zufall'])} % der Kanten, die adaptive Reihenfolge {fmt(g4['adaptiv'])} %",
              f"Grad-4-Graphen im Mittel {fmt(g4['tabu'])} %")
    passes = [DATA["aufwand"][k]["means"]["tabu2000_passes"] for k in ("grad4", "grad10", "dicht")]
    in_readme(f"rund {passes[0]:.0f}-mal so viele", f"(Grad 10: {passes[1]:.0f}-mal, dicht: {passes[2]:.0f}-mal)")
    for k in ("grad4", "grad10", "dicht"):
        m = DATA["aufwand"][k]["means"]
        assert m["tabu100"] > m["adaptiv"] and 1.5 < m["tabu100_passes"] < 2.5


def test_zaehlungen_ueber_alle_140_instanzen():
    compare = [DATA["maxcut"][k]["compare"] for k in FAMILIES]
    assert sum(c["zufall"]["ahead"] for c in compare) == 140
    assert sum(c["ls1"]["ahead"] for c in compare) == 140
    assert [sum(c["tabu"][x] for c in compare) for x in ("ahead", "equal", "behind")] == [0, 40, 100]
    assert [k for k in FAMILIES if DATA["maxcut"][k]["compare"]["tabu"]["equal"] == 20] == ["torus10", "torus9x11"]
    in_readme("in 140 von 140 Instanzen vor der Zufallsfolge", "in keiner Instanz vorn, in 40 gleich (beide Tori), in 100 dahinter")


def test_lokalsuche_beste_von_20_und_beste_von_200():
    c = {k: DATA["maxcut"][k]["compare"] for k in FAMILIES}
    assert c["dicht"]["ls20"]["behind"] == 20 and c["grad10"]["ls20"]["behind"] == 17
    assert abs(c["grad4"]["ls20"]["mean"]) <= 2 * c["grad4"]["ls20"]["se"]
    assert abs(c["regulaer4"]["best200"]["mean"]) <= 2 * c["regulaer4"]["best200"]["se"]
    assert c["dreieck"]["best200"]["behind"] == 20
    for k in FAMILIES:
        assert c[k]["tabu_vs_best20"]["mean"] > 2 * c[k]["tabu_vs_best20"]["se"]
    in_readme("(20 von 20) und Grad 10 (17 von 20) dahinter", "liegen die 200 Folgen in 20 von 20 Instanzen vorn")


def test_dicht_acht_spalten_dicht_beieinander():
    assert fmt_ceil(DATA["maxcut"]["dicht"]["column_span"]) == "2,4"
    in_readme("acht Spalten ohne „beste v. 200“ innerhalb von 2,4 Punkten")


def test_zufallsspanne_je_instanz_und_breitensuche_auf_tori():
    assert DATA["maxcut"]["torus10"]["means"]["breite"] == 100.0 == DATA["maxcut"]["torus10"]["means"]["adaptiv"]
    assert DATA["maxcut"]["torus9x11"]["means"]["adaptiv"] == pytest.approx(100 * 178 / 198)
    assert DATA["maxcut"]["torus9x11"]["means"]["tabu"] == pytest.approx(100 * 178 / 198)


def test_nachbessern_und_tabu_200():
    for k in ("grad4", "grad10", "dicht"):
        c = DATA["aufwand"][k]["compare"]
        assert c["tabu200_vs_nachbessern"]["ahead"] == 20 and c["nachbessern_vs_adaptiv"]["ahead"] == 20
    assert [DATA["aufwand"][k]["compare"]["tabu100_vs_adaptiv"]["ahead"] for k in ("grad4", "grad10", "dicht")] == [18, 20, 20]


def test_app_satz_seite_0_im_mittel_vorn_auf_allen_sieben():
    assert all(DATA["gleichstand"][k]["means"]["null"] > DATA["gleichstand"][k]["means"]["zufall"] for k in FAMILIES)
    assert len(FAMILIES) == 7
    assert "Auf den sieben gemessenen Familien lag „Seite 0“ in Zufallsfolge **im Mittel** vorn" in APP


def test_kleinere_seite_und_vorzeichenwechsel_gegen_lokalsuche():
    g = {k: DATA["gleichstand"][k] for k in FAMILIES}
    assert all(g[k]["means"]["kleiner"] <= g[k]["means"]["zufall"] for k in FAMILIES)
    flips = [k for k in FAMILIES if g[k]["compare"]["null_vs_ls"]["mean"] > 2 * g[k]["compare"]["null_vs_ls"]["se"]
             and g[k]["compare"]["zufall_vs_ls"]["mean"] < -2 * g[k]["compare"]["zufall_vs_ls"]["se"]]
    assert flips == ["regulaer4", "torus10", "torus9x11"]
    in_readme("Auf drei Familien (4-regulär, beide Tori) dreht die Regel das Vorzeichen")


def test_adaptiv_seitenregel_in_der_messung_exakt_null():
    for k in FAMILIES:
        c = DATA["gleichstand"][k]["compare"]["adaptiv_null_vs_zufall"]
        assert c == {"mean": 0.0, "se": 0.0, "ahead": 0, "equal": 20, "behind": 0}
    in_readme("Gemessen ist die Differenz auf jeder Instanz exakt 0")


def test_knotenwahl_und_andere_reihenfolgen_bei_gleichstand():
    gaps = {key: max(abs(DATA["maxcut"][k]["means"][key] - DATA["maxcut"][k]["means"][key + "_nr"]) for k in FAMILIES)
            for key in ("adaptiv", "breite", "grad")}
    assert fmt_ceil(gaps["adaptiv"], 2) == "0,28"
    assert fmt_ceil(max(gaps["breite"], gaps["grad"]), 2) == "0,90"
    in_readme("das Familienmittel der adaptiven Folge um höchstens 0,28 Punkte, Breitensuche und Grad um höchstens 0,90")


def _adaptive_most_set_neighbours(graph, rng):
    """Andere Regel der Knotenwahl (nicht in der App): größtes |c0 - c1|, darunter die meisten gesetzten Nachbarn, dann Zufall."""
    sides = [-1] * graph.n
    c = [[0] * graph.n, [0] * graph.n]
    open_nodes = list(range(graph.n))
    while open_nodes:
        key = {v: (abs(c[0][v] - c[1][v]), c[0][v] + c[1][v]) for v in open_nodes}
        top = max(key.values())
        best = [v for v in open_nodes if key[v] == top]
        v = best[rng.below(len(best))]
        open_nodes.remove(v)
        sides[v] = 1 if c[0][v] > c[1][v] else 0
        for u in graph.adj[v]:
            c[sides[v]][u] += 1
    return M.cut_value(graph, sides)


def test_andere_knotenwahl_aendert_dreiecksgitter_und_4_regulaer():
    """Dieselben Instanzen und Ströme wie die Messreihe `maxcut`; nur die Wahl unter gleich großen Beträgen ist anders."""
    gain, behind_random, ahead_other = {}, {}, {}
    for family in ("dreieck", "regulaer4"):
        gains, base_diffs, other_diffs = [], [], []
        for seed in M_.SEEDS:
            graph = S.large_graph(family, seed)
            best200 = max(M.derandomize(graph, permutation(graph.n, derived_rng(seed, M_.M_RUN + 1, i))).cut for i in range(200))
            rng = [derived_rng(seed, M_.M_RUN + 4, i) for i in range(20)]
            base = st.mean(M.adaptive(graph, r).cut for r in rng)
            other = st.mean(_adaptive_most_set_neighbours(graph, derived_rng(seed, M_.M_RUN + 4, i)) for i in range(20))
            gains.append(100 * (other - base) / graph.m)
            base_diffs.append(100 * (base - best200) / graph.m)
            other_diffs.append(100 * (other - best200) / graph.m)
        gain[family] = st.mean(gains)
        behind_random[family] = M_.stat(base_diffs)
        ahead_other[family] = M_.stat(other_diffs)
    assert (fmt(gain["dreieck"], 2), fmt(gain["regulaer4"], 2)) == ("1,02", "0,83")
    assert behind_random["dreieck"]["behind"] == 20 and ahead_other["dreieck"]["ahead"] == 20
    # 4-regulär: mit Zufall nicht trennbar, mit der anderen Regel trennbar vor der besten von 200 Folgen
    assert abs(behind_random["regulaer4"]["mean"]) <= 2 * behind_random["regulaer4"]["se"]
    assert ahead_other["regulaer4"]["mean"] > 2 * ahead_other["regulaer4"]["se"]
    in_readme("auf dem Dreiecksgitter um 1,02 Punkte höher (4-regulär: 0,83)",
              "in 20 von 20 Instanzen vor der besten von 200 Zufallsfolgen")


def test_tabu_aufwand_gegen_20_zufallsfolgen():
    """20 Folgen sind 20 Durchgänge; ein Tabu-Lauf liest je Familie im Mittel 15 bis 21 und prüft 20n mal n Knoten."""
    means = []
    for family in FAMILIES:
        passes = []
        for seed in M_.SEEDS:
            graph = S.large_graph(family, seed)
            run = M.tabu_search(graph, derived_rng(seed, M_.M_RUN + 6), C.TABU_FACTOR * graph.n)
            passes.append(run["reads"] / (2 * graph.m))
        means.append(st.mean(passes))
    assert (round(min(means)), round(max(means))) == (15, 21)
    assert C.TABU_FACTOR * C.LARGE_N * C.LARGE_N == 200_000
    in_readme("der Tabu-Lauf liest je Familie im Mittel 15 bis 21 Durchgänge", "bei n = 100 sind das 200 000 Prüfungen")


def test_seitenwahl_beim_gleichstand_spiegelt_nur_bis_zum_naechsten_gleichstand():
    """Zwei einzelne Kanten a-b und c-d, Folge a, b, c, d: Wird nur beim ersten Gleichstand (a) anders entschieden und danach
    „Seite 0“ gewählt, spiegelt sich b, aber nicht c und d. Die Beträge und der Schnitt bleiben."""
    graph = G.make_graph(4, [(0, 1), (2, 3)])

    def run(first_side):
        sides, amounts = [-1] * 4, []
        for v in range(4):
            c0, c1 = M.count_set_neighbours(graph, sides, v)
            sides[v] = first_side if v == 0 else (1 if c0 > c1 else 0)
            amounts.append(abs(c0 - c1))
        return sides, amounts, M.cut_value(graph, sides)

    a, b = run(0), run(1)
    assert a[0] == [0, 1, 0, 1] and b[0] == [1, 0, 0, 1]
    assert a[1] == b[1] and a[2] == b[2] == 2
    for text in (README, APP):
        assert "spiegelt alle späteren" not in text
        assert "bis zum nächsten Gleichstand" in text


def test_140_instanzen_satz_in_der_app():
    assert all(DATA["maxcut"][k]["compare"]["tabu"]["ahead"] == 0 for k in FAMILIES)
    assert "lag in keiner der 140 gemessenen Instanzen hinter dem Mittel der adaptiven Läufe" in APP


# --------------------------------------------------------------------------- kleiner Raum
def test_raum_gegen_freie_wuerfe_und_verfahren_ueber_alle_zellen():
    cells = DATA["raum"]["cells"].values()
    gaps = [c["space_minus_free"]["mean"] for c in cells]
    assert (fmt(min(gaps), 2), fmt(max(gaps), 2)) == ("0,13", "1,30")
    ahead = sorted(c["space_minus_free"]["ahead"] for c in cells)
    assert ahead == [16, 16, 19, 19, 19, 20, 20, 20]
    assert all(c["derand_ahead_of_space"] == 20 for c in cells)      # die Zellen selbst stehen wörtlich in der Tabelle


def test_natuerliche_nummerierung_ueber_allen_gemischten_auf_allen_netzen():
    nets = DATA["raum"]["nets"]
    assert len(nets) == 8 and all(v["natural"] > v["shuffled_max"] for v in nets.values())
    assert max(abs(v["shuffled_mean"] - v["free"]) for v in nets.values()) < 2
    assert nets["Torus 10x10"]["natural"] < nets["Torus 10x10"]["random_order"]
    in_readme("Auf allen 8 Netzen liegt die natürliche Nummerierung über der besten der 100 gemischten",
              f"Pfad 63: {fmt(nets['Pfad 63']['shuffled_mean'])} gegen {fmt(nets['Pfad 63']['free'])} %",
              f"Torus 10 × 10: {fmt(nets['Torus 10x10']['natural'])} gegen {fmt(nets['Torus 10x10']['random_order'])} %")


def test_torus_in_schlangenlinie_nummeriert_ein_punkt_schneidet_alles():
    """Die Werte „der Reihe nach“ hängen an der zeilenweisen Nummerierung: In Schlangenlinie schneidet ein Punkt alle Kanten."""
    graph = G.torus(10, 10)
    snake = [r * 10 + (c if r % 2 == 0 else 9 - c) for r in range(10) for c in range(10)]
    assert int(Sp.space_values(graph, snake).max()) == graph.m == 200
    assert int(Sp.space_values(graph, range(graph.n)).max()) == 160          # zeilenweise: 80,0 %
    in_readme("In Schlangenlinie nummeriert (jede zweite Zeile rückwärts) schneidet auf dem Torus 10 × 10 ein Punkt alle 200 Kanten")


# --------------------------------------------------------------------------- Löschen
def test_derandomisiert_in_zufallsfolge_hinter_der_gier_in_jeder_zelle_unter_beiden_gierregeln():
    for key in R.VARIANTS:
        for reference in ("gier", "gier_nr"):
            ahead, _, high = R.variant_range(DATA, key, reference)
            assert ahead == 0 and high < 0, (key, reference)
    assert "In Zufallsfolge lag die derandomisierte Menge auf den gemessenen Zufallsfamilien im Mittel hinter der Mindestgrad-Gier." in APP


def test_nehmen_und_auffuellen_spannen():
    cells = DATA["loeschen"]["cells"].values()
    take = [c["zufall_nehmen"] - c["zufall"] for c in cells]
    fill = [c["zufall_fill"] - c["zufall"] for c in cells]
    in_readme(f"um {fmt(min(take), 2)} bis +{fmt(max(take), 2)} Knoten", f"je Zellmittel {fmt(min(fill))} bis {fmt(max(fill))} Knoten")


def test_zusage_und_caro_wei_in_den_zellen():
    for c in DATA["loeschen"]["cells"].values():
        assert c["promise"] <= c["caro_wei"] <= c["gier"]
        assert all(c[k] >= c["promise"] for k in ("zufall", "zufall_nehmen", "grad", "last"))


def test_schwelle_zaehlungen_und_abweichende_graphen():
    threshold = DATA["loeschen"]["threshold"]
    for tie, expected in (("streng", (289, 288)), ("nehmen", (349, 348))):
        cells = threshold[tie]
        assert (sum(c["same"] for c in cells.values()), sum(c["same_numbers"] for c in cells.values())) == expected
        assert all(c["same"] == c["never"] and c["same_numbers"] == c["never_numbers"] for c in cells.values())
        assert sum(30 - c["never"] for k, c in cells.items() if k.endswith("geometrisch")) == 11
    strict = threshold["streng"]
    for size in C.DELETE_SIZES:
        assert strict[f"{size}/regulaer3"]["never"] == 0 and strict[f"{size}/regulaer3"]["refused"] == 1.0
    assert strict["60/regulaer3"]["diff"] > 0 > strict["60/regulaer3"]["diff_numbers"]
    others = [c for k, c in threshold["nehmen"].items() if not k.endswith("geometrisch")]
    assert all(c["never"] == 30 for c in others)
    assert 289 / 360 > 0.5 and 349 / 360 > 0.5
    assert (fmt_signed(strict["60/regulaer3"]["diff"], 2), fmt_signed(strict["60/regulaer3"]["diff_numbers"], 2)) == ("+0,30", "-0,17")
    in_readme("alle 60 3-regulären Graphen", "und 11 geometrische",
              "bei +0,30 Knoten mit Zufallszahlen und bei -0,17 mit „kleinster Nummer“")


def test_vorzeichen_auf_3_regulaer_ist_nicht_stabil():
    """Dieselben 30 Graphen (3-regulär, n = 60), 200 neue Ziehungen der Vorrangzahlen: Das Zellmittel liegt auf beiden Seiten von 0."""
    graphs = [(seed, S.deletion_graph("regulaer3", 60, 0, seed)[0]) for seed in M_.DEL_SEEDS]
    means = []
    for draw in range(200):
        diffs = []
        for seed, graph in graphs:
            ranks = permutation(graph.n, derived_rng(seed, 7100, draw))
            diffs.append(len(D.derandomize_min_degree(graph, ranks, "streng").chosen) - len(D.min_degree_greedy(graph, ranks)))
        means.append(sum(diffs) / len(diffs))
    assert (fmt_signed(min(means), 2), fmt_signed(max(means), 2)) == ("-0,50", "+0,47")
    assert (sum(x > 1e-9 for x in means), sum(x < -1e-9 for x in means)) == (100, 92)
    in_readme("zwischen -0,50 und +0,47, 100-mal über und 92-mal unter 0")
    assert "hängt an der Vorrangregel" not in README


def test_beweisgroesse_gegen_menge():
    z = DATA["zuege"].values()
    assert (fmt(min(c["proof"] for c in z)), fmt(max(c["proof"] for c in z))) == ("40,4", "52,8")
    for c in z:
        assert c["konflikte"] < c["proof"] and c["kante"] < c["proof"]


def test_falle_tabelle_saetze():
    t = DATA["falle"]["table"]
    for key in ("gier", "gier_best100", "mindest", "blockweise", "tausch"):
        assert t[key]["min"] == t[key]["max"] == 17
    assert t["suche"]["optimum"] == t["suche"]["count"] == 30 and t["suche_stoerungen"]["max"] == 7
    in_readme(f"brauchte im Median {fmt(t['suche_stoerungen']['median'], 0)}, höchstens 7 Störungen")


def test_mindestgrad_folge_restgrad_hoechstens_11_unter_der_schranke():
    """Begründung der 17: Der kleinste Restgrad ist in jedem Schritt höchstens 11 und damit unter 2m/n = 469/33."""
    base, _ = G.block_chain(6, 16)
    for i in range(30):
        graph = G.relabel(base, permutation(base.n, derived_rng(961, i)))
        alive = set(range(graph.n))
        ranks = permutation(graph.n, derived_rng(962, i))
        while alive:
            rest = {v: sum(u in alive for u in graph.adj[v]) for v in alive}
            v = min(alive, key=lambda x: (rest[x], ranks[x]))
            assert rest[v] <= 11 < 2 * graph.m / graph.n
            alive -= {v, *graph.adj[v]}


def test_gier_auf_der_blockkette_ein_knoten_je_clique():
    """Begründung der 17: Randcliquen Grad 11, unabhängige Blöcke 12; die Gier nimmt je Clique einen Knoten, sonst keinen."""
    base, blocks = G.block_chain(6, 16)
    assert {base.degree(v) for v in blocks[0] + blocks[-1]} == {11}
    assert {base.degree(v) for block in blocks[1::2] for v in block} == {12}
    for i in range(30):
        numbers = permutation(base.n, derived_rng(961, i))
        graph = G.relabel(base, numbers)
        chosen = set(D.min_degree_greedy(graph, permutation(graph.n, derived_rng(962, i))))
        assert [sum(numbers[v] in chosen for v in block) for block in blocks] == [1 if k % 2 == 0 else 0 for k in range(33)]
    assert len(blocks[0::2]) == 17


def test_kontrolle_ohne_schaetzer_feste_gradschwelle_entgeht_der_falle():
    """Dieselben 300 Zufallsfolgen wie `zufall300`: erst nur Knoten mit Grad unter 2m/n (ganzer Graph) nehmen, dann auffüllen."""
    base, _ = G.block_chain(C.CHAIN_BLOCK, C.CHAIN_LINKS)
    sizes = []
    for i in range(300):
        order = permutation(base.n, derived_rng(M_.M_RUN + 67, i))
        first = D.greedy_in_order(base, [v for v in order if base.degree(v) * base.n < 2 * base.m])
        sizes.append(len(D.greedy_in_order(base, order, first)))
    assert (st.median(sizes), fmt(st.mean(sizes)), min(sizes), max(sizes), sizes.count(96)) == (91, "90,9", 86, 96, 76)
    derand = DATA["falle"]["table"]["zufall300"]
    assert (derand["median"], fmt(derand["mean"]), derand["optimum"]) == (91, "89,8", 69)
    in_readme("Median 91, Mittel 90,9, 86 bis 96, 96 in 76 von 300 Läufen", "(derandomisiert, Zeile oben: Median 91, Mittel 89,8, 69 von 300)")
    # der App-Satz „auch eine einfache Gier in anderer Reihenfolge kann ihr entgehen“: schlichte Gier nach Grad
    assert DATA["falle"]["table"]["gier_sortiert"]["min"] == 86


def test_zerbrechlichkeit_satz_in_app_und_readme():
    f = DATA["falle"]["fragile"]
    assert f["0"]["gier"]["median"] == 17 and f["0.5"]["gier"]["median"] > 77
    assert DATA["falle"]["instances"] == 300


def test_ein_wurf_gegen_ein_verfahren():
    w = DATA["wurf"]
    assert all(v["instances"] == 210 for v in w.values())
    assert all(0.99 < v["variance_ratio"] < 1.01 for v in w.values())
    assert w["200"]["reached"] == {"100": 0, "1000": 0, "10000": 0}
    # Torus und Dreiecksgitter: je Größe derselbe Graph, nur neu nummeriert
    for family in ("torus", "dreieck"):
        for n in M_.WURF_SIZES:
            shapes = {(g.n, g.m, tuple(sorted(g.degree(v) for v in range(g.n))))
                      for g in (M_.wurf_graph(family, n, seed) for seed in M_.DEL_SEEDS)}
            assert len(shapes) == 1
    in_readme("je 30 Instanzen je Größe (bei Torus und Dreiecksgitter derselbe Graph, neu nummeriert)")


def test_spanne_setzung_vier_punkte():
    s = DATA["spanne"]
    assert s["dicht"]["within4"] == 60 and s["grad10"]["within4"] == 0 and s["dreieck"]["within4"] == 57


def test_keine_alten_zahlen_aus_einer_messung_ausserhalb_des_repos():
    assert "alt → neu" not in README and "Erwartung vor dem Bau" not in README


# --------------------------------------------------------------------------- Zahlen der App, die aus dem Code kommen
def test_zahlen_im_app_text_aus_den_konstanten():
    graph, blocks = G.block_chain(C.CHAIN_BLOCK, C.CHAIN_LINKS)
    assert len(blocks) == 33 and graph.n == 198 and "33 Blöcke zu 6 Knoten" in APP
    assert C.CHAIN_OPTIMUM == G.block_chain_optimum(6, 16) == 96
    assert C.LARGE_N == 100 and G.torus(9, 11).n == 99
    assert "0,878" in APP                                     # Goemans-Williamson: 0,87856 (Literaturwert, siehe Demo Kegel-MaxCut)


def test_caro_wei_und_loeschmethode_aussage_im_formelteil():
    assert "die Mindestgrad-Gier erreicht sie" in APP
    graph = G.gnp(40, 0.1, derived_rng(5, 5))
    chosen = D.min_degree_greedy(graph, list(range(40)))
    assert len(chosen) >= sum(1 / (graph.degree(v) + 1) for v in range(40)) - 1e-9


# --------------------------------------------------------------------------- Messreihen neu gerechnet (Stichprobe bzw. ganz)
def assert_same(old, new):
    problems = M_.differences(old, new)
    assert not problems, problems[:5]


def _json(value):
    import json
    return json.loads(json.dumps(value))


@pytest.mark.parametrize("name", ["falle", "raum", "loeschen", "zuege", "wurf"])
def test_ganze_messreihe_neu_gerechnet(name):
    assert_same(DATA[name], _json(M_.SECTIONS[name]()))


@pytest.mark.parametrize("name,families", [("maxcut", ("torus10", "grad4")), ("gleichstand", ("regulaer4", "dreieck")),
                                           ("aufwand", ("grad4",)), ("spanne", ("dicht", "dreieck"))])
def test_messreihe_als_stichprobe_neu_gerechnet(name, families):
    new = _json(M_.SECTIONS[name](families=families))
    assert_same({k: DATA[name][k] for k in families}, new)


def test_check_modus_erkennt_abweichungen():
    assert M_.differences({"a": 1.0}, {"a": 1.0000000001}) == []
    assert M_.differences({"a": 1.0}, {"a": 1.01})
    assert M_.differences({"a": 1}, {"a": 2}) and M_.differences({"a": 1}, {"b": 1})


def test_readme_testzahl_platzhalter_ersetzt():
    assert not re.search(r"TESTZAHL|LAUFZEIT|TODO", README)
