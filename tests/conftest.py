"""Gemeinsame Fixtures: die Mini-Instanzen, an denen jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import mtl_experimente as E  # noqa: E402


@pytest.fixture
def hand():
    """Handbeispiel: acht Schritte, Takt 10 (Zeiten 3, 5, 4, 7, 5, 3, 4, 7)."""
    return E.handbeispiel()
