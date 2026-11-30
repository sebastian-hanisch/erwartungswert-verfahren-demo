"""Tabellenzeilen der README aus den eingefrorenen Messreihen. `test_claims.py` verlangt jede Zeile wörtlich in der README.

Aufruf zum Nachziehen: python tests/readme_rows.py  (gibt alle Tabellen aus)."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import ewv_constants as C  # noqa: E402
from ewv_texte import fmt, fmt_int, fmt_signed  # noqa: E402

FAMILIES_D = {"grad3": "Grad 3", "grad6": "Grad 6", "grad12": "Grad 12", "regulaer3": "3-regulär", "geometrisch": "geometrisch",
              "schief": "schiefe Grade"}
SHORT = {"grad4": "Grad 4", "grad10": "Grad 10", "dicht": "dicht", "regulaer4": "4-regulär", "torus10": "Torus 10 × 10",
         "torus9x11": "Torus 9 × 11", "dreieck": "Dreiecksgitter"}
NETS = {"Pfad 63": "Pfad 63", "Pfad 100": "Pfad 100", "Gitter 8x8": "Gitter 8 × 8", "Gitter 10x10": "Gitter 10 × 10",
        "Torus 8x8": "Torus 8 × 8", "Torus 10x10": "Torus 10 × 10", "Wuerfel Q6": "Würfel Q6", "K32,32": "K₃₂,₃₂"}


def data():
    return json.loads((ROOT / "ewv_messungen.json").read_text(encoding="utf-8"))


def row(*cells):
    return "| " + " | ".join(str(c) for c in cells) + " |"


def counts(entry):
    return f"{entry['ahead']}/{entry['equal']}/{entry['behind']}"


def diff(entry, digits=2):
    return f"{fmt_signed(entry['mean'], digits)} ± {fmt(entry['se'], digits)}"


def orders(d):
    out = []
    for key, name in SHORT.items():
        m = d["maxcut"][key]["means"]
        out.append(row(name, *(fmt(m[k]) for k in ("zufall", "best20", "best200", "grad", "breite", "adaptiv", "ls1", "ls20", "tabu"))))
    return out


def order_counts(d):
    out = []
    for key, name in SHORT.items():
        c = d["maxcut"][key]["compare"]
        out.append(row(name, counts(c["zufall"]), counts(c["ls1"]), f"{diff(c['ls20'])} ({counts(c['ls20'])})",
                       f"{diff(c['best200'])} ({counts(c['best200'])})", counts(c["tabu"])))
    return out


def effort(d):
    out = []
    for key in ("grad4", "grad10", "dicht"):
        m = d["aufwand"][key]["means"]
        c = d["aufwand"][key]["compare"]
        out.append(row(SHORT[key], fmt(m["adaptiv"], 2), f"{fmt(m['nachbessern'], 2)} ({fmt(m['flips'])})",
                       f"{fmt(m['tabu100'], 2)} ({fmt(m['tabu100_passes'])})", fmt(m["tabu200"], 2),
                       f"{fmt(m['tabu2000'], 2)} ({fmt(m['tabu2000_passes'])})",
                       f"{diff(c['tabu100_vs_adaptiv'])} ({counts(c['tabu100_vs_adaptiv'])})",
                       counts(c["tabu200_vs_nachbessern"])))
    return out


def ties(d):
    out = []
    for key, name in SHORT.items():
        m = d["gleichstand"][key]["means"]
        c = d["gleichstand"][key]["compare"]
        out.append(row(name, fmt(m["null"], 2), fmt(m["zufall"], 2), fmt(m["kleiner"], 2), fmt(m["ls"], 2),
                       diff(c["null_vs_zufall"]), diff(c["null_vs_ls"]), diff(c["zufall_vs_ls"])))
    return out


def node_ties(d):
    out = []
    for key, name in SHORT.items():
        m = d["maxcut"][key]["means"]
        out.append(row(name, f"{fmt(m['adaptiv'], 2)} / {fmt(m['adaptiv_nr'], 2)}", f"{fmt(m['breite'], 2)} / {fmt(m['breite_nr'], 2)}",
                       f"{fmt(m['grad'], 2)} / {fmt(m['grad_nr'], 2)}"))
    return out


def throws(d):
    out = []
    for n in ("20", "60", "200"):
        w = d["wurf"][n]
        out.append(row(f"≈ {n}", w["instances"], f"{fmt(w['share_at_least_half'])} %", fmt(w["variance_ratio"], 3),
                       f"{w['reached']['100']} / {w['reached']['1000']} / {w['reached']['10000']}"))
    return out


def spread(d):
    return [row(SHORT[k], f"{fmt(v['min'])} bis {fmt(v['max'])}", f"{v['within4']} von {v['count']}") for k, v in
            ((k, d["spanne"][k]) for k in SHORT)]


def space_cells(d):
    out = []
    for n in (20, 60, 100, 200):
        for degree in (4, 10):
            c = d["raum"]["cells"][f"{n}/{degree}"]
            m = c["means"]
            out.append(row(n, degree, c["points"], fmt(m["space"]), fmt(m["free"]), fmt(m["derand"]),
                           f"{diff(c['space_minus_free'])} ({c['space_minus_free']['ahead']} von 20 vorn)",
                           f"{c['derand_ahead_of_space']} von 20"))
    return out


def nets(d):
    out = []
    for key, name in NETS.items():
        v = d["raum"]["nets"][key]
        out.append(row(name, v["points"], fmt(v["natural"]), f"{fmt(v['shuffled_mean'])} (≤ {fmt(v['shuffled_max'])})",
                       fmt(v["free"]), fmt(v["random_order"])))
    return out


VARIANTS = {"zufall": "derandomisiert, Zufallsfolge, streng", "zufall_fill": "… mit Auffüllen",
            "zufall_nehmen": "derandomisiert, Zufallsfolge, „nehmen“", "grad": "derandomisiert, einmal nach Grad, streng",
            "grad_fill": "… mit Auffüllen", "last": "derandomisiert, kleinste Nachbarsumme zuerst, streng",
            "last_fill": "… mit Auffüllen", "zufallsgier": "Zufallsgier", "gier_sortiert": "Gier in einmal sortierter Gradfolge"}


def variant_range(d, key, reference="gier"):
    gaps = [c[key] - c[reference] for c in d["loeschen"]["cells"].values()]
    return sum(g > 1e-9 for g in gaps), min(gaps), max(gaps)


def deletion(d):
    out = []
    for key, name in VARIANTS.items():
        ahead, low, high = variant_range(d, key)
        ahead_nr, low_nr, high_nr = variant_range(d, key, "gier_nr")
        out.append(row(name, f"{ahead} von 12", f"{fmt_signed(low)} bis {fmt_signed(high)}",
                       f"{ahead_nr} von 12", f"{fmt_signed(low_nr)} bis {fmt_signed(high_nr)}"))
    return out


def deletion_cells(d):
    out = []
    for size in C.DELETE_SIZES:
        for key, name in FAMILIES_D.items():
            c = d["loeschen"]["cells"][f"{size}/{key}"]
            out.append(row(f"{name}, n = {size}", fmt(c["promise"]), fmt(c["zufall"]), fmt(c["gier"]), fmt(c["zufallsgier"])))
    return out


def threshold(d):
    out = []
    for tie, name in (("streng", "streng"), ("nehmen", "nehmen")):
        cells = d["loeschen"]["threshold"][tie].values()
        for suffix, label in (("", "Zufallszahlen"), ("_numbers", "kleinste Nummer")):
            same = sum(c["same" + suffix] for c in cells)
            never = sum(c["never" + suffix] for c in cells)
            gaps = [c["diff" + suffix] for c in cells]
            out.append(row(name, label, f"{same} von 360", f"{never} von 360",
                           f"{fmt_signed(min(gaps), 2)} bis {fmt_signed(max(gaps), 2)}"))
    return out


def draws(d):
    out = []
    for size in C.DELETE_SIZES:
        for key, name in FAMILIES_D.items():
            z = d["zuege"][f"{size}/{key}"]
            out.append(row(f"{name}, n = {size}", f"{fmt(z['proof'])} %", f"{fmt(z['kante'])} %", f"{fmt(z['konflikte'])} %"))
    return out


TRAP = {"gier": "Mindestgrad-Gier", "gier_best100": "Mindestgrad-Gier, beste von 100", "mindest": "derandomisiert, kleinster Restgrad zuerst",
        "blockweise": "derandomisiert, Nummernfolge blockweise", "grad": "derandomisiert, einmal nach Grad",
        "gier_sortiert": "schlichte Gier in derselben Gradfolge", "zufall300": "derandomisiert, Zufallsfolge",
        "zufallsgier": "Zufallsgier, ein Lauf", "zufallsgier_best100": "Zufallsgier, bester von 100",
        "tausch": "(1,2)-Tausch ab der Mindestgrad-Gier", "suche": "iterierte (1,2)-Suche mit Störung ab derselben Lösung"}


def trap(d):
    out = []
    for key, name in TRAP.items():
        v = d["falle"]["table"][key]
        out.append(row(name, v["count"], fmt(v["mean"]), fmt(v["median"], 0), f"{v['min']} bis {v['max']}", f"{v['optimum']} von {v['count']}"))
    return out


def fragile(d):
    out = []
    for eps in ("0", "0.5", "1", "2", "5", "10", "20"):
        e = d["falle"]["fragile"][eps]
        cells = [f"{eps.replace('.', ',')} %", fmt(e["struck_mean"])]
        for key in ("gier", "zufall"):
            v = e[key]
            cells.append(f"{fmt(v['median'], 1 if v['median'] % 1 else 0)}; {v['min']} bis {v['max']}; {v['ge90']}")
        out.append(row(*cells))
    return out


TABLES = {"Reihenfolgen": orders, "Zaehlungen": order_counts, "Aufwand": effort, "Seitenregel": ties, "Knotenwahl": node_ties,
          "Wuerfe": throws, "Spanne": spread, "Raum Zufall": space_cells, "Raum Netze": nets, "Loeschen Zellen": deletion_cells,
          "Loeschen Varianten": deletion, "Schwelle": threshold, "Zuege": draws, "Falle": trap, "Zerbrechlich": fragile}


if __name__ == "__main__":
    d = data()
    for name, make in TABLES.items():
        print(f"== {name}")
        print("\n".join(make(d)))
    print(fmt_int(10000))
