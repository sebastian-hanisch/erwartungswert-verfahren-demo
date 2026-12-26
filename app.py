"""Aus dem Erwartungswert wird ein Verfahren - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Größter Schnitt: Aus der Zusage E[Schnitt] = m/2 eines Wurfs wird durch schrittweises Festlegen mit bedingten Erwartungswerten
ein Verfahren. Die Reihenfolge lässt der Beweis offen. Reiter: kleiner Stichprobenraum und „Erst ziehen, dann löschen“.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import math
from fractions import Fraction

import pandas as pd
import streamlit as st

import ewv_constants as C
import ewv_deletion as D
import ewv_evaluation as E
import ewv_graph as G
import ewv_space as Sp
import ewv_visualization as V
from ewv_layout import dunkles_design, kopf_css
from ewv_pdf_export import build_pdf
from ewv_presets import (
    bounds,
    init_session_state_defaults,
    keep,
    load_permalink_settings,
    randomize_seed,
    seed_widget,
    sidebar_presets,
    sync_query_params,
)
from ewv_scenario import LETTERS
from ewv_texte import fmt, fmt_half, fmt_int, percent

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Aus dem Erwartungswert wird ein Verfahren – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _small(kind, n, density, order, tie, seed):
    return E.analyse_small(kind, n, density, order, tie, seed)


@st.cache_data(show_spinner="Rechne Reihenfolgen, Lokalsuche und Tabu-Suche …")
def _large(family, order, tie, seed):
    return E.analyse_large(family, order, tie, seed)


@st.cache_data(show_spinner=False)
def _throws(family, count, seed):
    return E.throws(family, count, seed)


@st.cache_data(show_spinner=False)
def _space(net, numbering, seed):
    return E.analyse_space(net, numbering, seed)


@st.cache_data(show_spinner=False)
def _deletion(kind, size, order, tie, eps, fill, seed):
    return E.analyse_deletion(kind, size, order, tie, eps, fill, seed)


@st.cache_data(show_spinner=False)
def _measurements():
    return E.load_measurements()


def show_verdict(verdict):
    kind, text = verdict
    getattr(st, kind)(text)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in ewv_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧭 Aus dem Erwartungswert wird ein Verfahren")
st.markdown(
    f"""
Beim **größten Schnitt** bekommt jeder Knoten eines Graphen eine von zwei Seiten; gezählt werden die Kanten zwischen verschiedenen Seiten. Würfelt man jede Seite, schneidet ein Wurf im **Erwartungswert** die Hälfte aller Kanten. Wer die Knoten stattdessen **schrittweise festlegt (derandomisiert)** und den bedingten Erwartungswert dabei nie fallen lässt, bekommt sicher mindestens diese Hälfte. Wie viel darüber herauskommt, kann an der **Reihenfolge** und an der Regel bei Gleichstand hängen; beides lässt der Beweis offen.

*{C.LEITFRAGEN}*

Alle Graphen sind ausgedacht (Zufallsgraphen, Gitter, gebaute Beispiele). Weiter unten: zwei Experimente an großen Graphen, zwei Reiter (kleiner Stichprobenraum, „Erst ziehen, dann löschen“), die **Kernfragen**, **🚧 Wo die Annahmen enden** und **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/muenzwurf-zum-verfahren-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Jeder Punkt eines Netzes bekommt eine von zwei Seiten, und gezählt werden die Linien zwischen verschiedenen Seiten. Würfelt man jede Seite, ist im **Erwartungswert** die Hälfte aller Linien dabei. Ein einzelner Wurf kann darunter liegen.

Wer die Punkte nacheinander auf die Seite setzt, auf der weniger ihrer schon gesetzten Nachbarn sind, erreicht sicher **mindestens die Hälfte**, in jeder Reihenfolge und mit jeder Regel bei Gleichstand. Wie viel darüber herauskommt, legt das nicht fest. Das kann an der Reihenfolge und an der Regel hängen, und manche anderen Verfahren kommen weiter. Alle Netze sind ausgedacht.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/muenzwurf-zum-verfahren-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert das Festlegen", expanded=True):
    st.markdown(
        """
1. **Am Anfang** ist jede Seite offen. Jede Kante wird mit Wahrscheinlichkeit 1/2 geschnitten, der Erwartungswert ist **m/2** (m = Zahl der Kanten).
2. **Bedingter Erwartungswert:** Sind einige Knoten festgelegt, zählt man die geschnittenen Kanten zwischen ihnen voll und jede Kante mit einem offenen Ende halb.
3. **Ein Schritt:** Der nächste Knoten hat c₀ schon gesetzte Nachbarn auf Seite 0 und c₁ auf Seite 1. Er kommt auf die Seite mit **weniger** Nachbarn. Der bedingte Erwartungswert steigt um |c₀ − c₁|/2, also nie nach unten. Bei c₀ = c₁ sind beide Seiten erlaubt.
4. **Am Ende** ist nichts mehr offen, und der Erwartungswert ist der Schnitt selbst: **m/2 plus die Summe aller Stufen**, also mindestens m/2, in jeder Reihenfolge und mit jeder Regel bei Gleichstand.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider. Zum Teilen eines Szenarios einfach die Adresse kopieren.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("🧭 Treppe (kleiner Graph)")
    g_graph = st.selectbox("Graph", list(C.SMALL_GRAPHS), format_func=C.SMALL_GRAPHS.get, key="g_graph")
    if g_graph == "zufall":
        seed_widget("g_n")
        g_n = st.slider("Knoten", *bounds("g_n"), key="g_n")
        keep("g_n")
        seed_widget("g_dichte")
        g_density = st.slider("Dichte (% der Paare)", *bounds("g_dichte"), step=C.DENSITY_STEP, key="g_dichte")
        keep("g_dichte")
    else:
        g_n, g_density = C.SMALL_N_DEFAULT, C.DENSITY_DEFAULT
    g_order = st.radio("Folge", list(C.SMALL_ORDERS), format_func=C.SMALL_ORDERS.get, key="g_folge",
                       help="„ungeschickt“: eine Reihenfolge mit dem kleinsten Ergebnis bei „Seite 0“; beim Pfad a, d, b, c.")
    g_tie = st.radio("Bei c₀ = c₁", list(C.SMALL_TIES), format_func=C.SMALL_TIES.get, key="g_tie", horizontal=True)

    st.header("🔬 1 und 2: großer Graph")
    family = st.selectbox("Familie", list(C.FAMILIES), format_func=C.FAMILIES.get, key="family",
                          help="100 Knoten (Torus 9 × 11: 99), zufällig nummeriert.")
    order = st.selectbox("Reihenfolge", list(C.ORDERS), format_func=C.ORDERS.get, key="order",
                         help="„adaptiv“: als Nächstes ein offener Knoten mit größtem |c₀ − c₁|.")
    tie = st.radio("Seitenregel bei Gleichstand", list(C.TIES), format_func=C.TIES.get, key="tie")
    k = st.select_slider("Zahl der Würfe k", options=list(C.THROWS), key="k", format_func=fmt_int)

    st.header("🔬 3: kleiner Stichprobenraum")
    net = st.selectbox("Netz", list(C.NETS), format_func=C.NETS.get, key="net")
    numbering = st.radio("Nummerierung", list(C.NUMBERINGS), format_func=C.NUMBERINGS.get, key="numbering")

    st.header("🔬 4: erst ziehen, dann löschen")
    dgraph = st.selectbox("Graph zum Löschen", list(C.DELETE_GRAPHS), format_func=C.DELETE_GRAPHS.get, key="dgraph")
    if dgraph != "kette":
        seed_widget("dsize")
        dsize = st.radio("Knoten", list(C.DELETE_SIZES), key="dsize", horizontal=True)
        keep("dsize")
        deps = "0"
    else:
        dsize = C.DELETE_SIZES[-1]
        seed_widget("deps")
        deps = st.select_slider("Anteil gestrichener Kanten", options=list(C.EPS_CHOICES), key="deps",
                                format_func=lambda x: x.replace(".", ",") + " %")
        keep("deps")
    dorder = st.selectbox("Folge beim Festlegen", list(C.DELETE_ORDERS), format_func=C.DELETE_ORDERS.get, key="dorder")
    dtie = st.radio("Bei Nachbarsumme genau 1", list(C.DELETE_TIE_LABELS), format_func=C.DELETE_TIE_LABELS.get, key="dtie")
    dfill = st.checkbox("Auffüllen, bis die Menge maximal ist", key="dfill")

    st.header("🎲 Zufall")
    seed = int(st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1,
                               help="Bestimmt Zufallsgraphen, Nummerierungen, Zufallsfolgen, Würfe und Züge."))
    st.button("🎲 Neuen Zufalls-Seed wählen", width="stretch", on_click=randomize_seed)

sync_query_params()

small = _small(g_graph, int(g_n), int(g_density), g_order, g_tie, seed)
large = _large(family, order, tie, seed)
M_BIG = large.m

# =========================================================================== Hauptbild: die Treppe
st.markdown("## 🎯 Die Treppe")
graph = small.graph
order_letters = ", ".join(LETTERS[v] for v in small.run.order)
step = st.slider("Schritt", 0, graph.n, graph.n, key=f"step_{g_graph}_{g_n}_{g_density}_{g_order}_{g_tie}_{seed}",
                 help="Wie viele Knoten schon festgelegt sind.")
sides = [-1] * graph.n
for v in small.run.order[:step]:
    sides[v] = small.run.sides[v]
next_node = small.run.order[step] if step < graph.n else None
next_counts = small.run.counts[step] if step < graph.n else None

m1, m2, m3, m4 = st.columns(4)
m1.metric("Zusage m/2", fmt_half(graph.m))
m2.metric(f"E[Schnitt] nach Schritt {step}", fmt_half(int(2 * small.stairs[step])))
m3.metric("Ergebnis dieser Folge", f"{small.run.cut} von {graph.m}")
m4.metric("Größter Schnitt", str(small.max_cut), help="Alle 2ⁿ Aufteilungen durchgezählt.")

left, right = st.columns(2)
with left:
    st.plotly_chart(V.build_small_graph(graph, g_graph, sides, next_node, next_counts), width="stretch", key="small_graph")
with right:
    st.plotly_chart(V.build_staircase(small.stairs, graph.m, step), width="stretch", key="staircase")
note = f"Reihenfolge: {order_letters}. "
if step < graph.n:
    c0, c1 = next_counts
    side = small.run.sides[next_node]
    why = "Gleichstand, hier" if c0 == c1 else "die Seite mit weniger Nachbarn,"
    note += (f"Als Nächstes {LETTERS[next_node]} mit c₀ = {c0} und c₁ = {c1}: {why} also Seite {side}. "
             f"Stufe |c₀ − c₁|/2 = {fmt_half(abs(c0 - c1))}.")
else:
    stufen = sum(abs(a - b) for a, b in small.run.counts)
    note += f"Fertig: Schnitt = m/2 + halbe Summe der |c₀ − c₁| = {fmt_half(graph.m)} + {fmt_half(stufen)} = {small.run.cut}."
st.caption(note)
verdict_small = E.verdict_stairs(small.run.cut, graph.m, small.order_dist, small.max_cut, g_tie, g_order in ("zufall", "adaptiv") or g_tie == "zufall")
show_verdict(verdict_small)
if graph.m:
    st.plotly_chart(V.build_distributions(small.order_dist, small.throw_dist, small.run.cut), width="stretch", key="distributions")
    tie_note = ", samt Zufall bei Gleichstand" if g_tie == "zufall" else ""
    st.caption(f"Exakte Verteilungen: das Verfahren über eine gleichverteilt zufällige Reihenfolge (alle {fmt_int(math.factorial(graph.n))} "
               f"Reihenfolgen{tie_note}), daneben ein einzelner Wurf (alle {fmt_int(2 ** graph.n)} Aufteilungen).")

if st.button("📄 PDF erstellen", key="pdf_button"):
    st.session_state["pdf"] = (
        (g_graph, g_n, g_density, g_order, g_tie, family, order, tie, seed),
        build_pdf(small, g_graph, g_order, g_tie, verdict_small[1], large, family, E.VALUE_LABELS, seed))
pdf_state = st.session_state.get("pdf")
if pdf_state and pdf_state[0] == (g_graph, g_n, g_density, g_order, g_tie, family, order, tie, seed):
    st.download_button("⬇️ PDF herunterladen", pdf_state[1], file_name="erwartungswert-verfahren.pdf", mime="application/pdf")

st.markdown("---")

# =========================================================================== Experiment 1
st.subheader("🔬 1: Ein Wurf oder ein Verfahren?")
st.caption(f"{C.FAMILIES[family]}, n = {large.graph.n}, m = {M_BIG} Kanten (Zufalls-Seed {seed}). "
           f"Marke „ein Durchgang“: Folge „{C.ORDERS[order]}“" + (" (die erste der 100 Zufallsfolgen)" if order == "zufall" else "")
           + f", bei Gleichstand „{C.TIES[tie]}“.")
values = _throws(family, int(k), seed)
e1, e2, e3, e4 = st.columns(4)
e1.metric(f"Bester von {fmt_int(k)} Würfen" if k > 1 else "Der eine Wurf", f"{int(values.max())}")
e2.metric("Ein Durchgang", f"{large.one_pass}")
e3.metric("Würfe mit mindestens m/2", percent(int((2 * values >= M_BIG).sum()), len(values)))
e4.metric("Aufwand", f"{fmt_int(k)} gegen 1", help="Auswertungen aller m Kanten gegen einen Durchgang durch die Nachbarschaftslisten.")
st.plotly_chart(V.build_throws(values, M_BIG, large.one_pass), width="stretch", key="throws_chart")
show_verdict(E.verdict_throws(int(values.max()), large.one_pass, int(k), M_BIG))

# =========================================================================== Experiment 2
st.subheader("🔬 2: Welche Reihenfolge?")
st.caption("Derselbe Graph: dieselbe Zusage m/2, verschiedene Reihenfolgen, daneben zwei Suchverfahren. "
           "Lokalsuche: ab einem Wurf immer den besten Seitenwechsel eines Knotens ausführen, solange er gewinnt. "
           f"Tabu-Suche: {C.TABU_FACTOR}n Züge, je Zug der beste nicht gesperrte Wechsel; ein eben gewechselter Knoten ist für einige Züge gesperrt, außer der Zug brächte einen neuen Bestwert.")
st.plotly_chart(V.build_orders(large, E.VALUE_LABELS), width="stretch", key="orders_chart")
table = pd.DataFrame({"Verfahren": [E.VALUE_LABELS[x] for x in E.VALUE_KEYS],
                      "Kanten": [fmt(large.values[x], 0 if large.values[x].denominator == 1 else 2) for x in E.VALUE_KEYS],
                      "Anteil": [percent(float(large.values[x]), M_BIG) for x in E.VALUE_KEYS],
                      "Durchgänge an Einträgen": [fmt(large.passes[x]) for x in E.VALUE_KEYS]})
st.dataframe(table, hide_index=True, width="stretch")
st.caption("Ein Durchgang = 2m gelesene Einträge der Nachbarschaftslisten. Nicht mitgezählt sind das Bilden der Reihenfolge und die Wahl "
           "des nächsten Knotens bzw. Zugs; die Tabu-Suche prüft zusätzlich in jedem Zug alle Knoten. Bester von 20 Starts: Aufwand aller 20.")
show_verdict(E.verdict_order(large.values, M_BIG, order, large.bipartite, large.connected, large.passes["tabu"]))
mean, se = E.paired_difference(large.random_null, large.random_zufall, M_BIG)
show_verdict(E.verdict_tie(order, mean, se, Fraction(100 * large.adaptive_tie_diff, M_BIG)))
st.markdown(
    "Auf den sieben gemessenen Familien lag „Seite 0“ in Zufallsfolge **im Mittel** vorn. Für eine einzelne Folge gilt das nicht: Auf dem Pfad "
    "in der Folge a, d, b, c kostet „Seite 0“ sicher eine Kante, der Zufall nur in der Hälfte der Fälle. Warum die Regel im Mittel hilft, "
    "ist nicht eigens gemessen.\n\n"
    "Zu jedem Graphen gibt es eine Reihenfolge, mit der das Verfahren (bei Gleichstand „Seite 0“) einen größten Schnitt liefert. Der Beweis "
    "setzt diesen Schnitt schon voraus; eine solche Reihenfolge allgemein zu finden ist NP-schwer, denn mit ihr hätte man den größten Schnitt."
)

data = _measurements()
st.markdown("**Eingefrorene Messreihe:** je Familie 20 Instanzen (Zufalls-Seeds 1001 bis 1020), „Seite 0“ bei Gleichstand, Anteil geschnittener Kanten in %.")
rows_c = []
for key, label in C.FAMILIES.items():
    means = data["maxcut"][key]["means"]
    rows_c.append({"Familie": label, "Zufallsfolge (200)": fmt(means["zufall"]), "beste von 20 Folgen": fmt(means["best20"]),
                   "Grad": fmt(means["grad"]), "Breitensuche": fmt(means["breite"]), "adaptiv": fmt(means["adaptiv"]),
                   "Lokalsuche 1 Start": fmt(means["ls1"]), "Lokalsuche, bester v. 20": fmt(means["ls20"]),
                   "Tabu 20n (1 Lauf)": fmt(means["tabu"])})
st.dataframe(pd.DataFrame(rows_c), hide_index=True, width="stretch")
st.caption("Grad, Breitensuche, adaptiv: je Instanz Mittel über 20 Läufe; Lokalsuche 1 Start: Mittel über 20 Starts.")
rows_c2 = []
for key in ("grad4", "grad10", "dicht"):
    means = data["aufwand"][key]["means"]
    rows_c2.append({"Familie": C.FAMILIES[key], "adaptiv": fmt(means["adaptiv"], 2), "adaptiv + Nachbessern": fmt(means["nachbessern"], 2),
                    "Tabu 100 Züge (Durchgänge)": f"{fmt(means['tabu100'], 2)} ({fmt(means['tabu100_passes'])})",
                    "Tabu 200 Züge": fmt(means["tabu200"], 2),
                    "Tabu 2 000 Züge (Durchgänge)": f"{fmt(means['tabu2000'], 2)} ({fmt(means['tabu2000_passes'])})"})
st.dataframe(pd.DataFrame(rows_c2), hide_index=True, width="stretch")
st.caption("Dieselben 20 Instanzen, hier adaptiv und Tabu je Instanz Mittel über 20 Läufe. „Nachbessern“: nach dem Verfahren die Lokalsuche. "
           "Durchgänge: gelesene Einträge; in jedem Tabu-Zug werden zusätzlich alle Knoten geprüft.")

st.markdown("---")

# =========================================================================== Reiter
tab_space, tab_delete = st.tabs(["Kleiner Stichprobenraum", "Erst ziehen, dann löschen"])

with tab_space:
    space = _space(net, numbering, seed)
    st.subheader(f"🔬 3: {space.points} statt 2^{space.graph.n} Würfe")
    st.caption("Statt für jeden Knoten eine eigene Münze zu werfen, genügen b zufällige Startbits (b = Bitlänge von n): Die Seite des Knotens "
               "mit Nummer v ist die Parität von r AND (v + 1) für den Startwert r, also ob die Zahl der gemeinsamen Einsen von r und v + 1 "
               "in Binärschreibweise gerade (Seite 0) oder ungerade (Seite 1) ist. Je zwei Knoten sind so unabhängig, mehr braucht die "
               "Rechnung E = m/2 nicht.")
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Punkte 2^b", fmt_int(space.points))
    s2.metric("Bester Punkt", f"{space.best} von {space.graph.m}")
    s3.metric(f"Bester von {space.points} freien Würfen", fmt(space.free_mean), help=f"Mittel über {C.N_FREE_REPEATS} Wiederholungen.")
    s4.metric("Ein adaptiver Durchgang", str(space.adaptive))
    st.plotly_chart(V.build_space(space), width="stretch", key="space_chart")
    top = sorted(space.differences.items(), key=lambda x: (-x[1], x[0]))[:5]
    variance = Sp.variance_of(space.values)
    st.caption(
        "Häufigste Differenzen d (XOR der Codes zweier Nachbarn) mit ihrer Kantenzahl c_d: "
        + ", ".join(f"d = {d}: {c}" for d, c in top)
        + f". Varianz über den Raum: {fmt(variance, 1)} = ¼ Σ c_d²; ein freier Wurf hat m/4 = {fmt(Fraction(space.graph.m, 4), 1)}.")
    show_verdict(E.verdict_space(space.points, space.mean_is_half, space.best, space.free_mean, space.adaptive, max(space.compare_best),
                                 space.structured_natural))
    nets = data["raum"]["nets"]
    above = sum(v["natural"] > v["shuffled_max"] for v in nets.values())
    st.caption(f"Eingefroren: Auf {above} von {len(nets)} festen Netzen (Pfade, Gitter, Tori, Würfel, vollständig zweiteilig) liegt die "
               "Nummerierung der Reihe nach über der besten von 100 gemischten.")

with tab_delete:
    st.subheader("🔬 4: Erst ziehen, dann löschen")
    st.caption("Zweites Objekt: eine **unabhängige Menge** (keine zwei gewählten Knoten benachbart). Die Löschmethode nimmt jeden Knoten mit "
               "p = n/(2m) in S und entfernt dann je Kante in S einen Endpunkt; zugesagt ist E[|S| − Kanten in S] = n²/(4m). Derandomisiert "
               "hat jeder Knoten einen Wert: p solange offen, 1 genommen, 0 verworfen. Der **Schätzer** ist die Summe der Werte minus je "
               "Kante das Produkt der beiden Werte, die **Nachbarsumme** die Summe der Werte der Nachbarn. Knoten für Knoten wird so "
               "genommen oder verworfen, dass der Schätzer nicht fällt. Messlatte ist die **Mindestgrad-Gier**: immer den Knoten mit "
               "kleinstem Grad im Restgraphen nehmen und seine Nachbarn entfernen.")
    res = _deletion(dgraph, int(dsize), dorder, dtie, deps, bool(dfill), seed)
    if not res.ok:
        st.warning(f"Voraussetzung verletzt: Die Zusage n²/(4m) braucht m ≥ n/2, sonst wäre p = n/(2m) größer als 1. "
                   f"Dieser Graph hat n = {res.graph.n} und m = {res.graph.m}. Bitte einen anderen Zufalls-Seed oder Graphen wählen.")
    else:
        n_del, m_del = res.graph.n, res.graph.m
        d1, d2, d3, d4 = st.columns(4)
        d1.metric("Derandomisiert", f"{len(res.chosen)}", help="Mit „Auffüllen“ samt der nachträglich ergänzten Knoten.")
        d2.metric("Mindestgrad-Gier", f"{len(res.greedy)}")
        d3.metric("Gelöscht (Kanten in der Menge)", str(D.conflicts(res.graph, res.chosen)),
                  help="So viele Konflikte müsste man nachträglich löschen.")
        if dorder == "mindest":
            d4.metric("Schwelle hat abgelehnt", f"{res.run.refused} mal", help="Gier und derandomisierte Folge nutzen bei gleichem Restgrad dieselben Vorrangzahlen.")
        else:
            d4.metric("Zusage n²/(4m)", fmt(res.promise, 2))
        st.caption(f"n = {n_del}, m = {m_del}, p = n/(2m) = {fmt(Fraction(n_del, 2 * m_del), 3)}, Schranke 2m/n = {fmt(Fraction(2 * m_del, n_del), 2)}.")
        left, right = st.columns(2)
        with left:
            st.plotly_chart(V.build_deletion_bars(res), width="stretch", key="deletion_bars")
        with right:
            st.plotly_chart(V.build_estimator(res), width="stretch", key="estimator_chart")
        if dgraph == "kette":
            _, blocks = G.block_chain(C.CHAIN_BLOCK, C.CHAIN_LINKS)
            st.plotly_chart(V.build_chain(blocks, res.chosen, res.greedy), width="stretch", key="chain_chart")
            st.caption("Blockschema: 33 Blöcke zu 6 Knoten, abwechselnd Clique (grau umrandet) und unabhängiger Block (blau umrandet), "
                       "benachbarte Blöcke vollständig verbunden. Zahl = gewählte Knoten im Block. Größte unabhängige Menge der ungestörten Kette: 96.")
        show_verdict(E.verdict_deletion(dorder, res.run.refused, len(res.chosen), len(res.greedy), res.same_set))
        if dgraph == "kette":
            trap = E.verdict_trap(res.struck, len(res.chosen), len(res.greedy))
            if trap:
                show_verdict(trap)
            table_trap = data["falle"]["table"]
            fragile = data["falle"]["fragile"]["0.5"]
            st.markdown(
                f"Eine iterierte Tauschsuche erreichte auf der ungestörten Kette 96 in "
                f"**{table_trap['suche']['optimum']} von {table_trap['suche']['count']}** Läufen (eingefroren). Und die Falle ist zerbrechlich: "
                f"Mit je 0,5 % gestrichenen Kanten findet die Gier im Median **{fmt(fragile['gier']['median'], 0)}** statt 17 Knoten "
                f"({fragile['gier']['min']} bis {fragile['gier']['max']}; {fragile['gier']['ge90']} von {data['falle']['instances']} "
                "Instanzen mindestens 90, eingefroren).")
        draws = res.draws
        z1, z2 = st.columns(2)
        z1.metric("|S| − Kanten in S unter n²/(4m)", percent(draws["proof_below"], draws["count"]),
                  help=f"Anteil von {fmt_int(draws['count'])} Zügen ohne Derandomisierung.")
        z2.metric("Menge nach dem Löschen darunter", percent(draws["set_below"], draws["count"]),
                  help="Gelöscht wird zuerst der Knoten mit den meisten Konflikten (bei Gleichstand die kleinste Nummer).")
        st.caption(f"{fmt_int(draws['count'])} Züge auf diesem Graphen: Die Beweisgröße |S| − Kanten in S ist nur eine untere Schranke "
                   "für die Menge, die nach dem Löschen bleibt.")

st.markdown("---")

# =========================================================================== Kernfragen
st.markdown("## ❓ Kernfragen")
st.markdown("**1. Hält das Verfahren die Zusage?**")
runs = {"schwächste der 100 Zufallsfolgen": min(large.random_cuts), "Grad absteigend": large.singles["grad"],
        "Breitensuche": large.singles["breite"], "adaptiv": large.singles["adaptiv"]}
show_verdict(E.verdict_promise(small.run.cut, graph.m, runs, M_BIG))
st.markdown("**2. Wie stark streuen zufällige Reihenfolgen?**")
show_verdict(E.verdict_open(large.random_cuts, M_BIG))
st.markdown("**3. Was ändern Gleichstandsregel und Folge am selben Graphen?**")
show_verdict(E.verdict_choice(large))
st.caption("Kernfragen 2 und 3 beziehen sich auf den großen Graphen aus den Experimenten 1 und 2.")

st.markdown("---")

# =========================================================================== Grenzen
st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme oder Grenze | Was daraus folgt | Wer setzt an |
|---|---|---|
| **Gemessen auf ungewichteten Graphen** der genannten Familien | Die Zusage m/2 gilt auch mit nichtnegativen Gewichten, die gemessenen Anteile nicht. | – |
| **Zugesagt ist m/2, nicht „gut“** | Mit anderen Verfahren ist mehr möglich. Ein längerer Lauf Tabu-Suche lag in keiner der 140 gemessenen Instanzen hinter dem Mittel der adaptiven Läufe (Aufwand siehe 🔬 2). | Eine bessere Gütezusage relativ zum Optimum (im Erwartungswert mindestens 0,878 mal Optimum statt 0,5) gibt es mit [Kegel-MaxCut](https://sebastianhanisch-kegel-maxcut-demo.streamlit.app/); die Längen der Wege der Lokalsuche zeigt [Lokale Optima](https://sebastianhanisch-lokale-optima-demo.streamlit.app/) |
| **Beim Löschen sagt n²/(4m) nichts darüber, wie die Menge gegen eine Gier abschneidet** | In Zufallsfolge lag die derandomisierte Menge auf den gemessenen Zufallsfamilien im Mittel hinter der Mindestgrad-Gier. | Suche nach großen unabhängigen Mengen: [Lokale Suche für unabhängige Mengen](https://sebastianhanisch-mis-local-search-demo.streamlit.app/) |
| **Hier ist das Ziel eine Summe, und ihr Mittel ist die Zusage** | Anders bei Wegen durch Lagergassen: Sollen viele Gassen **zugleich** unter einer Grenze bleiben, folgt das nicht schon daraus, dass jede im Mittel darunter liegt. Dann hilft zum Beispiel eine andere Summe: die erwartete Zahl überlasteter Gassen. Liegt sie zu Beginn unter 1 und lässt man ihren bedingten Wert nicht steigen, ist am Ende keine Gasse überlastet. | die Seite „Ein Weg je Auftrag“ dieser Reihe |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/muenzwurf-zum-verfahren-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist ein ungerichteter Graph ohne Gewichte. Gesucht ist eine Aufteilung der Knoten in zwei Seiten, bei der möglichst viele Kanten zwischen den Seiten verlaufen. Das Festlegen Knoten für Knoten sichert davon mindestens die Hälfte aller Kanten, nicht das Maximum.

| Symbol | Bedeutung |
|---|---|
| $n$, $m$ | Zahl der Knoten und der Kanten |
| $x_v$ | Seite des Knotens $v$ ($0$ oder $1$) |
| $F$ | schon festgelegte Knoten |
| $c_0(v)$, $c_1(v)$ | Nachbarn von $v$ in $F$ auf Seite $0$ bzw. $1$ |
| $q_v$ | Werte der Löschmethode: $p$ offen, $1$ genommen, $0$ verworfen |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/muenzwurf-zum-verfahren-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist ein ungerichteter Graph ohne Gewichte; gesucht ist eine Aufteilung der Knoten in zwei Seiten mit möglichst vielen Kanten zwischen den Seiten.

| Symbol | Bedeutung |
|---|---|
| $G = (V, E)$, $n = \lvert V\rvert$, $m = \lvert E\rvert$ | Graph, Knoten- und Kantenzahl |
| $x_v \in \{0, 1\}$ | Seite des Knotens $v$ |
| $F \subseteq V$ | schon festgelegte Knoten |
| $c_0(v), c_1(v)$ | Nachbarn von $v$ in $F$ auf Seite 0 bzw. 1 |
| $q_v$ | Werte der Löschmethode: $p$ offen, 1 genommen, 0 verworfen |

**Ziel und Wurf.** Der Schnitt ist

$$\mathrm{cut}(x) = \sum_{\{u,v\} \in E} [x_u \ne x_v].$$

Sind die $x_v$ unabhängig und gleichverteilt, ist jede Kante mit Wahrscheinlichkeit 1/2 geschnitten:

$$\mathbb{E}[\mathrm{cut}] = \frac{m}{2}, \qquad \mathrm{Var}[\mathrm{cut}] = \frac{m}{4}.$$

**Bedingte Erwartung.** Mit den Festlegungen auf $F$ gilt

$$\mathbb{E}[\mathrm{cut} \mid x_F] = \sum_{\{u,v\} \in E,\ \{u,v\} \subseteq F} [x_u \ne x_v] + \frac{1}{2}\,\bigl\lvert \{ e \in E : e \not\subseteq F \}\bigr\rvert.$$

Setzt man $v$ auf die Seite mit weniger gesetzten Nachbarn, steigt dieser Wert um $\tfrac12 \lvert c_0(v) - c_1(v)\rvert$. Nach $n$ Schritten folgt, für **jede** Reihenfolge (auch eine während des Laufs gewählte) und jede Wahl bei $c_0 = c_1$:

$$\mathrm{cut} = \frac{m}{2} + \frac12 \sum_{v \in V} \lvert c_0(v) - c_1(v)\rvert \;\ge\; \frac{m}{2}.$$

**Zusammenhängende Folge auf zweiteilbarem Graphen.** Ist $G$ zusammenhängend und zweiteilbar und hat jeder Knoten nach dem ersten schon einen gesetzten Nachbarn, werden **alle** Kanten geschnitten, mit jeder Gleichstandsregel: Alle gesetzten Nachbarn liegen dann auf einer Seite (Induktion). Das gilt für Breitensuche, Tiefensuche und die adaptive Folge.

**Adaptive Folge und Seitenregel.** Wählt man stets einen offenen Knoten mit größtem $\lvert c_0 - c_1\rvert$ (Gleichstände der Knotenwahl nach einer Regel, die sich beim Vertauschen von $c_0$ und $c_1$ nicht ändert), hängt die Zahl der geschnittenen Kanten nicht davon ab, wie man bei $c_0 = c_1$ entscheidet. Denn dann ist der größte Betrag 0, also sind alle offenen Knoten ausgeglichen. Die andere Seite zu wählen spiegelt die folgenden Seiten bis zum nächsten Gleichstand und ändert keinen Betrag $\lvert c_0 - c_1\rvert$. Dort sind wieder alle offenen Knoten ausgeglichen, und dasselbe Argument gilt erneut. Die Beträge und damit die Größe des Schnitts bleiben gleich, die Aufteilung selbst nicht unbedingt.

**Eine Folge mit größtem Schnitt (Regel „Seite 0“).** Nimm unter den größten Schnitten $\sigma$ einen mit den meisten Nullen und hänge an die gesetzte Menge nacheinander Knoten an, die die Regel auf $\sigma(v)$ setzt. Bliebe ein Rest ohne solchen Knoten, könnte man ihn ganz spiegeln und bekäme einen größeren Schnitt oder gleich viele Kanten mit mehr Nullen, ein Widerspruch. Gilt auch mit nichtnegativen Gewichten.

**Kleiner Stichprobenraum.** Mit $b$ = Bitlänge von $n$ und Startwert $r \in \{0, \dots, 2^b - 1\}$ ist $x_v(r)$ die Parität von $r \wedge (v + 1)$. Die Bits sind paarweise unabhängig, also ist das Mittel über alle $r$ genau $m/2$. Mit $c_d$ = Zahl der Kanten, deren Codes sich per XOR in $d$ unterscheiden, ist die Varianz über den Raum (nie unter $m/4$, gleich bei lauter verschiedenen $d$)

$$\mathrm{Var}_r[\mathrm{cut}] = \frac14 \sum_{d} c_d^2.$$

**Löschmethode** (Voraussetzung $m \ge n/2$). Mit $p = n/(2m)$ und unabhängigem Ziehen ist

$$\mathbb{E}\bigl[\lvert S\rvert - \lvert E(S)\rvert\bigr] = np - mp^2 = \frac{n^2}{4m}.$$

Derandomisiert hält man $\Phi(q) = \sum_v q_v - \sum_{\{u,v\} \in E} q_u q_v$: $v$ wird genommen, wenn $\sum_{u \in N(v)} q_u < 1$, verworfen, wenn die Summe $> 1$; bei genau 1 sind beide Wahlen erlaubt. Mit dieser Regel (bei Gleichstand nur nehmen, wenn kein Nachbar gewählt ist) wird **nie gelöscht**: Ein Nachbar eines Gewählten hat Summe $\ge 1$. In der Folge „kleinster Restgrad zuerst“ ist das die Mindestgrad-Gier mit der Schwelle: nicht nehmen, wenn der Restgrad $\ge 2m/n$ ist (bei „nehmen“: $> 2m/n$). Eine andere Beweistechnik gibt die stärkere Caro-Wei-Schranke $\sum_v 1/(\deg v + 1)$; die Mindestgrad-Gier erreicht sie.

**Quellen.** Methode der bedingten Erwartungswerte und das Gierverfahren in fester Reihenfolge: Williamson, Shmoys, [The Design of Approximation Algorithms](https://www.designofapproxalgs.com/) (Abschnitt 5.2, Übung 5.2, dort Sahni und Gonzalez zugeschrieben; Satz 6.9 für die 0,878-Zusage). Gierige Max-Cut-Verfahren mit Beweis der Hälfte bei beliebiger Knotenfolge (SG) und die Auswahlregel „größtes |Differenz|“ (SG3): Wang, Wu, Zuo, [arXiv 2312.10895](https://arxiv.org/abs/2312.10895) (Stellen gelesen; die dort genannten Originalarbeiten nicht). Die adaptive Folge hier benutzt die Auswahlregel von SG3 (Start und Gleichstände weichen ab), das Verfahren selbst ist SG. Derandomisieren als Dekodierschritt eines neuronalen Verfahrens (dort am größten Schnitt eingeführt): Karalias, Loukas, [Erdős Goes Neural](https://arxiv.org/abs/2006.10643). Mindestgrad-Gier und die Schranke $\sum_v 1/(\deg v + 1)$: Wei (1981), zitiert nach Sakai, Togasaki, Yamazaki, [On greedy algorithms for maximum weighted independent set problem](https://repository.kulib.kyoto-u.ac.jp/server/api/core/bitstreams/9f3fee68-86c7-4bba-a2c9-a0054832ef0a/content) (RIMS Kôkyûroku 1093, 1999).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
