"""
core_explorer.ratios
====================

Natural-log ratios computed straight from counts: ln(a/b) equals
clr(a) - clr(b), but unlike CLR it does not change when the element pool
changes. Includes the Rh scatter ratio inc/coh (rises with organic matter
and water). A ratio is blank where either count is missing or <= 0.

Fonte do dado: compiled counts of core_explorer.pool.
Obtido em: per run.
Reproduzir: ln_ratios(areas, ratio_list).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C


def ratio_name(a: str, b: str) -> str:
    return f"ln({a}/{b})"


def ln_ratios(areas: pd.DataFrame, ratios=None, include_scatter: bool = True) -> tuple:
    """Returns (DataFrame of ln ratios, list of notices for ratios that could not be made)."""
    ratios = C.DEFAULT_RATIOS if ratios is None else ratios
    out, notes, meaning = {}, [], {}
    for item in ratios:
        a, b = item[0], item[1]
        if a not in areas or b not in areas:
            notes.append(f"{ratio_name(a, b)} skipped: {a if a not in areas else b} not measured")
            continue
        num, den = areas[a], areas[b]
        ok = (num > 0) & (den > 0)
        out[ratio_name(a, b)] = np.log(num.where(ok) / den.where(ok))
        meaning[ratio_name(a, b)] = item[2] if len(item) > 2 else ""
    if include_scatter:
        inc, coh, label = C.SCATTER_RATIO
        if inc in areas and coh in areas:
            ok = (areas[inc] > 0) & (areas[coh] > 0)
            out[f"ln({label})"] = np.log(areas[inc].where(ok) / areas[coh].where(ok))
            meaning[f"ln({label})"] = "organic matter and water content (higher = more)"
        else:
            notes.append(f"ln({label}) skipped: Rh K-alpha scatter peaks not found")
    df = pd.DataFrame(out, index=areas.index)
    df.attrs["meaning"] = meaning
    return df, notes
