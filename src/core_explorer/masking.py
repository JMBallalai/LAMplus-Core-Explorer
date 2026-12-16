"""
core_explorer.masking
=====================

Step 2, QC masking (QC mode only). For each voltage, blanks the element
values (Area, AreaStd, Chi2) at the positions the QC flagged in that
voltage. No row is removed: depth, metadata and the other voltages stay,
and a `Mask_<kV>` column says what was blanked and why. INDETERMINATE
positions are always kept and listed.

Fonte do dado: QualityFlag column written by lamplus-Avaatech-QC.
Obtido em: per run.
Reproduzir: apply_qc_mask(loaded, choice) with the same choice.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import config as C
from .io import LoadedInput, section_key, numeric


@dataclass
class MaskResult:
    choice: str
    frames: dict = field(default_factory=dict)        # label -> Rep0 rows, masked, with Mask_<kV>
    masked_keys: dict = field(default_factory=dict)   # label -> set of (section key, ruler mm)
    masked_cells: dict = field(default_factory=dict)  # label -> list of (row index, column) blanked
    summary: pd.DataFrame = None                      # sheet, flag, positions, cells
    indeterminate: pd.DataFrame = None                # positions flagged INDETERMINATE (kept)


def apply_qc_mask(loaded: LoadedInput, choice: str = C.DEFAULT_MASK_CHOICE) -> MaskResult:
    flags = C.MASK_CHOICES[choice]
    res = MaskResult(choice=choice)
    srows, irows = [], []
    for label, sh in loaded.sheets.items():
        meas = sh.measurements().copy()
        mask_col = f"Mask_{label}"
        meas[mask_col] = ""
        keys = (meas[sh.section_col].astype(str).map(section_key) if sh.section_col
                else pd.Series("all", index=meas.index))
        ruler = numeric(meas[sh.depth_col])
        res.masked_keys[label] = set()
        res.masked_cells[label] = []
        if sh.has_qc:
            qf = meas[C.QF_COL].astype(str).str.strip()
            hit = qf.isin(flags)
            cols = [c for ec in sh.elements.values() for c in (ec.area, ec.error, ec.chi2) if c]
            if hit.any():
                meas.loc[hit, cols] = np.nan
                meas.loc[hit, mask_col] = qf[hit]
                res.masked_keys[label] = set(zip(keys[hit], ruler[hit].round(3)))
                res.masked_cells[label] = [(i, c) for i in meas.index[hit] for c in cols]
            for flag in sorted(flags):
                n = int((qf == flag).sum())
                srows.append({"sheet": label, "flag": flag, "positions": n,
                              "cells": n * len(cols)})
            ind = qf.eq("INDETERMINATE")
            for i in meas.index[ind]:
                irows.append({"sheet": label, "section": keys[i], "ruler_mm": ruler[i],
                              "cause": meas.at[i, "QF_Cause"] if "QF_Cause" in meas else ""})
        res.frames[label] = meas
    res.summary = pd.DataFrame(srows, columns=["sheet", "flag", "positions", "cells"])
    res.indeterminate = pd.DataFrame(irows, columns=["sheet", "section", "ruler_mm", "cause"])
    return res


def no_mask(loaded: LoadedInput) -> MaskResult:
    """RAW mode, or the user chose not to mask: same structure, nothing blanked."""
    res = apply_qc_mask(loaded, "none")
    res.choice = "none"
    return res
