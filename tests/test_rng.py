"""Zufallsgenerator: Kopie der Vorlage und der numpy-Baustein, Wort für Wort gleich."""

from pathlib import Path

import numpy as np
import pytest

import ewv_maxcut as M
import ewv_rng_np
from ewv_graph import derived_rng, gnp
from ewv_rng import SplitMix64

ROOT = Path(__file__).resolve().parent.parent
VORLAGE = ROOT.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"


def test_veroeffentlichte_referenzwerte_von_splitmix64():
    rng = SplitMix64(0)
    assert [rng.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]


def test_kopie_gleicht_der_vorlage():
    if not VORLAGE.exists():
        pytest.skip("Vorlage liegt nur im Website-Repo (in der CI nicht vorhanden)")
    lesen = lambda p: p.read_bytes().replace(b"\r\n", b"\n")  # noqa: E731
    assert lesen(ROOT / "ewv_rng.py") == lesen(VORLAGE)


@pytest.mark.parametrize("seed", [0, 1, 7, 999999, 2**64 - 1, 0x61C8864680B583EB])
def test_numpy_block_ist_bitgleich_zur_vorlage(seed):
    scalar, block = SplitMix64(seed), SplitMix64(seed)
    for count in (0, 1, 5, 1000):
        values = ewv_rng_np.block_u64(block, count)
        assert [int(v) for v in values] == [scalar.next_u64() for _ in range(count)]
        assert block.state == scalar.state


@pytest.mark.parametrize("cols", [1, 63, 64, 65, 130])
def test_muenzmatrix_nimmt_die_bits_der_vorlage(cols):
    scalar, block = SplitMix64(5), SplitMix64(5)
    matrix = ewv_rng_np.coin_matrix(block, 4, cols)
    for row in range(4):
        words = [scalar.next_u64() for _ in range((cols + 63) // 64)]
        assert matrix[row].tolist() == [(words[j // 64] >> (j % 64)) & 1 for j in range(cols)]
    assert block.state == scalar.state


def test_negative_zahl_wird_abgelehnt():
    with pytest.raises(ValueError):
        ewv_rng_np.block_u64(SplitMix64(1), -1)


def test_wuerfe_haengen_nicht_an_der_blockgroesse_und_sind_praefixe():
    graph = gnp(70, 0.1, derived_rng(3, 1))
    full = M.throw_values(graph, 500, derived_rng(3, 2), chunk=500)
    assert np.array_equal(full, M.throw_values(graph, 500, derived_rng(3, 2), chunk=7))
    assert np.array_equal(full[:100], M.throw_values(graph, 100, derived_rng(3, 2)))


def test_abgeleitete_stroeme_sind_keine_verschobenen_kopien():
    a = [derived_rng(1, 31, i).next_u64() for i in range(50)]
    assert len(set(a)) == 50
    first = derived_rng(1, 31)
    sequence = {first.next_u64() for _ in range(200)}
    assert not sequence & set(a)
