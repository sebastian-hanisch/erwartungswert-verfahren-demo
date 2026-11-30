"""Permalink (Begrenzen), Presets (Schnellstart in der Seitenleiste, aktives Preset hervorgehoben) und Zufalls-Seed-Button.

Vier Regler sind nur bei manchen Einstellungen sichtbar (`KEPT`): Streamlit löscht ihren Zustand, sobald sie nicht gezeichnet
werden. Permalink und Preset legen ihren Wert deshalb nur in `KEPT` ab; unmittelbar vor dem Zeichnen holt `seed_widget` ihn."""

import random
from dataclasses import dataclass

import streamlit as st

import ewv_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: object
    default: object
    lo: float | None = None
    hi: float | None = None
    options: tuple = ()


def _choice(options):
    def cast(text):
        for option in options:
            if str(option) == str(text):
                return option
        raise ValueError(text)
    return cast


def _bool(text):
    if str(text) in ("1", "True", "true"):
        return True
    if str(text) in ("0", "False", "false"):
        return False
    raise ValueError(text)


def _pick(url_param, state_key, options):
    options = tuple(options)
    return SettingSpec(url_param, _choice(options), C.DEFAULTS[state_key], options=options)


SETTING_SPECS = {
    "g_graph": _pick("graph", "g_graph", C.SMALL_GRAPHS),
    "g_n": SettingSpec("kn", int, C.DEFAULTS["g_n"], C.SMALL_N_MIN, C.SMALL_N_MAX),
    "g_dichte": SettingSpec("dichte", int, C.DEFAULTS["g_dichte"], C.DENSITY_MIN, C.DENSITY_MAX),
    "g_folge": _pick("folge", "g_folge", C.SMALL_ORDERS),
    "g_tie": _pick("gleich", "g_tie", C.SMALL_TIES),
    "family": _pick("familie", "family", C.FAMILIES),
    "order": _pick("reihenfolge", "order", C.ORDERS),
    "tie": _pick("seite", "tie", C.TIES),
    "k": _pick("wuerfe", "k", C.THROWS),
    "net": _pick("netz", "net", C.NETS),
    "numbering": _pick("nummern", "numbering", C.NUMBERINGS),
    "dgraph": _pick("loesch", "dgraph", C.DELETE_GRAPHS),
    "dsize": _pick("n", "dsize", C.DELETE_SIZES),
    "dorder": _pick("lfolge", "dorder", C.DELETE_ORDERS),
    "dtie": _pick("lgleich", "dtie", C.DELETE_TIE_LABELS),
    "deps": _pick("gestrichen", "deps", C.EPS_CHOICES),
    "dfill": SettingSpec("auffuellen", _bool, C.DEFAULTS["dfill"], options=(False, True)),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
}
PRESET_KEYS = {key: key for key in SETTING_SPECS}
KEPT = {key: f"_kept_{key}" for key in ("g_n", "g_dichte", "dsize", "deps")}


def relevant(state_key: str, value_of) -> bool:
    """Wird der Regler bei diesen Einstellungen gezeichnet (und wirkt er)?"""
    if state_key in ("g_n", "g_dichte"):
        return value_of("g_graph") == "zufall"
    if state_key == "dsize":
        return value_of("dgraph") != "kette"
    if state_key == "deps":
        return value_of("dgraph") == "kette"
    return True


def current(state_key: str):
    """Aktueller Wert eines Reglers, auch wenn er gerade ausgeblendet ist."""
    if state_key in st.session_state:
        return st.session_state[state_key]
    if state_key in KEPT and KEPT[state_key] in st.session_state:
        return st.session_state[KEPT[state_key]]
    return SETTING_SPECS[state_key].default


def init_session_state_defaults():
    """Standardwerte für Regler, die immer gezeichnet werden; ausblendbare bekommen ihren Wert erst in `seed_widget`."""
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in KEPT and state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def seed_widget(state_key):
    """Unmittelbar vor dem Zeichnen eines ausblendbaren Reglers: fehlt sein Zustand, kommt der zuletzt gewählte Wert."""
    if state_key not in st.session_state:
        st.session_state[state_key] = st.session_state.get(KEPT[state_key], SETTING_SPECS[state_key].default)


def keep(state_key):
    """Nach dem Zeichnen eines ausblendbaren Reglers den Wert merken."""
    st.session_state[KEPT[state_key]] = st.session_state[state_key]


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Grenzen begrenzt; Unbekanntes wird ignoriert."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if spec.lo is not None:
                value = max(spec.lo, value)
            if spec.hi is not None:
                value = min(spec.hi, value)
            if state_key == "g_dichte":
                value = C.DENSITY_MIN + C.DENSITY_STEP * round((value - C.DENSITY_MIN) / C.DENSITY_STEP)
            st.session_state[KEPT.get(state_key, state_key)] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params():
    """Die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, spec in SETTING_SPECS.items():
            value = current(state_key)
            st.query_params[spec.url_param] = str(int(value)) if isinstance(value, bool) else str(value)
    except Exception:
        pass


def preset_values(name) -> dict:
    """Alle Einstellungen eines Presets (nicht genannte haben den Standardwert)."""
    preset = C.PRESETS[name]
    return {state_key: preset.get(state_key, spec.default) for state_key, spec in SETTING_SPECS.items()}


def apply_preset(name):
    for state_key, value in preset_values(name).items():
        if state_key in KEPT:
            st.session_state[KEPT[state_key]] = value
            st.session_state.pop(state_key, None)      # der Regler nimmt den Wert aus KEPT, sobald er gezeichnet wird
        else:
            st.session_state[state_key] = value


def aktives_preset():
    """Name des Presets, dessen Werte genau den wirksamen Einstellungen entsprechen, sonst None (zustandslos).

    Ausgeblendete Regler zählen nicht mit. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS."""
    for name in C.PRESETS:
        values = preset_values(name)
        if all(current(k) == values[k] for k in SETTING_SPECS if relevant(k, current)):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden (setzt alle Einstellungen; der Hilfetext nennt den Teil der Seite):")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
