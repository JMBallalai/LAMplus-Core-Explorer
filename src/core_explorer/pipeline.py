"""
core_explorer.pipeline
======================

Phase A in one call (command line and tests): steps 0-5 with the default
choices or those in RunParams. The work is done by analysis.Analysis, which
the interface runs step by step.

Fonte do dado: Avaatech XRF-CS workbook (RAW or QC output).
Obtido em: recorded per run in the workbook README.
Reproduzir: run_phase_a(RunParams(...)) or python -m core_explorer.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from .analysis import Analysis, RunParams  # noqa: F401  (RunParams re-exported)


def run_phase_a(p: RunParams, run_dir: Optional[Path] = None) -> dict:
    return Analysis(p).run_all(run_dir)
