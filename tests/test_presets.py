"""Presets: Vollständigkeit, gültige Werte, Standard = erstes Preset, Kennzeichnung gewählter Presets, Seed 1; Permalink."""

import pytest
from streamlit.testing.v1 import AppTest

import ewv_constants as C
import ewv_presets as P

APP = str(__import__("pathlib").Path(__file__).resolve().parent.parent / "app.py")
GEWAEHLT = ("Pfad: ungeschickte Folge", "Torus 10×10", "Pfad: Nummern passen", "Blockkette (Falle)")


def test_jedes_preset_hat_hilfe_und_nur_bekannte_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) <= set(P.SETTING_SPECS), name
        assert C.PRESET_HELP[name]


def test_werte_gueltig_und_seed_eins():
    for name in C.PRESETS:
        values = P.preset_values(name)
        for key, value in values.items():
            spec = P.SETTING_SPECS[key]
            if spec.options:
                assert value in spec.options, (name, key)
            else:
                assert spec.lo <= value <= spec.hi, (name, key)
        assert values["seed_input"] == 1


def test_standard_ist_das_erste_preset():
    assert P.preset_values(next(iter(C.PRESETS))) == {k: s.default for k, s in P.SETTING_SPECS.items()}
    assert {k: s.default for k, s in P.SETTING_SPECS.items()} == C.DEFAULTS


def test_nach_ansicht_gewaehlte_presets_sind_gekennzeichnet():
    for name in C.PRESETS:
        assert ("Nach dem Ergebnis ausgesucht" in C.PRESET_HELP[name]) == (name in GEWAEHLT), name


def test_presets_unterscheiden_sich_untereinander():
    werte = [tuple(sorted(P.preset_values(n).items())) for n in C.PRESETS]
    assert len(set(werte)) == len(werte)


def test_permalink_wird_begrenzt_eingerastet_und_unsinn_ignoriert():
    at = AppTest.from_file(APP, default_timeout=240)
    for key, value in {"graph": "zufall", "kn": "99", "dichte": "44", "wuerfe": "10", "seed": "-4", "familie": "quatsch",
                       "auffuellen": "1", "loesch": "kette", "gestrichen": "0.5"}.items():
        at.query_params[key] = value
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.session_state["g_graph"] == "zufall" and at.session_state["g_n"] == C.SMALL_N_MAX
    assert at.session_state["g_dichte"] == 40 and at.session_state["k"] == 10
    assert at.session_state["seed_input"] == 0 and at.session_state["family"] == "grad4"
    assert at.session_state["dfill"] is True and at.session_state["deps"] == "0.5"


def test_adresszeile_spiegelt_auch_ausgeblendete_regler():
    at = AppTest.from_file(APP, default_timeout=240)
    at.run()
    assert not at.exception
    params = at.query_params
    for key, spec in P.SETTING_SPECS.items():
        assert spec.url_param in params, key


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_relevanz_der_ausblendbaren_regler(name):
    values = P.preset_values(name)
    assert P.relevant("g_n", values.get) == (values["g_graph"] == "zufall")
    assert P.relevant("dsize", values.get) == (values["dgraph"] != "kette")
    assert P.relevant("deps", values.get) == (values["dgraph"] == "kette")
