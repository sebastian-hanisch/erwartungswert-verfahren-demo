"""Verdikte an von Hand gesetzten Werten (jeder Zweig, jede Schwelle, jede Gleichheit) und danach über das Reglerraster:
Jede Aussage muss zu den berechneten Größen passen."""

import itertools
import re
from fractions import Fraction as F

import pytest

import ewv_constants as C
import ewv_evaluation as E


# --------------------------------------------------------------------------- Treppe
DIST = {2: F(1, 4), 3: F(3, 4)}


def test_treppe_bestes_schlechtestes_und_dazwischen():
    kind, text = E.verdict_stairs(3, 3, DIST, 3, "null", False)
    assert kind == "success" and "**3 von 3 Kanten**" in text and "mindestens 1,5" in text
    assert "Mehr geht mit keiner Reihenfolge (75,0 % der Reihenfolgen kommen auf 3)" in text and "größte Schnitt" in text
    kind, text = E.verdict_stairs(2, 3, DIST, 3, "null", False)
    assert kind == "warning" and "Weniger geht mit keiner Reihenfolge; möglich sind bis zu 3 (75,0 %" in text
    kind, text = E.verdict_stairs(9, 12, {8: F(1, 4), 9: F(1, 4), 12: F(1, 2)}, 12, "zufall", True)
    assert kind == "info" and "In diesem Lauf" in text and "Je nach Reihenfolge sind 8 bis 12 möglich" in text


def test_treppe_alle_gleich_leer_unter_zusage_und_anderer_groesster_schnitt():
    kind, text = E.verdict_stairs(4, 5, {4: F(1)}, 4, "null", False)
    assert kind == "info" and "Jede Reihenfolge ergibt hier genau 4" in text
    assert "Jede Reihenfolge mit jeder Wahl" in E.verdict_stairs(4, 5, {4: F(1)}, 4, "zufall", False)[1]
    assert "wäre 5" in E.verdict_stairs(4, 6, {3: F(1, 2), 4: F(1, 2)}, 5, "null", False)[1]
    assert E.verdict_stairs(1, 3, DIST, 3, "null", False)[0] == "error"
    assert E.verdict_stairs(0, 0, {0: F(1)}, 0, "null", False)[0] == "info"


# --------------------------------------------------------------------------- Würfe
def test_wuerfe_unter_gleich_darueber():
    kind, text = E.verdict_throws(120, 160, 100, 200)
    assert kind == "success" and "der beste von 100 Würfen 40 Kanten unter einem Durchgang" in text
    assert "30,0 Punkte über der Hälfte" in text
    assert "eine Kante unter" in E.verdict_throws(159, 160, 100, 200)[1]
    kind, text = E.verdict_throws(160, 160, 10000, 200)
    assert kind == "info" and "zieht" in text and "mit 10 000 Auswertungen gegen einen Durchgang" in text
    kind, text = E.verdict_throws(161, 160, 10, 200)
    assert kind == "warning" and "liegt der beste von 10 Würfen vorn" in text
    assert "0,0 Punkte über" in E.verdict_throws(99, 100, 1, 200)[1]


# --------------------------------------------------------------------------- Reihenfolge: sieben Fälle, alle Gleichheiten
def values(chosen, ls1, ls20, tabu, other=None, m=200):
    other = chosen if other is None else other
    return {k: F(v) for k, v in {"zufall": other, "grad": other, "breite": other, "adaptiv": chosen,
                                 "ls1": ls1, "ls20": ls20, "tabu": tabu}.items()}


def case(chosen, ls1, ls20, tabu, bipartite=False, connected=False, other=None, m=200):
    return E.verdict_order(values(chosen, ls1, ls20, tabu, other, m), m, "adaptiv", bipartite, connected, 15.4)


def test_fall_1_spanne_genau_4_punkte_und_knapp_darueber():
    kind, text = case(108, 100, 104, 108, other=100)             # Spanne 8 von 200 = genau 4 Punkte
    assert kind == "info" and "höchstens 4,0 Punkte auseinander" in text
    assert text.startswith("Die sieben beschrifteten Werte (ohne die grauen Einzelfolgen)")    # die grauen Punkte reichen oft weiter
    kind, text = case(109, 100, 104, 109, other=100)             # 4,5 Punkte
    assert "höchstens" not in text
    assert "höchstens 2,1" in case(F(1041, 10), 100, 102, 104, other=100)[1]   # 2,05 wird aufgerundet, nie ab


def test_fall_1_geht_vor_dem_satz_vom_zweiteilbaren_graphen():
    assert "höchstens" in case(200, 196, 198, 200, bipartite=True, connected=True)[1]


def test_fall_2_nur_mit_beiden_bedingungen_und_allen_kanten():
    kind, text = case(200, 150, 170, 200, bipartite=True, connected=True)
    assert kind == "success" and "Alle Kanten" in text and "gesetzten Nachbarn" in text
    assert "Alle Kanten" not in case(200, 150, 170, 200, bipartite=True, connected=False)[1]
    assert "Alle Kanten" not in case(200, 150, 170, 200, bipartite=False, connected=True)[1]
    assert "Alle Kanten" not in case(190, 150, 170, 200, bipartite=True, connected=True)[1]


def test_faelle_3_bis_7_und_alle_gleichheiten():
    assert "Unter einem Lauf der Lokalsuche im Mittel" in case(149, 150, 170, 190)[1]
    for chosen in (150, 160, 170):                              # W = LS1 und W = LS20 gehören zum Fall 4
        text = case(chosen, 150, 170, 190)[1]
        assert "Mindestens so gut wie ein Lauf" in text and "nicht besser als der beste von 20" in text
    text = case(171, 150, 170, 190)[1]
    assert "Über beiden Werten der Lokalsuche, unter dem Tabu-Lauf (15 Durchgänge" in text and "alle Knoten geprüft" in text
    assert "gleich viele Kanten wie der Tabu-Lauf" in case(190, 150, 170, 190)[1]
    kind, text = case(191, 150, 170, 190)
    assert kind == "success" and "vor allen gezeigten Verfahren der Suche" in text
    # W > T, aber W <= LS20 bleibt Fall 4
    assert "nicht besser als der beste" in case(170, 150, 175, 160)[1]


def test_fall_3_bis_7_mit_gebrochenen_mittelwerten_exakt():
    assert "Unter einem Lauf" in case(F(2999, 20), 150, 170, 190)[1]
    assert "Mindestens so gut" in case(F(3000, 20), 150, 170, 190)[1]


def test_reihenfolge_nennt_die_gewaehlte_folge():
    v = values(171, 150, 170, 190, other=120)
    v["breite"] = F(130)
    assert E.verdict_order(v, 200, "breite", False, False, 15.0)[1].startswith("**Breitensuche:** Unter einem Lauf")


def test_spanne_zaehlt_alle_sieben_werte():
    v = values(100, 100, 100, 100)
    v["tabu"] = F(110)
    assert E.spread_points(v, 200) == 5


# --------------------------------------------------------------------------- Gleichstandsregel
def test_gleichstand_zufallsfolge_drei_faelle_und_grenze():
    assert "„Seite 0“ liegt im Mittel vorn" in E.verdict_tie("zufall", 1.0, 0.4, F(0))[1]
    assert "„Zufall“ liegt im Mittel vorn" in E.verdict_tie("grad", -1.0, 0.4, F(0))[1]
    assert "nicht trennbar" in E.verdict_tie("breite", 0.8, 0.4, F(0))[1]         # genau 2 Standardfehler
    assert "nicht trennbar" in E.verdict_tie("zufall", 0.0, 0.0, F(0))[1]
    assert "+0,81 ± 0,40 Punkte" in E.verdict_tie("zufall", 0.81, 0.4, F(0))[1]


def test_gleichstand_bei_adaptiv_ist_null_und_sonst_ein_fehler():
    kind, text = E.verdict_tie("adaptiv", 5.0, 0.1, F(0))
    assert kind == "info" and "ändert die Seitenregel an der Zahl der geschnittenen Kanten nichts" in text and "±0 Punkte" in text
    assert "keinen späteren Betrag" in text and "Spiegel" not in text
    kind, text = E.verdict_tie("adaptiv", 5.0, 0.1, F(1, 2))
    assert kind == "error" and "+0,5" in text


def test_gepaarte_differenz_von_hand():
    mean, se = E.paired_difference([3, 5, 4, 4], [2, 4, 4, 2], 10)   # Differenzen 1, 1, 0, 2 Kanten
    assert mean == pytest.approx(10.0)
    assert se == pytest.approx((200 / 3) ** 0.5 / 2)


# --------------------------------------------------------------------------- Kernfragen
def test_zusage_halten_und_verletzt():
    kind, text = E.verdict_promise(2, 3, {"adaptiv": 150, "Breitensuche": 140}, 200)
    assert kind == "success" and "**2 von 3**" in text and "(Breitensuche) schneidet **140 von 200**" in text
    assert E.verdict_promise(1, 3, {"adaptiv": 150}, 200)[0] == "error"
    assert E.verdict_promise(2, 3, {"adaptiv": 99}, 200)[0] == "error"
    assert E.verdict_promise(2, 4, {"adaptiv": 100}, 200)[0] == "success"       # genau m/2 zählt


def test_offen_spanne_und_ohne_spanne():
    text = E.verdict_open([140, 160, 150], 200)[1]
    assert "zwischen **140 und 160** von 200" in text and "(70,0 % bis 80,0 %)" in text and "nur 100" in text
    assert "alle 3 Zufallsfolgen 150 von 200" in E.verdict_open([150] * 3, 200)[1]


def test_offen_nennt_die_spanne_nicht_als_obergrenze():
    """Die Spanne der Zufallsfolgen ist keine Obergrenze; sind schon alle Kanten geschnitten, gibt es nichts darüber."""
    for cuts in ([140, 160], [150, 150]):
        assert E.verdict_open(cuts, 200)[1].endswith("Gezielt gewählte Reihenfolgen können darüber liegen.")
    for cuts in ([140, 200], [200, 200]):
        assert "darüber liegen" not in E.verdict_open(cuts, 200)[1]
    r = E.analyse_large("torus10", "zufall", "null", 1)             # Gegenprobe: es kommt wirklich vor
    assert r.singles["adaptiv"] > max(r.random_cuts)


# --------------------------------------------------------------------------- Raum
def space(best=126, free=F(1209, 10), adaptive=164, compare=127, structured=False, mean_ok=True):
    return E.verdict_space(128, mean_ok, best, free, adaptive, compare, structured)


def test_raum_mittel_immer_zuerst_und_fehlerfall():
    assert space()[1].startswith("Das Mittel über alle 128 Punkte ist genau m/2. Also schneidet mindestens einer")
    assert space(mean_ok=False)[0] == "error"


def test_raum_ausrichtung_nur_bei_struktur_sonst_glueck():
    kind, text = space(best=130, compare=129, structured=True)
    assert kind == "warning" and "Die Nummern passen zur Struktur" in text and "Ausrichtung" in text
    kind, text = space(best=130, compare=129, structured=False)
    assert kind == "info" and "Glück der Ziehung" in text and "passen zur Struktur" not in text
    assert "Vergleichsnummerierungen" not in space(best=129, compare=129, structured=True)[1]    # gleich ist nicht darüber


def test_raum_gegen_freie_wuerfe():
    assert "höchstens 1 Kante auseinander" in space(best=121, free=F(120))[1]
    assert "höchstens 1 Kante auseinander" in space(best=119, free=F(120))[1]
    assert "liegt vor dem besten von 128 freien Würfen" in space(best=122, free=F(120))[1]
    assert "128 freien Würfen (im Mittel 120,0) liegt vor dem besten Punkt" in space(best=118, free=F(120))[1]


def test_raum_gegen_adaptiv():
    assert "Der beste Punkt liegt darüber" in space(best=165, compare=170, adaptive=164)[1]
    assert "gleich viele Kanten" in space(best=164, compare=170, adaptive=164)[1]
    assert "bleibt darunter" in space(best=163, compare=170, adaptive=164)[1]


# --------------------------------------------------------------------------- Löschen und Falle
def test_loeschen_vier_faelle():
    assert "Die Schwelle hat nie abgelehnt" in E.verdict_deletion("mindest", 0, 17, 17, True)[1]
    assert "nie abgelehnt" not in E.verdict_deletion("mindest", 1, 17, 17, True)[1]
    assert "nie abgelehnt" not in E.verdict_deletion("zufall", 0, 17, 17, True)[1]
    assert E.verdict_deletion("zufall", 0, 15, 17, False) == ("warning", "Auf diesem Graphen ist die Menge der Gier größer: 17 gegen 15 Knoten.")
    assert "dieselbe Auswahl" in E.verdict_deletion("grad", 0, 17, 17, True)[1]
    assert "nicht dieselben Knoten" in E.verdict_deletion("grad", 0, 17, 17, False)[1]
    kind, text = E.verdict_deletion("zufall", 0, 91, 17, False)
    assert kind == "success" and text == "Hier ist die derandomisierte Menge größer: 91 gegen 17 Knoten der Mindestgrad-Gier."
    assert "Folge aus dem Beweis" not in text                      # der Beweis lässt die Reihenfolge frei


def test_falle_ohne_streichung():
    text = E.verdict_trap(0, 91, 17)[1]
    assert text.startswith("Die Falle trifft die Mindestgrad-Gier.") and "nicht allein am Festlegen" in text
    assert "nicht diese Folge" not in text
    assert "Dieselbe Falle" in E.verdict_trap(0, 17, 17)[1]
    assert E.verdict_trap(0, 19, 19)[1].startswith("Dieselbe Falle")        # 19 <= 19,2
    assert E.verdict_trap(0, 20, 19)[1].startswith("Die Falle trifft die Mindestgrad-Gier")
    assert E.verdict_trap(0, 91, 20) is None


def test_falle_mit_streichung_nur_aus_der_gier():
    assert "in diese Falle läuft sie nicht mehr" in E.verdict_trap(7, 10, 77)[1]
    assert "teilweise, die Gier findet 76" in E.verdict_trap(7, 10, 76)[1]
    assert "teilweise" in E.verdict_trap(7, 91, 21)[1]
    assert "wirkt noch, die Gier findet 20" in E.verdict_trap(7, 91, 20)[1]
    for greedy in (20, 50, 90):
        assert "mindestens 96, nicht berechnet" in E.verdict_trap(7, 91, greedy)[1]
    assert E.verdict_trap(1, 91, 90)[1].startswith("Mit einer gestrichenen Kante findet")


# --------------------------------------------------------------------------- Reglerraster: jede Aussage passt zur Rechnung
def test_raster_treppe():
    seen = set()
    for kind, order, tie, seed in itertools.product(C.SMALL_GRAPHS, C.SMALL_ORDERS, C.SMALL_TIES, (1, 2, 3)):
        r = E.analyse_small(kind, 7, 40, order, tie, seed)
        k, text = E.verdict_stairs(r.run.cut, r.graph.m, r.order_dist, r.max_cut, tie, order in ("zufall", "adaptiv"))
        assert k != "error", (kind, order, tie, seed)
        assert 2 * r.run.cut >= r.graph.m
        if r.graph.m == 0:
            continue
        assert max(r.order_dist) == r.max_cut                # eine Folge mit größtem Schnitt gibt es immer
        assert r.run.cut in r.order_dist or order == "adaptiv"
        low, high = min(r.order_dist), max(r.order_dist)
        assert ("Mehr geht mit keiner" in text) == (r.run.cut == high and low < high)
        assert ("Weniger geht mit keiner" in text) == (r.run.cut == low and low < high)
        assert ("Jede Reihenfolge" in text and "ergibt hier genau" in text) == (low == high)
        if order == "ungeschickt" and tie == "null":
            assert r.run.cut == low
        seen.add(k)
    assert seen == {"success", "warning", "info"}


@pytest.mark.parametrize("family", list(C.FAMILIES))
def test_raster_reihenfolge_und_wuerfe(family):
    for seed in (1, 1001):
        for order, tie in itertools.product(C.ORDERS, C.TIES):
            r = E.analyse_large(family, order, tie, seed)
            kind, text = E.verdict_order(r.values, r.m, order, r.bipartite, r.connected, r.passes["tabu"])
            v = r.values
            spread = 100 * (max(v.values()) - min(v.values())) / r.m
            if spread <= 4:
                assert "höchstens" in text
                shown = float(re.search(r"höchstens ([\d,]+) Punkte", text).group(1).replace(",", "."))
                assert shown >= float(spread) - 1e-9
            elif "Alle Kanten" in text:
                assert r.bipartite and r.connected and v[order] == r.m
            elif "Unter einem Lauf" in text:
                assert v[order] < v["ls1"]
            elif "nicht besser" in text:
                assert v["ls1"] <= v[order] <= v["ls20"]
            elif "unter dem Tabu-Lauf" in text:
                assert v["ls20"] < v[order] < v["tabu"]
            elif "gleich viele Kanten wie der Tabu" in text:
                assert v["ls20"] < v[order] == v["tabu"]
            else:
                assert v[order] > v["ls20"] and v[order] > v["tabu"]
            assert all(2 * c >= r.m for c in r.random_cuts) and all(2 * c >= r.m for c in r.singles.values())
            assert r.adaptive_tie_diff == 0
            mean, se = E.paired_difference(r.random_null, r.random_zufall, r.m)
            assert E.verdict_tie(order, mean, se, F(100 * r.adaptive_tie_diff, r.m))[0] == "info"
            for k in (1, 100, 10000):
                w = E.throws(family, k, seed)
                kind, text = E.verdict_throws(int(w.max()), r.one_pass, k, r.m)
                assert ("unter einem Durchgang" in text) == (int(w.max()) < r.one_pass)
                assert ("zieht" in text) == (int(w.max()) == r.one_pass)
                assert ("liegt" in text.split(".")[0]) == (int(w.max()) > r.one_pass)


@pytest.mark.parametrize("net", list(C.NETS))
def test_raster_raum(net):
    for numbering, seed in itertools.product(C.NUMBERINGS, (1, 2, 3)):
        r = E.analyse_space(net, numbering, seed)
        kind, text = E.verdict_space(r.points, r.mean_is_half, r.best, r.free_mean, r.adaptive, max(r.compare_best), r.structured_natural)
        assert kind != "error" and r.mean_is_half and 2 * r.best >= r.graph.m
        assert ("passen zur Struktur" in text) == (r.structured_natural and r.best > max(r.compare_best))
        assert ("Glück der Ziehung" in text) == (not r.structured_natural and r.best > max(r.compare_best))
        if r.best <= max(r.compare_best):
            diff = r.best - r.free_mean
            assert ("höchstens 1 Kante" in text) == (abs(diff) <= 1)
        assert ("liegt darüber" in text) == (r.best > r.adaptive)


@pytest.mark.parametrize("dgraph", list(C.DELETE_GRAPHS))
def test_raster_loeschen(dgraph):
    eps_values = C.EPS_CHOICES if dgraph == "kette" else ("0",)
    for order, tie, eps, fill in itertools.product(C.DELETE_ORDERS, C.DELETE_TIE_LABELS, eps_values, (False, True)):
        r = E.analyse_deletion(dgraph, 60, order, tie, eps, fill, 1)
        assert r.ok
        assert E.D.conflicts(r.graph, r.chosen) == 0 and E.D.independent(r.graph, r.greedy)
        assert len(r.chosen) >= r.promise and r.run.trail[-1] == len(r.run.chosen)
        assert all(b >= a for a, b in zip(r.run.trail, r.run.trail[1:]))
        kind, text = E.verdict_deletion(order, r.run.refused, len(r.chosen), len(r.greedy), r.same_set)
        if order == "mindest" and r.run.refused == 0:
            assert "nie abgelehnt" in text and r.chosen == r.greedy
        else:
            assert ("Menge der Gier größer" in text) == (len(r.chosen) < len(r.greedy))
            assert ("Gleich groß" in text) == (len(r.chosen) == len(r.greedy))
            assert ("derandomisierte Menge größer" in text) == (len(r.chosen) > len(r.greedy))
        if dgraph == "kette":
            trap = E.verdict_trap(r.struck, len(r.chosen), len(r.greedy))
            if r.struck:
                assert trap and "mindestens 96" in trap[1]
            elif trap:
                assert len(r.greedy) <= 19
                assert ("trifft die Mindestgrad-Gier" in trap[1]) == (len(r.chosen) > 19)
