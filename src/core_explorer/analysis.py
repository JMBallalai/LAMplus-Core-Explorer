"""
core_explorer.analysis
======================

One analysis of one core, step by step (Phase A, steps 0-5). The command
line (`pipeline.run_phase_a`) runs every step at once; the interface
(`app.py`) runs them one at a time, lets the user change the pool and the
voltage of each element, and comes back to step 3 to refine the pool
(pool v2, v3...). Figures are built by the same factories in both cases,
so what the interface shows is what is saved.

Fonte do dado: Avaatech XRF core scanner workbook (RAW) or its QC output
(lamplus-Avaatech-QC), optional RAW for replicates, section table, age model.
Obtido em: recorded per run in the workbook README (file names and MD5).
Reproduzir: Analysis(params).run_all() or the steps in order; session.json keeps every choice.
"""

from __future__ import annotations

import os
import datetime as dt
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from . import agemodel as A
from . import config as C
from . import lines as Lm
from . import explore as E
from . import figures as F
from . import masking as M
from . import pool as P
from . import ratios as R
from . import sections as S
from . import workbook as W
from .integrity import has_blocking, run_integrity_check
from .io import attach_replicates, find_replicate_file, helper_columns, read_workbook, section_key
from .session import Session, new_run_dir


@dataclass
class RunParams:
    input_path: str
    core: str
    output_root: str
    layout: str = "lamplus"
    raw_path: Optional[str] = None               # QC mode: RAW workbook for replicates (found next to the QC file)
    age_from_file: bool = True                    # hand-edited workbook: use its age column when no age file is given
    section_col: Optional[str] = None
    section_overrides: Optional[pd.DataFrame] = None
    section_source: str = "user"
    depth_method: str = "top_base"
    nominal_length_mm: Optional[float] = None
    edge_trim_cm: float = C.EDGE_TRIM_CM
    section_order: Optional[list] = None          # core order given by the user (sections, top first)
    rescan_use: dict = field(default_factory=dict)  # section measured more than once -> latest | first | all
    age_model_path: Optional[str] = None
    age_depth_unit: str = "cm"
    age_unit: str = "ka"
    age_sigma_level: str = "1σ"                   # what the uncertainty column of the tie points is
    age_interval: str = "95%"                     # what lower/upper of a ready model are
    age_uncertainty: bool = True                  # propagate the uncertainty when there is one (Monte Carlo)
    age_type_sigma: dict = field(default_factory=dict)  # type -> 1σ for tie points without one
    age_other_sigma: float = 0.0                  # 1σ for the other tie points without one (0 = exact)
    biplot_color: str = "depth"                   # depth | age | none (colour of the points only)
    biplot_pcs: tuple = (0, 1)                    # components on the biplot axes (0 = PC1)
    mask_choice: str = C.DEFAULT_MASK_CHOICE
    zero_rule: str = "drop"
    pool: Optional[list] = None                  # None: the suggested pool
    pool_remove: list = field(default_factory=list)
    voltages: dict = field(default_factory=dict)  # element -> voltage label chosen by the user
    pca_scaling: str = "correlation"             # correlation (default) | covariance | replicate
    ratios: Optional[list] = None
    smooth_points: int = 11                      # running median in the down-core figures


SECTION_TITLES = {"Order": "Section order", "Scan": "Measurement order", "Scans": "Times measured",
                  "Use": "Measurement used", "Section": "Section", "Top_mm": "Top (mm)", "Base_mm": "Base (mm)",
                  "First_mm": "First point given (mm)", "Last_mm": "Last point given (mm)",
                  "Ruler_min_mm": "First data point, ruler (mm)", "Ruler_max_mm": "Last data point, ruler (mm)",
                  "Data_top_cm": "First data point, composite (cm)", "Data_base_cm": "Last data point, composite (cm)",
                  "Step_mm": "Step (mm)", "N_points": "Data points", "Names": "Names in the file", "Flags": "Flags",
                  "Resolution": "Resolution"}
SECTION_EXPORT = ["Order", "Scan", "Section", "Top_mm", "Base_mm", "Ruler_min_mm", "Ruler_max_mm", "Data_top_cm",
                  "Data_base_cm", "Step_mm", "N_points", "Scans", "Use", "Names", "Flags", "Resolution"]
STEP_NAMES = {"0": "Load and check", "1": "Depth and age", "2": "QC masking", "3": "Element pool",
              "4": "CLR PCA", "5": "Export workbook and figures", "6": "Manual exploration", "7": "Compare versions"}
FIGURE_GROUPS = {"0": "Summary", "1": "Input and depth", "3": "Element pool", "4": "PCA", "5": "CLR and ratios"}
# never offered by "include all reliable": not sediment, the other voltage of an element, overlapped lines, doubtful lines,
# and the elements the LAM+ default leaves out (Cl, Co, Cu); the user can still tick any of them by hand
NOT_SENSIBLE = {"NOT_SEDIMENT", "DUPLICATE", "OVERLAP", "SUSPECT", "LAB_DEFAULT"}
NOT_OFFERED = {"NOT_SEDIMENT", "DUPLICATE", "OVERLAP"}   # instrument lines and overlapped lines: never in a pool


def _why(r) -> str:
    """Reason written in README for an element left out of the pool."""
    if r.get("note"):
        return r["note"]
    if r["exclusion_code"] == "QUALITY" and pd.notna(r.get("median_rel_err_pct")):
        return (f"{r['status']}: median counting error {r['median_rel_err_pct']:.1f}%, "
                f"counts <= 0 {r['pct_counts_le0']:.1f}%")
    return C.EXCLUSION_CODES.get(r["exclusion_code"], "")


def _keys(sh, fr):
    keys = fr[sh.section_col].astype(str).map(section_key) if sh.section_col else pd.Series("all", index=fr.index)
    ruler = pd.to_numeric(fr[sh.depth_col], errors="coerce").round(3)
    return keys, ruler


def _mark_edges(mres: M.MaskResult, loaded, edge_keys: set):
    """Blank the element values of edge-trimmed positions (row kept, Mask = EDGE)."""
    for label, sh in loaded.sheets.items():
        fr = mres.frames[label]
        keys, ruler = _keys(sh, fr)
        hit = pd.Series([(k, r) in edge_keys for k, r in zip(keys, ruler)], index=fr.index)
        hit &= fr[f"Mask_{label}"].eq("")
        if hit.any():
            cols = [c for ec in sh.elements.values() for c in (ec.area, ec.error, ec.chi2) if c]
            fr.loc[hit, cols] = np.nan
            fr.loc[hit, f"Mask_{label}"] = "EDGE"
            mres.masked_cells[label] += [(i, c) for i in fr.index[hit] for c in cols]
            mres.masked_keys[label] |= set(zip(keys[hit], ruler[hit]))


def _mark_rescans(mres: M.MaskResult, loaded, use: dict) -> int:
    """Blank the measurement of a section that is not used (Mask = RESCAN); rows kept."""
    if not use:
        return 0
    pos = S.positions(loaded)
    keep = S.rescan_keep(pos, use)
    n = 0
    for label, sh in loaded.sheets.items():
        fr = mres.frames[label]
        drop_rows = pos.loc[(pos["sheet"] == label) & ~keep, "row"]
        hit = fr.index.isin(drop_rows)
        if hit.any():
            cols = [c for ec in sh.elements.values() for c in (ec.area, ec.error, ec.chi2) if c]
            fr.loc[hit, cols] = np.nan
            fr.loc[hit, f"Mask_{label}"] = "RESCAN"
            n += int(hit.sum())
    return n



def _thin_dense_ages(pts: pd.DataFrame, step_cm: float = 2.0) -> pd.DataFrame:
    """Ages given at every scanner position (interpolated by hand) are kept on a regular grid of `step_cm`, so
    that the sedimentation rate is not dominated by the rounding of depth and age; the model itself does not
    change (it was linear between the original tie points)."""
    if len(pts) <= 400:
        return pts
    d, a = pts["depth_cm"].to_numpy(float), pts["age"].to_numpy(float)
    grid = np.arange(np.ceil(d.min() / step_cm) * step_cm, d.max(), step_cm)
    grid = np.unique(np.r_[d.min(), grid, d.max()])
    return pd.DataFrame({"depth_cm": grid, "age": np.interp(grid, d, a)})


def _start_worker(job: dict):
    """Start `python -m core_explorer.bgwrite <job>` (nothing of the app is re-imported, same on Windows);
    returns a function that waits and says whether the worker succeeded, or None when it could not start."""
    if os.environ.get("LAMPLUS_CE_NO_WORKERS"):
        return None
    import pickle
    import subprocess
    import sys
    import tempfile
    try:
        fd, path = tempfile.mkstemp(prefix="lamplus_ce_job_", suffix=".pkl")
        with os.fdopen(fd, "wb") as fh:
            pickle.dump(job, fh, protocol=pickle.HIGHEST_PROTOCOL)
        env = dict(os.environ)
        src = str(Path(__file__).resolve().parents[1])
        env["PYTHONPATH"] = src + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        env["MPLBACKEND"] = "Agg"
        proc = subprocess.Popen([sys.executable, "-m", "core_explorer.bgwrite", path], env=env,
                                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception:  # noqa: BLE001
        return None

    def wait() -> bool:
        proc.communicate()
        try:
            os.remove(path)
        except OSError:
            pass
        return proc.returncode == 0
    return wait


def _submit(fn, *args, **kw):
    """Run a workbook writer (a function of core_explorer.workbook) in a separate Python process while the
    figures are drawn here; returns a callable that waits for it. The worker is started with
    `python -m core_explorer.bgwrite <job>`, so nothing of the app is re-imported (same on Windows).
    LAMPLUS_CE_NO_WORKERS=1, or any failure to start, writes in this process instead."""
    w = _start_worker({"fn": fn.__name__, "args": args, "kw": kw})
    if w is None:
        return lambda: fn(*args, **kw)

    def wait():
        if not w():                      # the worker failed: write it here (a real error then raises here)
            fn(*args, **kw)
    return wait


class Analysis:
    """State of one analysis. Call the steps in order; step 3 and 4 can be repeated (refine pool)."""

    def __init__(self, p: RunParams, progress=None):
        self.p = p
        self.progress = progress or (lambda message, fraction=None: None)
        self.ses = Session(core=p.core, run_dir=None)
        self.t0 = dt.datetime.now()
        self.done = set()
        self.history = []            # one entry per pool version
        self.states = {}             # pool version -> full state of the analysis (to show, explore or save it)
        self.view = None             # the version shown now
        self.exports = []            # run folders written

    # ------------------------------------------------------------ step 0
    def step0(self) -> bool:
        """Read and check. Returns False when a blocking problem stops the analysis."""
        p, ses = self.p, self.ses
        self.progress(f"Reading {Path(p.input_path).name} (every voltage sheet)…", 0.05)
        self.loaded = read_workbook(p.input_path, p.section_col)
        ses.choose("0 Load and check", "input", f"{Path(p.input_path).name} (MD5 {self.loaded.md5})")
        ses.choose("0 Load and check", "mode", self.loaded.mode)
        ses.choose("0 Load and check", "workbook", self.loaded.kind)
        for sev, text in self.loaded.notes:
            ses.issue("0 Load and check", text, sev)
        if self.loaded.layout == "simple":
            lo = self.loaded
            axis = "depth" if lo.record_axis == "depth" else "age"
            ses.issue("0 Load and check", f"Simple table: the record is already placed by its {axis} "
                      f"(composite {axis}); no sections, no quality flags"
                      + ("" if lo.voltage_known else ", no voltage") + "; element counts only", "info")
            if not lo.voltage_known:
                ses.issue("0 Load and check", "The workbook does not say at which voltage each element was read: "
                          "every element of the table can go into the pool; the voltage rules of the LAM+ pool "
                          "cannot be checked")
        elif self.loaded.edited:
            sh0 = next(iter(self.loaded.sheets.values()))
            ses.issue("0 Load and check", f"Composite depth already in the workbook: column '{sh0.file_depth_col}' "
                      f"({sh0.file_depth_unit})"
                      + (f"; age from '{sh0.file_age_col}'" if self.loaded.has_file_age else "")
                      + ("; the section table is rebuilt from it" if sh0.section_col else ""), "info")
        if self.loaded.mode == "RAW" and self.loaded.layout != "simple":
            ses.issue("0 Load and check",
                      "No QC information (no QualityFlag column): nothing is masked and every output is marked NOT "
                      "QC-CHECKED" if self.loaded.other_lab else
                      "RAW mode: data not quality-checked; every output is marked NOT QC-CHECKED"
                      if not self.loaded.edited else
                      "No quality-flag column: if the flagged rows were removed by hand, nothing more is masked; "
                      "outputs are marked NOT QC-CHECKED")
        if self.loaded.mode == "RAW" and self.loaded.layout != "simple":
            rs = self.loaded.replicate_summary()
            detected = any(sh.replicates_detected for sh in self.loaded.sheets.values())
            ses.issue("0 Load and check",
                      (f"Replicates in the file: {rs}" + (" (no replicate column: repeated positions taken as "
                                                          "replicates)" if detected else "")
                       + "; used for the replicate RSD of each element and the “replicate” PCA scaling")
                      if rs else "No replicates in the file: the replicate RSD and the “replicate” PCA scaling are "
                                 "not available", "info")
        if not p.raw_path and self.loaded.mode == "QC":
            found = find_replicate_file(p.input_path)
            if found:
                p.raw_path = str(found)
                ses.issue("0 Load and check", f"Replicates read from {found.name}, found next to the QC file", "info")
        if p.raw_path and self.loaded.mode == "QC":
            self.progress(f"Reading the replicates from {Path(p.raw_path).name}…", 0.5)
            raw = read_workbook(p.raw_path, p.section_col)
            for n in attach_replicates(self.loaded, raw):
                ses.issue("0 Load and check", n, "info")
            ses.choose("0 Load and check", "replicates from", f"{Path(p.raw_path).name} (MD5 {raw.md5})")
        self.progress("Checking the data (blanks, text, duplicated positions, section names)…", 0.85)
        self.check = run_integrity_check(self.loaded)
        info = S.scan_info(S.positions(self.loaded))
        for r in info[info["Scans"] > 1].itertuples():
            ses.issue("0 Load and check", f"Section {r.Section} was measured {r.Scans} times (scans "
                      f"{', '.join('#' + str(n) for n in r.Scan_numbers)}); the latest measurement is used unless "
                      "you choose otherwise in step 1. The other one stays in the voltage sheets, marked RESCAN.")
        for _, r in self.check[self.check["severity"] != "info"].iterrows():
            ses.issue("0 Load and check", f"{r['sheet']}: {r['issue']} ({r['column']}) x{r['count']}: {r['examples']}",
                      r["severity"])
        self.labels = list(self.loaded.sheets)
        self.vcol = F.voltage_colors(self.labels)
        self.info = F.FigureInfo(core=p.core, source=Path(p.input_path).name, stamp=ses.stamp)
        self.blocked = has_blocking(self.check)
        self.done = {0}
        return not self.blocked

    @property
    def qf_counts(self) -> Optional[pd.DataFrame]:
        if self.loaded.mode != "QC":
            return None
        return pd.DataFrame({lab: sh.measurements()[C.QF_COL].astype(str).str.strip().value_counts()
                             for lab, sh in self.loaded.sheets.items()}).T.fillna(0).astype(int)

    # ------------------------------------------------------------ step 1
    def step1(self):
        p, ses, loaded = self.p, self.ses, self.loaded
        table = S.suggest_section_table(loaded)
        if p.section_overrides is not None and len(p.section_overrides):
            table = S.apply_user_table(table, p.section_overrides, p.section_source)
            ses.choose("1 Depth and age", "section overrides",
                       f"{len(p.section_overrides)} sections from {p.section_source}")
        order = p.section_order
        if order is None and p.section_overrides is not None and "Order" in p.section_overrides \
                and p.section_overrides["Order"].notna().any():
            o = p.section_overrides.dropna(subset=["Order"]).sort_values("Order")
            order = [str(x) if str(x) in set(table["Section"]) else section_key(str(x)) for x in o["Section"]]
        if order:
            table = S.set_order(table, order)
            ses.choose("1 Depth and age", "core order", "set by the user: " + ", ".join(order[:6])
                       + ("..." if len(order) > 6 else ""))
        for sec, use in (p.rescan_use or {}).items():
            hit = (table["Section"] == sec) & (table["Scans"] > 1)
            if hit.any() and use in S.USE_OPTIONS:
                table.loc[hit, "Use"] = use
                table.loc[hit, "Resolution"] = table.loc[hit, "Resolution"].fillna("").map(
                    lambda r_: "; ".join(x for x in r_.split("; ") if x and not x.startswith("latest measurement used")))
                table.loc[hit, "Resolution"] = table.loc[hit, "Resolution"].map(
                    lambda r_: "; ".join(filter(None, [r_, f"{use} measurement used (chosen by the user)"])))
        self.rescan_use = {r["Section"]: r["Use"] or "latest" for _, r in table.iterrows() if r["Scans"] > 1}
        simple = loaded.layout == "simple"
        if simple or (loaded.edited and p.depth_method == "file"):
            if simple:
                p.depth_method = "file"
                if p.edge_trim_cm:
                    ses.log("1 Depth and age", "Edge trim not applied: a simple table has no sections")
                p.edge_trim_cm = 0.0
            table = table.assign(Flags="", Resolution="")
        ses.choose("1 Depth and age", "depth method", p.depth_method)
        anchor_col = "Top_mm"
        known = table["Top_mm"].notna() | (table["First_mm"].notna() if p.depth_method == "measured" else False)
        unknown = table.loc[~known, "Section"].tolist() if p.depth_method not in ("stack", "file") else []
        if unknown:
            ses.issue("1 Depth and age", f"No {anchor_col} for {len(unknown)} sections ({', '.join(unknown[:8])}"
                      f"{'...' if len(unknown) > 8 else ''}): placed right below the section above (continuity assumed)")
            miss = table["Section"].isin(unknown) & (table["Resolution"].fillna("") == "")
            table.loc[miss, "Resolution"] = "no top known: placed right below the section above (continuity assumed)"
        for _, r in table[table["Flags"] != ""].iterrows():
            if r["Resolution"]:
                ses.issue("1 Depth and age", f"Section {r['Section']}: {r['Flags']} -> {r['Resolution']}", "info")
            else:
                ses.issue("1 Depth and age", f"Section {r['Section']}: {r['Flags']} (not resolved)")
        pos = S.positions(loaded)
        if p.depth_method == "file":
            if simple and not loaded.edited:
                # age only: the rows are placed by their age; the depth axis becomes the order of the positions
                rank = pos["Ruler_mm"].rank(method="dense")
                pos["File_depth_mm"] = rank.to_numpy(float) * 10.0
                ses.issue("1 Depth and age", "No depth in the table: the record is placed by its age; the depth "
                          "axis of the figures and workbook shows the position number (1, 2, 3...) instead of cm", "info")
            elif not loaded.edited:
                raise ValueError("This workbook has no composite depth column: choose another depth method")
            else:
                pos["File_depth_mm"] = self._file_values(pos, "depth")
        pos["Composite_mm"] = S.composite_depth(pos, table, p.depth_method, p.nominal_length_mm)
        if p.depth_method == "file" and not simple:
            # sections of the workbook placed by its composite depth: top and base of the data of each section
            ext = pos.groupby("Section")["Composite_mm"].agg(["min", "max"])
            fill = table["Top_mm"].isna() & table["Section"].isin(ext.index)
            if fill.any():
                table = table.astype({"Top_mm": float, "Base_mm": float})   # pandas >= 3.1: no float into int columns
                table.loc[fill, "Top_mm"] = table.loc[fill, "Section"].map(ext["min"]).round(1)
                table.loc[fill, "Base_mm"] = table.loc[fill, "Section"].map(ext["max"]).round(1)
                table.loc[fill, "Source"] = "composite column"
                table = S.check_section_table(S.order_sections(table))
        nodepth = pos["Composite_mm"].isna()
        if nodepth.any():
            ses.issue("1 Depth and age", f"{int(nodepth.sum())} positions without composite depth "
                      f"(sections: {', '.join(sorted(pos.loc[nodepth, 'Section'].unique()))})")
        self.breaks = S.depth_breaks(pos.dropna(subset=["Composite_mm"]), table)
        for _, b in self.breaks.iterrows():
            ses.issue("1 Depth and age", f"Composite depth does not increase from {b['section']} to {b['next_section']} "
                      f"(end {b['end_mm']:.0f} mm, next start {b['next_start_mm']:.0f} mm)")
        if self.breaks.empty:
            ses.log("1 Depth and age", "Composite depth increases to the end of the record")
        self.age_model = None
        pos["Age"] = np.nan
        file_age = (not p.age_model_path and (p.age_from_file or (simple and not loaded.edited)) and loaded.has_file_age)
        if p.age_model_path or file_age:
            if file_age:
                am = self._file_age_model(pos)
            else:
                am = A.read_age_file(p.age_model_path, p.age_depth_unit, p.age_unit, p.age_sigma_level,
                                     p.age_interval)
                am = A.fill_uncertainty(am, p.age_type_sigma, p.age_other_sigma)
            if am.kind == "model":
                am.method = "as_given"
            elif p.age_uncertainty and am.has_uncertainty:
                self.progress("Age model: Monte Carlo draws of the tie-point ages…", 0.6)
                am = A.monte_carlo(am)
            for n in am.notes:
                ses.issue("1 Depth and age", f"Age model: {n}")
            ages = A.age_at(am, pos["Composite_mm"] / 10.0)
            ages.index = pos.index
            if file_age:          # the ages of the workbook are used exactly as given at each position
                exact = self._file_values(pos, "age")
                ages["Age"] = np.where(np.isfinite(exact), exact, ages["Age"].to_numpy(float))
            pos = pd.concat([pos.drop(columns="Age"), ages], axis=1)
            rec = pos["Composite_mm"].dropna() / 10
            md = am.points["depth_cm"]
            if rec.min() < md.min() or rec.max() > md.max():
                ses.issue("1 Depth and age", f"Record spans {rec.min():.1f}-{rec.max():.1f} cm; the age model covers "
                          f"{md.min():.1f}-{md.max():.1f} cm; positions outside have no age", "info")
            ses.choose("1 Depth and age", "age model", f"{am.file} ({am.kind}, depth {am.depth_unit}, age {am.age_unit})")
            ses.choose("1 Depth and age", "age uncertainty", A.method_text(am))
            self.age_model = am
        ses.choose("1 Depth and age", "edge trim (cm)", p.edge_trim_cm)
        edge = S.edge_mask(pos, table, p.edge_trim_cm)
        self.edge_keys = set(zip(pos.loc[edge, "Section"], pos.loc[edge, "Ruler_mm"].round(3)))
        self.age_cols = [c for c in pos.columns if c.startswith("Age ")]
        self.depth_tab = pos.drop_duplicates(["Section", "Ruler_mm"])[["Section", "Ruler_mm", "Composite_mm", "Age"]
                                                                      + self.age_cols]
        self.has_age = bool(self.depth_tab["Age"].notna().any())
        self.dmap = self.depth_tab.assign(Ruler_mm=self.depth_tab["Ruler_mm"].round(3)).set_index(["Section", "Ruler_mm"])
        self.flag_state = {r["Section"]: ("resolved" if r["Resolution"] else "not resolved")
                           for _, r in table.iterrows() if r["Flags"]}
        self.ext = pos.groupby("Section")["Composite_mm"].agg(["min", "max"]).dropna()
        kept = pos[S.rescan_keep(pos, self.rescan_use)] if "Scan_of_section" in pos else pos
        ext_cm = kept.groupby("Section")["Composite_mm"].agg(["min", "max"]) / 10.0
        table = table.copy()
        table["Data_top_cm"] = table["Section"].map(ext_cm["min"])
        table["Data_base_cm"] = table["Section"].map(ext_cm["max"])
        self.table, self.pos = table, pos
        self.done = {0, 1}

    def _file_values(self, pos: pd.DataFrame, what: str) -> np.ndarray:
        """Composite depth (mm) or age (ka) of every position, from the columns of a hand-edited workbook."""
        out = np.full(len(pos), np.nan)
        for label, sh in self.loaded.sheets.items():
            hit = (pos["sheet"] == label).to_numpy()
            rows = pos.loc[hit, "row"]
            if what == "depth":
                v = pd.to_numeric(sh.raw.loc[rows, sh.file_depth_col], errors="coerce").to_numpy(float)
                v = v * {"mm": 1.0, "cm": 10.0, "m": 1000.0}[sh.file_depth_unit]
            else:
                v = pd.to_numeric(sh.raw.loc[rows, sh.file_age_col], errors="coerce").to_numpy(float) * sh.file_age_factor
            out[hit] = v
        return out

    def _file_age_model(self, pos: pd.DataFrame) -> A.AgeModel:
        """A hand-edited workbook with an age column: depth-age pairs used as a ready model (no uncertainty)."""
        d = (pos["Composite_mm"] / 10.0).to_numpy(float)
        a = self._file_values(pos, "age")
        pts = _thin_dense_ages(pd.DataFrame({"depth_cm": d, "age": a}).dropna()
                               .groupby("depth_cm", as_index=False)["age"].mean().sort_values("depth_cm"))
        if len(pts) < 2:
            raise ValueError("The age column of the workbook has fewer than two values")
        pts["lower"], pts["upper"] = np.nan, np.nan
        sh0 = next(iter(self.loaded.sheets.values()))
        am = A.AgeModel(kind="model", points=pts.reset_index(drop=True),
                        file=f"{Path(self.p.input_path).name} (column {sh0.file_age_col})", age_unit="ka")
        am.method = "as_given"
        if (np.diff(pts["age"].to_numpy()) < 0).any():
            am.notes.append("age decreases with depth somewhere in the age column of the workbook")
        return am

    def removed_in_file(self) -> dict:
        """{voltage: (QF2/QF3 positions, of which already empty in the file)}: values removed by hand after QC."""
        out = {}
        for label, sh in self.loaded.sheets.items():
            if not sh.has_qc:
                continue
            fl = sh.raw[C.QF_COL].astype(str).str.strip()
            bad = fl.isin(["QF2", "QF3"])
            areas = sh.raw[[ec.area for ec in sh.elements.values()]].apply(pd.to_numeric, errors="coerce")
            out[label] = (int(bad.sum()), int((bad & areas.isna().all(axis=1)).sum()))
        return out

    def file_age_preview(self) -> Optional[A.AgeModel]:
        """The age model held by the workbook (its depth and age columns), before step 1 runs; None when the
        workbook has no age column, or no depth column to place it on before the composite depth is built."""
        if not self.loaded.has_file_age or not self.loaded.edited:
            return None
        parts = []
        for sh in self.loaded.sheets.values():
            dep = pd.to_numeric(sh.raw[sh.file_depth_col], errors="coerce") * {"mm": 0.1, "cm": 1.0,
                                                                                 "m": 100.0}[sh.file_depth_unit]
            age = pd.to_numeric(sh.raw[sh.file_age_col], errors="coerce") * sh.file_age_factor
            parts.append(pd.DataFrame({"depth_cm": dep.to_numpy(float), "age": age.to_numpy(float)}))
        pts = _thin_dense_ages(pd.concat(parts).dropna().assign(depth_cm=lambda x: x["depth_cm"].round(3))
                               .groupby("depth_cm", as_index=False)["age"].mean().sort_values("depth_cm"))
        if len(pts) < 2:
            return None
        pts["lower"], pts["upper"] = np.nan, np.nan
        sh0 = next(iter(self.loaded.sheets.values()))
        am = A.AgeModel(kind="model", points=pts.reset_index(drop=True),
                        file=f"{Path(self.p.input_path).name} (column {sh0.file_age_col})", age_unit="ka")
        am.method = "as_given"
        if (np.diff(pts["age"].to_numpy()) < 0).any():
            am.notes.append("age decreases with depth somewhere in the age column of the workbook")
        return am

    # ------------------------------------------------------------ step 2
    def step2(self):
        p, ses, loaded = self.p, self.ses, self.loaded
        if loaded.mode == "QC" and p.mask_choice != "none":
            mres = M.apply_qc_mask(loaded, p.mask_choice)
        else:
            mres = M.no_mask(loaded)
        ses.choose("2 QC masking", "mask", mres.choice if loaded.mode == "QC" else "not applicable (RAW)")
        _mark_edges(mres, loaded, self.edge_keys)
        n_rescan = _mark_rescans(mres, loaded, self.rescan_use)
        if n_rescan:
            ses.log("2 QC masking", f"{n_rescan} rows of sections measured more than once set aside (RESCAN)")
        for _, r in mres.summary.iterrows():
            ses.log("2 QC masking", f"{r['sheet']}: {r['positions']} positions {r['flag']} masked ({r['cells']} cells)")
        if mres.indeterminate is not None and len(mres.indeterminate):
            ses.issue("2 QC masking", f"{len(mres.indeterminate)} INDETERMINATE positions kept in the data")
        else:
            ses.log("2 QC masking", "No INDETERMINATE positions")
        n_edge = sum(1 for lab in mres.frames for v in mres.frames[lab][f"Mask_{lab}"] if v == "EDGE")
        ses.log("2 QC masking", f"Edge trim blanked {n_edge} rows (all voltages)")
        self.mres = mres
        self.n_masked = len(set().union(*[set(mres.masked_keys[l]) for l in self.labels]))
        self._set_note()
        self.suspects = P.suspect_checks(loaded, mres)
        self.done = {0, 1, 2}

    def _set_note(self):
        self.info.note = ((f"QC mask {self.mres.choice}" if self.loaded.mode == "QC" else "NOT QC-CHECKED")
                          + f"  ·  pool v{self.ses.pool_version}")

    # ------------------------------------------------------------ step 3
    def step3_candidates(self, voltages: Optional[dict] = None):
        """Voltage per element (user choices win), compiled table and element quality."""
        ses = self.ses
        ses.drop_issues(("3", "4", "5"))
        self.user_voltages = dict(voltages if voltages is not None else self.p.voltages)
        choice = P.voltage_choice(self.loaded, self.mres, self.suspects, self.user_voltages)
        for (eid, lab), reasons in self.suspects.items():
            row = choice[(choice["element"] == eid) & (choice["voltage"] == lab)]
            if len(row) and not row["chosen"].iloc[0] and eid not in self.user_voltages:
                other = choice[(choice["element"] == eid) & choice["chosen"]]["voltage"].iloc[0]
                ses.issue("3 Element pool", f"{eid} read at {other} instead of {lab}, because {lab} is doubtful: "
                          f"{'; '.join(reasons)}")
        self.choice = choice
        self.meta, self.areas, self.errs, self.chis, self.masks = P.build_compiled(self.loaded, self.mres, choice,
                                                                                    self.depth_tab)
        self.rsd = P.replicate_rsd(self.loaded, choice, self.mres)
        q = P.element_quality(self.areas, self.errs, self.chis, choice, self.rsd)
        lo = self.loaded
        if any(sh.est_error for sh in lo.sheets.values()):
            # the counting error of a simple table is sqrt(counts): the status is a rough guide only
            est = "counting error estimated as sqrt(counts) (no error column in the table)"
            q["method_note"] = [("; ".join(filter(None, [m_, est]))) if c_ != "DUPLICATE" else m_
                                for m_, c_ in zip(q["method_note"], q["suggested_code"])]
            ses.issue("3 Element pool", "No counting error in the table: the quality status uses sqrt(counts) as the "
                      "error, a rough guide only; look at the profiles before you trust an element", "info")
        if not lo.voltage_known:
            ses.issue("3 Element pool", "No information on the voltage each element was read at: only the elements "
                      "of the table are offered, and the voltage rules of the LAM+ pool are not applied")
        self.quality_base = q
        self.volt_of = choice[choice["chosen"]].set_index("element")["voltage"].to_dict()
        self.done = {d for d in self.done if d < 3}

    def element_table(self) -> pd.DataFrame:
        """One row per element (chosen voltage), with the other voltages it was measured at."""
        q = self.quality_base
        t = q[q["suggested_code"] != "DUPLICATE"].copy()
        t["voltages"] = t["element"].map(lambda e: list(self.choice.loc[self.choice["element"] == e, "voltage"]))
        t["note"] = [("; ".join(filter(None, [n_, m_]))) for n_, m_ in zip(t["note"], t["method_note"])]
        return t.sort_values(["Z", "element"], kind="stable").reset_index(drop=True)

    def suggested_pool(self) -> list:
        q = self.quality_base
        return q.loc[q["in_pool_default"], "element"].tolist()

    def all_pool(self) -> list:
        """Literally every element measured in the sediment ("include all"): only instrument and overlapped lines
        and the other voltage of an element stay out."""
        t = self.element_table()
        return t.loc[~t["suggested_code"].isin(NOT_OFFERED), "element"].tolist()

    def sensible_pool(self) -> list:
        """Every reliable element for a first exploratory PCA ("include all reliable")."""
        t = self.element_table()
        ok = ~t["suggested_code"].isin(NOT_SENSIBLE) & (t["status"] != "Reject")
        return t.loc[ok, "element"].tolist()

    def step3_pool(self, pool: Optional[list] = None, note: str = ""):
        """Set the pool (None: the suggested one) and build the CLR input."""
        p, ses = self.p, self.ses
        if self.history:
            ses.pool_version = max(h["version"] for h in self.history) + 1
            self._set_note()
        elif 4 in self.done:
            ses.pool_version += 1
            self._set_note()
        default = self.suggested_pool()
        if pool is None:
            pool = p.pool if p.pool is not None else default
        pool = [e for e in pool if e in self.areas.columns and e not in set(p.pool_remove)]
        q = self.quality_base.copy()
        q["in_pool"] = q["element"].isin(pool) & (q["suggested_code"] != "DUPLICATE")
        removed = set(default) - set(pool)
        q["exclusion_code"] = np.where(q["in_pool"], "",
                                       np.where(q["element"].isin(removed | set(p.pool_remove)), "USER",
                                                np.where(q["suggested_code"] != "", q["suggested_code"], "QUALITY")))
        added = [e for e in pool if e not in default]
        added_why = {}
        for e in added:
            r = q[q["element"] == e].iloc[0]
            was = r["suggested_code"] or ("QUALITY" if r["status"] != "Good" else "")
            added_why[e] = f"was {was}: {r['note'] or r['status']}" if was else ""
            q.loc[q["element"] == e, "voltage_note"] = "; ".join(
                x for x in [r["voltage_note"], f"added by the user ({added_why[e]})" if was else "added by the user"] if x)
        self.quality = q
        pool = sorted(pool, key=Lm.order_key)
        self.pool = pool
        for _, r in q[(q["exclusion_code"] == "SUSPECT")].iterrows():
            ses.issue("3 Element pool", f"{r['element']} ({r['voltage']}) left out of the pool as doubtful: {r['note']}")
        for e in added:
            ses.issue("3 Element pool", f"{e} added to the pool by the user" + (f" ({added_why[e]})" if added_why[e] else ""))
        self.labd = q[q["exclusion_code"] == "LAB_DEFAULT"]
        if len(self.labd):
            ses.issue("3 Element pool", "Left out of the LAM+ default pool (can be added back): "
                      + "; ".join(f"{r['element']} ({r['note']})" for _, r in self.labd.iterrows()), "info")
        multi = self.choice[self.choice["chosen"] & self.choice["measured_at"].str.contains(",")]
        ses.choose("3 Element pool", "voltage per element", "; ".join(f"{r.element}: {r.voltage}" for r in multi.itertuples()))
        ses.choose("3 Element pool", "zero rule", p.zero_rule)
        ses.choose("3 Element pool", f"pool v{ses.pool_version}", ", ".join(pool))
        self.pr = P.build_pca_input(self.meta, self.areas, pool, p.zero_rule)
        if self.pr.n_left_out:
            ses.issue("3 Element pool", f"{self.pr.n_left_out} of {self.pr.n_positions} positions have a blank or "
                      f"non-positive value in at least one pool element: left out of CLR and PCA, kept in Compiled",
                      "info")
        self.pool_note = note or ("first pool" if ses.pool_version == 1 else "refined pool")
        self.done = {d for d in self.done if d < 3} | {3}

    # ------------------------------------------------------------ step 4
    def step4(self):
        p, ses = self.p, self.ses
        ses.choose("4 CLR PCA", "scaling", p.pca_scaling)
        pca = E.run_clr_pca(self.pr.clr, self.pool, p.pca_scaling, None)
        ses.log("4 CLR PCA", f"pool v{ses.pool_version}: {pca['n_significant']} PCs pass parallel analysis; "
                f"N_eff = {pca['n_eff']:.0f}")
        low = pca["low_loading"]
        if low["suggest_LOW_LOADING"].any():
            ses.issue("4 CLR PCA", "LOW_LOADING suggestion (not applied): "
                      + ", ".join(low.loc[low["suggest_LOW_LOADING"], "element"]), "info")
        self.pca = pca
        k_sig = max(2, pca["n_significant"])
        self.sc = pca["scores"].iloc[:, :k_sig].copy()
        self.sc.index = self.pr.clr.index
        self.vt = pca["variance_table"]
        prev = self.history[-1]["pool"] if self.history else []
        self.history = [h for h in self.history if h["version"] != ses.pool_version]
        self.history.append({
            "version": ses.pool_version, "date": dt.datetime.now(), "pool": list(self.pool),
            "added": [e for e in self.pool if prev and e not in prev], "removed": [e for e in prev if e not in self.pool],
            "positions": len(self.pr.clr), "n_pcs": pca["n_significant"],
            "pc1": float(self.vt.iloc[0]["explained_variance_pct"]), "pc2": float(self.vt.iloc[1]["explained_variance_pct"]),
            "pcs_pct": [float(v) for v in self.vt["explained_variance_pct"].iloc[:max(1, pca["n_significant"])]],
            "note": self.pool_note,
            # snapshot to look back at this version in the interface
            "quality": self.quality.copy(), "variance": self.vt.copy(), "loadings": pca["loadings"].copy(),
            "scores": self._scores_table(), "voltages": dict(self.volt_of),
            "clr": self._clr_table(), "settings": self.settings(), "age": self._age_snapshot()})
        self.rat, notes = R.ln_ratios(self.areas, p.ratios)
        for n in notes:
            ses.issue("5 Export", n, "info")
        self.ratio_defs = []
        for item in (p.ratios or C.DEFAULT_RATIOS):
            name = R.ratio_name(item[0], item[1])
            if name in self.rat.columns:
                self.ratio_defs.append((name, item[0], item[1]))
        inc, coh, lab_sc = C.SCATTER_RATIO
        if f"ln({lab_sc})" in self.rat.columns:
            self.ratio_defs.append((f"ln({lab_sc})", inc, coh))
        self.done |= {4}
        self.states[ses.pool_version] = self._capture()
        self.view = ses.pool_version

    # ------------------------------------------------------------ pool versions
    _SHARED = {"p", "progress", "ses", "t0", "done", "history", "states", "view", "exports", "loaded", "check",
               "labels", "vcol", "blocked"}

    def _capture(self) -> dict:
        """Everything a version needs to be shown, explored or written again."""
        import copy
        st = {k: v for k, v in self.__dict__.items() if k not in self._SHARED}
        st["p"] = copy.deepcopy(self.p)
        st["info"] = copy.copy(self.info)
        st["_rat_defs"] = list(getattr(self, "ratio_defs", []))
        st["_choices"] = copy.deepcopy(self.ses.choices)       # the README of each version lists its own choices
        st["_issues"] = copy.deepcopy(self.ses.issues)
        return st

    def activate(self, version: int):
        """Show (and explore, and write) pool version `version`; the refine loop goes on from it."""
        import copy
        if version not in self.states or version == self.view:
            return
        st = self.states[version]
        for k, v in st.items():
            if k == "p":
                self.p = copy.deepcopy(v)
            elif k == "info":
                self.info = copy.copy(v)
            elif not k.startswith("_"):
                setattr(self, k, v)
        self.ratio_defs = list(st.get("_rat_defs", []))
        if "_choices" in st:
            self.ses.choices = copy.deepcopy(st["_choices"])
            self.ses.issues = copy.deepcopy(st["_issues"])
        self.ses.pool_version = version
        self.view = version
        self._set_note()

    @property
    def versions(self) -> list:
        return sorted(self.states)

    def figure_list(self, version: int) -> list:
        """[(label, description)] of the figures written for a version (every significant biplot pair)."""
        shown = self.view
        self.activate(version)
        try:
            return [(f[0], f[2]) for f in self.figures(all_pairs=True)]
        finally:
            if shown is not None:
                self.activate(shown)

    def settings(self) -> dict:
        """The choices behind a pool version (what can differ between two versions)."""
        p, am = self.p, self.age_model
        return {"Pool": ", ".join(self.pool), "Elements": len(self.pool),
                "Voltages changed by the user": "; ".join(f"{e}: {v}" for e, v in self._voltage_overrides()) or "none",
                "PCA scaling": self.pca["scaling"] if hasattr(self, "pca") else p.pca_scaling,
                "Zeros and negatives": {"drop": "position left out", "half_min": "half the smallest positive"}.get(
                    p.zero_rule, p.zero_rule),
                "QC mask": self.mres.choice if hasattr(self, "mres") else "",
                "Depth method": p.depth_method, "Section edges (cm)": p.edge_trim_cm,
                "Age model": (f"{am.file} ({am.kind}; {am.method.replace('_', ' ')})" if am is not None else "none"),
                "Positions in the PCA": len(self.pr.clr) if hasattr(self, "pr") else ""}

    def _voltage_overrides(self) -> list:
        """(element, voltage) where the user's voltage differs from the automatic pick, in pool order."""
        if not hasattr(self, "choice") or "suggested" not in self.choice:
            return []
        auto = self.choice[self.choice["suggested"]].set_index("element")["voltage"].to_dict()
        return [(e, self.volt_of[e]) for e in self.pool if e in auto and self.volt_of.get(e) != auto[e]]

    def _clr_table(self) -> pd.DataFrame:
        """clr of the pool elements at every position in the PCA (to compare versions)."""
        clr = self.pr.clr
        out = pd.DataFrame({"Section": clr.index.get_level_values(0), "Section depth (mm)": clr.index.get_level_values(1),
                            "Composite depth (cm)": clr["Composite_depth_cm"].to_numpy(),
                            "Age": clr["Age"].to_numpy() if "Age" in clr else np.nan})
        for e in self.pool:
            out[e] = clr[e].to_numpy()
        return out

    def _age_snapshot(self) -> Optional[dict]:
        am = self.age_model
        if am is None:
            return None
        g = A.grid(am, step_cm=max(0.5, float(am.points["depth_cm"].max() - am.points["depth_cm"].min()) / 800))
        return {"label": f"{am.file} ({am.kind}; {am.method.replace('_', ' ')})", "unit": self.p.age_unit,
                "points": am.points.copy(), "grid": g, "kind": am.kind}

    def _scores_table(self) -> pd.DataFrame:
        """PC scores of the significant components with depth and age (one row per position in the PCA)."""
        clr = self.pr.clr
        out = pd.DataFrame({"Section": clr.index.get_level_values(0), "Section depth (mm)": clr.index.get_level_values(1),
                            "Composite depth (cm)": clr["Composite_depth_cm"].to_numpy()})
        if "Age" in clr and clr["Age"].notna().any():
            out[f"Age ({self.p.age_unit})"] = clr["Age"].to_numpy()
        for c in self.sc.columns:
            out[f"{c} score"] = self.sc[c].to_numpy()
        return out

    @property
    def low_loading(self) -> list:
        if 4 not in self.done:
            return []
        low = self.pca["low_loading"]
        return low.loc[low["suggest_LOW_LOADING"], "element"].tolist()

    # ------------------------------------------------------------ overview
    def cards(self) -> list:
        """Key numbers (value, label) for the summary of the page and of Figure 0.1."""
        out = []
        if 1 in self.done:
            dmax = float(np.nanmax(self.pos["Composite_mm"])) / 10
            out += [(f"{len(self.table)}", "sections") if self.loaded.layout != "simple" else
                    ("1", "record (" + self.loaded.record_axis + " from the file)"),
                    (f"{self.pos.drop_duplicates(['Section', 'Ruler_mm']).shape[0]:,}", "positions"),
                    (f"{dmax / 100:.1f} m" if dmax > 1000 else f"{dmax:.0f} cm", "composite depth")]
        if 2 in self.done:
            out.append((f"{self.n_masked:,}",
                        f"masked positions ({self.mres.choice})" if self.loaded.mode == "QC" else "masked (RAW)"))
        if 3 in self.done:
            out.append((f"{len(self.pool)}", "elements in the pool"))
        if 4 in self.done:
            k = max(1, self.pca["n_significant"])
            out += [(f"{self.pca['n_significant']}", "significant PCs"),
                    (f"{self.vt.iloc[:k]['explained_variance_pct'].sum():.0f}%", f"variance in PC1-PC{k}")]
        return out

    @property
    def status(self) -> str:
        return ("NOT QC-CHECKED (simple table)" if self.loaded.layout == "simple"
                else "NOT QC-CHECKED (RAW workbook)" if self.loaded.mode == "RAW"
                else f"QC workbook; masked: {self.mres.choice}" if 2 in self.done else "QC workbook")

    # ------------------------------------------------------------ figures
    def figures(self, all_pairs: bool = False) -> list:
        """(label, slug, description, sheet, factory(kicker) -> Figure) for every figure available now.

        all_pairs: one biplot for every pair of significant components (what is written to disk, so the files
        never depend on the axes chosen on screen); otherwise one biplot with the axes in p.biplot_pcs."""
        p, info = self.p, self.info
        F.set_record_axis("order" if self.loaded.layout == "simple" and self.loaded.record_axis == "age" else "depth")
        figs = []
        if 4 in self.done:
            figs.append(("Fig 0.1", "summary", "Visual summary of the session", "README", self._summary_figure))
        if 1 not in self.done:
            return figs
        table, ext, pos = self.table, self.ext, self.pos
        if self.loaded.layout != "simple":
            figs.append(("Fig 1.1", "sections", "Sections on the composite scale", "Section_Depths",
                         lambda k: F.sections_figure(table, ext, info=info, kicker=k)))
        order_only = self.loaded.layout == "simple" and self.loaded.record_axis == "age"
        if self.age_model is not None and not order_only:     # an age-only table has no depth to model
            am = self.age_model
            figs.append(("Fig 1.2", "age-model", "Age model and sedimentation rate", "Age_Model",
                         lambda k: F.age_model_figure(am, pos["Composite_mm"] / 10, info=info, kicker=k)))
        n1 = 3 if self.age_model is not None and not order_only else 2
        for i, (label, sh) in enumerate(self.loaded.sheets.items()):
            meas = sh.measurements()
            keys, ruler = _keys(sh, meas)
            dcm = pd.Series(self.dmap["Composite_mm"].reindex(list(zip(keys, ruler))).values / 10.0, index=meas.index)
            vals = pd.DataFrame({eid: pd.to_numeric(meas[ec.area], errors="coerce")
                                 for eid, ec in sorted(sh.elements.items(), key=lambda kv: Lm.order_key(kv[0]))})
            flags = meas[C.QF_COL].astype(str).str.strip() if sh.has_qc else None
            fc = {k2: C.QF_COLORS[k2] for k2 in ("QF2", "QF3", "INDETERMINATE")} if sh.has_qc else None
            deep, pale = self.vcol[label]
            gone = (flags.isin(["QF2", "QF3"]) & vals.isna().all(axis=1)).sum() if sh.has_qc else 0
            sub = (f"Peak area counts at {label}, before masking"
                   + ("; QF2, QF3 and INDETERMINATE positions marked" if sh.has_qc else
                      " · quality flags not found in the file" if self.loaded.edited else " · NOT QC-CHECKED")
                   + (f"; {gone} QF2/QF3 positions already empty in the file, ticked on the depth axis" if gone else ""))

            ttl = f"Element counts at {label}" if sh.voltage_known else f"Element counts, sheet {label}"
            sub = sub if sh.voltage_known else sub.replace(f"Peak area counts at {label}", "Counts of the table")

            def _f(k, dcm=dcm, vals=vals, flags=flags, fc=fc, deep=deep, pale=pale, label=label, sub=sub, ttl=ttl, **kw):
                return F.downcore_figure(dcm, vals, info=info, kicker=k, title=ttl,
                                         subtitle=sub, colors={c: (deep, pale) for c in vals.columns},
                                         sublabels={c: "counts" for c in vals.columns}, flags=flags, flag_colors=fc,
                                         smooth=p.smooth_points, **kw)
            figs.append((f"Fig 1.{n1 + i}", f"counts-{label}", f"{label} element counts vs depth, QF marked", label, _f))
        if 3 not in self.done:
            return figs
        pool, pr, meta, areas = self.pool, self.pr, self.meta, self.areas
        volt_of, vcol = self.volt_of, self.vcol
        pool_colors = {e: vcol[volt_of[e]] for e in pool}
        vlegend = [(v, vcol[v][0], "box") for v in self.labels if v in set(volt_of[e] for e in pool)]
        figs.append(("Fig 3.1", "pool-counts", "Pool elements (counts) vs depth after masking", "Compiled",
                     lambda k, **kw: F.downcore_figure(meta["Composite_depth_cm"], areas[pool], info=info, kicker=k,
                                                       title="Pool elements after masking",
                                                       subtitle="Peak area counts of the elements that enter the PCA, "
                                                                "each at its chosen voltage; masked positions are gaps",
                                                       colors=pool_colors,
                                                       sublabels={e: f"{volt_of[e]} · counts" for e in pool},
                                                       smooth=p.smooth_points, legend_extra=vlegend, **kw)))
        figs.append(("Fig 3.2", "pca-raw-vs-clr", "PCA on standardized counts beside PCA on CLR", "CLR",
                     lambda k: F.raw_vs_clr_figure(E.raw_vs_clr(pr.pca_input, pr.clr, pool),
                                                   pr.clr["Composite_depth_cm"].to_numpy(), info=info, kicker=k)))
        if 4 not in self.done:
            return figs
        pca, sc, vt = self.pca, self.sc, self.vt
        dpc = pr.clr["Composite_depth_cm"].to_numpy()
        pc_sub = {c: f"{vt.iloc[i]['explained_variance_pct']:.1f}% of variance" for i, c in enumerate(sc.columns)}
        age_s = pr.clr["Age"] if "Age" in pr.clr else None
        if all_pairs:
            n_s = min(max(2, int(pca["n_significant"])), len(vt))
            pairs = [(i, j) for i in range(n_s) for j in range(i + 1, n_s)]
        else:
            pairs = [(int(p.biplot_pcs[0]), int(p.biplot_pcs[1])) if p.biplot_pcs else (0, 1)]
        for n_, (bx, by) in enumerate(pairs):
            lab = "Fig 4.1" if len(pairs) == 1 else f"Fig 4.1{chr(97 + n_)}"
            slug = "biplot" if not all_pairs else f"biplot-pc{bx + 1}-pc{by + 1}"
            figs.append((lab, slug, f"CLR PCA biplot PC{bx + 1}-PC{by + 1}", "PCA_Scores",
                         lambda k, bx=bx, by=by: F.pca_biplot_figure(pca, dpc, info=info, kicker=k,
                                                                     color_by=p.biplot_color, pcs=(bx, by),
                                                                     age=age_s, age_unit=p.age_unit)))
        figs.append(("Fig 4.2", "scree", "Scree with parallel analysis", "PCA_Results",
                     lambda k: F.scree_figure(pca, info=info, kicker=k)))
        figs.append(("Fig 4.3", "loadings", "Loadings", "PCA_Results",
                     lambda k: F.loadings_figure(pca, info=info, kicker=k)))
        figs.append(("Fig 4.4", "scores-depth", "PC scores vs depth", "PCA_Scores",
                     lambda k, **kw: F.downcore_figure(pr.clr["Composite_depth_cm"], sc, info=info, kicker=k,
                                                       title="Principal component scores",
                                                       subtitle=f"Scores of the components that pass parallel analysis "
                                                                f"(CLR PCA on the {pca['scaling']})",
                                                       sublabels=pc_sub, smooth=p.smooth_points, compact=False, **kw)))
        if self.has_age:
            figs.append(("Fig 4.5", "scores-age", "PC scores vs age", "PCA_Scores",
                         lambda k, **kw: F.downcore_figure(pr.clr["Composite_depth_cm"], sc, info=info, kicker=k,
                                                           title="Principal component scores against age",
                                                           subtitle="Scores of the components that pass parallel "
                                                                    "analysis" + self._band_note(),
                                                           sublabels=pc_sub, axis="age", age=pr.clr["Age"],
                                                           age_unit=p.age_unit, smooth=p.smooth_points, compact=False,
                                                           bands=self.age_bands(sc, pr.clr["Composite_depth_cm"]),
                                                           **kw)))
        rat = self.rat
        meaning = rat.attrs.get("meaning", {})
        figs.append(("Fig 5.1", "clr-depth", "Pool elements in CLR vs depth", "CLR",
                     lambda k, **kw: F.downcore_figure(pr.clr["Composite_depth_cm"], pr.clr[pool], info=info, kicker=k,
                                                       title="Pool elements in centred log-ratio",
                                                       subtitle="clr(X) = ln(X / geometric mean of the pool), for the "
                                                                "positions where every pool element has a positive count",
                                                       colors=pool_colors, sublabels={e: "clr" for e in pool},
                                                       smooth=p.smooth_points, legend_extra=vlegend, compact=False, **kw)))
        if self.has_age:
            figs.append(("Fig 5.2", "clr-age", "Pool elements in CLR vs age", "CLR",
                         lambda k, **kw: F.downcore_figure(pr.clr["Composite_depth_cm"], pr.clr[pool], info=info,
                                                           kicker=k, title="Pool elements in centred log-ratio against age",
                                                           subtitle="clr(X) = ln(X / geometric mean of the pool)"
                                                                    + self._band_note(),
                                                           colors=pool_colors, sublabels={e: "clr" for e in pool},
                                                           axis="age", age=pr.clr["Age"], age_unit=p.age_unit,
                                                           smooth=p.smooth_points, compact=False, legend_extra=vlegend,
                                                           bands=self.age_bands(pr.clr[pool], pr.clr["Composite_depth_cm"]),
                                                           **kw)))
        n5 = 3 if self.has_age else 2
        figs.append((f"Fig 5.{n5}", "ratios-depth", "Main ln ratios vs depth", "Ln_Ratios",
                     lambda k, **kw: F.downcore_figure(meta["Composite_depth_cm"], rat, info=info, kicker=k,
                                                       title="Main element ratios",
                                                       subtitle="Natural-log ratios of counts (pool-independent); "
                                                                "label under each ratio: what it is commonly used for",
                                                       sublabels={c: meaning.get(c, "") for c in rat.columns},
                                                       smooth=p.smooth_points, compact=False, **kw)))
        if self.has_age:
            figs.append(("Fig 5.4", "ratios-age", "Main ln ratios vs age", "Ln_Ratios",
                         lambda k, **kw: F.downcore_figure(meta["Composite_depth_cm"], rat, info=info, kicker=k,
                                                           title="Main element ratios against age",
                                                           subtitle="ln ratios of counts" + self._band_note(),
                                                           sublabels={c: meaning.get(c, "") for c in rat.columns},
                                                           axis="age", age=meta["Age"], age_unit=p.age_unit,
                                                           smooth=p.smooth_points, compact=False,
                                                           bands=self.age_bands(rat, meta["Composite_depth_cm"]), **kw)))
        return figs

    def _band_note(self) -> str:
        am = self.age_model
        if am is not None and am.method == "monte_carlo":
            return "; shaded: 95 % range from the age-model uncertainty"
        return ""

    def age_bands(self, values: pd.DataFrame, depth_cm) -> Optional[dict]:
        """{column: (age grid, low, high)}: 95 % range of each series placed on the ages of 200 Monte Carlo draws."""
        am = self.age_model
        if am is None or am.method != "monte_carlo":
            return None
        key = (tuple(values.columns), len(values), self.ses.pool_version)
        cache = getattr(self, "_band_cache", {})
        if key in cache:
            return cache[key]
        reals = A.realizations(am, np.asarray(depth_cm, float))
        d = np.asarray(depth_cm, float)
        order = np.argsort(d, kind="stable")
        reals = reals[:, order]
        age_c = A.age_at(am, d[order])["Age"].to_numpy()
        g = np.linspace(np.nanmin(age_c), np.nanmax(age_c), 900)
        smooth = max(self.p.smooth_points, int(round(np.isfinite(d).sum() / 300)))
        out = {}
        for c in values.columns:
            lo, hi = A.series_band(reals, values[c].to_numpy(float)[order], g, smooth)
            out[c] = (g, lo, hi)
        cache[key] = out
        self._band_cache = cache
        return out

    @staticmethod
    def kicker(label: str) -> str:
        num = label.split()[1]
        return f"Figure {num}  ·  {FIGURE_GROUPS[num.split('.')[0]]}"

    def _summary_figure(self, k):
        q = self.quality
        chips = q[q["suggested_code"] != "DUPLICATE"][["element", "voltage"]].assign(
            in_pool=q["in_pool"], code=q["exclusion_code"], switch=q["voltage_note"])
        ov = {"cards": self.cards(), "subtitle": f"{Path(self.p.input_path).name}  ·  {self.status}  ·  "
                                                 f"{len(self.labels)} voltages"}
        return F.summary_figure(ov, self.qf_counts, chips, info=self.info, vcolors=self.vcol, kicker=k)

    # ------------------------------------------------------------ manual exploration (step 6)
    def explore_series(self, items: list, kind: str) -> pd.DataFrame:
        """Columns for the manual exploration: kind counts | clr | ratio (items 'a/b')."""
        if kind == "counts":
            return self.areas[[e for e in items if e in self.areas.columns]]
        if kind == "clr":
            return self.pr.clr[[e for e in items if e in self.pr.clr.columns]].reindex(self.meta.index)
        out = {}
        for it in items:
            a, b = it.split("/")
            ra, rb = self.areas[a], self.areas[b]
            out[f"ln({a}/{b})"] = np.log(ra.where(ra > 0) / rb.where(rb > 0))
        return pd.DataFrame(out, index=self.meta.index)

    def explore_pcs(self, pcs: list, versions: list) -> pd.DataFrame:
        """PC scores for the manual exploration: one column per PC and pool version ('PC1 · v2'), on the positions
        of the version shown; the sign of each PC of the other versions is aligned with the first version."""
        hist = {h["version"]: h for h in self.history}
        versions = [v for v in versions if v in hist] or [self.view]
        out, ref = {}, {}
        for v in versions:
            sc = hist[v]["scores"]
            idx = pd.MultiIndex.from_arrays([sc["Section"], sc["Section depth (mm)"]])
            for k in pcs:
                col = f"PC{k} score"
                if col not in sc:
                    continue
                s_ = pd.Series(sc[col].to_numpy(float), index=idx)
                s_ = s_[~s_.index.duplicated()].reindex(self.meta.index)
                if k in ref:
                    both = ref[k].notna() & s_.notna()
                    if both.sum() > 2 and np.corrcoef(ref[k][both], s_[both])[0, 1] < 0:
                        s_ = -s_
                else:
                    ref[k] = s_
                out[f"PC{k} · v{v}"] = s_.to_numpy()
        order = sorted(out, key=lambda c: (int(c.split()[0][2:]), versions.index(int(c.split("v")[-1]))))
        return pd.DataFrame({c: out[c] for c in order}, index=self.meta.index)

    # ------------------------------------------------------------ step 5
    def export_versions(self, plan: dict, run_root: Optional[Path] = None) -> list:
        """Write several pool versions at once, one run folder each.

        plan: {version: {"workbook": bool, "figures": [figure labels] | True | False}}. The version shown before
        is shown again afterwards."""
        shown, out = self.view, []
        for k, v in enumerate(sorted(plan)):
            self.activate(v)
            item = plan[v]
            base = self.progress
            self.progress = lambda m, f=None, k=k: base(f"pool v{v}: {m}", None if f is None else
                                                        (k + f) / len(plan))
            try:
                out.append(self.export(figures=item.get("figures", True), workbook=item.get("workbook", True),
                                       age_workbook=item.get("age_workbook")))
            finally:
                self.progress = base
        if shown is not None:
            self.activate(shown)
        return out

    def export(self, run_dir: Optional[Path] = None, figures=True, workbook: bool = True,
               age_workbook: Optional[bool] = None) -> dict:
        """Write the workbook (unless workbook=False), the figures (True: all; a list: those labels; False: none)
        and the session files to a new run folder."""
        p, ses = self.p, self.ses
        ses.run_dir = Path(run_dir) if run_dir else new_run_dir(p.output_root, p.core, p.layout,
                                                                pool_version=ses.pool_version)
        ses.figures = []
        loaded, meta, areas, masks, pool, pr, pca = self.loaded, self.meta, self.areas, self.masks, self.pool, self.pr, self.pca
        quality, table, flag_state, labels = self.quality, self.table, self.flag_state, self.labels
        has_age, volt_of, vt, sc, rat, mres = self.has_age, self.volt_of, self.vt, self.sc, self.rat, self.mres
        cross = [t for t, a, b in self.ratio_defs if volt_of.get(a) != volt_of.get(b)]
        ses.choose("5 Export", "ratios", ", ".join(rat.columns))

        age_t = f"Age ({p.age_unit})"
        pos_cols = {"Section": "Section", "Ruler_mm": "Section depth (mm)", "Composite_depth_cm": "Composite depth (cm)",
                    "Age": age_t}
        m_reset = meta.reset_index().rename(columns=pos_cols)
        if not has_age:
            m_reset = m_reset.drop(columns=[age_t], errors="ignore")
        elem_title = {e: f"{e} {volt_of.get(e, '')} (counts)".replace("  ", " ") for e in areas.columns}
        compiled = pd.concat([m_reset, areas.reset_index(drop=True).rename(columns=elem_title),
                              masks.reset_index(drop=True).rename(columns=lambda c: f"Mask ({c.replace('Mask_', '')})")],
                             axis=1)
        compiled["Section flag"] = m_reset["Section"].map(
            lambda s: f"{flag_state[s]}: see Section_Depths" if s in flag_state else "").values

        def _row_fills(sections) -> dict:
            return {i: (W.FLAG_FILL if flag_state[s] == "resolved" else W.FLAG_OPEN_FILL)
                    for i, s in enumerate(sections) if s in flag_state}

        clr_meta = pr.clr.reset_index().rename(columns=pos_cols)
        if not has_age:
            clr_meta = clr_meta.drop(columns=[age_t], errors="ignore")
        clr_tab = clr_meta.rename(columns={e: f"clr({e})" for e in pool})
        keep_pos = [c for c in clr_tab.columns if not c.startswith("clr(")]
        z = pr.clr[pool]
        if pca["scaling"].startswith("correlation"):
            z, ztitle = (z - z.mean()) / z.std(), "z-score"
        else:
            z, ztitle = z - z.mean(), "centred"
        pin_tab = pd.concat([clr_tab[keep_pos], z.reset_index(drop=True).rename(columns=lambda e: f"clr({e}) {ztitle}")],
                            axis=1)
        scores_tab = pd.concat([clr_tab[keep_pos],
                                pca["scores"].reset_index(drop=True).rename(columns=lambda c: f"{c} score")], axis=1)
        var_tab = vt.rename(columns={"component": "Component", "explained_variance_pct": "Explained variance (%)",
                                     "cumulative_pct": "Cumulative variance (%)", "eigenvalue": "Eigenvalue",
                                     "parallel_threshold": "Parallel analysis 95% threshold",
                                     "passes_parallel": "Passes parallel analysis",
                                     "separated_north": "Separated from next (North's rule)"})
        chart_series = pd.concat([rat.reset_index(drop=True),
                                  sc.reindex(meta.index).reset_index(drop=True).rename(columns=lambda c: f"{c} score")],
                                 axis=1)
        cmeta = m_reset[["Composite depth (cm)"] + ([age_t] if has_age else [])]
        chart_tab, bin_cm = W.chart_data(cmeta.rename(columns={"Composite depth (cm)": "Composite_depth_cm"}), chart_series)
        chart_tab = chart_tab.rename(columns={"Composite_depth_cm": "Composite depth (cm)"})
        chart_groups = [("Main ratios (ln)", list(rat.columns)),
                        ("Principal component scores", [f"{c} score" for c in sc.columns])]

        vframes, vflags = {}, {}
        for label, sh in loaded.sheets.items():
            fr = mres.frames[label].copy()
            keys, ruler = _keys(sh, fr)
            idx = list(zip(keys, ruler))
            mask_col = fr.pop(f"Mask_{label}")
            fr = fr.drop(columns=helper_columns(fr.columns))
            fr["Composite depth (cm)"] = self.dmap["Composite_mm"].reindex(idx).values / 10.0
            if has_age:
                fr[age_t] = self.dmap["Age"].reindex(idx).values
            fr[f"Mask ({label})"] = mask_col.values
            fr["Section flag"] = [f"{flag_state[k]}: see Section_Depths" if k in flag_state else "" for k in keys]
            vframes[label] = fr
            vflags[label] = _row_fills(keys)

        # the workbooks are written by a worker process while the figures are drawn here
        readme = self._readme(cross, age_t)
        wb_path = ses.run_dir / f"{ses.bloco}.xlsx"
        waits = []
        if workbook:
            self.progress("Writing the workbook and drawing the figures…", 0.05)
            waits.append((_submit(
                W.write_workbook, wb_path, readme=readme,
                section_table=None if loaded.layout == "simple" else table[[c for c in SECTION_EXPORT if c in table]
                                    + (["First_mm", "Last_mm"] if p.depth_method == "measured" else [])]
                .rename(columns=SECTION_TITLES),
                age_model=self.age_model.display_table() if self.age_model is not None else None,
                voltage_frames=vframes, masked_cells=mres.masked_cells,
                flagged_rows=vflags, compiled=compiled, compiled_flag_rows=_row_fills(m_reset["Section"]),
                element_columns=elem_title, clr=clr_tab, ratio_frame=m_reset.copy(),
                ratio_defs=self.ratio_defs, pca_input=pin_tab, pca_variance=var_tab,
                pca_loadings=pca["loadings"].rename_axis("Element"), pca_scores=scores_tab,
                chart_table=chart_tab, chart_bin_cm=bin_cm, chart_groups=chart_groups, age_unit=p.age_unit,
                sheet_names=self.voltage_sheet_names()), f"Workbook written: {wb_path.name}"))
        if age_workbook is None:
            age_workbook = workbook                      # by default the age model goes with the main workbook
        if age_workbook and self.age_model is not None:
            am_path = ses.run_dir / f"{p.core}_CoreExplorer_{ses.stamp}_age-model.xlsx"
            waits.append((_submit(W.write_age_workbook, am_path, **self.age_tables(), title=f"{p.core}  ·  age model",
                                  method=A.method_text(self.age_model), notes=self.age_model.notes,
                                  references=C.REFERENCES, age_unit=p.age_unit),
                          f"Age model workbook written: {am_path.name}"))

        # figures, summary first; every pair of significant PCs gets its biplot
        figs = self.figures(all_pairs=True) if figures else []
        if isinstance(figures, (list, tuple, set)):
            want = set(figures)
            figs = [f for f in figs if f[0] in want or f[0].rstrip("abcdefghij") in want]
        if not figures:
            ses.log("5 Export", "Workbook only: figures not written (they can be written later "
                                              "from the same pool, or downloaded one by one in the interface)")
        # numbering and file names are fixed first; a worker process draws every other figure meanwhile
        first = sum(1 for f in ses.figures if f["bloco"] == ses.bloco) + 1
        plan = []
        for i, (label, slug, desc, sheet, factory) in enumerate(figs):
            stem = f"{ses.bloco}-{first + i:02d}.{slug}"
            plan.append((label, stem, desc, factory))
            ses.figures.append({"bloco": ses.bloco, "n": first + i, "label": label, "file": f"{stem}.png",
                                "description": desc, "sheet": sheet})
        fdir = ses.run_dir / "figures"
        theirs = [x for i, x in enumerate(plan) if i % 2 == 1] if len(plan) > 3 else []
        fig_wait = None
        if theirs:
            prog, self.progress = self.progress, None
            try:
                fig_wait = _start_worker({"fn": "figures", "analysis": self, "dir": str(fdir),
                                          "jobs": [(lab, stem) for lab, stem, _, _ in theirs]})
            except Exception:  # noqa: BLE001
                fig_wait = None
            finally:
                self.progress = prog
        mine = plan if fig_wait is None else [x for x in plan if x not in theirs]
        for i, (label, stem, desc, factory) in enumerate(mine):
            self.progress(f"Figure {i + 1} of {len(mine)}" + (" (the others in parallel)" if fig_wait else "")
                          + f": {desc}…", 0.05 + 0.8 * i / max(1, len(mine)))
            F.save_png_svg(factory(self.kicker(label)), fdir / f"{stem}.png")
        if fig_wait is not None:
            self.progress("Finishing the figures drawn in parallel…", 0.86)
            if not fig_wait():                     # worker failed: draw its share here
                for label, stem, desc, factory in theirs:
                    F.save_png_svg(factory(self.kicker(label)), fdir / f"{stem}.png")
            for label, stem, desc, factory in theirs:
                if not (fdir / f"{stem}.png").exists():
                    F.save_png_svg(factory(self.kicker(label)), fdir / f"{stem}.png")
        for label, stem, desc, factory in plan:
            ses.log("figures", f"{label} saved as {stem}.png (+ .svg)")

        if waits:
            self.progress("Finishing the workbook…", 0.92)
        for wait_, msg in waits:
            wait_()
            ses.log("5 Export", msg)
        summary = [f"Input {Path(p.input_path).name} ({loaded.kind})",
                   ("one record, composite " + loaded.record_axis + " from the file" if loaded.layout == "simple" else
                    f"{len(table)} sections; composite depth by {p.depth_method}; {len(self.breaks)} depth breaks"),
                   f"Masked: {mres.choice}; pool v{ses.pool_version} of {len(pool)} elements; "
                   f"{len(pr.clr)} of {pr.n_positions} positions in the PCA",
                   f"{pca['n_significant']} PCs pass parallel analysis (PC1 {vt.iloc[0]['explained_variance_pct']:.1f}%, "
                   f"PC2 {vt.iloc[1]['explained_variance_pct']:.1f}%)",
                   f"Run time {(dt.datetime.now() - self.t0).seconds} s"]
        ses.write_files(summary)
        self.done |= {5}
        self.exports.append(ses.run_dir)
        return {"run_dir": ses.run_dir, "session": ses, "loaded": loaded, "check": self.check, "table": table,
                "positions": self.pos, "mask": mres, "choice": self.choice, "meta": meta, "areas": areas,
                "quality": quality, "pool": pool, "pool_result": pr, "pca": pca, "ratios": rat, "workbook": wb_path,
                "summary": summary, "suspects": self.suspects}

    def _readme(self, cross: list, age_t: str) -> dict:
        p, ses, q = self.p, self.ses, self.quality
        meta, pr, pca, vt = self.meta, self.pr, self.pca, self.vt
        elements_tab = pd.DataFrame({
            "Element": q["element"], "Voltage": q["voltage"], "Measured at": q["measured_at"],
            "Median counts": q["median_counts"].round(0), "Median counting error (%)": q["median_rel_err_pct"],
            "Counts <= 0 (%)": q["pct_counts_le0"], "Replicate RSD (%)": q["replicate_rsd_pct"],
            "Status": q["status"], "In pool": np.where(q["in_pool"], "yes", ""), "Code": q["exclusion_code"],
            "Reason (left out) or note": [_why(r) if not r["in_pool"] else (r["voltage_note"] or "")
                                          for _, r in q.iterrows()]})
        green = W.GREEN_FILL
        elements_tab.attrs["row_fills"] = {
            i: (W.FLAG_FILL if (c == "SUSPECT" or (ip == "yes" and note)) else green if ip == "yes" else None)
            for i, (c, ip, note) in enumerate(zip(elements_tab["Code"], elements_tab["In pool"],
                                                  elements_tab["Reason (left out) or note"]))}
        dmin, dmax = np.nanmin(meta["Composite_depth_cm"]), np.nanmax(meta["Composite_depth_cm"])
        switches = [f"{r['element']} {r['voltage_note']}" for _, r in q.iterrows()
                    if r["voltage_note"] and "read at" in r["voltage_note"]]
        fs = self.flag_state
        overview = [
            ("Input", f"{Path(p.input_path).name}  ·  MD5 {self.loaded.md5}"),
            ("Quality status", self.status),
            ("Replicates", Path(p.raw_path).name if p.raw_path else
             ("from the input file: " + self.loaded.replicate_summary()) if self.loaded.replicate_summary()
             else "none"),
            ("Voltages", ", ".join(self.labels)),
            ("Sections", f"{len(self.table)} ({len(fs)} flagged: {sum(v == 'resolved' for v in fs.values())} resolved, "
                         f"{sum(v != 'resolved' for v in fs.values())} not resolved)"),
            ("Composite depth", f"{dmin:.1f} to {dmax:.1f} cm ({p.depth_method}; edge trim {p.edge_trim_cm} cm)"),
            ("Age", f"{np.nanmin(meta['Age']):.1f} to {np.nanmax(meta['Age']):.1f} {p.age_unit}: "
                    f"{A.method_text(self.age_model)}" if self.has_age else "no age model"),
            ("Element pool", f"pool v{ses.pool_version}, {len(self.pool)} elements: {', '.join(self.pool)}"),
            ("Voltage changes", "; ".join(switches) if switches else "none"),
            ("PCA", f"{len(pr.clr)} of {pr.n_positions} positions (zeros and negatives: "
                    f"{'dropped' if p.zero_rule == 'drop' else 'half the minimum positive'}); "
                    f"{pca['n_significant']} PCs pass parallel analysis; PC1 {vt.iloc[0]['explained_variance_pct']:.1f}%, "
                    f"PC2 {vt.iloc[1]['explained_variance_pct']:.1f}%"),
            ("Ratios crossing voltages", ", ".join(cross) if cross else "none"),
        ]
        dc = self.check[self.check["severity"] != "info"][["severity", "sheet", "issue", "column", "count", "examples"]]
        dc = dc.rename(columns=str.capitalize).rename(columns={"Examples": "Example Excel rows"})
        dc.attrs["spans"] = [1, 1, 3, 2, 1, 6]
        fig_tab = pd.DataFrame([{"Figure": f["label"], "File": f["file"], "What it shows": f["description"],
                                 "Sheet": f["sheet"]} for f in ses.figures])
        if fig_tab.empty:
            fig_tab = pd.DataFrame({"Result": ["Workbook only: no figure was written in this run"]})
        else:
            fig_tab.attrs["spans"] = [1, 6, 5, 2]
        iss_tab = (pd.DataFrame([{"Id": i["id"], "Severity": i["severity"], "Step": i["step"], "Message": i["message"]}
                                 for i in ses.issues]) if ses.issues else pd.DataFrame({"Result": ["No issue"]}))
        if ses.issues:
            iss_tab.attrs["spans"] = [1, 1, 2, 10]
        attention = [i["message"] for i in ses.issues
                     if i["severity"] in ("warning", "error") and "Section name differs" not in i["message"]]
        attention += [i["message"] for i in ses.issues if "added to the pool by the user" in i["message"]]
        if fs:
            n_open = sum(v != "resolved" for v in fs.values())
            attention.append(f"{len(fs)} sections flagged ({len(fs) - n_open} resolved, {n_open} not resolved): "
                             "see Section_Depths; their rows are highlighted in the voltage sheets and in Compiled")
        if len(self.labd):
            attention.append("Left out of the LAM+ default pool (can be added back): " + ", ".join(self.labd["element"]))
        choices_tab = pd.DataFrame([{"Step": s_, "Choice": k, "Value": str(v)}
                                    for s_, kv in ses.choices.items() for k, v in kv.items()])
        choices_tab.attrs["spans"] = [3, 3, 8]
        vh = pd.DataFrame([{"Version": f"pool v{h['version']}" + ("  (this workbook)" if h["version"] == ses.pool_version
                                                                   else ""),
                            "Date": f"{h['date']:%Y-%m-%d %H:%M}", "PCA": h.get("settings", {}).get("PCA scaling", ""),
                            "PCs": h["n_pcs"], "Elements in the pool": f"{len(h['pool'])}: {', '.join(h['pool'])}"}
                           for h in self.history])
        vh.attrs["spans"] = [2, 2, 2, 1, 7]
        sheets_tab = W.sheet_description_table(list(self.voltage_sheet_names().values()), self.age_model is not None,
                                               sections=self.loaded.layout != "simple")
        sheets_tab.attrs["spans"] = [3, 11]
        inp = [ov for ov in overview if ov[0] in ("Input", "Quality status", "Replicates", "Voltages")]
        dep = [ov for ov in overview if ov[0] in ("Sections", "Composite depth", "Age")]
        pca_b = [ov for ov in overview if ov[0] in ("Element pool", "Voltage changes", "PCA", "Ratios crossing voltages")]
        units = [("Section depth (mm)", "position on the section ruler (Avaatech CoreDepth)"),
                 ("Composite depth (cm)", "depth in the core after joining the sections"),
                 (age_t, "age from the age model"),
                 ("<element> (counts)", "peak area counts (Avaatech Area); voltage in the title"),
                 ("clr(X)", "centred log-ratio, dimensionless"),
                 ("ln(a/b)", "natural-log ratio, dimensionless")]
        codes = pd.DataFrame({"Code": list(C.EXCLUSION_CODES), "Meaning": list(C.EXCLUSION_CODES.values())})
        blocks = [("SHEETS IN THIS WORKBOOK", "table", sheets_tab, "#0B5D4A")]
        if attention:
            blocks.append(("ATTENTION", "list", attention, "#C0772B"))
        blocks += [("1 · INPUT", "kv", inp), ("2 · DEPTH AND AGE", "kv", dep), ("3 · ELEMENT POOL AND PCA", "kv", pca_b),
                   ("4 · POOL VERSIONS OF THIS SESSION", "table", vh),
                   ("5 · ELEMENTS (pool in green; amber: doubtful or added by the user)", "table", elements_tab),
                   ("6 · CHOICES", "table", choices_tab),
                   ("7 · DATA CHECK (step 0; the data are never changed)", "table",
                    dc if len(dc) else pd.DataFrame({"Result": ["No problem found"]})),
                   ("8 · FIGURES", "table", fig_tab), ("9 · ISSUES", "table", iss_tab),
                   ("10 · UNITS", "kv", units), ("11 · EXCLUSION CODES", "table", codes),
                   ("12 · REFERENCES", "kv", [(k, v) for k, v in C.REFERENCES.items()])]
        return {
            "title": f"{p.core}  ·  {C.APP_NAME} {C.VERSION}",
            "subtitle": f"Session {ses.stamp}  ·  pool v{ses.pool_version}  ·  {self.status}",
            "logo": str(F.ASSETS / "core_explorer_lockup.png"),
            "kpis": self.cards(),
            "blocks": blocks,
        }

    def voltage_sheet_names(self) -> dict:
        """Voltage sheet names in the workbook: '10kV (QF2+QF3 masked)'."""
        qc = self.loaded.mode == "QC"
        choice = self.mres.choice if hasattr(self, "mres") else ""
        return {lab: W.voltage_sheet_name(lab, choice, qc) for lab in self.labels}

    def age_tables(self) -> dict:
        """Tie points (as given), the model every 0.5 cm, and the age at every XRF position."""
        am, u = self.age_model, self.p.age_unit
        if am is None:
            return {}
        ren = lambda df: df.rename(columns=lambda c: f"{c} ({u})" if c.startswith("Age") else c)
        rec = self.pos["Composite_mm"].dropna() / 10
        rate_t = f"Sedimentation rate (cm/{u})"
        sr = A.sed_rate(am)

        def rate_at(depth_cm):
            d = np.asarray(depth_cm, float)
            out = np.full(len(d), np.nan)
            for t_, b_, r_ in sr.itertuples(index=False):
                out[(d >= t_) & (d <= b_)] = r_
            return out

        grid = ren(A.grid(am, 0.5)).rename(columns={"Depth (cm)": "Composite depth (cm)"})
        grid[rate_t] = rate_at(grid["Composite depth (cm)"])
        xrf = self.depth_tab.copy()
        xrf = xrf.assign(**{"Section depth (mm)": xrf["Ruler_mm"], "Composite depth (cm)": xrf["Composite_mm"] / 10})
        xrf = xrf[["Section", "Section depth (mm)", "Composite depth (cm)", "Age"] + self.age_cols]
        xrf = ren(xrf.sort_values("Composite depth (cm)").reset_index(drop=True))
        xrf[rate_t] = rate_at(xrf["Composite depth (cm)"])
        tp = am.display_table()
        tp[f"{rate_t}, to the next point"] = list(sr["rate"]) + [np.nan] if len(tp) == len(sr) + 1 else np.nan
        return {"tie_points": tp, "grid": grid, "xrf": xrf, "record": (float(rec.min()), float(rec.max()))}

    # ------------------------------------------------------------ all at once
    def run_all(self, run_dir: Optional[Path] = None) -> dict:
        if not self.step0():
            self.ses.run_dir = Path(run_dir) if run_dir else new_run_dir(self.p.output_root, self.p.core, self.p.layout)
            self.ses.write_files(["Stopped at step 0: blocking problem in the input"])
            return {"run_dir": self.ses.run_dir, "session": self.ses, "blocked": self.check}
        self.step1()
        self.step2()
        self.step3_candidates()
        self.step3_pool()
        self.step4()
        return self.export(run_dir)
