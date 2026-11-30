"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.

Die Hervorhebung ist zustandslos (`aktives_preset` vergleicht jeden wirksamen Regler aus SETTING_SPECS). Der Test stellt
sicher, dass jeder Regler der Seitenleiste dort steht und seine Änderung die Markierung aufhebt."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import ewv_constants as C
import ewv_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")
# Regler, die nur unter einer Bedingung sichtbar sind: dort zuerst die Bedingung herstellen
BEDINGUNG = {"g_n": ("selectbox", "g_graph", "zufall"), "g_dichte": ("selectbox", "g_graph", "zufall"),
             "deps": ("selectbox", "dgraph", "kette")}
ANDERER_WERT = {"g_graph": "gitter24", "g_n": 7, "g_dichte": 60, "g_folge": "zufall", "g_tie": "zufall", "family": "grad10",
                "order": "breite", "tie": "kleiner", "k": 10, "net": "torus10", "numbering": "zufall", "dgraph": "schief",
                "dsize": 200, "dorder": "grad", "dtie": "nehmen", "deps": "1", "dfill": True, "seed_input": 5}


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=240)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at.sidebar, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} steht nicht in der Seitenleiste")


def _setze(at, key, value):
    _regler(at, key).set_value(value).run()
    assert not at.exception, [str(e) for e in at.exception]


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value == "🧭 Aus dem Erwartungswert wird ein Verfahren"


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    typen = _typen(_app())
    assert [name for name, typ in typen.items() if typ == "primary"] == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es_im_naechsten_lauf(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    at.run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]


def test_jeder_regler_der_seitenleiste_steht_in_setting_specs():
    for graph, delete in (("pfad4", "grad6"), ("zufall", "kette")):
        at = _app()
        _setze(at, "g_graph", graph)
        _setze(at, "dgraph", delete)
        schluessel = {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
        assert not schluessel - set(P.SETTING_SPECS)
    assert set(ANDERER_WERT) == set(P.SETTING_SPECS)


@pytest.mark.parametrize("state_key", list(P.SETTING_SPECS))
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(state_key):
    at = _app()
    if state_key in BEDINGUNG:
        _, key, value = BEDINGUNG[state_key]
        _setze(at, key, value)
        at.sidebar.button(key=f"preset_{next(iter(C.PRESETS))}").click().run()
        _setze(at, key, value)
    neu = ANDERER_WERT[state_key]
    assert _regler(at, state_key).value != neu
    _setze(at, state_key, neu)
    assert "primary" not in _typen(at).values()
    name = next(iter(C.PRESETS))
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _typen(at)[name] == "primary"


def test_ausgeblendeter_regler_behaelt_seinen_wert():
    at = _app()
    _setze(at, "g_graph", "zufall")
    _setze(at, "g_n", 10)
    _setze(at, "g_graph", "pfad4")
    _setze(at, "g_graph", "zufall")
    assert _regler(at, "g_n").value == 10
    _setze(at, "dsize", 200)
    _setze(at, "dgraph", "kette")
    _setze(at, "deps", "2")
    _setze(at, "dgraph", "grad3")
    assert _regler(at, "dsize").value == 200
    _setze(at, "dgraph", "kette")
    assert _regler(at, "deps").value == "2"


def test_zufalls_seed_steht_am_ende_der_seitenleiste():
    at = _app()
    assert at.sidebar.button[len(at.sidebar.button) - 1].label == "🎲 Neuen Zufalls-Seed wählen"
    assert at.sidebar.number_input(key="seed_input").label == "Zufalls-Seed"
