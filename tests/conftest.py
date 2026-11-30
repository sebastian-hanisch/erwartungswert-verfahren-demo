"""Gemeinsame Fixtures: die Mini-Instanzen, an denen jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import ewv_graph as G  # noqa: E402


@pytest.fixture
def pfad():
    """Pfad a-b-c-d (m = 3). Von Hand: Folge a, d, b, c ergibt die Treppe 3/2, 3/2, 3/2, 2, 2."""
    return G.path(4)


@pytest.fixture
def wuerfel():
    """Würfel Q3 (8 Knoten, 12 Kanten, 3-regulär, zweiteilbar)."""
    return G.cube(3)
