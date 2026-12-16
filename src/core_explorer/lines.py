"""
core_explorer.lines
===================

Atomic number, periodic-table position and X-ray line energy of each
element line, for ordering and labelling the elements.

Fonte do dado: assets/xray_lines.csv, generated with xraylib 4.3.0
(Schoonjans et al., 2011, Spectrochimica Acta B 66, 776-784,
doi:10.1016/j.sab.2011.09.011), each peak weighted by the radiative rates of its lines
(Ka = K-L2 + K-L3, Kb = K-M2 + K-M3, La = L3-M4 + L3-M5, Lb = L2-M4); checked against the NIOZ/Avaatech
XRF core scanner periodic table (differences <= 0.004 keV for Ka, Kb, La, Lb; Ba Kb 0.019 keV).
Obtido em: 2026-12-10.
Reproduzir: the generator lines are in the CSV header; xraylib.LineEnergy(Z, line).
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd

TABLE = Path(__file__).resolve().parents[2] / "assets" / "xray_lines.csv"
LINE_LABEL = {"Ka": "Kα", "Kb": "Kβ", "La": "Lα", "Lb": "Lβ"}


@lru_cache(None)
def table() -> pd.DataFrame:
    return pd.read_csv(TABLE, comment="#").set_index("Symbol")


def symbol(eid: str) -> str:
    return str(eid).split("_")[0].split(" ")[0]


def line_of(eid: str) -> str:
    """'Ka' unless the element id names another line (e.g. Ba_La -> 'La')."""
    parts = str(eid).split("_")
    return parts[1] if len(parts) > 1 and parts[1] in LINE_LABEL else "Ka"


def z(eid: str) -> int:
    t = table()
    s = symbol(eid)
    return int(t.at[s, "Z"]) if s in t.index else 999


def energy(eid: str, line: str | None = None) -> float:
    t = table()
    s, ln = symbol(eid), line or line_of(eid)
    if s not in t.index:
        return float("nan")
    v = t.at[s, f"{ln}_keV"]
    return float(v) if pd.notna(v) and v != "" else float("nan")


def label(eid: str) -> str:
    """e.g. 'Kα 6.40 keV' (Kβ in brackets when known)."""
    ln = line_of(eid)
    e = energy(eid, ln)
    if e != e:
        return ""
    other = {"Ka": "Kb", "La": "Lb"}.get(ln)
    e2 = energy(eid, other) if other else float("nan")
    tail = f" · {LINE_LABEL[other]} {e2:.2f}" if e2 == e2 else ""
    return f"{LINE_LABEL[ln]} {e:.2f}{tail} keV"


def position(zz: int) -> tuple:
    """(row, column) in an 18-column periodic table; lanthanides row 8, actinides row 9 (1-based)."""
    if zz == 1:
        return 1, 1
    if zz == 2:
        return 1, 18
    starts = [(3, 2), (11, 3), (19, 4), (37, 5), (55, 6), (87, 7)]
    for start, period in reversed(starts):
        if zz >= start:
            k = zz - start
            break
    if period in (2, 3):
        return period, (k + 1 if k < 2 else k + 11)
    if period in (4, 5):
        return period, k + 1
    # periods 6 and 7: f-block apart
    if k < 2:
        return period, k + 1
    if 2 <= k <= 16:                       # La..Lu / Ac..Lr
        return period + 2, k + 1          # f rows, columns 3..17
    return period, k - 13                  # Hf (k=17) -> column 4


def order_key(eid: str) -> tuple:
    return (z(eid), line_of(eid))
