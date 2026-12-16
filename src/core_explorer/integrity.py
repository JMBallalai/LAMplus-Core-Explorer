"""
core_explorer.integrity
=======================

Step 0, checking: reports problems in the input and never edits it. Every
finding is one row with a severity: `block` stops the run (no depth column,
or no QualityFlag in QC mode), `warning` needs the user's attention, `info`
is context.

Fonte do dado: the workbook loaded by core_explorer.io.
Obtido em: per run.
Reproduzir: run_integrity_check(loaded) on the same file.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C
from .io import LoadedInput, numeric, section_key

COLUMNS = ["severity", "sheet", "issue", "column", "count", "examples"]


def _row(sev, sheet, issue, column="", count=0, examples=""):
    return {"severity": sev, "sheet": sheet, "issue": issue, "column": column,
            "count": int(count), "examples": str(examples)[:300]}


def _examples(idx, n=6):
    # Excel row numbers (header is row 1)
    return ", ".join(str(int(i) + 2) for i in list(idx)[:n])


def run_integrity_check(loaded: LoadedInput) -> pd.DataFrame:
    rows = []
    keys_by_sheet = {}
    names_by_key = {}
    for label, sh in loaded.sheets.items():
        df = sh.raw
        if sh.depth_col is None:
            rows.append(_row("block", label, "No depth column found", "", 0,
                             f"looked for {C.DEPTH_COL_CANDIDATES}"))
            continue
        if loaded.mode == "QC" and not sh.has_qc:
            rows.append(_row("block", label, "QC mode but no QualityFlag column", C.QF_COL))
        if sh.simple:
            rows.append(_row("info", label, "Simple table: one record placed by its "
                             + ("depth" if sh.file_depth_col else "age") + "; no sections",
                             sh.file_depth_col or sh.file_age_col or ""))
            if sh.est_error:
                rows.append(_row("info", label, "No counting error in the table: sqrt(counts) used as the error"))
        elif sh.section_col is None:
            rows.append(_row("warning", label, "No section column found; the whole sheet is treated as one section"))
        meas = sh.measurements()
        rows.append(_row("info", label, "Measurement rows (Rep0)", "", len(meas)))
        nrep = len(sh.replicates())
        rows.append(_row("info", label, "Replicate rows", "", nrep))

        depth = numeric(meas[sh.depth_col])
        miss = depth.isna()
        if miss.any():
            rows.append(_row("warning", label, "Missing or non-numeric depth", sh.depth_col, miss.sum(), _examples(meas.index[miss])))

        # element columns: blanks, text, zeros, negatives
        for eid, ec in sh.elements.items():
            col = meas[ec.area]
            num = numeric(col)
            text = col.notna() & num.isna()
            if text.any():
                rows.append(_row("warning", label, "Text in a numeric column", ec.area, text.sum(), _examples(meas.index[text])))
            blank = col.isna()
            if blank.any():
                rows.append(_row("warning", label, "Blank cells", ec.area, blank.sum(), _examples(meas.index[blank])))
            zero = num.eq(0)
            if zero.any():
                rows.append(_row("info", label, "Zero counts", ec.area, zero.sum(), _examples(meas.index[zero])))
            neg = num.lt(0)
            if neg.any():
                rows.append(_row("info", label, "Negative counts", ec.area, neg.sum(), _examples(meas.index[neg])))

        # sections, duplicated and decreasing depths
        sec = meas[sh.section_col].astype(str) if sh.section_col else pd.Series("all", index=meas.index)
        keys = sec.map(section_key)
        for k, n in zip(keys, sec):
            names_by_key.setdefault(k, {}).setdefault(label, set()).add(n)
        pos = pd.DataFrame({"key": keys, "depth": depth})
        dup = pos.duplicated(["key", "depth"], keep=False) & pos["depth"].notna()
        if dup.any():
            rows.append(_row("warning", label, "Duplicated position (same section and depth)", sh.depth_col,
                             dup.sum(), _examples(meas.index[dup])))
        dec = pos.groupby("key")["depth"].diff().lt(0)
        if dec.any():
            rows.append(_row("warning", label, "Depth decreases inside a section", sh.depth_col,
                             dec.sum(), _examples(meas.index[dec])))
        keys_by_sheet[label] = set(zip(pos["key"], pos["depth"].round(3)))

        if sh.has_qc:
            qf = meas[C.QF_COL].astype(str).str.strip()
            counts = qf.value_counts()
            for flag in ["QF0", "QF1", "QF2", "QF3", "INDETERMINATE"]:
                if counts.get(flag, 0):
                    sev = "warning" if flag == "INDETERMINATE" else "info"
                    note = "kept in the data" if flag == "INDETERMINATE" else ""
                    rows.append(_row(sev, label, f"Positions flagged {flag}", C.QF_COL, counts[flag], note))

    # same section written differently between voltages
    for k, per in names_by_key.items():
        allnames = set().union(*per.values())
        if len(allnames) > 1:
            detail = "; ".join(f"{lab}: {sorted(v)[0]}" for lab, v in per.items())
            rows.append(_row("warning", "all", "Section name differs between voltages", "Spectrum", len(allnames),
                             f"{k} -> {detail}"))

    # positions in one voltage but not another
    labels = list(keys_by_sheet)
    for a in labels:
        others = set().union(*(keys_by_sheet[b] for b in labels if b != a)) if len(labels) > 1 else set()
        if not others:
            continue
        only = keys_by_sheet[a] - set.intersection(*(keys_by_sheet[b] for b in labels))
        if only:
            ex = ", ".join(f"{k}@{d:g}" for k, d in sorted(only)[:6])
            rows.append(_row("warning", a, "Positions missing in another voltage", "", len(only), ex))

    out = pd.DataFrame(rows, columns=COLUMNS)
    order = {"block": 0, "warning": 1, "info": 2}
    return out.sort_values("severity", key=lambda s: s.map(order), kind="stable").reset_index(drop=True)


def has_blocking(report: pd.DataFrame) -> bool:
    return bool((report["severity"] == "block").any())
