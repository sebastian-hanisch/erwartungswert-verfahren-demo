"""Smoke-Tests mit AppTest: Standard, jedes Preset mit dem, was es verspricht, jede Auswahl, jeder Regler am Rand, PDF.

Kein Auto-Play. AppTest sieht keine Plotly-Interaktion und keine KaTeX-Darstellung (das prüft der Browser)."""

import os
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import ewv_constants as C
import ewv_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(**state) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for key, value in state.items():
        at.session_state[P.KEPT.get(key, key)] = value
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _verdicts(at) -> list[str]:
    return [e.value for kind in (at.success, at.info, at.warning, at.error) for e in kind]


def _text(at) -> str:
    return "\n".join(_verdicts(at))


def test_standard_laedt_ohne_fehler_und_ohne_fehlerverdikt():
    at = _app()
    assert not at.error
    assert [s.value for s in at.subheader if s.value.startswith("🔬")] == [
        "🔬 1: Ein Wurf oder ein Verfahren?", "🔬 2: Welche Reihenfolge?", "🔬 3: 128 statt 2^100 Würfe",
        "🔬 4: Erst ziehen, dann löschen"]
    assert "🚧 Wo die Annahmen enden" in [s.value for s in at.subheader]
    assert [e.label for e in at.expander] == ["💬 In einfachen Worten", "So funktioniert das Festlegen", "📐 Mathematische Formulierung"]
    assert [t.label for t in at.tabs] == ["Kleiner Stichprobenraum", "Erst ziehen, dann löschen"]
    page = "\n".join(m.value for m in at.markdown)
    assert C.LEITFRAGEN in page
    assert "MAX-SAT" not in page and "nächste Seite" not in page


# Was jedes Preset verspricht (Teile der Verdikte)
VERSPRECHEN = {
    "Pfad: ungeschickte Folge": ["**2 von 3 Kanten**", "Weniger geht mit keiner Reihenfolge"],
    "Würfel": ["**8 von 12 Kanten**", "Weniger geht mit keiner Reihenfolge"],
    "Fünfeck: jede Folge gleich": ["Jede Reihenfolge ergibt hier genau 4"],
    "Zufallsgraph, Grad 4": ["**adaptiv:**", "bleibt der beste von 1 000 Würfen"],
    "Torus 10×10": ["**adaptiv:** Alle Kanten"],
    "Dicht: wenig zu holen": ["Die sieben beschrifteten Werte (ohne die grauen Einzelfolgen) liegen höchstens"],
    "Pfad: Nummern passen": ["Die Nummern passen zur Struktur"],
    "Blockkette (Falle)": ["Die Falle trifft die Mindestgrad-Gier."],
}


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_zeigt_was_es_verspricht(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert not at.error, [e.value for e in at.error]
    text = _text(at)
    for part in VERSPRECHEN[name]:
        assert part in text, (name, part, text)


def test_versprechen_decken_alle_presets():
    assert set(VERSPRECHEN) == set(C.PRESETS)


def _auswahlen():
    for key, spec in P.SETTING_SPECS.items():
        for option in spec.options:
            if option != spec.default:
                yield key, option


@pytest.mark.parametrize("key,value", list(_auswahlen()))
def test_jede_auswahl_laeuft(key, value):
    state = {key: value}
    if key == "deps":
        state["dgraph"] = "kette"
    if key == "dsize":
        state["dgraph"] = "grad3"
    at = _app(**state)
    assert not at.error, [e.value for e in at.error]


@pytest.mark.parametrize("state", [
    {"g_graph": "zufall", "g_n": C.SMALL_N_MIN, "g_dichte": C.DENSITY_MIN, "seed_input": 0},
    {"g_graph": "zufall", "g_n": C.SMALL_N_MAX, "g_dichte": C.DENSITY_MAX, "g_tie": "zufall", "seed_input": C.SEED_MAX},
    {"family": "dicht", "k": 10000, "order": "grad", "tie": "kleiner"},
    {"family": "torus9x11", "k": 1, "order": "breite", "tie": "zufall"},
    {"net": "gitter8", "numbering": "zufall", "dgraph": "grad12", "dsize": 200, "dorder": "mindest", "dtie": "nehmen", "dfill": True},
    {"dgraph": "kette", "deps": "5", "dorder": "mindest", "dtie": "nehmen", "dfill": True},
])
def test_ecken_der_regler(state):
    _app(**state)


def _extrem(oben: bool) -> dict:
    state = {}
    for key, spec in P.SETTING_SPECS.items():
        if spec.options:
            state[key] = spec.options[-1] if oben else spec.options[0]
        else:
            state[key] = spec.hi if oben else spec.lo
    # die ausblendbaren Regler müssen sichtbar sein: Zufallsgraph oben, Familie (Knoten) bzw. Kette (gestrichen) beim Löschen
    state["g_graph"] = "zufall"
    state["dgraph"] = "kette" if oben else "grad3"
    return state


@pytest.mark.parametrize("oben", [False, True], ids=["alle Minima", "alle Maxima"])
def test_alle_regler_gleichzeitig_am_rand(oben):
    at = _app(**_extrem(oben))
    assert not at.error, [e.value for e in at.error]


def test_schritt_regler_minimum_und_maximum():
    at = _app()
    step = at.slider[0]
    assert step.label == "Schritt" and (step.min, step.max, step.value) == (0, 4, 4)
    for value in (0, 2, 4):
        at.slider[0].set_value(value).run(timeout=TIMEOUT)
        assert not at.exception
    at.slider[0].set_value(0).run()
    assert any("Als Nächstes a mit c₀ = 0 und c₁ = 0" in c.value for c in at.caption)


def test_treppe_metriken_stimmen_mit_dem_pfad():
    at = _app()
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Zusage m/2"] == "1,5"
    assert metrics["E[Schnitt] nach Schritt 4"] == "2"
    assert metrics["Ergebnis dieser Folge"] == "2 von 3" and metrics["Größter Schnitt"] == "3"
    assert any("Reihenfolge: a, d, b, c." in c.value for c in at.caption)


def test_zufalls_seed_knopf_setzt_den_gezogenen_seed(monkeypatch):
    import random
    monkeypatch.setattr(random, "randint", lambda a, b: 4242 if (a, b) == (0, C.SEED_MAX) else a)
    at = _app()
    next(b for b in at.sidebar.button if b.label.startswith("🎲")).click().run(timeout=TIMEOUT)
    assert not at.exception
    assert at.session_state["seed_input"] == 4242 and at.sidebar.number_input(key="seed_input").value == 4242


def test_pdf_nur_auf_klick():
    at = _app()
    assert not [e for e in at.get("download_button")]
    at.button(key="pdf_button").click().run(timeout=TIMEOUT)
    assert not at.exception
    assert len(at.get("download_button")) == 1
    at.sidebar.radio(key="g_tie").set_value("zufall").run(timeout=TIMEOUT)
    assert not at.get("download_button")                       # veraltetes PDF verschwindet


def test_voraussetzung_verletzt_zeigt_meldung_statt_zahlen(monkeypatch):
    import ewv_evaluation as E
    import ewv_graph as G
    import streamlit as st

    monkeypatch.setattr(E.S, "deletion_graph", lambda *a: (G.make_graph(6, [(0, 1)]), 0))
    st.cache_data.clear()                       # sonst käme ein früher gerechnetes Ergebnis mit denselben Reglern
    try:
        at = _app(dsize=60, seed_input=987654)
        assert any("m ≥ n/2" in w.value for w in at.warning)
        assert "Gelöscht (Kanten in der Menge)" not in [m.label for m in at.metric]
    finally:
        st.cache_data.clear()


def test_zahlen_in_den_tabellen_haben_dezimalkomma():
    at = _app()
    for frame in at.dataframe:
        text = frame.value.to_csv(index=False)
        assert not re.search(r"\d\.\d", text), text
