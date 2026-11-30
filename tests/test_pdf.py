"""PDF-Export: für jedes Preset ein gültiges PDF, nur Latin-1-Zeichen."""

import pytest

import ewv_constants as C
import ewv_evaluation as E
import ewv_pdf_export as X
import ewv_presets as P


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_pdf_je_preset(name):
    v = P.preset_values(name)
    small = E.analyse_small(v["g_graph"], v["g_n"], v["g_dichte"], v["g_folge"], v["g_tie"], v["seed_input"])
    large = E.analyse_large(v["family"], v["order"], v["tie"], v["seed_input"])
    verdict = E.verdict_stairs(small.run.cut, small.graph.m, small.order_dist, small.max_cut, v["g_tie"], False)[1]
    data = X.build_pdf(small, v["g_graph"], v["g_folge"], v["g_tie"], verdict, large, v["family"], E.VALUE_LABELS, v["seed_input"])
    assert data[:5] == b"%PDF-" and len(data) > 1500


def test_latin1_ersetzt_sonderzeichen():
    assert X.latin1("„a“ ≥ b – c … **x** ²") == '"a" >= b - c ... x ²'
    with pytest.raises(UnicodeEncodeError):
        X.latin1("Ω")


def test_pdf_leerer_graph():
    small = E.analyse_small("zufall", 6, 20, "nummern", "null", 3)
    large = E.analyse_large("grad4", "zufall", "null", 1)
    data = X.build_pdf(small, "zufall", "nummern", "null", "Dieser Graph hat keine Kante.", large, "grad4", E.VALUE_LABELS, 3)
    assert data[:5] == b"%PDF-"
