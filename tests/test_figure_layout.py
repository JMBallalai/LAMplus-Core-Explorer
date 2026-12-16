"""Layout of the figures: no overlapping panels, no text over another panel or another text, nothing outside
the page, tick labels of at least 8 pt (tools/figcheck.py), on the example workbook with three voltages.

Fonte: LAM+ XRF-CS Core Explorer 0.5.3 review. Obtido em: 2026-12-15.
Reproduzir: python -m pytest -q tests/test_figure_layout.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from simulate_figures import simulate  # noqa: E402

EXAMPLE = ROOT / "tests" / "data" / "example_three_energies_QC.xlsx"


def test_every_figure_passes_the_layout_check(tmp_path):
    rep = simulate(str(EXAMPLE), "EX", out=str(tmp_path), quick=False, verbose=False)
    assert len(rep) >= 80          # every figure and variant (85 with this workbook)
    bad = {k: v for k, v in rep.items() if v}
    assert not bad, bad
